"use client";

import { useState, useEffect } from "react";
import { Plus, Trash2, Tags, X, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Skeleton } from "@/components/ui/skeleton";

interface Category {
    id: string;
    name: string;
    slug: string;
    icon?: string;
    order: number;
}

export default function CategoriesPage() {
    const [categories, setCategories] = useState<Category[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [isSaving, setIsSaving] = useState(false);
    const [showModal, setShowModal] = useState(false);

    const [name, setName] = useState("");
    const [slug, setSlug] = useState("");
    const [order, setOrder] = useState(0);

    const fetchCategories = async () => {
        try {
            const res = await fetch("/api/categories");
            const data = await res.json();
            setCategories(Array.isArray(data) ? data : []);
        } catch {
            toast.error("Gagal memuat kategori");
        } finally {
            setIsLoading(false);
        }
    };

    useEffect(() => {
        fetchCategories();
    }, []);

    const handleNameChange = (val: string) => {
        setName(val);
        setSlug(
            val
                .toLowerCase()
                .trim()
                .replace(/[^a-z0-9\s-]/g, "")
                .replace(/\s+/g, "-")
        );
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setIsSaving(true);
        try {
            const res = await fetch("/api/categories", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name: name.trim(), slug: slug.trim(), order }),
            });
            if (!res.ok) throw new Error("Failed");
            toast.success("Kategori berhasil ditambahkan!");
            fetchCategories();
            setShowModal(false);
            setName("");
            setSlug("");
            setOrder(0);
        } catch {
            toast.error("Gagal menambahkan kategori");
        } finally {
            setIsSaving(false);
        }
    };

    const handleDelete = async (id: string, catName: string) => {
        if (!confirm(`Hapus kategori "${catName}"?`)) return;
        try {
            const res = await fetch(`/api/categories/${id}`, { method: "DELETE" });
            if (res.ok) {
                toast.success("Kategori dihapus");
                setCategories((prev) => prev.filter((c) => c.id !== id));
            }
        } catch {
            toast.error("Gagal menghapus kategori");
        }
    };

    return (
        <div className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-5xl mx-auto">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">Genre & Kategori</h1>
                    <p className="text-xs sm:text-sm text-zinc-400 mt-0.5">
                        Atur genre dan urutan kategori pencarian drama di aplikasi.
                    </p>
                </div>
                <button
                    onClick={() => setShowModal(true)}
                    className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black font-bold px-4 py-2.5 text-sm shadow-lg shadow-amber-500/20 transition-all cursor-pointer"
                >
                    <Plus size={17} />
                    <span>Tambah Kategori</span>
                </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
                {/* Mobile Card List */}
                <div className="lg:col-span-8 space-y-2.5 md:hidden">
                    {isLoading ? (
                        Array(4)
                            .fill(0)
                            .map((_, i) => <Skeleton key={i} className="h-16 rounded-2xl bg-zinc-900" />)
                    ) : categories.length > 0 ? (
                        categories.map((item) => (
                            <div
                                key={item.id}
                                className="flex items-center justify-between rounded-2xl border border-white/[0.07] bg-[#111114] p-4"
                            >
                                <div className="flex items-center gap-3 min-w-0">
                                    <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400 flex-shrink-0">
                                        <Tags size={15} />
                                    </div>
                                    <div className="min-w-0">
                                        <p className="font-semibold text-white text-sm truncate">{item.name}</p>
                                        <p className="text-xs text-zinc-500 font-mono truncate">
                                            /{item.slug} · urutan #{item.order}
                                        </p>
                                    </div>
                                </div>
                                <button
                                    onClick={() => handleDelete(item.id, item.name)}
                                    className="p-2 rounded-lg text-zinc-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors"
                                    aria-label="Hapus"
                                >
                                    <Trash2 size={16} />
                                </button>
                            </div>
                        ))
                    ) : (
                        <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-8 text-center text-sm text-zinc-500">
                            Belum ada kategori.
                        </div>
                    )}
                </div>

                {/* Desktop / iPad Table */}
                <div className="hidden md:block lg:col-span-8 rounded-2xl border border-white/[0.07] bg-[#111114] overflow-hidden">
                    <table className="w-full text-left text-sm">
                        <thead className="bg-black/40 border-b border-white/[0.07] text-xs uppercase text-zinc-500">
                            <tr>
                                <th className="px-5 py-3.5 font-semibold">Nama Kategori</th>
                                <th className="px-5 py-3.5 font-semibold">Slug</th>
                                <th className="px-5 py-3.5 font-semibold">Urutan</th>
                                <th className="px-5 py-3.5 text-right font-semibold">Aksi</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-white/[0.06]">
                            {isLoading ? (
                                Array(5)
                                    .fill(0)
                                    .map((_, i) => (
                                        <tr key={i}>
                                            <td className="px-5 py-4"><Skeleton className="h-5 w-32 bg-zinc-800" /></td>
                                            <td className="px-5 py-4"><Skeleton className="h-5 w-24 bg-zinc-800" /></td>
                                            <td className="px-5 py-4"><Skeleton className="h-5 w-10 bg-zinc-800" /></td>
                                            <td className="px-5 py-4"><Skeleton className="h-7 w-7 ml-auto bg-zinc-800" /></td>
                                        </tr>
                                    ))
                            ) : categories.length > 0 ? (
                                categories.map((item) => (
                                    <tr key={item.id} className="hover:bg-white/[0.03] transition-colors">
                                        <td className="px-5 py-3.5 font-medium text-white flex items-center gap-2.5">
                                            <Tags size={14} className="text-amber-400" />
                                            {item.name}
                                        </td>
                                        <td className="px-5 py-3.5 text-zinc-400 font-mono text-xs">{item.slug}</td>
                                        <td className="px-5 py-3.5 text-zinc-400">{item.order}</td>
                                        <td className="px-5 py-3.5 text-right">
                                            <button
                                                onClick={() => handleDelete(item.id, item.name)}
                                                className="p-1.5 rounded-lg text-zinc-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors cursor-pointer"
                                                aria-label="Hapus kategori"
                                            >
                                                <Trash2 size={16} />
                                            </button>
                                        </td>
                                    </tr>
                                ))
                            ) : (
                                <tr>
                                    <td colSpan={4} className="px-5 py-10 text-center text-zinc-500">
                                        Belum ada kategori.
                                    </td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>

                {/* Summary Side */}
                <div className="lg:col-span-4 rounded-2xl border border-white/[0.07] bg-[#111114] p-5 space-y-3">
                    <h3 className="text-sm font-bold text-white uppercase tracking-wider">Ringkasan Genre</h3>
                    <div className="flex justify-between items-center py-2.5 border-t border-white/[0.06]">
                        <span className="text-sm text-zinc-400">Total Kategori Aktif</span>
                        <span className="text-lg font-bold text-amber-400">{categories.length}</span>
                    </div>
                    <p className="text-xs text-zinc-500 leading-relaxed">
                        Kategori yang ditambahkan di sini otomatis muncul sebagai pilihan genre saat mengedit drama dan filter pencarian di aplikasi mobile.
                    </p>
                </div>
            </div>

            {/* Modal */}
            {showModal && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
                    <div className="bg-[#141418] border border-white/[0.1] rounded-2xl p-6 w-full max-w-md space-y-5 shadow-2xl">
                        <div className="flex items-center justify-between">
                            <h3 className="text-lg font-bold text-white">Tambah Kategori Baru</h3>
                            <button
                                onClick={() => setShowModal(false)}
                                className="p-1.5 rounded-lg text-zinc-400 hover:text-white hover:bg-white/[0.06]"
                            >
                                <X size={18} />
                            </button>
                        </div>
                        <form onSubmit={handleSubmit} className="space-y-4">
                            <div className="space-y-1.5">
                                <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                    Nama Kategori
                                </label>
                                <input
                                    className="w-full bg-black/60 border border-white/[0.1] rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                    value={name}
                                    onChange={(e) => handleNameChange(e.target.value)}
                                    placeholder="Contoh: Romantis"
                                    required
                                />
                            </div>
                            <div className="space-y-1.5">
                                <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                    Slug URL
                                </label>
                                <input
                                    className="w-full bg-black/60 border border-white/[0.1] rounded-xl px-4 py-2.5 text-sm text-zinc-300 font-mono focus:outline-none focus:border-amber-500/50"
                                    value={slug}
                                    onChange={(e) => setSlug(e.target.value)}
                                    placeholder="romantis"
                                    required
                                />
                            </div>
                            <div className="space-y-1.5">
                                <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                    Urutan Tampil
                                </label>
                                <input
                                    type="number"
                                    className="w-full bg-black/60 border border-white/[0.1] rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                    value={order}
                                    onChange={(e) => setOrder(parseInt(e.target.value, 10) || 0)}
                                />
                            </div>
                            <div className="flex gap-2.5 pt-2">
                                <button
                                    type="button"
                                    onClick={() => setShowModal(false)}
                                    className="flex-1 rounded-xl border border-white/[0.1] bg-white/[0.04] hover:bg-white/[0.08] text-zinc-300 py-2.5 text-sm font-semibold transition-colors"
                                >
                                    Batal
                                </button>
                                <button
                                    type="submit"
                                    disabled={isSaving}
                                    className="flex-1 inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black py-2.5 text-sm font-bold disabled:opacity-60 transition-all cursor-pointer"
                                >
                                    {isSaving && <Loader2 size={15} className="animate-spin" />}
                                    <span>Simpan</span>
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
}
