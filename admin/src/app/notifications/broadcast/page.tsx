"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import {
    Bell,
    Send,
    CheckCircle2,
    AlertTriangle,
    Megaphone,
    Film,
    Gift,
    Info,
    X,
    Search,
    Loader2,
    Image as ImageIcon,
    Smartphone,
    Link2,
} from "lucide-react";
import { toast } from "sonner";

const NOTIFICATION_TYPES = [
    { value: "system", label: "Info Sistem", icon: Info, activeClass: "bg-sky-500/15 border-sky-500/40 text-sky-400" },
    { value: "drama_baru", label: "Drama Baru", icon: Film, activeClass: "bg-emerald-500/15 border-emerald-500/40 text-emerald-400" },
    { value: "promo", label: "Promo / Event", icon: Gift, activeClass: "bg-amber-500/15 border-amber-500/40 text-amber-400" },
    { value: "announcement", label: "Pengumuman", icon: Megaphone, activeClass: "bg-orange-500/15 border-orange-500/40 text-orange-400" },
];

interface Drama {
    id: string;
    title: string;
    cover: string;
    totalEpisodes: number;
}

function DramaPicker({
    selected,
    onSelect,
}: {
    selected: Drama | null;
    onSelect: (d: Drama | null) => void;
}) {
    const [query, setQuery] = useState("");
    const [results, setResults] = useState<Drama[]>([]);
    const [loading, setLoading] = useState(false);
    const [open, setOpen] = useState(false);
    const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
    const containerRef = useRef<HTMLDivElement>(null);

    const search = useCallback(async (q: string) => {
        if (!q.trim()) {
            setResults([]);
            return;
        }
        setLoading(true);
        try {
            const res = await fetch(`/api/dramas?q=${encodeURIComponent(q)}&limit=8`);
            const data = await res.json();
            setResults(data.dramas || (Array.isArray(data) ? data : []));
        } catch {
            setResults([]);
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        if (debounceRef.current) clearTimeout(debounceRef.current);
        debounceRef.current = setTimeout(() => search(query), 300);
        return () => {
            if (debounceRef.current) clearTimeout(debounceRef.current);
        };
    }, [query, search]);

    useEffect(() => {
        const handler = (e: MouseEvent) => {
            if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
                setOpen(false);
            }
        };
        document.addEventListener("mousedown", handler);
        return () => document.removeEventListener("mousedown", handler);
    }, []);

    return (
        <div ref={containerRef} className="relative space-y-2">
            <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                <Film size={13} className="text-amber-400" />
                <span>Tautkan Drama</span>
                <span className="normal-case font-normal text-zinc-500">(opsional · auto-isi poster & deep link)</span>
            </label>

            {selected ? (
                <div className="flex items-center gap-3 rounded-xl bg-amber-500/[0.06] border border-amber-500/30 p-2.5">
                    {selected.cover ? (
                        <img
                            src={selected.cover}
                            alt={selected.title}
                            className="h-12 w-9 rounded-lg object-cover flex-shrink-0 ring-1 ring-white/10"
                        />
                    ) : (
                        <div className="h-12 w-9 rounded-lg bg-zinc-800 flex-shrink-0" />
                    )}
                    <div className="flex-1 min-w-0">
                        <p className="text-sm font-semibold text-white truncate">{selected.title}</p>
                        <p className="text-xs text-zinc-400 mt-0.5">{selected.totalEpisodes} episode</p>
                    </div>
                    <button
                        type="button"
                        onClick={() => onSelect(null)}
                        className="p-1.5 rounded-lg text-zinc-400 hover:text-white hover:bg-white/[0.08] transition-colors"
                        aria-label="Hapus pilihan drama"
                    >
                        <X size={16} />
                    </button>
                </div>
            ) : (
                <div className="relative">
                    <Search size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-zinc-500" />
                    <input
                        type="text"
                        value={query}
                        onChange={(e) => {
                            setQuery(e.target.value);
                            setOpen(true);
                        }}
                        onFocus={() => setOpen(true)}
                        placeholder="Ketik judul drama untuk menautkan..."
                        className="w-full rounded-xl bg-black/50 border border-white/[0.08] pl-10 pr-10 py-2.5 text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-amber-500/50 transition-colors"
                    />
                    {loading && (
                        <Loader2 size={15} className="absolute right-3.5 top-1/2 -translate-y-1/2 text-amber-400 animate-spin" />
                    )}
                </div>
            )}

            {open && !selected && results.length > 0 && (
                <div className="absolute left-0 right-0 top-full mt-1.5 z-40 rounded-xl border border-white/[0.1] bg-[#16161b] shadow-2xl max-h-72 overflow-y-auto divide-y divide-white/[0.05]">
                    {results.map((d) => (
                        <button
                            key={d.id}
                            type="button"
                            onClick={() => {
                                onSelect(d);
                                setOpen(false);
                                setQuery("");
                            }}
                            className="w-full flex items-center gap-3 p-2.5 hover:bg-white/[0.06] text-left transition-colors"
                        >
                            {d.cover ? (
                                <img src={d.cover} alt="" className="h-11 w-8 rounded-md object-cover flex-shrink-0" />
                            ) : (
                                <div className="h-11 w-8 rounded-md bg-zinc-800 flex-shrink-0" />
                            )}
                            <div className="min-w-0 flex-1">
                                <p className="text-sm font-medium text-white truncate">{d.title}</p>
                                <p className="text-xs text-zinc-500">{d.totalEpisodes} episode</p>
                            </div>
                        </button>
                    ))}
                </div>
            )}

            {open && !selected && query.trim() && !loading && results.length === 0 && (
                <div className="absolute left-0 right-0 top-full mt-1.5 z-40 rounded-xl border border-white/[0.1] bg-[#16161b] p-4 text-center text-xs text-zinc-500 shadow-2xl">
                    Tidak ada drama ditemukan untuk &quot;{query}&quot;
                </div>
            )}
        </div>
    );
}

