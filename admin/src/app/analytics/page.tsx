"use client";

import { useState, useEffect } from "react";
import {
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    AreaChart,
    Area,
} from "recharts";
import { Download, Eye, Users, Film, Coins, Loader2, Star } from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";

interface AnalyticsData {
    viewershipData: Array<{ name: string; date: string; value: number }>;
    userGrowthData: Array<{ name: string; date: string; value: number }>;
    topDramas: Array<{ id: string; title: string; views: number; rating: number; episodes: number }>;
    stats: {
        totalViews: number;
        totalUsers: number;
        totalDramas: number;
        totalRevenue: number;
    };
}

export default function AnalyticsPage() {
    const [data, setData] = useState<AnalyticsData | null>(null);
    const [loading, setLoading] = useState(true);
    const [exporting, setExporting] = useState(false);
    const [period, setPeriod] = useState("7d");

    useEffect(() => {
        const loadAnalytics = async () => {
            setLoading(true);
            try {
                const token = localStorage.getItem("token") || "";
                const res = await fetch(`/api/analytics?period=${period}`, {
                    headers: { Authorization: `Bearer ${token}` },
                });
                if (!res.ok) throw new Error("Failed to load analytics");
                const json = await res.json();
                setData(json);
            } catch (error) {
                console.error("Failed to load analytics:", error);
                toast.error("Gagal memuat data analitik");
            } finally {
                setLoading(false);
            }
        };
        loadAnalytics();
    }, [period]);

    const handleExport = async () => {
        setExporting(true);
        const toastId = toast.loading("Menyiapkan laporan CSV...");
        try {
            const res = await fetch(`/api/analytics/export?period=${period}`);
            if (!res.ok) throw new Error("Export gagal");
            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = `kingshort-analytics-${period}-${new Date().toISOString().slice(0, 10)}.csv`;
            document.body.appendChild(a);
            a.click();
            a.remove();
            URL.revokeObjectURL(url);
            toast.success("Laporan CSV berhasil diunduh!", { id: toastId });
        } catch {
            toast.error("Gagal mengekspor laporan", { id: toastId });
        } finally {
            setExporting(false);
        }
    };

    const formatNumber = (num: number) => {
        if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
        if (num >= 1000) return `${(num / 1000).toFixed(1)}k`;
        return num.toString();
    };

    const formatRevenue = (num: number) => {
        if (num >= 1000000000) return `Rp ${(num / 1000000000).toFixed(1)}M`;
        if (num >= 1000000) return `Rp ${(num / 1000000).toFixed(1)}jt`;
        if (num >= 1000) return `Rp ${(num / 1000).toFixed(0)}rb`;
        return `Rp ${num.toFixed(0)}`;
    };

    if (loading) {
        return (
            <div className="p-8 flex items-center justify-center min-h-[60vh]">
                <Loader2 className="animate-spin text-amber-500" size={38} />
            </div>
        );
    }

    return (
        <div className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-[1500px] mx-auto">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">Analitik & Laporan</h1>
                    <p className="text-xs sm:text-sm text-zinc-400 mt-0.5">
                        Pantau performa penayangan, pertumbuhan pengguna, dan konten terpopuler.
                    </p>
                </div>
                <div className="flex items-center gap-2.5 flex-wrap">
                    <select
                        value={period}
                        onChange={(e) => setPeriod(e.target.value)}
                        className="flex-1 sm:flex-none bg-[#111114] border border-white/[0.1] text-zinc-200 px-3.5 py-2.5 rounded-xl text-xs sm:text-sm focus:outline-none focus:border-amber-500/50"
                    >
                        <option value="7d">7 Hari Terakhir</option>
                        <option value="30d">30 Hari Terakhir</option>
                        <option value="90d">90 Hari Terakhir</option>
                    </select>
                    <button
                        onClick={handleExport}
                        disabled={exporting}
                        className="flex-1 sm:flex-none inline-flex items-center justify-center gap-2 bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black px-4 py-2.5 rounded-xl text-xs sm:text-sm font-bold shadow-lg shadow-amber-500/20 disabled:opacity-60 transition-all cursor-pointer"
                    >
                        {exporting ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />}
                        <span>Export CSV</span>
                    </button>
                </div>
            </div>

            {/* Stats Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
                <StatCard title="Total Views" value={formatNumber(data?.stats.totalViews || 0)} icon={Eye} color="text-sky-400" bg="bg-sky-500/10" />
                <StatCard title="Total Users" value={formatNumber(data?.stats.totalUsers || 0)} icon={Users} color="text-emerald-400" bg="bg-emerald-500/10" />
                <StatCard title="Total Drama" value={formatNumber(data?.stats.totalDramas || 0)} icon={Film} color="text-amber-400" bg="bg-amber-500/10" />
                <StatCard title="Total Revenue" value={formatRevenue(data?.stats.totalRevenue || 0)} icon={Coins} color="text-yellow-400" bg="bg-yellow-500/10" />
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                {/* Viewership Trend */}
                <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-6">
                    <h3 className="text-base font-semibold text-white mb-5">Tren Penonton</h3>
                    <div className="h-[260px] sm:h-[300px] w-full">
                        {data?.viewershipData && data.viewershipData.length > 0 ? (
                            <ResponsiveContainer width="100%" height="100%">
                                <AreaChart data={data.viewershipData}>
                                    <defs>
                                        <linearGradient id="colorViewsGold" x1="0" y1="0" x2="0" y2="1">
                                            <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.55} />
                                            <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
                                        </linearGradient>
                                    </defs>
                                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                                    <XAxis dataKey="name" stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} />
                                    <YAxis stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} width={36} />
                                    <Tooltip
                                        contentStyle={{
                                            backgroundColor: "#16161b",
                                            borderColor: "rgba(255,255,255,0.1)",
                                            borderRadius: "12px",
                                            color: "#fff",
                                            fontSize: "12px",
                                        }}
                                    />
                                    <Area type="monotone" dataKey="value" stroke="#f59e0b" strokeWidth={2.2} fillOpacity={1} fill="url(#colorViewsGold)" />
                                </AreaChart>
                            </ResponsiveContainer>
                        ) : (
                            <div className="h-full flex items-center justify-center text-sm text-zinc-500">Belum ada data</div>
                        )}
                    </div>
                </div>

                {/* User Growth */}
                <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-6">
                    <h3 className="text-base font-semibold text-white mb-5">Pertumbuhan Pengguna</h3>
                    <div className="h-[260px] sm:h-[300px] w-full">
                        {data?.userGrowthData && data.userGrowthData.length > 0 ? (
                            <ResponsiveContainer width="100%" height="100%">
                                <BarChart data={data.userGrowthData}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
                                    <XAxis dataKey="name" stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} />
                                    <YAxis stroke="#71717a" fontSize={11} tickLine={false} axisLine={false} width={36} />
                                    <Tooltip
                                        cursor={{ fill: "rgba(255,255,255,0.04)" }}
                                        contentStyle={{
                                            backgroundColor: "#16161b",
                                            borderColor: "rgba(255,255,255,0.1)",
                                            borderRadius: "12px",
                                            color: "#fff",
                                            fontSize: "12px",
                                        }}
                                    />
                                    <Bar dataKey="value" fill="#10b981" radius={[6, 6, 0, 0]} barSize={period === "7d" ? 28 : period === "30d" ? 11 : 6} />
                                </BarChart>
                            </ResponsiveContainer>
                        ) : (
                            <div className="h-full flex items-center justify-center text-sm text-zinc-500">Belum ada data</div>
                        )}
                    </div>
                </div>
            </div>

            {/* Top Content */}
            <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-6">
                <h3 className="text-base font-semibold text-white mb-4">Konten Terpopuler</h3>

                {/* Mobile Card List */}
                <div className="space-y-2.5 md:hidden">
                    {data?.topDramas?.length ? (
                        data.topDramas.map((drama, i) => (
                            <Link
                                key={drama.id}
                                href={`/dramas/${drama.id}`}
                                className="flex items-center gap-3 rounded-xl bg-black/40 border border-white/[0.06] p-3 hover:border-amber-500/30 transition-colors"
                            >
                                <span className="h-7 w-7 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-400 font-bold text-xs flex items-center justify-center flex-shrink-0">
                                    {i + 1}
                                </span>
                                <div className="flex-1 min-w-0">
                                    <p className="text-sm font-semibold text-white truncate">{drama.title}</p>
                                    <p className="text-xs text-zinc-500 mt-0.5">
                                        {formatNumber(drama.views)} views · {drama.episodes} eps
                                    </p>
                                </div>
                                <span className="inline-flex items-center gap-1 text-xs font-semibold text-amber-400">
                                    <Star size={12} className="fill-amber-400" />
                                    {Number(drama.rating || 0).toFixed(1)}
                                </span>
                            </Link>
                        ))
                    ) : (
                        <p className="py-8 text-center text-sm text-zinc-500">Belum ada data drama</p>
                    )}
                </div>

                {/* Desktop / iPad Table */}
                <div className="hidden md:block overflow-x-auto">
                    <table className="w-full text-left text-sm">
                        <thead className="text-xs uppercase text-zinc-500 border-b border-white/[0.07]">
                            <tr>
                                <th className="pb-3 font-semibold w-12">#</th>
                                <th className="pb-3 font-semibold">Judul Drama</th>
                                <th className="pb-3 font-semibold">Views</th>
                                <th className="pb-3 font-semibold">Episode</th>
                                <th className="pb-3 font-semibold text-right">Rating</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-white/[0.06]">
                            {data?.topDramas?.length ? (
                                data.topDramas.map((drama, i) => (
                                    <tr key={drama.id} className="hover:bg-white/[0.03] transition-colors">
                                        <td className="py-3.5 text-zinc-500 font-medium">{i + 1}</td>
                                        <td className="py-3.5 font-medium text-white">
                                            <Link href={`/dramas/${drama.id}`} className="hover:text-amber-400 transition-colors">
                                                {drama.title}
                                            </Link>
                                        </td>
                                        <td className="py-3.5 text-zinc-300">{formatNumber(drama.views)}</td>
                                        <td className="py-3.5 text-zinc-400">{drama.episodes} eps</td>
                                        <td className="py-3.5 text-right">
                                            <span className="inline-flex items-center justify-end gap-1 text-amber-400 font-medium">
                                                <Star size={13} className="fill-amber-400" />
                                                {Number(drama.rating || 0).toFixed(1)}
                                            </span>
                                        </td>
                                    </tr>
                                ))
                            ) : (
                                <tr>
                                    <td colSpan={5} className="py-8 text-center text-zinc-500">
                                        Belum ada data drama
                                    </td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}

function StatCard({ title, value, icon: Icon, color, bg }: any) {
    return (
        <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-5">
            <div className="flex items-center gap-3">
                <div className={`p-2.5 rounded-xl ${bg} ${color} flex-shrink-0`}>
                    <Icon size={18} />
                </div>
                <div className="min-w-0">
                    <p className="text-xs text-zinc-400 truncate">{title}</p>
                    <p className="text-xl sm:text-2xl font-bold text-white tracking-tight mt-0.5">{value}</p>
                </div>
            </div>
        </div>
    );
}
