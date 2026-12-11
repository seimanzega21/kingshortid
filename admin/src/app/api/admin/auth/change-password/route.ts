import { NextRequest, NextResponse } from 'next/server';
import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import prisma from '@/lib/prisma';

// POST /api/admin/auth/change-password
export async function POST(request: NextRequest) {
    try {
        const token = request.cookies.get('admin_token')?.value;
        const secret = process.env.JWT_SECRET;

        if (!token || !secret) {
            return NextResponse.json(
                { message: 'Sesi tidak valid. Silakan login ulang.' },
                { status: 401 }
            );
        }

        let payload: { id?: string; role?: string };
        try {
            payload = jwt.verify(token, secret) as { id?: string; role?: string };
        } catch {
            return NextResponse.json(
                { message: 'Sesi kedaluwarsa. Silakan login ulang.' },
                { status: 401 }
            );
        }

        if (!payload.id || payload.role !== 'admin') {
            return NextResponse.json(
                { message: 'Akses ditolak. Hanya administrator yang diizinkan.' },
                { status: 403 }
            );
        }

        const { currentPassword, newPassword } = await request.json();

        if (!currentPassword || !newPassword) {
            return NextResponse.json(
                { message: 'Password lama dan password baru wajib diisi.' },
                { status: 400 }
            );
        }

        if (typeof newPassword !== 'string' || newPassword.length < 8) {
            return NextResponse.json(
                { message: 'Password baru minimal 8 karakter.' },
                { status: 400 }
            );
        }

        if (currentPassword === newPassword) {
            return NextResponse.json(
                { message: 'Password baru tidak boleh sama dengan password lama.' },
                { status: 400 }
            );
        }

        const admin = await prisma.user.findUnique({
            where: { id: payload.id },
            select: { id: true, email: true, password: true, role: true },
        });

        if (!admin || admin.role !== 'admin' || !admin.password) {
            return NextResponse.json(
                { message: 'Akun admin tidak ditemukan.' },
                { status: 404 }
            );
        }

        const isMatch = await bcrypt.compare(currentPassword, admin.password);
        if (!isMatch) {
            return NextResponse.json(
                { message: 'Password lama tidak sesuai.' },
                { status: 400 }
            );
        }

        const hashedPassword = await bcrypt.hash(newPassword, 10);
        await prisma.user.update({
            where: { id: admin.id },
            data: { password: hashedPassword },
        });

        return NextResponse.json({
            success: true,
            message: 'Password berhasil diperbarui.',
        });
    } catch (error) {
        console.error('Change password error:', error);
        return NextResponse.json(
            { message: 'Gagal memperbarui password.' },
            { status: 500 }
        );
    }
}
