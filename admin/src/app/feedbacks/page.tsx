"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Circle, MessageSquare, Search, Trash2, Check } from "lucide-react";
import { toast } from "sonner";

interface Feedback {
    id: string;
    message: string;
    status: "unread" | "read" | "resolved";
    createdAt: string;
    user: {
        id: string;
        name: string;
        email: string;
    } | null;
}

export default function FeedbacksPage() {
    const [feedbacks, setFeedbacks] = useState<Feedback[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [filter, setFilter] = useState<"all" | "unread" | "read">("all");
    const [search, setSearch] = useState("");

    const formatDate = (dateString: string) => {
        const date = new Date(dateString);
        return new Intl.DateTimeFormat("id-ID", {
            day: "2-digit",
            month: "short",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit",
        }).format(date);
    };

    const fetchFeedbacks = async () => {
        try {
            const token = localStorage.getItem("token") || "";
            const res = await fetch("/api/admin/feedbacks", {
                headers: { Authorization: `Bearer ${token}` },
            });
            if (!res.ok) throw new Error("Gagal mengambil data");
            const data = await res.json();
            setFeedbacks(data.feedbacks || []);
        } catch {
            toast.error("Gagal memuat data kotak saran");
        } finally {
            setIsLoading(false);
        }
    };

    useEffect(() => {
        fetchFeedbacks();
    }, []);

    const markAsRead = async (feedbackId: string, currentStatus: string) => {
        if (currentStatus === "read") return;
        try {
            const token = localStorage.getItem("token") || "";
            const res = await fetch(`/api/admin/feedbacks/${feedbackId}`, {
                method: "PUT",
                headers: {
                    Authorization: `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ status: "read" }),
            });
            if (!res.ok) throw new Error("Gagal update");
            setFeedbacks((prev) => prev.map((f) => (f.id === feedbackId ? { ...f, status: "read" } : f)));
            toast.success("Pesan ditandai sudah dibaca");
        } catch {
            toast.error("Gagal memperbarui status pesan");
        }
    };

    const deleteFeedback = async (feedbackId: string) => {
        if (!confirm("Hapus pesan saran ini secara permanen?")) return;
        try {
            const token = localStorage.getItem("token") || "";
            const res = await fetch(`/api/admin/feedbacks/${feedbackId}`, {
                method: "DELETE",
                headers: { Authorization: `Bearer ${token}` },
            });
            if (!res.ok) throw new Error("Gagal hapus");
            setFeedbacks((prev) => prev.filter((f) => f.id !== feedbackId));
            toast.success("Pesan berhasil dihapus");
        } catch {
            toast.error("Gagal menghapus pesan saran");
        }
    };

    const unreadCount = feedbacks.filter((f) => f.status === "unread").length;
    const filtered = feedbacks.filter((f) => {
        if (filter === "unread" && f.status !== "unread") return false;
        if (filter === "read" && f.status === "unread") return false;
        if (search.trim()) {
            const q = search.toLowerCase();
            const matchMsg = f.message?.toLowerCase().includes(q);
            const matchName = f.user?.name?.toLowerCase().includes(q);
            const matchEmail = f.user?.email?.toLowerCase().includes(q);
            if (!matchMsg && !matchName && !matchEmail) return false;
        }
        return true;
    });

    return (
        <div className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-6xl mx-auto">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                    <div className="h-11 w-11 rounded-2xl bg-amber-500/15 border border-amber-500/25 flex items-center justify-center text-amber-400 flex-shrink-0">
                        <MessageSquare size={21} />
                    </div>
                    <div>
                        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">Kotak Saran</h1>
                        <p className="text-xs sm:text-sm text-zinc-400 mt-0.5">
                            Keluhan dan masukan langsung dari pengguna aplikasi mobile.
                        </p>
                    </div>
                </div>
                {unreadCount > 0 && (
                    <span className="w-fit inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 border border-amber-500/30 px-3.5 py-1.5 text-xs font-semibold text-amber-400">
                        <Circle size={8} className="fill-amber-400" />
                        {unreadCount} Belum Dibaca
                    </span>
                )}
            </div>

            {/* Filter & Search Bar */}
            <div className="flex flex-col sm:flex-row gap-3 justify-between">
                <div className="flex gap-1.5 bg-[#111114] border border-white/[0.07] p-1 rounded-xl w-fit">
                    {[
                        { id: "all" as const, label: `Semua (${feedbacks.length})` },
                        { id: "unread" as const, label: `Belum Dibaca (${unreadCount})` },
                        { id: "read" as const, label: `Dibaca (${feedbacks.length - unreadCount})` },
                    ].map((tab) => (
                        <button
                            key={tab.id}
                            onClick={() => setFilter(tab.id)}
                            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors cursor-pointer ${
                                filter === tab.id
                                    ? "bg-amber-500 text-black"
                                    : "text-zinc-400 hover:text-white"
                            }`}
                        >
                            {tab.label}
                        </button>
                    ))}
                </div>

                <div className="relative flex-1 sm:max-w-xs">
                    <Search size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-zinc-500" />
                    <input
                        type="text"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Cari pesan atau pengguna..."
                        className="w-full rounded-xl bg-[#111114] border border-white/[0.08] pl-10 pr-4 py-2 text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-amber-500/50"
                    />
                </div>
            </div>

            {/* Mobile Card View */}
            <div className="space-y-3 md:hidden">
                {isLoading ? (
                    <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-8 text-center text-sm text-zinc-500">
                        Memuat data...
                    </div>
                ) : filtered.length === 0 ? (
                    <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-8 text-center text-sm text-zinc-500">
                        Belum ada pesan saran.
                    </div>
                ) : (
                    filtered.map((item) => (
                        <div
                            key={item.id}
                            className={`rounded-2xl border p-4 space-y-3 ${
                                item.status === "unread"
                                    ? "border-amber-500/25 bg-amber-500/[0.04]"
                                    : "border-white/[0.07] bg-[#111114]"
                            }`}
                        >
                            <div className="flex items-start justify-between gap-2">
                                <div className="min-w-0">
                                    <p className="text-sm font-semibold text-white truncate">
                                        {item.user?.name || "Anonim"}
                                    </p>
                                    <p className="text-xs text-zinc-500 truncate">{item.user?.email || "—"}</p>
                                </div>
                                <span
                                    className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-medium flex-shrink-0 ${
                                        item.status === "unread"
                                            ? "bg-amber-500/15 text-amber-400 border border-amber-500/25"
                                            : "bg-white/[0.05] text-zinc-400 border border-white/[0.08]"
                                    }`}
                                >
                                    {item.status === "unread" ? "Baru" : "Dibaca"}
                                </span>
                            </div>

                            <p className="text-sm text-zinc-200 leading-relaxed whitespace-pre-wrap break-words">
                                {item.message}
                            </p>

                            <div className="flex items-center justify-between pt-2 border-t border-white/[0.06]">
                                <span className="text-[11px] text-zinc-500">{formatDate(item.createdAt)}</span>
                                <div className="flex items-center gap-2">
                                    {item.status === "unread" && (
                                        <button
                                            onClick={() => markAsRead(item.id, item.status)}
                                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-amber-500/15 text-amber-400 text-xs font-semibold"
                                        >
                                            <Check size={13} /> Dibaca
                                        </button>
                                    )}
                                    <button
                                        onClick={() => deleteFeedback(item.id)}
                                        className="p-1.5 rounded-lg bg-rose-500/10 text-rose-400"
                                        aria-label="Hapus"
                                    >
                                        <Trash2 size={14} />
                                    </button>
                                </div>
                            </div>
                        </div>
                    ))
                )}
            </div>

            {/* Desktop / iPad Table View */}
            <div className="hidden md:block rounded-2xl border border-white/[0.07] bg-[#111114] overflow-hidden">
                <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm text-zinc-400">
                        <thead className="bg-black/40 text-xs uppercase text-zinc-500 border-b border-white/[0.07]">
                            <tr>
                                <th className="px-5 py-3.5 font-semibold">Tanggal</th>
                                <th className="px-5 py-3.5 font-semibold">Pengguna</th>
                                <th className="px-5 py-3.5 font-semibold">Pesan</th>
                                <th className="px-5 py-3.5 font-semibold">Status</th>
                                <th className="px-5 py-3.5 font-semibold text-right">Aksi</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-white/[0.06]">
                            {isLoading ? (
                                <tr>
                                    <td colSpan={5} className="px-5 py-10 text-center text-zinc-500">
                                        Memuat data...
                                    </td>
                                </tr>
                            ) : filtered.length === 0 ? (
                                <tr>
                                    <td colSpan={5} className="px-5 py-10 text-center text-zinc-500">
                                        Tidak ada pesan saran yang cocok.
                                    </td>
                                </tr>
                            ) : (
                                filtered.map((item) => (
                                    <tr
                                        key={item.id}
                                        className={`transition-colors ${
                                            item.status === "unread" ? "bg-amber-500/[0.03]" : "hover:bg-white/[0.02]"
                                        }`}
                                    >
                                        <td className="px-5 py-4 whitespace-nowrap text-xs text-zinc-400">
                                            {formatDate(item.createdAt)}
                                        </td>
                                        <td className="px-5 py-4">
                                            {item.user ? (
                                                <div>
                                                    <div className="text-white font-medium">{item.user.name}</div>
                                                    <div className="text-xs text-zinc-500">{item.user.email}</div>
                                                </div>
                                            ) : (
                                                <span className="text-zinc-500">Anonim</span>
                                            )}
                                        </td>
                                        <td className="px-5 py-4">
                                            <div className={`max-w-md ${item.status === "unread" ? "text-white font-medium" : "text-zinc-300"}`}>
                                                {item.message}
                                            </div>
                                        </td>
                                        <td className="px-5 py-4">
                                            <span
                                                className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${
                                                    item.status === "unread"
                                                        ? "bg-amber-500/15 text-amber-400 border border-amber-500/25"
                                                        : "bg-white/[0.05] text-zinc-400 border border-white/[0.08]"
                                                }`}
                                            >
                                                {item.status === "unread" ? (
                                                    <Circle className="h-2.5 w-2.5 fill-amber-400" />
                                                ) : (
                                                    <CheckCircle2 className="h-3 w-3" />
                                                )}
                                                {item.status === "unread" ? "Belum Dibaca" : "Sudah Dibaca"}
                                            </span>
                                        </td>
                                        <td className="px-5 py-4 text-right whitespace-nowrap">
                                            <div className="flex items-center justify-end gap-3">
                                                {item.status === "unread" && (
                                                    <button
                                                        onClick={() => markAsRead(item.id, item.status)}
                                                        className="text-xs font-semibold text-amber-400 hover:text-amber-300 cursor-pointer"
                                                    >
                                                        Tandai Dibaca
                                                    </button>
                                                )}
                                                <button
                                                    onClick={() => deleteFeedback(item.id)}
                                                    className="text-xs font-semibold text-rose-400 hover:text-rose-300 cursor-pointer"
                                                >
                                                    Hapus
                                                </button>
                                            </div>
                                        </td>
                                    </tr>
                                ))
                            )}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}
