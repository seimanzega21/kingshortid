import { NextRequest, NextResponse } from 'next/server';
import prisma from '@/lib/prisma';

function escapeCsv(val: unknown): string {
    const str = String(val ?? '');
    if (str.includes(',') || str.includes('"') || str.includes('\n')) {
        return `"${str.replace(/"/g, '""')}"`;
    }
    return str;
}

/**
 * GET /api/analytics/export?period=7d|30d|90d
 * Downloads a clean CSV report of KingShort overview + top dramas.
 * Protected by middleware.ts (admin_token cookie required).
 */
export async function GET(request: NextRequest) {
    try {
        const period = request.nextUrl.searchParams.get('period') || '7d';
        const days = period === '90d' ? 90 : period === '30d' ? 30 : 7;
        const startDate = new Date(Date.now() - days * 24 * 60 * 60 * 1000);

        const [totalUsers, newUsers, totalDramas, totalEpisodes, topDramas] = await Promise.all([
            prisma.user.count(),
            prisma.user.count({ where: { createdAt: { gte: startDate } } }),
            prisma.drama.count({ where: { isActive: true } }),
            prisma.episode.count({ where: { isActive: true } }),
            prisma.drama.findMany({
                where: { isActive: true },
                orderBy: { views: 'desc' },
                take: 25,
                select: {
                    title: true,
                    views: true,
                    totalEpisodes: true,
                    rating: true,
                    status: true,
                    isVip: true,
                },
            }),
        ]);

        const lines: string[] = [];
        lines.push('KINGSHORT ANALYTICS REPORT');
        lines.push(`Periode,${days} Hari Terakhir`);
        lines.push(`Tanggal Export,${new Date().toISOString()}`);
        lines.push('');
        lines.push('RINGKASAN,NILAI');
        lines.push(`Total Pengguna,${totalUsers}`);
        lines.push(`Pengguna Baru (${days} Hari),${newUsers}`);
        lines.push(`Total Drama Aktif,${totalDramas}`);
        lines.push(`Total Episode Aktif,${totalEpisodes}`);
        lines.push('');
        lines.push('TOP 25 DRAMA TERPOPULER');
        lines.push('No,Judul Drama,Views,Total Episode,Rating,Status,VIP');

        topDramas.forEach((d, idx) => {
            lines.push([
                idx + 1,
                escapeCsv(d.title),
                d.views ?? 0,
                d.totalEpisodes ?? 0,
                Number(d.rating || 0).toFixed(1),
                d.status || 'ongoing',
                d.isVip ? 'Ya' : 'Tidak',
            ].join(','));
        });

        const csv = '\uFEFF' + lines.join('\n');
        const dateTag = new Date().toISOString().slice(0, 10);

        return new NextResponse(csv, {
            headers: {
                'Content-Type': 'text/csv; charset=utf-8',
                'Content-Disposition': `attachment; filename="kingshort-analytics-${period}-${dateTag}.csv"`,
            },
        });
    } catch (error) {
        console.error('Error exporting analytics:', error);
        return NextResponse.json(
            { error: 'Gagal mengekspor laporan analitik' },
            { status: 500 }
        );
    }
}
