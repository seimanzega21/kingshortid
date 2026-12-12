"use client";

import { useState, useEffect, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import {
    ChevronLeft, Save, PlayCircle, Trash2, Loader2,
    Image as ImageIcon, Eye, Clock, Film, Globe, Languages,
    ToggleLeft, ToggleRight, ExternalLink, X, Plus, Camera, Link2, Lock,
    SkipBack, SkipForward, Maximize2, Minimize2, List
} from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";
import { Skeleton } from "@/components/ui/skeleton";

interface DramaData {
    id: string; title: string; description: string; cover: string;
    banner: string | null; genres: string[]; status: string;
    country: string; language: string; totalEpisodes: number;
    views: number; likes: number; rating: number; isActive: boolean; isVip: boolean; isFeatured: boolean;
    createdAt: string; updatedAt: string;
}

interface Episode {
    id: string; episodeNumber: number; title: string; videoUrl: string;
    thumbnail: string | null; duration: number; views: number;
    isVip: boolean; coinPrice: number; isActive: boolean;
}

interface Category {
    id: string; name: string; slug: string; icon: string | null;
}

export default function DramaDetailPage() {
    const { id } = useParams();
    const router = useRouter();
    const [drama, setDrama] = useState<DramaData | null>(null);
    const [episodes, setEpisodes] = useState<Episode[]>([]);
    const [categories, setCategories] = useState<Category[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [isSaving, setIsSaving] = useState(false);
    const [isEditing, setIsEditing] = useState(false);
    const [showGenrePicker, setShowGenrePicker] = useState(false);
    
    // Delete Episodes State
    const [episodesToDelete, setEpisodesToDelete] = useState<string[]>([]);
    const [isDeletingEpisodes, setIsDeletingEpisodes] = useState(false);

    // VIP Episodes State
    const [showVipModal, setShowVipModal] = useState(false);
    const [vipSettings, setVipSettings] = useState({ isVip: true, coinPrice: 50 });
    const [isUpdatingVip, setIsUpdatingVip] = useState(false);
    
    const [showVipRangeModal, setShowVipRangeModal] = useState(false);
    const [vipRange, setVipRange] = useState({ start: 1, end: 1, isVip: true, coinPrice: 50 });

    // Video Preview Modal State
    const [previewEpisode, setPreviewEpisode] = useState<{ id: string; episodeNumber: number; title?: string; videoUrl: string; subtitleUrl: string | null } | null>(null);
    const [autoPlayNext, setAutoPlayNext] = useState(true);
    const [playbackRate, setPlaybackRate] = useState(1);
    const [isTheaterFullscreen, setIsTheaterFullscreen] = useState(false);
    const [showFsEpisodes, setShowFsEpisodes] = useState(false);
    const [showFsOverlay, setShowFsOverlay] = useState(true);
    const previewVideoRef = useRef<HTMLVideoElement | null>(null);
    const theaterContainerRef = useRef<HTMLDivElement | null>(null);
    const fsIdleTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

    // Cover edit state
    const [coverFile, setCoverFile] = useState<File | null>(null);
    const [coverPreview, setCoverPreview] = useState<string | null>(null);
    const [coverUrl, setCoverUrl] = useState("");
    const [showCoverUrlInput, setShowCoverUrlInput] = useState(false);
    const [isUploadingCover, setIsUploadingCover] = useState(false);
    const coverInputRef = useRef<HTMLInputElement>(null);

    const [formData, setFormData] = useState({
        title: "", description: "", status: "", isVip: false, isFeatured: false, genres: [] as string[],
        views: 0, likes: 0, rating: 0
    });

    useEffect(() => { if (id) fetchData(); }, [id]);

    const fetchData = async () => {
        try {
            const [resDrama, resCats] = await Promise.all([
                fetch(`/api/dramas/${id}?includeInactive=true&_t=${Date.now()}`, {
                    cache: 'no-store',
                    headers: { 'Cache-Control': 'no-cache' }
                }),
                fetch(`/api/categories?_t=${Date.now()}`, {
                    cache: 'no-store',
                    headers: { 'Cache-Control': 'no-cache' }
                }),
            ]);
            const dataDrama = await resDrama.json();
            const dataCats = await resCats.json();

            setDrama(dataDrama);
            // Worker API returns episodes embedded in drama response
            const eps = dataDrama.episodes || [];
            setEpisodes(Array.isArray(eps) ? eps : []);
            setCategories(Array.isArray(dataCats) ? dataCats : []);
            setFormData({
                title: dataDrama.title,
                description: dataDrama.description || "",
                status: dataDrama.status,
                isVip: dataDrama.isVip,
                isFeatured: dataDrama.isFeatured || false,
                genres: dataDrama.genres || [],
                views: Number(dataDrama.views) || 0,
                likes: Number(dataDrama.likes) || 0,
                rating: Number(dataDrama.rating) || 0,
            });
        } catch (error) {
            console.error("Failed to load drama:", error);
            toast.error("Gagal memuat data drama!");
        } finally {
            setIsLoading(false);
        }
    };

    const playEpisode = async (ep: Episode) => {
        if (!ep.videoUrl) return;
        try {
            // Hit our own Next.js internal API proxy to bypass CORS
            const res = await fetch(`/api/episodes/${ep.id}/subtitles`);
            if (!res.ok) throw new Error(`API Error: ${res.status}`);
            
            const data = await res.json();
            const subs = data.subtitles || [];
            const indoSub = subs.find((s: any) => s.language === 'id' || s.language === 'Indonesian' || s.language === 'indonesia' || s.isDefault) || subs[0];
            
            // Standardize CDN urls matching getMediaUrl logic
            let subUrl = indoSub?.url || null;
            if (subUrl && subUrl.startsWith('http://localhost:8787')) {
                 subUrl = subUrl.replace('http://localhost:8787', 'https://api.shortlovers.id');
            }
            if (subUrl && subUrl.startsWith('http://127.0.0.1:8787')) {
                 subUrl = subUrl.replace('http://127.0.0.1:8787', 'https://api.shortlovers.id');
            }

            setPreviewEpisode({
                id: ep.id,
                episodeNumber: ep.episodeNumber,
                title: ep.title || `Episode ${ep.episodeNumber}`,
                videoUrl: ep.videoUrl,
                subtitleUrl: subUrl ? `/api/proxy-vtt?url=${encodeURIComponent(subUrl)}&cb=${Date.now()}` : null
            });
        } catch (e: any) {
            console.error("Subtitle fetch error:", e);
            toast.error("Gagal menarik subtitle: " + e.message);
            setPreviewEpisode({
                id: ep.id,
                episodeNumber: ep.episodeNumber,
                title: ep.title || `Episode ${ep.episodeNumber}`,
                videoUrl: ep.videoUrl,
                subtitleUrl: null
            });
        }
    };

    const sortedPlayableEpisodes = [...episodes].sort((a, b) => a.episodeNumber - b.episodeNumber);
    const currentPreviewIndex = previewEpisode
        ? sortedPlayableEpisodes.findIndex((ep) => ep.id === previewEpisode.id)
        : -1;
    const prevPlayableEpisode =
        currentPreviewIndex > 0
            ? sortedPlayableEpisodes
                  .slice(0, currentPreviewIndex)
                  .reverse()
                  .find((ep) => Boolean(ep.videoUrl)) || null
            : null;
    const nextPlayableEpisode =
        currentPreviewIndex >= 0 && currentPreviewIndex < sortedPlayableEpisodes.length - 1
            ? sortedPlayableEpisodes
                  .slice(currentPreviewIndex + 1)
                  .find((ep) => Boolean(ep.videoUrl)) || null
            : null;

    useEffect(() => {
        if (previewVideoRef.current) {
            previewVideoRef.current.playbackRate = playbackRate;
        }
    }, [playbackRate, previewEpisode?.id]);

    useEffect(() => {
        if (!previewEpisode) {
            setIsTheaterFullscreen(false);
            setShowFsEpisodes(false);
            return;
        }
        const onKeyDown = (e: KeyboardEvent) => {
            if (e.key === "Escape") {
                if (showFsEpisodes) {
                    setShowFsEpisodes(false);
                } else if (!document.fullscreenElement) {
                    setPreviewEpisode(null);
                }
            } else if ((e.key === "ArrowRight" || e.key.toLowerCase() === "n") && nextPlayableEpisode) {
                playEpisode(nextPlayableEpisode);
            } else if ((e.key === "ArrowLeft" || e.key.toLowerCase() === "p") && prevPlayableEpisode) {
                playEpisode(prevPlayableEpisode);
            }
        };
        const onFsChange = () => {
            const active = Boolean(document.fullscreenElement);
            setIsTheaterFullscreen(active);
            if (!active) setShowFsEpisodes(false);
        };
        window.addEventListener("keydown", onKeyDown);
        document.addEventListener("fullscreenchange", onFsChange);
        return () => {
            window.removeEventListener("keydown", onKeyDown);
            document.removeEventListener("fullscreenchange", onFsChange);
        };
    }, [previewEpisode, nextPlayableEpisode, prevPlayableEpisode, showFsEpisodes]);

    const bumpFsOverlay = () => {
        setShowFsOverlay(true);
        if (fsIdleTimerRef.current) clearTimeout(fsIdleTimerRef.current);
        fsIdleTimerRef.current = setTimeout(() => {
            setShowFsOverlay(false);
        }, 3500);
    };

    const toggleTheaterFullscreen = async () => {
        const el = theaterContainerRef.current;
        if (!el) return;
        try {
            if (document.fullscreenElement) {
                await document.exitFullscreen();
                setIsTheaterFullscreen(false);
            } else if (el.requestFullscreen) {
                await el.requestFullscreen();
                setIsTheaterFullscreen(true);
                bumpFsOverlay();
            } else {
                // Fallback for iOS Safari / browsers without Element.requestFullscreen
                setIsTheaterFullscreen((v) => !v);
                bumpFsOverlay();
            }
        } catch {
            setIsTheaterFullscreen((v) => !v);
            bumpFsOverlay();
        }
    };

    // Helper to compress image client-side to max 1080x1620, quality 0.85 (JPEG)
    // Instantly drops an 8-15MB upscaled photo down to ~150-250KB for instant upload
    const compressImage = async (file: File): Promise<File> => {
        if (file.type === 'image/svg+xml' || file.type === 'image/gif') {
            return file;
        }
        return new Promise((resolve) => {
            const img = new window.Image();
            const reader = new FileReader();
            reader.onload = (e) => {
                img.src = e.target?.result as string;
            };
            img.onload = () => {
                const MAX_WIDTH = 1080;
                const MAX_HEIGHT = 1620;
                let width = img.width;
                let height = img.height;

                if (width > MAX_WIDTH || height > MAX_HEIGHT) {
                    if (width / height > MAX_WIDTH / MAX_HEIGHT) {
                        height = Math.round((height * MAX_WIDTH) / width);
                        width = MAX_WIDTH;
                    } else {
                        width = Math.round((width * MAX_HEIGHT) / height);
                        height = MAX_HEIGHT;
                    }
                }

                const canvas = document.createElement('canvas');
                canvas.width = width;
                canvas.height = height;
                const ctx = canvas.getContext('2d');
                if (!ctx) {
                    resolve(file);
                    return;
                }

                ctx.fillStyle = '#000000';
                ctx.fillRect(0, 0, width, height);
                ctx.drawImage(img, 0, 0, width, height);

                canvas.toBlob(
                    (blob) => {
                        if (!blob) {
                            resolve(file);
                            return;
                        }
                        const cleanName = file.name.replace(/\.[^/.]+$/, "") + ".jpg";
                        const optimized = new File([blob], cleanName, {
                            type: 'image/jpeg',
                            lastModified: Date.now()
                        });
                        resolve(optimized);
                    },
                    'image/jpeg',
                    0.85
                );
            };
            img.onerror = () => resolve(file);
            reader.readAsDataURL(file);
        });
    };

    // Handle cover file selection
    const handleCoverSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;
        if (!file.type.startsWith('image/')) {
            toast.error('File harus berupa gambar');
            return;
        }
        if (file.size > 25 * 1024 * 1024) {
            toast.error('Ukuran file maksimal 25MB');
            return;
        }

        try {
            // Instantly compress in browser
            const compressed = await compressImage(file);
            setCoverFile(compressed);
            setCoverPreview(URL.createObjectURL(compressed));
            setCoverUrl("");
            setShowCoverUrlInput(false);

            if (file.size > 1024 * 1024) {
                toast.success(`Gambar dioptimasi: ${(file.size / 1024 / 1024).toFixed(1)}MB ➔ ${(compressed.size / 1024).toFixed(0)}KB`);
            }
        } catch {
            setCoverFile(file);
            setCoverPreview(URL.createObjectURL(file));
        } finally {
            e.target.value = '';
        }
    };

    // Reset cover edit state
    const resetCoverState = () => {
        if (coverPreview && coverPreview.startsWith('blob:')) URL.revokeObjectURL(coverPreview);
        setCoverFile(null);
        setCoverPreview(null);
        setCoverUrl("");
        setShowCoverUrlInput(false);
    };

    const handleSave = async () => {
        setIsSaving(true);
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 30000); // 30s timeout

        try {
            let newCoverUrl: string | undefined;

            // 1. Upload cover file if selected
            if (coverFile) {
                setIsUploadingCover(true);
                const uploadData = new FormData();
                uploadData.append('file', coverFile);
                uploadData.append('folder', 'dramas');

                const uploadRes = await fetch('/api/upload', {
                    method: 'POST',
                    body: uploadData,
                    signal: controller.signal
                });

                if (!uploadRes.ok) {
                    const errJson = await uploadRes.json().catch(() => ({}));
                    throw new Error(errJson.message || 'Gagal mengunggah gambar ke server');
                }
                const uploadResult = await uploadRes.json();
                newCoverUrl = uploadResult.url;
                setIsUploadingCover(false);
            } else if (coverUrl.trim()) {
                const trimmed = coverUrl.trim();
                // If user pasted a base64 data URL, convert it to blob and upload to R2
                if (trimmed.startsWith('data:image/')) {
                    setIsUploadingCover(true);
                    const base64Res = await fetch(trimmed);
                    const blob = await base64Res.blob();
                    const fileFromBase64 = new File([blob], 'cover_pasted.jpg', { type: blob.type || 'image/jpeg' });
                    const compressed = await compressImage(fileFromBase64);

                    const uploadData = new FormData();
                    uploadData.append('file', compressed);
                    uploadData.append('folder', 'dramas');
                    const uploadRes = await fetch('/api/upload', {
                        method: 'POST',
                        body: uploadData,
                        signal: controller.signal
                    });
                    if (!uploadRes.ok) throw new Error('Gagal mengunggah gambar base64');
                    const uploadResult = await uploadRes.json();
                    newCoverUrl = uploadResult.url;
                    setIsUploadingCover(false);
                } else {
                    newCoverUrl = trimmed;
                }
            }

            const patchBody = {
                ...formData,
                ...(newCoverUrl ? { cover: newCoverUrl } : {}),
            };

            const res = await fetch(`/api/dramas/${id}`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(patchBody),
                signal: controller.signal
            });

            if (res.ok) {
                toast.success("Perubahan drama & cover berhasil disimpan! 🚀");
                setIsEditing(false);
                resetCoverState();
                fetchData();
            } else {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.message || "Gagal memperbarui data drama");
            }
        } catch (err: any) {
            console.error("Save error:", err);
            if (err.name === 'AbortError') {
                toast.error("Waktu koneksi habis (timeout). Silakan periksa jaringan internet.");
            } else {
                toast.error(err.message || "Gagal menyimpan");
            }
        } finally {
            clearTimeout(timeoutId);
            setIsSaving(false);
            setIsUploadingCover(false);
        }
    };

    const deleteEpisode = async (epId: string) => {
        if (!confirm("Hapus episode ini?")) return;
        try {
            const res = await fetch(`/api/episodes/${epId}`, { method: "DELETE" });
            if (res.ok) { toast.success("Episode dihapus"); fetchData(); }
        } catch { toast.error("Gagal hapus episode"); }
    };

    const toggleEpisodeDelete = (epId: string) => {
        if (episodesToDelete.includes(epId)) {
            setEpisodesToDelete(episodesToDelete.filter(id => id !== epId));
        } else {
            setEpisodesToDelete([...episodesToDelete, epId]);
        }
    };

    const deleteSelectedEpisodes = async () => {
        if (episodesToDelete.length === 0) return;
        if (!confirm(`Hapus ${episodesToDelete.length} episode terpilih?`)) return;
        
        setIsDeletingEpisodes(true);
        try {
            await Promise.all(episodesToDelete.map(epId => 
                fetch(`/api/episodes/${epId}`, { method: "DELETE" })
            ));
            toast.success(`${episodesToDelete.length} episode dihapus`);
            setEpisodesToDelete([]);
            fetchData();
        } catch {
            toast.error("Gagal menghapus beberapa episode");
        } finally {
            setIsDeletingEpisodes(false);
        }
    };

    const [isDeletingSubtitles, setIsDeletingSubtitles] = useState(false);

    const handleDeleteSubtitles = async () => {
        if (!confirm(`Hapus semua relasi subtitle (.vtt) untuk drama "${drama?.title || ''}"?\n\nGunakan fitur ini jika video aslinya sudah memiliki subtitle bawaan (hardsub) agar aplikasi mobile tidak menampilkan subtitle ganda.`)) return;
        setIsDeletingSubtitles(true);
        try {
            const res = await fetch(`/api/dramas/${id}/subtitles`, { method: "DELETE" });
            const data = await res.json();
            if (res.ok) {
                toast.success(data.message || "Semua relasi subtitle .vtt berhasil dihapus!");
                fetchData();
            } else {
                toast.error(data.message || data.error || "Gagal menghapus subtitle");
            }
        } catch {
            toast.error("Terjadi kesalahan jaringan saat menghapus subtitle");
        } finally {
            setIsDeletingSubtitles(false);
        }
    };

    const updateSelectedVip = async () => {
        if (episodesToDelete.length === 0) return;
        setIsUpdatingVip(true);
        try {
            await Promise.all(episodesToDelete.map(epId => 
                fetch(`/api/episodes/${epId}`, {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(vipSettings)
                })
            ));
            toast.success(`${episodesToDelete.length} episode berhasil diupdate VIP-nya`);
            setShowVipModal(false);
            setEpisodesToDelete([]); // Reset seleksi setelah sukses
            fetchData();
        } catch {
            toast.error("Gagal mengupdate VIP pada beberapa episode");
        } finally {
            setIsUpdatingVip(false);
        }
    };

    const applyVipRange = async () => {
        const targetEpisodes = episodes.filter(ep => ep.episodeNumber >= vipRange.start && ep.episodeNumber <= vipRange.end);
        if (targetEpisodes.length === 0) {
            toast.error("Tidak ada episode dalam rentang tersebut");
            return;
        }
        
        setIsUpdatingVip(true);
        try {
            await Promise.all(targetEpisodes.map(ep => 
                fetch(`/api/episodes/${ep.id}`, {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ isVip: vipRange.isVip, coinPrice: vipRange.coinPrice })
                })
            ));
            toast.success(`${targetEpisodes.length} episode berhasil diupdate VIP-nya`);
            setShowVipRangeModal(false);
            fetchData();
        } catch {
            toast.error("Gagal mengupdate rentang VIP");
        } finally {
            setIsUpdatingVip(false);
        }
    };

    const toggleActive = async () => {
        if (!drama) return;
        const newStatus = !drama.isActive;
        try {
            const res = await fetch(`/api/dramas/${id}`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ isActive: newStatus }),
            });
            if (res.ok) {
                toast.success(newStatus ? "Drama berhasil ditayangkan! 🚀" : "Drama disembunyikan!");
                fetchData();
            } else throw new Error("Failed");
        } catch { toast.error("Gagal mengubah status penayangan"); }
    };

    const addGenre = (genreName: string) => {
        if (!formData.genres.includes(genreName)) {
            setFormData({ ...formData, genres: [...formData.genres, genreName] });
        }
        setShowGenrePicker(false);
    };

    const removeGenre = (genreName: string) => {
        setFormData({ ...formData, genres: formData.genres.filter(g => g !== genreName) });
    };

    // Available genres = categories not yet in formData.genres
    const availableGenres = categories.filter(c => !formData.genres.includes(c.name));

    if (isLoading) return (
        <div className="p-8 space-y-6">
            <Skeleton className="h-8 w-32 bg-zinc-800" />
            <Skeleton className="h-64 w-full rounded-xl bg-zinc-800" />
            <Skeleton className="h-48 w-full rounded-xl bg-zinc-800" />
        </div>
    );

    if (!drama) return (
        <div className="p-8 flex flex-col items-center justify-center text-center gap-4">
            <Film size={48} className="text-zinc-600" />
            <p className="text-zinc-400">Drama not found</p>
            <button onClick={() => router.back()} className="text-cyan-500 hover:text-cyan-400">← Kembali</button>
        </div>
    );

    const sortedEpisodes = [...episodes].sort((a, b) => a.episodeNumber - b.episodeNumber);
    const currentGenres = isEditing ? formData.genres : (drama.genres as string[]);

    return (
        <div className="p-4 md:p-6 lg:p-8 space-y-4 md:space-y-6 max-w-none">
            {/* Back + Actions */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <button onClick={() => router.back()} className="flex items-center gap-2 text-zinc-400 hover:text-white transition-colors self-start">
                    <ChevronLeft size={20} />
                    <span className="text-sm font-medium">Kembali</span>
                </button>
                <div className="flex items-center gap-2 flex-wrap">
                    {!isEditing && drama && (
                        <button
                            onClick={toggleActive}
                            className={`flex items-center gap-1.5 px-3 md:px-4 py-2 text-xs md:text-sm font-semibold rounded-xl transition-colors border cursor-pointer ${drama.isActive ? 'bg-zinc-900 text-zinc-200 border-white/[0.08] hover:bg-zinc-800' : 'bg-emerald-600 text-white border-emerald-500 hover:bg-emerald-700'}`}
                        >
                            {drama.isActive ? <ToggleRight size={16} className="text-emerald-400" /> : <ToggleLeft size={16} />}
                            {drama.isActive ? 'Sedang Tayang' : 'Tayangkan Drama'}
                        </button>
                    )}
                    {isEditing ? (
                        <>
                            <button
                                onClick={handleDeleteSubtitles}
                                disabled={isDeletingSubtitles}
                                className="flex items-center gap-1.5 px-3 md:px-4 py-2 text-xs md:text-sm font-semibold rounded-xl transition-colors border bg-rose-950/40 text-rose-300 border-rose-800/60 hover:bg-rose-900/50 hover:text-rose-200 cursor-pointer"
                                title="Hapus semua relasi subtitle .vtt jika video sudah memiliki hardsub bawaan agar tidak tampil dobel di mobile"
                            >
                                {isDeletingSubtitles ? <Loader2 size={15} className="animate-spin" /> : <Languages size={15} className="text-rose-400" />}
                                Hapus Subtitle (.VTT)
                            </button>
                            <button onClick={() => { setIsEditing(false); resetCoverState(); setEpisodesToDelete([]); fetchData(); }} className="px-3 md:px-4 py-2 text-xs md:text-sm text-zinc-300 border border-white/[0.1] rounded-xl hover:bg-white/[0.06] cursor-pointer">
                                Batal
                            </button>
                            <button onClick={handleSave} disabled={isSaving} className="flex items-center gap-1.5 md:gap-2 bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black px-4 md:px-5 py-2 rounded-xl font-bold text-xs md:text-sm shadow-lg shadow-amber-500/20 cursor-pointer">
                                {isSaving ? <Loader2 className="animate-spin" size={15} /> : <Save size={15} />}
                                Simpan
                            </button>
                        </>
                    ) : (
                        <button onClick={() => setIsEditing(true)} className="px-3 md:px-4 py-2 text-xs md:text-sm text-zinc-200 bg-zinc-900 hover:bg-zinc-800 hover:text-white border border-white/[0.1] rounded-xl font-semibold cursor-pointer">
                            Edit Data
                        </button>
                    )}
                </div>
            </div>

            {/* Hero Section */}
            <div className="rounded-xl border border-zinc-800 bg-[#111] overflow-hidden">
                <div className="flex flex-col md:flex-row">
                    {/* Cover */}
                    <div className="md:w-56 lg:w-72 flex-shrink-0 bg-zinc-900 relative group">
                        {/* Hidden file input */}
                        <input
                            ref={coverInputRef}
                            type="file"
                            accept="image/*"
                            className="hidden"
                            onChange={handleCoverSelect}
                        />

                        {/* Cover image or placeholder */}
                        {(coverPreview || drama.cover) ? (
                            <img
                                src={coverPreview || drama.cover}
                                alt={drama.title}
                                className="w-full h-full object-cover aspect-[2/3] md:aspect-auto"
                            />
                        ) : (
                            <div className="aspect-[2/3] flex items-center justify-center text-zinc-600">
                                <ImageIcon size={40} />
                            </div>
                        )}

                        {/* Edit overlay — visible in edit mode */}
                        {isEditing && (
                            <div className="absolute inset-0 bg-black/60 flex flex-col items-center justify-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer"
                                onClick={() => coverInputRef.current?.click()}
                            >
                                <Camera size={28} className="text-white" />
                                <span className="text-white text-xs font-semibold">Ganti Cover</span>
                                <button
                                    type="button"
                                    className="mt-1 flex items-center gap-1 text-[10px] text-cyan-400 hover:text-cyan-300 bg-zinc-900/80 px-2 py-1 rounded transition-colors"
                                    onClick={(e) => { e.stopPropagation(); setShowCoverUrlInput(!showCoverUrlInput); }}
                                >
                                    <Link2 size={10} /> Paste URL
                                </button>
                            </div>
                        )}

                        {/* Upload indicator */}
                        {isUploadingCover && (
                            <div className="absolute inset-0 bg-black/70 flex items-center justify-center">
                                <Loader2 className="animate-spin text-cyan-500" size={28} />
                            </div>
                        )}

                        {/* Cover preview badge */}
                        {isEditing && (coverPreview || coverUrl) && (
                            <div className="absolute top-2 right-2 flex gap-1">
                                <span className="bg-emerald-500 text-white text-[10px] px-2 py-0.5 rounded-full font-semibold shadow">Baru</span>
                                <button
                                    onClick={(e) => { e.stopPropagation(); resetCoverState(); }}
                                    className="bg-red-500 hover:bg-red-600 text-white p-0.5 rounded-full shadow transition-colors"
                                >
                                    <X size={12} />
                                </button>
                            </div>
                        )}

                        {/* URL input below cover */}
                        {isEditing && showCoverUrlInput && (
                            <div className="absolute bottom-0 left-0 right-0 bg-zinc-900/95 p-2 border-t border-zinc-700">
                                <input
                                    type="text"
                                    placeholder="https://... cover URL"
                                    className="w-full bg-zinc-800 text-white text-xs px-2 py-1.5 rounded border border-zinc-700 focus:border-cyan-500 focus:outline-none"
                                    value={coverUrl}
                                    onChange={e => {
                                        const val = e.target.value;
                                        setCoverUrl(val);
                                        setCoverFile(null);
                                        setCoverPreview(val.trim() || null);
                                    }}
                                />
                            </div>
                        )}
                    </div>

                    {/* Info */}
                    <div className="flex-1 p-6 space-y-4">
                        {/* Title */}
                        <div className="flex items-start justify-between gap-4">
                            <div className="flex-1">
                                {isEditing ? (
                                    <input
                                        type="text"
                                        className="text-4xl font-bold text-white bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 w-full focus:outline-none focus:border-cyan-500"
                                        value={formData.title}
                                        onChange={e => setFormData({ ...formData, title: e.target.value })}
                                    />
                                ) : (
                                    <h1 className="text-4xl font-bold text-white leading-tight flex items-center gap-3">
                                        {drama.title}
                                        {drama.isVip && (
                                            <span className="bg-yellow-500/20 text-yellow-500 text-sm font-bold px-2.5 py-1 rounded-lg flex items-center gap-1.5 whitespace-nowrap flex-shrink-0">
                                                <Lock size={16} /> VIP
                                            </span>
                                        )}
                                    </h1>
                                )}
                            </div>
                            <div className="flex items-center gap-2 flex-shrink-0">
                                {drama.isActive ? (
                                    <button onClick={toggleActive} className="px-3 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 hover:bg-emerald-500/20 transition-colors shadow-sm cursor-pointer flex items-center gap-1" title="Klik untuk menyembunyikan">
                                        <div className="w-1.5 h-1.5 rounded-full bg-emerald-400"></div> Active
                                    </button>
                                ) : (
                                    <button onClick={toggleActive} className="px-3 py-1 rounded-full text-xs font-medium bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20 transition-colors shadow-sm cursor-pointer flex items-center gap-1" title="Klik untuk menayangkan">
                                        <div className="w-1.5 h-1.5 rounded-full bg-red-400"></div> Inactive
                                    </button>
                                )}
                            </div>
                        </div>

                        {/* Genres — Editable */}
                        <div className="relative">
                            <div className="flex flex-wrap gap-1.5 items-center">
                                {currentGenres?.map(g => (
                                    <span key={g} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
                                        {g}
                                        {isEditing && (
                                            <button onClick={() => removeGenre(g)} className="hover:text-red-400 transition-colors">
                                                <X size={12} />
                                            </button>
                                        )}
                                    </span>
                                ))}
                                {isEditing && (
                                    <button
                                        onClick={() => setShowGenrePicker(!showGenrePicker)}
                                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-zinc-800 text-zinc-400 border border-zinc-700 hover:border-cyan-500 hover:text-cyan-400 transition-colors"
                                    >
                                        <Plus size={12} /> Tambah Genre
                                    </button>
                                )}
                            </div>

                            {/* Genre Picker Dropdown */}
                            {isEditing && showGenrePicker && (
                                <div className="absolute top-full left-0 mt-2 w-72 bg-zinc-900 border border-zinc-700 rounded-xl shadow-xl z-50 max-h-64 overflow-y-auto">
                                    <div className="p-2">
                                        {availableGenres.length > 0 ? (
                                            availableGenres.map(cat => (
                                                <button
                                                    key={cat.id}
                                                    onClick={() => addGenre(cat.name)}
                                                    className="w-full text-left px-3 py-2 rounded-lg text-sm text-zinc-300 hover:bg-cyan-500/10 hover:text-cyan-400 transition-colors flex items-center gap-2"
                                                >
                                                    {cat.icon && <span>{cat.icon}</span>}
                                                    {cat.name}
                                                </button>
                                            ))
                                        ) : (
                                            <div className="px-3 py-4 text-center text-xs text-zinc-500">
                                                <p>Semua genre sudah ditambahkan.</p>
                                                <Link href="/categories" className="text-cyan-400 hover:text-cyan-300 mt-1 inline-block">
                                                    + Buat Genre Baru
                                                </Link>
                                            </div>
                                        )}
                                    </div>
                                    {availableGenres.length > 0 && (
                                        <div className="border-t border-zinc-800 p-2">
                                            <Link href="/categories" className="block text-center text-xs text-zinc-500 hover:text-cyan-400 py-1">
                                                Kelola Genre di Kategori →
                                            </Link>
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>

                        {/* Meta Info */}
                        <div className="flex flex-wrap gap-4 text-sm text-zinc-400">
                            <span className="flex items-center gap-1.5">
                                <Film size={14} className="text-zinc-500" />
                                <StatusBadge status={isEditing ? formData.status : drama.status} />
                                {isEditing && (
                                    <select
                                        className="bg-zinc-900 border border-zinc-700 rounded px-2 py-0.5 text-xs text-white ml-1"
                                        value={formData.status}
                                        onChange={e => setFormData({ ...formData, status: e.target.value })}
                                    >
                                        <option value="draft">Draft</option>
                                        <option value="ongoing">Ongoing</option>
                                        <option value="completed">Completed</option>
                                    </select>
                                )}
                            </span>
                            <span className="flex items-center gap-1.5">
                                <PlayCircle size={14} className="text-zinc-500" />
                                <span className="text-white font-medium">{drama.totalEpisodes}</span> episode
                            </span>
                            <span className="flex items-center gap-1.5">
                                <Globe size={14} className="text-zinc-500" />
                                {drama.country || 'Unknown'}
                            </span>
                            <span className="flex items-center gap-1.5">
                                <Languages size={14} className="text-zinc-500" />
                                {drama.language || 'Unknown'}
                            </span>
                            <span className="flex items-center gap-1.5">
                                <Eye size={14} className="text-zinc-500" />
                                {Number(isEditing ? formData.views : drama.views ?? 0).toLocaleString()} views
                            </span>
                            <span className="flex items-center gap-1.5">
                                <span className="text-zinc-500 text-xs">❤️</span>
                                {Number(isEditing ? formData.likes : drama.likes ?? 0).toLocaleString()} likes
                            </span>
                            <span className="flex items-center gap-1.5">
                                <span className="text-amber-500 text-xs">⭐</span>
                                <span className="text-amber-400 font-medium">{(isEditing ? formData.rating : drama.rating ?? 0).toFixed(1)}</span>
                            </span>
                            <span className="flex items-center gap-1.5">
                                <Clock size={14} className="text-zinc-500" />
                                {new Date(drama.createdAt).toLocaleDateString('id-ID', { year: 'numeric', month: 'long', day: 'numeric' })}
                            </span>
                        </div>

                        {/* Social Proof Editor (Views, Likes, Rating) in Edit Mode */}
                        {isEditing && (
                            <div className="bg-zinc-900/80 border border-zinc-700/80 p-3.5 rounded-xl space-y-2">
                                <div className="text-xs font-semibold text-cyan-400 flex items-center gap-1.5">
                                    <span>🔥</span> Form Edit Social Proof (Views, Likes, Rating)
                                </div>
                                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
                                    <div>
                                        <label className="text-xs text-zinc-400 mb-1 block">Total Views</label>
                                        <input
                                            type="number"
                                            className="w-full bg-[#111] border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-cyan-500"
                                            value={formData.views}
                                            onChange={e => setFormData({ ...formData, views: Math.max(0, parseInt(e.target.value) || 0) })}
                                            min="0"
                                            placeholder="Contoh: 1500000"
                                        />
                                        <span className="text-[10px] text-zinc-500 mt-0.5 block">Format HP: {(formData.views >= 1000000 ? (formData.views/1000000).toFixed(1) + 'M' : formData.views >= 1000 ? (formData.views/1000).toFixed(1) + 'K' : formData.views)}</span>
                                    </div>
                                    <div>
                                        <label className="text-xs text-zinc-400 mb-1 block">Total Likes ❤️</label>
                                        <input
                                            type="number"
                                            className="w-full bg-[#111] border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-pink-500"
                                            value={formData.likes}
                                            onChange={e => setFormData({ ...formData, likes: Math.max(0, parseInt(e.target.value) || 0) })}
                                            min="0"
                                            placeholder="Contoh: 250000"
                                        />
                                        <span className="text-[10px] text-zinc-500 mt-0.5 block">Format HP: {(formData.likes >= 1000000 ? (formData.likes/1000000).toFixed(1) + 'M' : formData.likes >= 1000 ? (formData.likes/1000).toFixed(1) + 'K' : formData.likes)}</span>
                                    </div>
                                    <div>
                                        <label className="text-xs text-zinc-400 mb-1 block">Rating Drama ⭐ (0 - 10)</label>
                                        <input
                                            type="number"
                                            step="0.1"
                                            className="w-full bg-[#111] border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-amber-400 font-semibold focus:outline-none focus:border-amber-500"
                                            value={formData.rating}
                                            onChange={e => {
                                                const val = parseFloat(e.target.value) || 0;
                                                setFormData({ ...formData, rating: Math.min(10, Math.max(0, val)) });
                                            }}
                                            min="0"
                                            max="10"
                                            placeholder="Contoh: 9.8"
                                        />
                                        <span className="text-[10px] text-zinc-500 mt-0.5 block">Format HP: {formData.rating.toFixed(1)} ⭐</span>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Featured & VIP */}
                        <div className="flex gap-2">
                            {isEditing ? (
                                <button
                                    onClick={() => setFormData({ ...formData, isFeatured: !formData.isFeatured })}
                                    className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium border transition-colors ${formData.isFeatured ? 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20' : 'bg-zinc-800 text-zinc-400 border-zinc-700'}`}
                                >
                                    {formData.isFeatured ? <ToggleRight size={14} /> : <ToggleLeft size={14} />}
                                    {formData.isFeatured ? 'Tampil di Banner' : 'Sembunyikan dr Banner'}
                                </button>
                            ) : drama.isFeatured && (
                                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                                    🌟 Featured Banner
                                </span>
                            )}

                            {isEditing ? (
                                <button
                                    onClick={() => setFormData({ ...formData, isVip: !formData.isVip })}
                                    className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium border transition-colors ${formData.isVip ? 'bg-amber-500/10 text-amber-400 border-amber-500/20' : 'bg-zinc-800 text-zinc-400 border-zinc-700'}`}
                                >
                                    {formData.isVip ? <ToggleRight size={14} /> : <ToggleLeft size={14} />}
                                    {formData.isVip ? 'VIP' : 'Free'}
                                </button>
                            ) : drama.isVip && (
                                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20">
                                    ⭐ VIP Exclusive
                                </span>
                            )}
                        </div>

                        {/* Description */}
                        <div>
                            <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wide mb-1">Deskripsi</h3>
                            {isEditing ? (
                                <textarea
                                    rows={3}
                                    className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm text-zinc-300 focus:outline-none focus:border-cyan-500"
                                    value={formData.description}
                                    onChange={e => setFormData({ ...formData, description: e.target.value })}
                                />
                            ) : (
                                <p className="text-sm text-zinc-300 leading-relaxed">
                                    {drama.description || <span className="text-zinc-600 italic">Tidak ada deskripsi.</span>}
                                </p>
                            )}
                        </div>
                    </div>
                </div>
            </div>

            {/* Episode List */}
            <div className="rounded-xl border border-zinc-800 bg-[#111]">
                <div className="flex items-center justify-between p-5 border-b border-zinc-800">
                    <div className="flex items-center gap-4">
                        <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                            <PlayCircle size={20} className="text-cyan-500" />
                            Episode ({episodes.length}{drama.totalEpisodes > 0 && episodes.length !== drama.totalEpisodes ? ` / ${drama.totalEpisodes}` : ''})
                        </h3>
                        {isEditing && (
                            <div className="flex items-center gap-2">
                                <button 
                                    onClick={() => {
                                        setVipRange({ start: 1, end: episodes.length > 0 ? Math.max(...episodes.map(e => e.episodeNumber)) : 1, isVip: true, coinPrice: 50 });
                                        setShowVipRangeModal(true);
                                    }}
                                    className="flex items-center gap-1.5 px-3 py-1.5 bg-cyan-500/10 text-cyan-500 border border-cyan-500/20 rounded-lg text-xs font-semibold hover:bg-cyan-500/20 transition-colors"
                                >
                                    👑 VIP Range
                                </button>
                                {episodesToDelete.length > 0 && (
                                    <>
                                        <button 
                                            onClick={() => setShowVipModal(true)}
                                            className="flex items-center gap-1.5 px-3 py-1.5 bg-amber-500/20 text-amber-500 border border-amber-500/30 rounded-lg text-xs font-semibold hover:bg-amber-500/30 transition-colors"
                                        >
                                            👑 Atur VIP ({episodesToDelete.length})
                                        </button>
                                        <button 
                                            onClick={deleteSelectedEpisodes}
                                            disabled={isDeletingEpisodes}
                                            className="flex items-center gap-1.5 px-3 py-1.5 bg-red-500/20 text-red-500 border border-red-500/30 rounded-lg text-xs font-semibold hover:bg-red-500/30 transition-colors"
                                        >
                                            {isDeletingEpisodes ? <Loader2 className="animate-spin" size={14} /> : <Trash2 size={14} />}
                                            Hapus Terpilih ({episodesToDelete.length})
                                        </button>
                                    </>
                                )}
                            </div>
                        )}
                    </div>
                    {drama.totalEpisodes > 0 && episodes.length < drama.totalEpisodes && (
                        <span className="text-xs px-2.5 py-1 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/20 font-medium">
                            {drama.totalEpisodes - episodes.length} episode belum terdaftar
                        </span>
                    )}
                </div>

                <div className="p-3 md:p-4">
                    {sortedEpisodes.length > 0 ? (
                        <div className="grid grid-cols-4 sm:grid-cols-6 md:grid-cols-8 lg:grid-cols-10 gap-2 md:gap-3">
                            {sortedEpisodes.map(ep => (
                                <div
                                    key={ep.id}
                                    onClick={() => isEditing ? toggleEpisodeDelete(ep.id) : ep.videoUrl && playEpisode(ep)}
                                    className={`group relative aspect-[2/1] rounded-lg border transition-all min-h-[52px] flex items-center justify-center ${episodesToDelete.includes(ep.id) ? 'border-red-500 bg-red-500/10 opacity-70' : 'border-emerald-500/40 bg-[#1a1a1a]'} ${isEditing ? 'cursor-pointer hover:border-red-400' : ep.videoUrl ? 'cursor-pointer hover:border-emerald-400 hover:bg-emerald-500/5' : 'cursor-default opacity-60'}`}
                                >
                                    <span className={`${episodesToDelete.includes(ep.id) ? 'text-red-400 line-through' : 'text-emerald-400'} font-bold text-base`}>{ep.episodeNumber}</span>

                                    {/* Delete icon in edit mode */}
                                    {isEditing && (
                                        <button 
                                            onClick={(e) => { e.stopPropagation(); toggleEpisodeDelete(ep.id); }}
                                            className={`absolute -top-1.5 -right-1.5 p-0.5 rounded-full text-white z-10 transition-colors shadow-sm ${episodesToDelete.includes(ep.id) ? 'bg-red-500 hover:bg-red-600' : 'bg-zinc-600 hover:bg-red-500'}`}
                                        >
                                            <X size={12} strokeWidth={3} />
                                        </button>
                                    )}

                                    {/* Hover tooltip (hidden in edit mode) */}
                                    {!isEditing && (
                                        <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 hidden group-hover:block z-50 w-48">
                                            <div className="bg-zinc-900 border border-zinc-700 rounded-lg p-3 shadow-xl text-xs">
                                                <p className="text-white font-semibold truncate">{ep.title || `Episode ${ep.episodeNumber}`}</p>
                                                <div className="flex items-center gap-3 text-zinc-400 mt-1.5">
                                                    <span className="flex items-center gap-1"><Eye size={10} /> {ep.views}</span>
                                                    {ep.duration > 0 && (
                                                        <span className="flex items-center gap-1">
                                                            <Clock size={10} /> {Math.floor(ep.duration / 60)}:{String(ep.duration % 60).padStart(2, '0')}
                                                        </span>
                                                    )}
                                                </div>
                                                {ep.isVip && (
                                                    <div className="flex items-center gap-2 mt-2">
                                                        <span className="px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20 text-[10px] font-bold">
                                                            VIP {ep.coinPrice > 0 ? `· 🪙 ${ep.coinPrice}` : ''}
                                                        </span>
                                                    </div>
                                                )}
                                            </div>
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="p-8 text-center text-zinc-500">
                            <PlayCircle className="mx-auto mb-2 text-zinc-600" size={32} />
                            <p>Belum ada episode.</p>
                        </div>
                    )}
                </div>
            </div>

            <p className="text-xs text-zinc-600 text-center py-2">
                Drama ID: <code className="text-zinc-500">{drama.id}</code>
            </p>

            {/* VIP Settings Modal */}
            {showVipModal && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
                    <div className="bg-zinc-900 border border-zinc-800 rounded-xl overflow-hidden shadow-2xl w-full max-w-sm">
                        <div className="flex items-center justify-between px-5 py-4 border-b border-zinc-800 bg-black/50">
                            <h3 className="text-white font-medium flex items-center gap-2">
                                <span className="text-amber-500">👑</span> Atur VIP
                            </h3>
                            <button onClick={() => setShowVipModal(false)} className="text-zinc-400 hover:text-white transition-colors">
                                <X size={20} />
                            </button>
                        </div>
                        <div className="p-5 space-y-4">
                            <label className="flex items-center justify-between cursor-pointer p-3 rounded-lg border border-zinc-800 hover:bg-zinc-800/50 transition-colors">
                                <span className="text-sm font-medium text-white">Aktifkan VIP</span>
                                <input 
                                    type="checkbox" 
                                    className="w-4 h-4 rounded accent-amber-500"
                                    checked={vipSettings.isVip}
                                    onChange={e => setVipSettings({ ...vipSettings, isVip: e.target.checked })}
                                />
                            </label>

                            {vipSettings.isVip && (
                                <div className="space-y-1.5">
                                    <label className="text-xs text-zinc-400 font-medium ml-1">Harga Koin per Episode</label>
                                    <div className="relative">
                                        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-zinc-400">🪙</div>
                                        <input 
                                            type="number" 
                                            className="w-full bg-[#111] border border-zinc-700 text-white rounded-lg pl-9 pr-4 py-2.5 text-sm focus:outline-none focus:border-amber-500 transition-colors"
                                            value={vipSettings.coinPrice}
                                            onChange={e => setVipSettings({ ...vipSettings, coinPrice: parseInt(e.target.value) || 0 })}
                                            min="0"
                                        />
                                    </div>
                                </div>
                            )}

                            <div className="flex gap-2 pt-2">
                                <button 
                                    onClick={() => setShowVipModal(false)}
                                    className="flex-1 py-2 rounded-lg bg-zinc-800 text-white font-medium hover:bg-zinc-700 transition-colors"
                                >
                                    Batal
                                </button>
                                <button 
                                    onClick={updateSelectedVip}
                                    disabled={isUpdatingVip}
                                    className="flex-1 py-2 rounded-lg bg-amber-500 text-black font-semibold hover:bg-amber-400 transition-colors flex items-center justify-center gap-2"
                                >
                                    {isUpdatingVip ? <Loader2 className="animate-spin" size={16} /> : "Simpan"}
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* VIP Range Settings Modal */}
            {showVipRangeModal && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
                    <div className="bg-zinc-900 border border-zinc-800 rounded-xl overflow-hidden shadow-2xl w-full max-w-sm">
                        <div className="flex items-center justify-between px-5 py-4 border-b border-zinc-800 bg-black/50">
                            <h3 className="text-white font-medium flex items-center gap-2">
                                <span className="text-cyan-500">👑</span> VIP Range Massal
                            </h3>
                            <button onClick={() => setShowVipRangeModal(false)} className="text-zinc-400 hover:text-white transition-colors">
                                <X size={20} />
                            </button>
                        </div>
                        <div className="p-5 space-y-4">
                            
                            <div className="flex items-center gap-3">
                                <div className="flex-1 space-y-1.5">
                                    <label className="text-xs text-zinc-400 font-medium ml-1">Dari Episode</label>
                                    <input 
                                        type="number" 
                                        className="w-full bg-[#111] border border-zinc-700 text-white rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                                        value={vipRange.start}
                                        onChange={e => setVipRange({ ...vipRange, start: parseInt(e.target.value) || 1 })}
                                        min="1"
                                    />
                                </div>
                                <span className="text-zinc-500 font-medium mt-6">-</span>
                                <div className="flex-1 space-y-1.5">
                                    <label className="text-xs text-zinc-400 font-medium ml-1">Sampai Episode</label>
                                    <input 
                                        type="number" 
                                        className="w-full bg-[#111] border border-zinc-700 text-white rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                                        value={vipRange.end}
                                        onChange={e => setVipRange({ ...vipRange, end: parseInt(e.target.value) || 1 })}
                                        min="1"
                                    />
                                </div>
                            </div>

                            <label className="flex items-center justify-between cursor-pointer p-3 rounded-lg border border-zinc-800 hover:bg-zinc-800/50 transition-colors">
                                <span className="text-sm font-medium text-white">Status VIP</span>
                                <div className="flex items-center gap-2">
                                    <span className="text-xs font-semibold text-zinc-400">{vipRange.isVip ? "Aktif" : "Gratis"}</span>
                                    <input 
                                        type="checkbox" 
                                        className="w-4 h-4 rounded accent-cyan-500"
                                        checked={vipRange.isVip}
                                        onChange={e => setVipRange({ ...vipRange, isVip: e.target.checked })}
                                    />
                                </div>
                            </label>

                            {vipRange.isVip && (
                                <div className="space-y-1.5">
                                    <label className="text-xs text-zinc-400 font-medium ml-1">Harga Koin per Episode</label>
                                    <div className="relative">
                                        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-zinc-400">🪙</div>
                                        <input 
                                            type="number" 
                                            className="w-full bg-[#111] border border-zinc-700 text-white rounded-lg pl-9 pr-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                                            value={vipRange.coinPrice}
                                            onChange={e => setVipRange({ ...vipRange, coinPrice: parseInt(e.target.value) || 0 })}
                                            min="0"
                                        />
                                    </div>
                                </div>
                            )}

                            <div className="flex gap-2 pt-2">
                                <button 
                                    onClick={() => setShowVipRangeModal(false)}
                                    className="flex-1 py-2 rounded-lg bg-zinc-800 text-white font-medium hover:bg-zinc-700 transition-colors"
                                >
                                    Batal
                                </button>
                                <button 
                                    onClick={applyVipRange}
                                    disabled={isUpdatingVip}
                                    className="flex-1 py-2 rounded-lg bg-cyan-600 text-white font-semibold hover:bg-cyan-500 transition-colors flex items-center justify-center gap-2"
                                >
                                    {isUpdatingVip ? <Loader2 className="animate-spin" size={16} /> : "Terapkan"}
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* Video Preview Modal — Split 9:16 Cinema Player */}
            {previewEpisode && (
                <div
                    className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 backdrop-blur-md p-2 sm:p-4"
                    onClick={() => setPreviewEpisode(null)}
                >
                    <div
                        className="bg-[#111114] border border-white/[0.1] rounded-2xl overflow-hidden shadow-2xl w-full max-w-4xl max-h-[94dvh] flex flex-col md:flex-row"
                        onClick={(e) => e.stopPropagation()}
                    >
                        {/* Left / Top: Vertical 9:16 Video Theater (supports Fullscreen with floating Prev/Next/Episodes) */}
                        <div
                            ref={theaterContainerRef}
                            onMouseMove={bumpFsOverlay}
                            onTouchStart={bumpFsOverlay}
                            className={`relative bg-black flex items-center justify-center flex-1 ${
                                isTheaterFullscreen
                                    ? "fixed inset-0 z-[9999] w-screen h-dvh max-h-none"
                                    : "min-h-[46vh] md:min-h-[75vh] max-h-[58dvh] md:max-h-[88dvh]"
                            }`}
                        >
                            <style dangerouslySetInnerHTML={{__html:`
                                video::cue {
                                    background: transparent !important;
                                    background-color: transparent !important;
                                    color: white !important;
                                    text-shadow: 1px 1px 3px rgba(0,0,0,1), -1px -1px 3px rgba(0,0,0,1), 2px 2px 5px black !important;
                                    font-family: Arial, sans-serif !important;
                                    font-size: 15px !important;
                                    font-weight: 500 !important;
                                }
                            `}} />
                            <video
                                key={previewEpisode.id}
                                src={previewEpisode.videoUrl}
                                controls
                                controlsList="nofullscreen"
                                autoPlay
                                playsInline
                                className={`h-full w-full object-contain outline-none ${
                                    isTheaterFullscreen ? "max-h-dvh" : "max-h-[58dvh] md:max-h-[88dvh]"
                                }`}
                                crossOrigin="anonymous"
                                onLoadedMetadata={(e) => {
                                    e.currentTarget.playbackRate = playbackRate;
                                    const tracks = e.currentTarget.textTracks;
                                    for (let i = 0; i < tracks.length; i++) {
                                        tracks[i].mode = 'showing';
                                    }
                                }}
                                onPlay={(e) => {
                                    e.currentTarget.playbackRate = playbackRate;
                                    const tracks = e.currentTarget.textTracks;
                                    for (let i = 0; i < tracks.length; i++) {
                                        tracks[i].mode = 'showing';
                                    }
                                }}
                                onEnded={() => {
                                    if (autoPlayNext && nextPlayableEpisode) {
                                        playEpisode(nextPlayableEpisode);
                                    }
                                }}
                                ref={(videoEl) => {
                                    previewVideoRef.current = videoEl;
                                    if (!videoEl) return;
                                    videoEl.playbackRate = playbackRate;
                                    if (!previewEpisode.subtitleUrl) return;
                                    const enableTrack = () => {
                                        const tracks = videoEl.textTracks;
                                        for (let i = 0; i < tracks.length; i++) {
                                            if (tracks[i].language === 'id' || tracks[i].label === 'Indonesian') {
                                                tracks[i].mode = 'showing';
                                            }
                                        }
                                    };
                                    enableTrack();
                                }}
                            >
                                {previewEpisode.subtitleUrl && (
                                    <track
                                        src={previewEpisode.subtitleUrl}
                                        kind="subtitles"
                                        srcLang="id"
                                        label="Indonesian"
                                        default
                                        onLoad={(e) => {
                                            const trackEl = e.currentTarget as HTMLTrackElement;
                                            if (trackEl && trackEl.track) {
                                                trackEl.track.mode = 'showing';
                                            }
                                        }}
                                    />
                                )}
                            </video>

                            {/* Subtle Top-Left Episode Pill (auto-fades when idle in fullscreen) */}
                            <div
                                className={`pointer-events-none absolute top-3 left-3 z-20 transition-opacity duration-300 ${
                                    isTheaterFullscreen && !showFsOverlay && !showFsEpisodes ? "opacity-0" : "opacity-100"
                                }`}
                            >
                                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-black/60 backdrop-blur-md border border-white/10 text-[11px] font-bold text-amber-400">
                                    Ep {previewEpisode.episodeNumber} / {sortedPlayableEpisodes.length}
                                </span>
                            </div>

                            {/* Unobtrusive Floating Right-Edge Controls (Prev / Next / Episodes / Zoom) */}
                            <div
                                className={`absolute right-3 top-1/2 -translate-y-1/2 z-20 flex flex-col items-center gap-2 transition-opacity duration-300 ${
                                    isTheaterFullscreen && !showFsOverlay && !showFsEpisodes ? "opacity-0 pointer-events-none" : "opacity-100"
                                }`}
                                onClick={(e) => e.stopPropagation()}
                            >
                                <button
                                    type="button"
                                    onClick={() => prevPlayableEpisode && playEpisode(prevPlayableEpisode)}
                                    disabled={!prevPlayableEpisode}
                                    title="Episode Sebelumnya"
                                    className="h-10 w-10 rounded-full bg-black/65 hover:bg-black/85 backdrop-blur-md border border-white/15 flex items-center justify-center text-white disabled:opacity-30 cursor-pointer transition-all"
                                >
                                    <SkipBack size={16} />
                                </button>
                                <button
                                    type="button"
                                    onClick={() => nextPlayableEpisode && playEpisode(nextPlayableEpisode)}
                                    disabled={!nextPlayableEpisode}
                                    title="Episode Berikutnya"
                                    className="h-10 w-10 rounded-full bg-amber-500/90 hover:bg-amber-400 backdrop-blur-md border border-amber-300/40 flex items-center justify-center text-black disabled:opacity-30 cursor-pointer shadow-lg shadow-amber-500/25 transition-all"
                                >
                                    <SkipForward size={16} />
                                </button>
                                <button
                                    type="button"
                                    onClick={() => {
                                        setShowFsEpisodes((v) => !v);
                                        setShowFsOverlay(true);
                                    }}
                                    title="Pilih Episode"
                                    className={`h-10 w-10 rounded-full backdrop-blur-md border flex items-center justify-center cursor-pointer transition-all ${
                                        showFsEpisodes
                                            ? "bg-amber-500 text-black border-amber-300"
                                            : "bg-black/65 hover:bg-black/85 text-white border-white/15"
                                    }`}
                                >
                                    <List size={16} />
                                </button>
                                <button
                                    type="button"
                                    onClick={toggleTheaterFullscreen}
                                    title={isTheaterFullscreen ? "Keluar Fullscreen" : "Fullscreen (Zoom)"}
                                    className="h-10 w-10 rounded-full bg-black/65 hover:bg-black/85 backdrop-blur-md border border-white/15 flex items-center justify-center text-white cursor-pointer transition-all"
                                >
                                    {isTheaterFullscreen ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
                                </button>
                            </div>

                            {/* Translucent Episode Picker Drawer inside Fullscreen / Theater */}
                            {showFsEpisodes && (
                                <div
                                    className="absolute right-16 top-1/2 -translate-y-1/2 z-30 w-64 max-h-[70dvh] rounded-2xl bg-[#111114]/92 backdrop-blur-xl border border-white/15 p-3.5 shadow-2xl flex flex-col"
                                    onClick={(e) => e.stopPropagation()}
                                >
                                    <div className="flex items-center justify-between mb-2.5 pb-2 border-b border-white/10">
                                        <span className="text-xs font-bold text-amber-400 uppercase tracking-wider">
                                            Pilih Episode ({sortedPlayableEpisodes.length})
                                        </span>
                                        <button
                                            type="button"
                                            onClick={() => setShowFsEpisodes(false)}
                                            className="p-1 rounded-lg text-zinc-400 hover:text-white hover:bg-white/10 cursor-pointer"
                                        >
                                            <X size={14} />
                                        </button>
                                    </div>
                                    <div className="grid grid-cols-4 gap-1.5 overflow-y-auto pr-1">
                                        {sortedPlayableEpisodes.map((ep) => {
                                            const isCurrent = ep.id === previewEpisode.id;
                                            return (
                                                <button
                                                    key={ep.id}
                                                    type="button"
                                                    disabled={!ep.videoUrl}
                                                    onClick={() => {
                                                        if (ep.videoUrl) {
                                                            playEpisode(ep);
                                                            setShowFsEpisodes(false);
                                                        }
                                                    }}
                                                    className={`py-2 rounded-lg text-xs font-bold transition-all cursor-pointer disabled:opacity-30 ${
                                                        isCurrent
                                                            ? "bg-amber-500 text-black"
                                                            : "bg-white/[0.06] hover:bg-white/[0.14] text-zinc-200"
                                                    }`}
                                                >
                                                    {ep.episodeNumber}
                                                </button>
                                            );
                                        })}
                                    </div>
                                </div>
                            )}
                        </div>

                        {/* Right / Bottom: Controls & Episode Picker */}
                        <div className="w-full md:w-80 flex flex-col border-t md:border-t-0 md:border-l border-white/[0.08] bg-[#111114] max-h-[36dvh] md:max-h-[88dvh]">
                            {/* Header */}
                            <div className="flex items-start justify-between gap-2 px-4 py-3.5 border-b border-white/[0.07]">
                                <div className="min-w-0">
                                    <p className="text-[11px] font-semibold uppercase tracking-wider text-amber-400">
                                        Episode {previewEpisode.episodeNumber} / {sortedPlayableEpisodes.length}
                                    </p>
                                    <h3 className="text-sm font-bold text-white truncate mt-0.5">
                                        {drama?.title}
                                    </h3>
                                </div>
                                <button
                                    onClick={() => setPreviewEpisode(null)}
                                    className="p-1.5 rounded-lg text-zinc-400 hover:text-white hover:bg-white/[0.08] transition-colors cursor-pointer flex-shrink-0"
                                    aria-label="Tutup Player"
                                >
                                    <X size={18} />
                                </button>
                            </div>

                            {/* Prev / Next + Speed + Auto-Next Controls */}
                            <div className="px-4 py-3 border-b border-white/[0.07] space-y-3">
                                <div className="grid grid-cols-2 gap-2">
                                    <button
                                        onClick={() => prevPlayableEpisode && playEpisode(prevPlayableEpisode)}
                                        disabled={!prevPlayableEpisode}
                                        className="flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl bg-white/[0.05] hover:bg-white/[0.1] border border-white/[0.08] text-xs font-semibold text-zinc-200 disabled:opacity-35 disabled:cursor-not-allowed transition-colors cursor-pointer"
                                    >
                                        <SkipBack size={14} />
                                        <span>Prev Ep</span>
                                    </button>
                                    <button
                                        onClick={() => nextPlayableEpisode && playEpisode(nextPlayableEpisode)}
                                        disabled={!nextPlayableEpisode}
                                        className="flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-xs font-bold text-black disabled:opacity-35 disabled:cursor-not-allowed transition-all cursor-pointer"
                                    >
                                        <span>Next Ep</span>
                                        <SkipForward size={14} />
                                    </button>
                                </div>

                                <div className="flex items-center justify-between gap-2 text-xs">
                                    <div className="flex items-center gap-1">
                                        {[1, 1.25, 1.5, 2].map((rate) => (
                                            <button
                                                key={rate}
                                                onClick={() => setPlaybackRate(rate)}
                                                className={`px-2 py-1 rounded-lg font-semibold transition-colors cursor-pointer ${
                                                    playbackRate === rate
                                                        ? "bg-amber-500/20 text-amber-400 border border-amber-500/35"
                                                        : "bg-white/[0.04] text-zinc-400 hover:text-white"
                                                }`}
                                            >
                                                {rate}x
                                            </button>
                                        ))}
                                    </div>
                                    <label className="flex items-center gap-1.5 text-zinc-400 cursor-pointer select-none">
                                        <input
                                            type="checkbox"
                                            checked={autoPlayNext}
                                            onChange={(e) => setAutoPlayNext(e.target.checked)}
                                            className="rounded border-zinc-600 bg-zinc-800 accent-amber-500"
                                        />
                                        <span>Auto-Next</span>
                                    </label>
                                </div>

                                {/* Clean Subtitle Status Badge */}
                                <div className="flex items-center gap-1.5 text-[11px]">
                                    {previewEpisode.subtitleUrl ? (
                                        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                                            <Globe size={12} /> Subtitle .VTT Aktif
                                        </span>
                                    ) : (
                                        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white/[0.04] text-zinc-400 border border-white/[0.07]">
                                            <Languages size={12} /> Hardsub / Tanpa .VTT terpisah
                                        </span>
                                    )}
                                </div>
                            </div>

                            {/* Scrollable Episode Picker Grid */}
                            <div className="flex-1 overflow-y-auto p-4">
                                <p className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500 mb-2.5">
                                    Pilih Episode
                                </p>
                                <div className="grid grid-cols-5 sm:grid-cols-6 md:grid-cols-4 gap-1.5">
                                    {sortedPlayableEpisodes.map((ep) => {
                                        const isCurrent = ep.id === previewEpisode.id;
                                        return (
                                            <button
                                                key={ep.id}
                                                disabled={!ep.videoUrl}
                                                onClick={() => ep.videoUrl && playEpisode(ep)}
                                                className={`py-2 rounded-lg text-xs font-bold transition-all cursor-pointer disabled:opacity-30 ${
                                                    isCurrent
                                                        ? "bg-amber-500 text-black shadow-md shadow-amber-500/25"
                                                        : "bg-white/[0.04] hover:bg-white/[0.1] text-zinc-300 border border-white/[0.06]"
                                                }`}
                                            >
                                                {ep.episodeNumber}
                                            </button>
                                        );
                                    })}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

function StatusBadge({ status }: { status: string }) {
    const styles: Record<string, string> = {
        completed: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
        ongoing: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
        draft: 'bg-zinc-500/10 text-zinc-400 border-zinc-500/20',
    };
    return (
        <span className={`px-2 py-0.5 rounded-full text-xs font-medium border ${styles[status] || styles.draft}`}>
            {status}
        </span>
    );
}
