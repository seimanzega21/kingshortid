"use client";

import { useEffect, useState } from "react";
import {
    Users,
    Video,
    Film,
    Eye,
    Activity,
    Clock,
    Wifi,
    Database,
    Zap,
    Crown,
    ArrowUpRight,
    ChevronDown,
} from "lucide-react";
import Link from "next/link";
import { Skeleton } from "@/components/ui/skeleton";

interface DashboardData {
    stats: {
        totalUsers: number;
        activeUsers?: {
            h12: number;
            h24: number;
            yesterday: number;
            d7: number;
            d30: number;
        };
        onlineUsers: number;
        activeVip: number;
        totalDramas: number;
        activeDramas: number;
        inactiveDramas: number;
        totalEpisodes: number;
        totalViews: number;
    };
    recentUsers: Array<{ id: string; name: string; email: string; role: string; createdAt: string }>;
    popularDramas: Array<{ id: string; title: string; cover: string; views: number }>;
    recentDramas: Array<{ id: string; title: string; cover: string; totalEpisodes: number; createdAt: string; genres: string[] | string }>;
    source?: string;
}

interface HealthData {
    status: string;
    database: { connected: boolean; type: string; latency?: number; error?: string };
}

export default function Dashboard() {
    const [data, setData] = useState<DashboardData | null>(null);
    const [loading, setLoading] = useState(true);
    const [health, setHealth] = useState<HealthData | null>(null);

    useEffect(() => {
        fetch("/api/dashboard")
            .then((r) => r.json())
            .then(setData)
            .catch(console.error)
            .finally(() => setLoading(false));

        fetch("/api/health")
            .then((r) => r.json())
            .then(setHealth)
            .catch(() =>
                setHealth({
                    status: "error",
                    database: { connected: false, type: "unknown", error: "Unreachable" },
                })
            );
    }, []);

    const s = data?.stats;
    const dbConnected = health?.database?.connected;

    return (
        <div className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-[1600px] mx-auto">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                    <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">Dashboard</h1>
                    <p className="text-zinc-400 mt-0.5 text-xs sm:text-sm">
                        Ringkasan performa real-time platform KingShort.
                    </p>
                </div>
                <div className="flex items-center gap-2 flex-wrap">
                    <div
                        className={`flex items-center gap-2 rounded-full px-3.5 py-1.5 border text-xs font-medium transition-colors ${
                            health === null
                                ? "bg-zinc-900/80 border-white/[0.08] text-zinc-400"
                                : dbConnected
                                ? "bg-emerald-500/10 border-emerald-500/25 text-emerald-400"
                                : "bg-rose-500/10 border-rose-500/25 text-rose-400"
                        }`}
                    >
                        <Database size={13} />
                        <span>{health === null ? "Checking..." : dbConnected ? "Supabase" : "DB Error"}</span>
                        {health?.database?.latency !== undefined && (
                            <span className="text-[10px] text-zinc-400 flex items-center gap-0.5 pl-1 border-l border-white/10">
                                <Zap size={9} className="text-amber-400" /> {health.database.latency}ms
                            </span>
                        )}
                    </div>

                    {data?.source && (
                        <div className="flex items-center gap-2 bg-[#111114] rounded-full px-3.5 py-1.5 border border-white/[0.08] text-xs font-medium text-emerald-400">
                            <span className="relative flex h-2 w-2">
                                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                                <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
                            </span>
                            <span>Live</span>
                        </div>
                    )}
                </div>
            </div>

            {/* Main Stats Grid: 2 cols on mobile, 3 on tablet/laptop, 6 on wide desktop */}
            <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3 sm:gap-4">
                {loading ? (
                    Array(6)
                        .fill(0)
                        .map((_, i) => <Skeleton key={i} className="h-[116px] rounded-2xl bg-zinc-900" />)
                ) : (
                    <>
                        <StatCard label="Total Users" value={s?.totalUsers || 0} icon={Users} accent="sky" href="/users" />
                        {s?.activeUsers && typeof s.activeUsers === "object" && "h24" in s.activeUsers ? (
                            <ActiveUsersCard activeUsers={s.activeUsers} />
                        ) : (
                            <StatCard label="User Online" value={s?.onlineUsers || 0} icon={Wifi} accent="emerald" href="/users/online" />
                        )}
                        <StatCard label="VIP Aktif" value={s?.activeVip || 0} icon={Crown} accent="amber" href="/users" />
                        <StatCard label="Drama Aktif" value={s?.activeDramas || 0} icon={Film} accent="gold" href="/dramas" />
                        <StatCard label="Total Episode" value={s?.totalEpisodes || 0} icon={Video} accent="teal" href="/dramas" />
                        <StatCard label="Total Views" value={s?.totalViews || 0} icon={Eye} accent="orange" href="/analytics" />
                    </>
                )}
            </div>

            {/* Two Column Layout: Popular Dramas & Recent Users */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
                {/* Popular Dramas */}
                <div className="lg:col-span-8 rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-6">
                    <div className="flex items-center justify-between mb-4 sm:mb-5">
                        <div>
                            <h3 className="text-base sm:text-lg font-semibold text-white">Drama Terpopuler</h3>
                            <p className="text-xs text-zinc-500">Top 4 drama dengan penayangan tertinggi</p>
                        </div>
                        <Link
                            href="/dramas"
                            className="inline-flex items-center gap-1 text-xs font-medium text-amber-400 hover:text-amber-300 transition-colors"
                        >
                            <span>Lihat Semua</span>
                            <ArrowUpRight size={14} />
                        </Link>
                    </div>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4">
                        {loading ? (
                            Array(4)
                                .fill(0)
                                .map((_, i) => <Skeleton key={i} className="aspect-[2/3] rounded-xl bg-zinc-900" />)
                        ) : data?.popularDramas?.length ? (
                            data.popularDramas.slice(0, 4).map((d, idx) => (
                                <Link
                                    key={d.id}
                                    href={`/dramas/${d.id}`}
                                    className="group relative aspect-[2/3] rounded-xl overflow-hidden bg-zinc-900 ring-1 ring-white/[0.06] hover:ring-amber-500/40 transition-all"
                                >
                                    {d.cover ? (
                                        <img
                                            src={d.cover}
                                            alt={d.title}
                                            className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
                                            referrerPolicy="no-referrer"
                                            onError={(e) => {
                                                (e.target as HTMLImageElement).style.display = "none";
                                            }}
                                        />
                                    ) : null}
                                    <div className="absolute top-2 left-2 h-6 w-6 rounded-lg bg-black/75 backdrop-blur-md border border-amber-500/30 flex items-center justify-center text-[11px] font-bold text-amber-400">
                                        #{idx + 1}
                                    </div>
                                    <div className="absolute inset-0 bg-gradient-to-t from-black/95 via-black/25 to-transparent" />
                                    <div className="absolute bottom-2.5 left-2.5 right-2.5">
                                        <h4 className="text-white font-semibold text-xs leading-snug line-clamp-2 group-hover:text-amber-300 transition-colors">
                                            {d.title}
                                        </h4>
                                        <p className="text-[11px] text-zinc-400 flex items-center gap-1 mt-1">
                                            <Eye size={10} className="text-amber-400" />
                                            <span>{d.views.toLocaleString()}</span>
                                        </p>
                                    </div>
                                </Link>
                            ))
                        ) : (
                            <p className="text-zinc-500 text-sm col-span-full py-8 text-center">Belum ada data drama.</p>
                        )}
                    </div>
                </div>

                {/* Recent Users */}
                <div className="lg:col-span-4 rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-6 flex flex-col">
                    <div className="flex items-center justify-between mb-4 sm:mb-5">
                        <div>
                            <h3 className="text-base sm:text-lg font-semibold text-white">User Terbaru</h3>
                            <p className="text-xs text-zinc-500">Pendaftar terakhir di aplikasi</p>
                        </div>
                        <Link
                            href="/users"
                            className="inline-flex items-center gap-1 text-xs font-medium text-amber-400 hover:text-amber-300 transition-colors"
                        >
                            <span>Semua</span>
                            <ArrowUpRight size={14} />
                        </Link>
                    </div>
                    <div className="space-y-2.5 flex-1">
                        {loading ? (
                            Array(5)
                                .fill(0)
                                .map((_, i) => <Skeleton key={i} className="h-12 w-full rounded-xl bg-zinc-900" />)
                        ) : data?.recentUsers?.length ? (
                            data.recentUsers.map((u) => (
                                <Link
                                    key={u.id}
                                    href={`/users/${u.id}`}
                                    className="flex gap-3 items-center p-2 -mx-2 rounded-xl hover:bg-white/[0.04] transition-colors"
                                >
                                    <div className="h-9 w-9 rounded-full bg-amber-500/15 border border-amber-500/20 flex items-center justify-center text-amber-400 font-bold text-xs uppercase flex-shrink-0">
                                        {u.name?.substring(0, 2) || "??"}
                                    </div>
                                    <div className="flex-1 min-w-0">
                                        <p className="text-sm font-medium text-white truncate">{u.name}</p>
                                        <p className="text-xs text-zinc-500 truncate">{u.email}</p>
                                    </div>
                                    <span className="text-[11px] text-zinc-500 whitespace-nowrap">
                                        {new Date(u.createdAt).toLocaleDateString("id-ID", { day: "2-digit", month: "short" })}
                                    </span>
                                </Link>
                            ))
                        ) : (
                            <p className="text-zinc-500 text-sm py-8 text-center">Belum ada user.</p>
                        )}
                    </div>
                </div>
            </div>

            {/* Recent Dramas Added */}
            {!loading && data?.recentDramas?.length ? (
                <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-6">
                    <div className="flex items-center justify-between mb-4">
                        <div>
                            <h3 className="text-base sm:text-lg font-semibold text-white">Drama Terbaru Ditambahkan</h3>
                            <p className="text-xs text-zinc-500">Katalog terakhir yang masuk ke database</p>
                        </div>
                    </div>
                    <div className="divide-y divide-white/[0.06]">
                        {data.recentDramas.map((d) => {
                            let parsedGenres: string[] = [];
                            try {
                                parsedGenres = typeof d.genres === "string" ? JSON.parse(d.genres || "[]") : d.genres || [];
                            } catch {
                                parsedGenres = [];
                            }
                            return (
                                <Link
                                    key={d.id}
                                    href={`/dramas/${d.id}`}
                                    className="flex items-center gap-3.5 py-3 hover:bg-white/[0.03] px-2 -mx-2 rounded-xl transition-colors"
                                >
                                    {d.cover ? (
                                        <img
                                            src={d.cover}
                                            alt={d.title}
                                            className="h-12 w-9 rounded-lg object-cover flex-shrink-0 ring-1 ring-white/10"
                                            referrerPolicy="no-referrer"
                                        />
                                    ) : (
                                        <div className="h-12 w-9 rounded-lg bg-zinc-800 flex-shrink-0" />
                                    )}
                                    <div className="flex-1 min-w-0">
                                        <p className="text-white font-medium text-sm truncate">{d.title}</p>
                                        <div className="flex items-center gap-1.5 mt-1 flex-wrap">
                                            {parsedGenres.slice(0, 2).map((g) => (
                                                <span
                                                    key={g}
                                                    className="text-[10px] px-2 py-0.5 rounded-md bg-white/[0.05] text-zinc-400 border border-white/[0.05]"
                                                >
                                                    {g}
                                                </span>
                                            ))}
                                        </div>
                                    </div>
                                    <div className="text-right flex-shrink-0">
                                        <p className="text-xs font-medium text-zinc-300">{d.totalEpisodes} eps</p>
                                        <p className="text-[11px] text-zinc-500 flex items-center justify-end gap-1 mt-0.5">
                                            <Clock size={10} />
                                            <span>{new Date(d.createdAt).toLocaleDateString("id-ID", { day: "2-digit", month: "short" })}</span>
                                        </p>
                                    </div>
                                </Link>
                            );
                        })}
                    </div>
                </div>
            ) : null}
        </div>
    );
}

function StatCard({
    label,
    value,
    icon: Icon,
    accent,
    href,
}: {
    label: string;
    value: number;
    icon: any;
    accent: string;
    href: string;
}) {
    const colors: Record<string, { bg: string; text: string; ring: string }> = {
        sky: { bg: "bg-sky-500/10", text: "text-sky-400", ring: "hover:border-sky-500/30" },
        emerald: { bg: "bg-emerald-500/10", text: "text-emerald-400", ring: "hover:border-emerald-500/30" },
        amber: { bg: "bg-amber-500/10", text: "text-amber-400", ring: "hover:border-amber-500/30" },
        gold: { bg: "bg-yellow-500/10", text: "text-yellow-400", ring: "hover:border-yellow-500/30" },
        teal: { bg: "bg-teal-500/10", text: "text-teal-400", ring: "hover:border-teal-500/30" },
        orange: { bg: "bg-orange-500/10", text: "text-orange-400", ring: "hover:border-orange-500/30" },
    };
    const c = colors[accent] || colors.amber;

    return (
        <Link
            href={href}
            className={`group rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-5 transition-all ${c.ring} hover:bg-[#141418]`}
        >
            <div className="flex items-center justify-between">
                <div className={`p-2 rounded-xl ${c.bg} ${c.text}`}>
                    <Icon size={18} />
                </div>
                <ArrowUpRight size={14} className="text-zinc-600 group-hover:text-zinc-300 transition-colors" />
            </div>
            <h3 className="text-xl sm:text-2xl font-bold text-white mt-3.5 tracking-tight">
                {value.toLocaleString()}
            </h3>
            <p className="text-xs text-zinc-500 mt-0.5 truncate">{label}</p>
        </Link>
    );
}

function ActiveUsersCard({
    activeUsers,
}: {
    activeUsers: { h12: number; h24: number; yesterday: number; d7: number; d30: number };
}) {
    const [period, setPeriod] = useState<"h12" | "h24" | "yesterday" | "d7" | "d30">("h24");
    const [isOpen, setIsOpen] = useState(false);

    const periods = {
        h12: { short: "12j", label: "Aktif (12 Jam)", value: activeUsers.h12 },
        h24: { short: "24j", label: "Aktif (24 Jam)", value: activeUsers.h24 },
        yesterday: { short: "Kmrn", label: "Aktif (Kemarin)", value: activeUsers.yesterday },
        d7: { short: "7h", label: "Aktif (7 Hari)", value: activeUsers.d7 },
        d30: { short: "30h", label: "Aktif (30 Hari)", value: activeUsers.d30 },
    };

    const current = periods[period];

    return (
        <div
            className="relative rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-5 hover:border-emerald-500/30 transition-all select-none cursor-pointer"
            onClick={() => setIsOpen(!isOpen)}
        >
            <div className="flex items-center justify-between gap-2">
                <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400">
                    <Activity size={18} />
                </div>
                <div className="relative">
                    <button
                        type="button"
                        onClick={(e) => {
                            e.stopPropagation();
                            setIsOpen(!isOpen);
                        }}
                        className="text-[11px] font-semibold text-zinc-300 bg-white/[0.05] border border-white/[0.08] rounded-lg px-2 py-1 hover:text-white hover:bg-white/[0.1] transition-colors flex items-center gap-1"
                    >
                        <span>{current.short}</span>
                        <ChevronDown size={11} className="text-zinc-500" />
                    </button>
                    {isOpen && (
                        <div className="absolute right-0 mt-1.5 w-36 bg-[#16161b] border border-white/[0.1] rounded-xl shadow-2xl py-1 z-50">
                            {(Object.keys(periods) as Array<keyof typeof periods>).map((k) => (
                                <button
                                    key={k}
                                    type="button"
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        setPeriod(k);
                                        setIsOpen(false);
                                    }}
                                    className={`w-full text-left px-3 py-2 text-xs hover:bg-white/[0.05] transition-colors flex items-center justify-between ${
                                        period === k ? "text-emerald-400 font-semibold bg-emerald-500/10" : "text-zinc-300"
                                    }`}
                                >
                                    <span>
                                        {k === "h12" && "12 Jam"}
                                        {k === "h24" && "24 Jam"}
                                        {k === "yesterday" && "Kemarin"}
                                        {k === "d7" && "7 Hari"}
                                        {k === "d30" && "30 Hari"}
                                    </span>
                                    <span className="text-[11px] text-zinc-500">{periods[k].value}</span>
                                </button>
                            ))}
                        </div>
                    )}
                </div>
            </div>
            <h3 className="text-xl sm:text-2xl font-bold text-white mt-3.5 tracking-tight">
                {current.value.toLocaleString()}
            </h3>
            <p className="text-xs text-zinc-500 mt-0.5 truncate">{current.label}</p>
        </div>
    );
}
