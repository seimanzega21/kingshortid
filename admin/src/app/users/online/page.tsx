"use client";

import { useState, useEffect, useCallback } from "react";
import { RefreshCw, Wifi, Crown, UserX, Chrome, Clock } from "lucide-react";
import Link from "next/link";
import { Skeleton } from "@/components/ui/skeleton";

interface OnlineUser {
    id: string;
    name: string;
    email: string;
    provider: string;
    isGuest: boolean;
    vipStatus: boolean;
    lastSeen: string | null;
}

export default function OnlineUsersPage() {
    const [users, setUsers] = useState<OnlineUser[]>([]);
    const [total, setTotal] = useState(0);
    const [loading, setLoading] = useState(true);
    const [autoRefresh, setAutoRefresh] = useState(true);

    const fetchOnlineUsers = useCallback(async () => {
        try {
            const res = await fetch("/api/users/online");
            if (res.ok) {
                const data = await res.json();
                setUsers(data.users || []);
                setTotal(data.total || 0);
            }
        } catch {
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchOnlineUsers();
    }, [fetchOnlineUsers]);

    useEffect(() => {
        if (!autoRefresh) return;
        const interval = setInterval(fetchOnlineUsers, 30000);
        return () => clearInterval(interval);
    }, [autoRefresh, fetchOnlineUsers]);

    const formatLastSeen = (dateStr: string | null) => {
        if (!dateStr) return "—";
        const diff = Math.floor((Date.now() - new Date(dateStr).getTime()) / 1000);
        if (diff < 60) return "Baru saja";
        if (diff < 300) return `${Math.floor(diff / 60)} menit lalu`;
        return new Date(dateStr).toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" });
    };

    return (
        <div className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-6xl mx-auto">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
                <div>
                    <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">Online Users</h1>
                    <p className="text-zinc-400 text-xs sm:text-sm mt-0.5">
                        Pengguna yang aktif di aplikasi dalam 5 menit terakhir.
                    </p>
                </div>

                <div className="flex items-center gap-3 flex-wrap">
                    <div className="flex items-center gap-2.5 bg-[#111114] border border-white/[0.08] rounded-xl px-4 py-2">
                        <div className="p-1.5 bg-emerald-500/15 rounded-lg text-emerald-400">
                            <Wifi size={16} />
                        </div>
                        <div>
                            <p className="text-[10px] text-zinc-500 font-bold uppercase tracking-wider">Online</p>
                            <p className="text-lg font-bold text-white leading-tight">{total}</p>
                        </div>
                    </div>

                    <button
                        onClick={fetchOnlineUsers}
                        className="p-2.5 rounded-xl bg-[#111114] border border-white/[0.08] text-zinc-400 hover:text-amber-400 hover:border-amber-500/30 transition-colors cursor-pointer"
                        title="Refresh sekarang"
                    >
                        <RefreshCw size={17} />
                    </button>

                    <label className="flex items-center gap-2 text-xs text-zinc-400 cursor-pointer select-none">
                        <input
                            type="checkbox"
                            checked={autoRefresh}
                            onChange={(e) => setAutoRefresh(e.target.checked)}
                            className="rounded border-zinc-600 bg-zinc-800 accent-amber-500"
                        />
                        <span>Auto 30s</span>
                    </label>
                </div>
            </div>

            {/* Mobile Card List */}
            <div className="space-y-2.5 md:hidden">
                {loading ? (
                    Array(4)
                        .fill(0)
                        .map((_, i) => <Skeleton key={i} className="h-20 rounded-2xl bg-zinc-900" />)
                ) : users.length > 0 ? (
                    users.map((user) => (
                        <Link
                            key={user.id}
                            href={`/users/${user.id}`}
                            className="flex items-center gap-3 rounded-2xl border border-white/[0.07] bg-[#111114] p-3.5 hover:border-amber-500/30 transition-colors"
                        >
                            <div className="relative flex-shrink-0">
                                <div className="h-10 w-10 rounded-full bg-amber-500/15 border border-amber-500/25 flex items-center justify-center text-amber-400 font-bold text-xs uppercase">
                                    {user.name?.substring(0, 2) || "??"}
                                </div>
                                <span className="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full bg-emerald-500 ring-2 ring-[#111114]" />
                            </div>
                            <div className="flex-1 min-w-0">
                                <div className="flex items-center gap-1.5">
                                    <p className="font-semibold text-white text-sm truncate">{user.name}</p>
                                    {user.vipStatus && (
                                        <Crown size={12} className="text-amber-400 flex-shrink-0" />
                                    )}
                                </div>
                                <p className="text-xs text-zinc-500 truncate">{user.email}</p>
                            </div>
                            <span className="text-[11px] text-zinc-400 whitespace-nowrap">
                                {formatLastSeen(user.lastSeen)}
                            </span>
                        </Link>
                    ))
                ) : (
                    <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-10 text-center text-zinc-500">
                        <Wifi className="mx-auto mb-2 text-zinc-600" size={28} />
                        <p className="text-sm">Tidak ada pengguna online saat ini.</p>
                    </div>
                )}
            </div>

            {/* Desktop / iPad Table */}
            <div className="hidden md:block rounded-2xl border border-white/[0.07] bg-[#111114] overflow-hidden">
                <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm whitespace-nowrap">
                        <thead className="bg-black/40 border-b border-white/[0.07] text-xs uppercase text-zinc-500">
                            <tr>
                                <th className="px-5 py-3.5 font-semibold w-14">Live</th>
                                <th className="px-5 py-3.5 font-semibold">Pengguna</th>
                                <th className="px-5 py-3.5 font-semibold">Tipe</th>
                                <th className="px-5 py-3.5 font-semibold">VIP</th>
                                <th className="px-5 py-3.5 font-semibold text-right">Terakhir Aktif</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-white/[0.06]">
                            {loading ? (
                                Array(5)
                                    .fill(0)
                                    .map((_, i) => (
                                        <tr key={i}>
                                            <td className="px-5 py-4"><Skeleton className="h-3 w-3 rounded-full bg-zinc-800" /></td>
                                            <td className="px-5 py-4"><Skeleton className="h-9 w-48 bg-zinc-800" /></td>
                                            <td className="px-5 py-4"><Skeleton className="h-6 w-16 bg-zinc-800" /></td>
                                            <td className="px-5 py-4"><Skeleton className="h-6 w-12 bg-zinc-800" /></td>
                                            <td className="px-5 py-4"><Skeleton className="h-4 w-24 ml-auto bg-zinc-800" /></td>
                                        </tr>
                                    ))
                            ) : users.length > 0 ? (
                                users.map((user) => (
                                    <tr key={user.id} className="hover:bg-white/[0.03] transition-colors">
                                        <td className="px-5 py-3.5">
                                            <span className="relative flex h-2.5 w-2.5">
                                                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                                                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500" />
                                            </span>
                                        </td>
                                        <td className="px-5 py-3.5">
                                            <Link href={`/users/${user.id}`} className="flex items-center gap-3 group">
                                                <div className="h-9 w-9 rounded-full bg-amber-500/15 border border-amber-500/20 flex items-center justify-center text-amber-400 font-bold text-xs uppercase flex-shrink-0">
                                                    {user.name?.substring(0, 2) || "??"}
                                                </div>
                                                <div className="min-w-0">
                                                    <p className="font-semibold text-white group-hover:text-amber-400 transition-colors truncate">
                                                        {user.name}
                                                    </p>
                                                    <p className="text-zinc-500 text-xs truncate">{user.email}</p>
                                                </div>
                                            </Link>
                                        </td>
                                        <td className="px-5 py-3.5">
                                            {user.isGuest ? (
                                                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-orange-500/10 text-orange-400 border border-orange-500/20">
                                                    <UserX size={11} /> Tamu
                                                </span>
                                            ) : user.provider === "google" ? (
                                                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-sky-500/10 text-sky-400 border border-sky-500/20">
                                                    <Chrome size={11} /> Google
                                                </span>
                                            ) : (
                                                <span className="text-xs text-emerald-400">Email</span>
                                            )}
                                        </td>
                                        <td className="px-5 py-3.5">
                                            {user.vipStatus ? (
                                                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-500/15 text-amber-400 border border-amber-500/25">
                                                    <Crown size={11} /> VIP
                                                </span>
                                            ) : (
                                                <span className="text-zinc-600 text-xs">—</span>
                                            )}
                                        </td>
                                        <td className="px-5 py-3.5 text-right">
                                            <span className="inline-flex items-center gap-1.5 text-zinc-400 text-xs">
                                                <Clock size={12} className="text-zinc-500" />
                                                {formatLastSeen(user.lastSeen)}
                                            </span>
                                        </td>
                                    </tr>
                                ))
                            ) : (
                                <tr>
                                    <td colSpan={5} className="px-6 py-12 text-center text-zinc-500">
                                        <Wifi className="mx-auto mb-2 text-zinc-600" size={30} />
                                        <p>Tidak ada pengguna online saat ini.</p>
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