export default function BroadcastNotificationPage() {
    const [title, setTitle] = useState("");
    const [body, setBody] = useState("");
    const [type, setType] = useState("drama_baru");
    const [imageUrl, setImageUrl] = useState("");
    const [dramaId, setDramaId] = useState("");
    const [episodeNumber, setEpisodeNumber] = useState("1");
    const [selectedDrama, setSelectedDrama] = useState<Drama | null>(null);
    const [sending, setSending] = useState(false);
    const [result, setResult] = useState<any>(null);
    const [error, setError] = useState("");

    const handleDramaSelect = (d: Drama | null) => {
        if (!d) {
            setSelectedDrama(null);
            setImageUrl("");
            setDramaId("");
            setEpisodeNumber("1");
            return;
        }
        setSelectedDrama(d);
        setImageUrl(d.cover || "");
        setDramaId(d.id);
        setEpisodeNumber("1");
        if (!title.trim()) setTitle(`🎬 ${d.title}`);
        if (!body.trim()) setBody("Episode terbaru sudah tayang! Tonton sekarang di KingShort.");
    };

    const handleSend = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!title.trim() || !body.trim()) {
            setError("Judul dan isi pesan wajib diisi.");
            return;
        }
        setSending(true);
        setError("");
        setResult(null);

        try {
            const payload: Record<string, any> = {
                title: title.trim(),
                body: body.trim(),
                type,
            };
            if (imageUrl.trim()) payload.imageUrl = imageUrl.trim();
            if (dramaId.trim()) payload.dramaId = dramaId.trim();
            if (dramaId.trim() && episodeNumber) payload.episodeNumber = episodeNumber;

            const res = await fetch("/api/notifications/broadcast", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || data.message || "Gagal mengirim broadcast");

            setResult(data);
            toast.success("Broadcast notifikasi berhasil dikirim!");
            setTitle("");
            setBody("");
            setImageUrl("");
            setDramaId("");
            setEpisodeNumber("1");
            setSelectedDrama(null);
        } catch (err: any) {
            const msg = err.message || "Gagal mengirim notifikasi";
            setError(msg);
            toast.error(msg);
        } finally {
            setSending(false);
        }
    };

    return (
        <div className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-6xl mx-auto">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-center gap-3.5">
                    <div className="h-11 w-11 rounded-2xl bg-gradient-to-br from-amber-500/20 to-yellow-600/10 border border-amber-500/30 flex items-center justify-center text-amber-400 flex-shrink-0">
                        <Megaphone size={22} />
                    </div>
                    <div>
                        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
                            Broadcast Notifikasi
                        </h1>
                        <p className="text-xs sm:text-sm text-zinc-400 mt-0.5">
                            Kirim push notification instan ke seluruh perangkat pengguna KingShort.
                        </p>
                    </div>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
                {/* Form */}
                <form
                    onSubmit={handleSend}
                    className="lg:col-span-7 rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-6 space-y-5"
                >
                    {/* Type Selector */}
                    <div className="space-y-2">
                        <label className="block text-xs font-semibold uppercase tracking-wider text-zinc-400">
                            Tipe Notifikasi
                        </label>
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                            {NOTIFICATION_TYPES.map((t) => {
                                const Icon = t.icon;
                                const isSelected = type === t.value;
                                return (
                                    <button
                                        key={t.value}
                                        type="button"
                                        onClick={() => setType(t.value)}
                                        className={`flex flex-col items-center justify-center gap-1.5 rounded-xl border p-3 text-xs font-medium transition-all cursor-pointer ${
                                            isSelected
                                                ? t.activeClass
                                                : "bg-black/40 border-white/[0.07] text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-200"
                                        }`}
                                    >
                                        <Icon size={17} />
                                        <span className="truncate">{t.label}</span>
                                    </button>
                                );
                            })}
                        </div>
                    </div>

                    {/* Drama Picker */}
                    <DramaPicker selected={selectedDrama} onSelect={handleDramaSelect} />

                    {/* Episode Picker (when drama selected) */}
                    {selectedDrama && (
                        <div className="flex flex-wrap items-center gap-3 rounded-xl bg-black/40 border border-white/[0.07] p-3.5">
                            <div className="flex items-center gap-2 text-xs text-zinc-400">
                                <Link2 size={14} className="text-amber-400" />
                                <span>Mulai dari Episode:</span>
                            </div>
                            <input
                                type="number"
                                min={1}
                                max={selectedDrama.totalEpisodes || 999}
                                value={episodeNumber}
                                onChange={(e) => setEpisodeNumber(e.target.value)}
                                className="w-24 rounded-lg bg-[#111114] border border-white/[0.1] px-3 py-1.5 text-sm text-white focus:outline-none focus:border-amber-500/60"
                            />
                            <span className="text-xs text-zinc-500">
                                dari {selectedDrama.totalEpisodes} episode
                            </span>
                        </div>
                    )}

                    {/* Title */}
                    <div className="space-y-1.5">
                        <div className="flex items-center justify-between">
                            <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                Judul Notifikasi <span className="text-rose-400">*</span>
                            </label>
                            <span className="text-[11px] text-zinc-500">{title.length}/100</span>
                        </div>
                        <input
                            type="text"
                            value={title}
                            onChange={(e) => setTitle(e.target.value)}
                            maxLength={100}
                            placeholder="Contoh: 🎬 Drama Baru Telah Hadir!"
                            required
                            className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-amber-500/50 transition-colors"
                        />
                    </div>

                    {/* Body */}
                    <div className="space-y-1.5">
                        <div className="flex items-center justify-between">
                            <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                Isi Pesan <span className="text-rose-400">*</span>
                            </label>
                            <span className="text-[11px] text-zinc-500">{body.length}/240</span>
                        </div>
                        <textarea
                            rows={3}
                            value={body}
                            onChange={(e) => setBody(e.target.value)}
                            maxLength={240}
                            placeholder="Tulis pesan singkat dan menarik agar pengguna langsung membuka aplikasi..."
                            required
                            className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-amber-500/50 transition-colors resize-none"
                        />
                    </div>

                    {/* Custom Image URL */}
                    <div className="space-y-1.5">
                        <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                            <ImageIcon size={13} className="text-zinc-500" />
                            <span>URL Gambar Poster</span>
                            <span className="normal-case font-normal text-zinc-500">(opsional)</span>
                        </label>
                        <input
                            type="url"
                            value={imageUrl}
                            onChange={(e) => setImageUrl(e.target.value)}
                            placeholder="https://stream.shortlovers.id/..."
                            className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-amber-500/50 transition-colors"
                        />
                    </div>

                    {/* Error / Success Feedback */}
                    {error && (
                        <div className="flex items-center gap-2.5 rounded-xl bg-rose-500/10 border border-rose-500/25 px-4 py-3 text-xs text-rose-300">
                            <AlertTriangle size={16} className="flex-shrink-0 text-rose-400" />
                            <span>{error}</span>
                        </div>
                    )}

                    {result && (
                        <div className="flex items-start gap-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/25 px-4 py-3 text-xs text-emerald-300">
                            <CheckCircle2 size={16} className="flex-shrink-0 text-emerald-400 mt-0.5" />
                            <div>
                                <p className="font-semibold">Broadcast terkirim!</p>
                                <p className="text-emerald-400/80 mt-0.5">
                                    {result.sent !== undefined
                                        ? `Berhasil dikirim ke ${result.sent} perangkat aktif.`
                                        : result.message || "Notifikasi sedang didistribusikan ke pengguna."}
                                </p>
                            </div>
                        </div>
                    )}

                    {/* Submit */}
                    <button
                        type="submit"
                        disabled={sending || !title.trim() || !body.trim()}
                        className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black font-bold py-3 px-5 text-sm shadow-lg shadow-amber-500/20 disabled:opacity-50 transition-all cursor-pointer active:scale-[0.99]"
                    >
                        {sending ? (
                            <>
                                <Loader2 size={17} className="animate-spin" />
                                <span>Mengirim Broadcast...</span>
                            </>
                        ) : (
                            <>
                                <Send size={16} />
                                <span>Kirim ke Semua Pengguna</span>
                            </>
                        )}
                    </button>
                </form>

                {/* Live Mobile Preview */}
                <div className="lg:col-span-5 lg:sticky lg:top-8 space-y-4">
                    <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-6 space-y-4">
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2 text-sm font-semibold text-white">
                                <Smartphone size={16} className="text-amber-400" />
                                <span>Preview di Layar HP</span>
                            </div>
                            <span className="text-[11px] text-zinc-500 bg-white/[0.04] px-2.5 py-1 rounded-full">
                                Android / iOS
                            </span>
                        </div>

                        {/* Phone Notification Mock */}
                        <div className="rounded-2xl bg-gradient-to-b from-zinc-900 to-black border border-white/[0.08] p-4 space-y-3 shadow-inner">
                            <div className="flex items-center justify-between text-[11px] text-zinc-500 px-1">
                                <span>09:41</span>
                                <span>5G · 100%</span>
                            </div>

                            <div className="rounded-2xl bg-[#1c1c21] border border-white/[0.1] p-3.5 shadow-xl space-y-2.5">
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <img
                                            src="/favicon.png"
                                            alt="KingShort"
                                            className="h-5 w-5 rounded-md object-cover"
                                        />
                                        <span className="text-xs font-semibold text-zinc-200">KingShort</span>
                                    </div>
                                    <span className="text-[10px] text-zinc-500">baru saja</span>
                                </div>

                                <div className="flex gap-3 items-start">
                                    <div className="flex-1 min-w-0">
                                        <p className="text-sm font-semibold text-white leading-snug break-words">
                                            {title.trim() || "Judul Notifikasi Anda"}
                                        </p>
                                        <p className="text-xs text-zinc-400 mt-1 leading-relaxed break-words">
                                            {body.trim() || "Isi pesan notifikasi akan tampil di sini secara real-time saat Anda mengetik."}
                                        </p>
                                    </div>
                                    {imageUrl && (
                                        <img
                                            src={imageUrl}
                                            alt="Preview"
                                            className="h-14 w-11 rounded-lg object-cover flex-shrink-0 ring-1 ring-white/10"
                                            onError={(e) => {
                                                (e.target as HTMLImageElement).style.display = "none";
                                            }}
                                        />
                                    )}
                                </div>

                                {selectedDrama && (
                                    <div className="pt-2 border-t border-white/[0.06] flex items-center gap-1.5 text-[11px] text-amber-400">
                                        <Bell size={11} />
                                        <span className="truncate">
                                            Tap untuk langsung buka Episode {episodeNumber}
                                        </span>
                                    </div>
                                )}
                            </div>
                        </div>

                        <p className="text-xs text-zinc-500 leading-relaxed">
                            Tips: Gunakan emoji di awal judul dan pesan singkat di bawah 120 karakter agar tidak terpotong di layar kunci HP pengguna.
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
}
