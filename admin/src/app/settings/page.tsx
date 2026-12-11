"use client";

import { useEffect, useState } from "react";
import {
    Settings as SettingsIcon,
    Shield,
    Save,
    User,
    FileText,
    Lock,
    Loader2,
    Eye,
    EyeOff,
    ExternalLink,
    Database,
    Zap,
    CheckCircle2,
    AlertCircle,
    Image as ImageIcon,
    Palette,
} from "lucide-react";
import { toast } from "sonner";

interface AppSettings {
    appName: string;
    appDescription: string;
    maintenanceMode: boolean;
    registrationsOpen: boolean;
    language: string;
    bannerMode: string;
    bannerRotationDays: number;
    landingTheme: "gold" | "ocean" | "crimson" | "emerald";
    termsUrl: string;
    privacyUrl: string;
    contactEmail: string;
    contactPhone: string;
}

interface HealthData {
    status: string;
    database: { connected: boolean; type: string; latency?: number; error?: string };
}

const Toggle = ({ enabled, onChange }: { enabled: boolean; onChange: () => void }) => (
    <button
        type="button"
        role="switch"
        aria-checked={enabled}
        onClick={onChange}
        className={`relative inline-flex h-6 w-11 flex-shrink-0 items-center rounded-full transition-colors cursor-pointer ${
            enabled ? "bg-amber-500" : "bg-zinc-700"
        }`}
    >
        <span
            className={`inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform ${
                enabled ? "translate-x-6" : "translate-x-1"
            }`}
        />
    </button>
);

const ToggleRow = ({
    title,
    desc,
    enabled,
    onChange,
}: {
    title: string;
    desc: string;
    enabled: boolean;
    onChange: () => void;
}) => (
    <div className="flex items-center justify-between gap-4 py-4 border-b border-white/[0.06] last:border-0">
        <div className="min-w-0">
            <p className="text-sm font-medium text-white">{title}</p>
            <p className="text-xs text-zinc-400 mt-0.5">{desc}</p>
        </div>
        <Toggle enabled={enabled} onChange={onChange} />
    </div>
);

export default function SettingsPage() {
    const [activeTab, setActiveTab] = useState<"general" | "legal" | "profile">("general");
    const [settings, setSettings] = useState<AppSettings | null>(null);
    const [health, setHealth] = useState<HealthData | null>(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);

    // Admin profile state
    const [adminInfo, setAdminInfo] = useState({ name: "Administrator", email: "admin@kingshort.id" });

    // Change Password state
    const [currentPassword, setCurrentPassword] = useState("");
    const [newPassword, setNewPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [showPwd, setShowPwd] = useState(false);
    const [changingPwd, setChangingPwd] = useState(false);

    useEffect(() => {
        try {
            const raw = localStorage.getItem("user");
            if (raw) {
                const parsed = JSON.parse(raw);
                setAdminInfo({
                    name: parsed.name || "Administrator",
                    email: parsed.email || "admin@kingshort.id",
                });
            }
        } catch {}

        Promise.all([
            fetch("/api/settings").then((r) => r.json()).catch(() => ({})),
            fetch("/api/health").then((r) => r.json()).catch(() => null),
        ])
            .then(([data, healthRes]) => {
                setSettings({
                    appName: data.appName || "KingShort",
                    appDescription: data.appDescription || "",
                    maintenanceMode: Boolean(data.maintenanceMode),
                    registrationsOpen: data.registrationsOpen ?? true,
                    language: data.language || "id",
                    bannerMode: data.bannerMode || "auto",
                    bannerRotationDays: data.bannerRotationDays || 2,
                    landingTheme: (["gold", "ocean", "crimson", "emerald"].includes(data.landingTheme) ? data.landingTheme : "gold") as AppSettings["landingTheme"],
                    termsUrl: data.termsUrl || "https://api.shortlovers.id/terms",
                    privacyUrl: data.privacyUrl || "https://api.shortlovers.id/privacy",
                    contactEmail: data.contactEmail || "",
                    contactPhone: data.contactPhone || "",
                });
                setHealth(healthRes);
            })
            .finally(() => setLoading(false));
    }, []);

    const updateSetting = <K extends keyof AppSettings>(key: K, value: AppSettings[K]) => {
        if (settings) setSettings({ ...settings, [key]: value });
    };

    const handleSave = async () => {
        if (!settings) return;
        setSaving(true);
        const toastId = toast.loading("Menyimpan pengaturan...");
        try {
            const res = await fetch("/api/settings", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(settings),
            });
            if (!res.ok) throw new Error("Gagal");
            toast.success("Pengaturan berhasil disimpan!", { id: toastId });
        } catch {
            toast.error("Gagal menyimpan pengaturan", { id: toastId });
        } finally {
            setSaving(false);
        }
    };

    const handleChangePassword = async (e: React.FormEvent) => {
        e.preventDefault();
        if (newPassword.length < 8) {
            toast.error("Password baru minimal 8 karakter");
            return;
        }
        if (newPassword !== confirmPassword) {
            toast.error("Konfirmasi password baru tidak cocok");
            return;
        }
        setChangingPwd(true);
        try {
            const res = await fetch("/api/admin/auth/change-password", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ currentPassword, newPassword }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.message || "Gagal mengubah password");

            toast.success("Password admin berhasil diperbarui!");
            setCurrentPassword("");
            setNewPassword("");
            setConfirmPassword("");
        } catch (err: any) {
            toast.error(err.message || "Gagal mengubah password");
        } finally {
            setChangingPwd(false);
        }
    };

    if (loading || !settings) {
        return (
            <div className="p-8 flex justify-center items-center min-h-[50vh]">
                <Loader2 className="animate-spin text-amber-500" size={36} />
            </div>
        );
    }

    const dbConnected = health?.database?.connected;
    const initials = adminInfo.name
        .split(" ")
        .map((w) => w[0])
        .join("")
        .slice(0, 2)
        .toUpperCase();

    return (
        <div className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-6xl mx-auto">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">Pengaturan</h1>
                    <p className="text-xs sm:text-sm text-zinc-400 mt-0.5">
                        Kelola sistem, banner, dokumen legal, dan keamanan akun administrator.
                    </p>
                </div>
                {activeTab !== "profile" && (
                    <button
                        onClick={handleSave}
                        disabled={saving}
                        className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black font-bold px-5 py-2.5 text-sm shadow-lg shadow-amber-500/20 disabled:opacity-60 transition-all cursor-pointer"
                    >
                        {saving ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}
                        <span>Simpan Pengaturan</span>
                    </button>
                )}
            </div>

            {/* Tabs */}
            <div className="flex gap-2 border-b border-white/[0.08] overflow-x-auto no-scrollbar">
                {[
                    { id: "general" as const, label: "Umum & Banner", icon: SettingsIcon },
                    { id: "legal" as const, label: "Legal & Kontak", icon: FileText },
                    { id: "profile" as const, label: "Profil & Password", icon: User },
                ].map((tab) => (
                    <button
                        key={tab.id}
                        onClick={() => setActiveTab(tab.id)}
                        className={`px-4 py-3 text-sm font-semibold border-b-2 transition-colors flex items-center gap-2 whitespace-nowrap cursor-pointer ${
                            activeTab === tab.id
                                ? "border-amber-500 text-amber-400"
                                : "border-transparent text-zinc-400 hover:text-zinc-200"
                        }`}
                    >
                        <tab.icon size={16} />
                        <span>{tab.label}</span>
                    </button>
                ))}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
                {/* Main Column */}
                <div className="lg:col-span-8 space-y-5">
                    {/* === TAB UMUM & BANNER === */}
                    {activeTab === "general" && (
                        <>
                            <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-5 sm:p-6 space-y-5">
                                <div className="flex items-center gap-3">
                                    <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400">
                                        <SettingsIcon size={18} />
                                    </div>
                                    <h3 className="text-base font-bold text-white">Detail Platform</h3>
                                </div>

                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                            Nama Platform
                                        </label>
                                        <input
                                            type="text"
                                            value={settings.appName}
                                            onChange={(e) => updateSetting("appName", e.target.value)}
                                            className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        />
                                    </div>
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                            Bahasa Default
                                        </label>
                                        <select
                                            value={settings.language}
                                            onChange={(e) => updateSetting("language", e.target.value)}
                                            className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        >
                                            <option value="id">Bahasa Indonesia</option>
                                            <option value="en">English</option>
                                        </select>
                                    </div>
                                </div>

                                <div className="space-y-1.5">
                                    <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                        Deskripsi Aplikasi
                                    </label>
                                    <input
                                        type="text"
                                        value={settings.appDescription}
                                        onChange={(e) => updateSetting("appDescription", e.target.value)}
                                        placeholder="Platform drama pendek terbaik"
                                        className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                    />
                                </div>
                            </div>

                            <div className="rounded-2xl border border-white/[0.07] bg-[#111114] px-5 sm:px-6 py-2">
                                <ToggleRow
                                    title="Mode Pemeliharaan (Maintenance)"
                                    desc="Tutup sementara akses publik saat melakukan perawatan server"
                                    enabled={settings.maintenanceMode}
                                    onChange={() => updateSetting("maintenanceMode", !settings.maintenanceMode)}
                                />
                                <ToggleRow
                                    title="Registrasi Pengguna Baru"
                                    desc="Izinkan pengguna baru mendaftar akun di aplikasi mobile"
                                    enabled={settings.registrationsOpen}
                                    onChange={() => updateSetting("registrationsOpen", !settings.registrationsOpen)}
                                />
                            </div>

                            <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-5 sm:p-6 space-y-5">
                                <div className="flex items-center gap-3">
                                    <div className="p-2 rounded-xl bg-orange-500/10 text-orange-400">
                                        <ImageIcon size={18} />
                                    </div>
                                    <div>
                                        <h3 className="text-base font-bold text-white">Banner Beranda Aplikasi</h3>
                                        <p className="text-xs text-zinc-500">Atur cara drama ditampilkan di slider utama mobile</p>
                                    </div>
                                </div>

                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                            Mode Banner
                                        </label>
                                        <select
                                            value={settings.bannerMode}
                                            onChange={(e) => updateSetting("bannerMode", e.target.value)}
                                            className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        >
                                            <option value="auto">Otomatis (Campuran & Rotasi)</option>
                                            <option value="manual">Manual (Hanya Drama Featured)</option>
                                        </select>
                                    </div>
                                    {settings.bannerMode === "auto" && (
                                        <div className="space-y-1.5">
                                            <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                                Interval Rotasi (Hari)
                                            </label>
                                            <input
                                                type="number"
                                                min={1}
                                                max={30}
                                                value={settings.bannerRotationDays}
                                                onChange={(e) =>
                                                    updateSetting("bannerRotationDays", parseInt(e.target.value, 10) || 2)
                                                }
                                                className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                            />
                                        </div>
                                    )}
                                </div>
                            </div>

                            {/* Landing Page Theme Switcher */}
                            <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-5 sm:p-6 space-y-4">
                                <div className="flex items-center justify-between gap-3 flex-wrap">
                                    <div className="flex items-center gap-3">
                                        <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400">
                                            <Palette size={18} />
                                        </div>
                                        <div>
                                            <h3 className="text-base font-bold text-white">Tema Warna Landing Page</h3>
                                            <p className="text-xs text-zinc-500">
                                                Ubah tampilan warna website publik shortlovers.id secara instan
                                            </p>
                                        </div>
                                    </div>
                                    <a
                                        href="https://shortlovers.id"
                                        target="_blank"
                                        rel="noreferrer"
                                        className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-400 hover:text-amber-300"
                                    >
                                        <span>Buka Website</span>
                                        <ExternalLink size={13} />
                                    </a>
                                </div>

                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                                    {[
                                        {
                                            id: "gold" as const,
                                            name: "Obsidian Gold (Default)",
                                            desc: "Hitam pekat & emas mewah khas KingShort",
                                            bg: "#09090b",
                                            accent: "#f59e0b",
                                        },
                                        {
                                            id: "ocean" as const,
                                            name: "Deep Ocean Sky",
                                            desc: "Biru laut dalam & biru langit segar",
                                            bg: "#051020",
                                            accent: "#0ea5e9",
                                        },
                                        {
                                            id: "crimson" as const,
                                            name: "Cinema Crimson",
                                            desc: "Hitam bioskop & merah dramatis",
                                            bg: "#0c0709",
                                            accent: "#e11d48",
                                        },
                                        {
                                            id: "emerald" as const,
                                            name: "Midnight Emerald",
                                            desc: "Gelap elegan & aksen hijau zamrud",
                                            bg: "#05110d",
                                            accent: "#10b981",
                                        },
                                    ].map((t) => {
                                        const active = settings.landingTheme === t.id;
                                        return (
                                            <button
                                                key={t.id}
                                                type="button"
                                                onClick={() => updateSetting("landingTheme", t.id)}
                                                className={`flex items-center gap-3.5 rounded-xl border p-3.5 text-left transition-all cursor-pointer ${
                                                    active
                                                        ? "border-amber-500/60 bg-amber-500/[0.08] ring-1 ring-amber-500/30"
                                                        : "border-white/[0.08] bg-black/40 hover:bg-white/[0.04]"
                                                }`}
                                            >
                                                <div
                                                    className="h-11 w-11 rounded-xl flex items-center justify-center flex-shrink-0 border border-white/15 shadow-inner"
                                                    style={{ background: t.bg }}
                                                >
                                                    <span
                                                        className="h-5 w-5 rounded-full shadow-md"
                                                        style={{ background: t.accent }}
                                                    />
                                                </div>
                                                <div className="min-w-0 flex-1">
                                                    <div className="flex items-center justify-between gap-2">
                                                        <p className="text-sm font-bold text-white truncate">{t.name}</p>
                                                        {active && (
                                                            <CheckCircle2 size={15} className="text-amber-400 flex-shrink-0" />
                                                        )}
                                                    </div>
                                                    <p className="text-xs text-zinc-400 truncate mt-0.5">{t.desc}</p>
                                                </div>
                                            </button>
                                        );
                                    })}
                                </div>
                            </div>
                        </>
                    )}

                    {/* === TAB LEGAL & KONTAK === */}
                    {activeTab === "legal" && (
                        <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-5 sm:p-6 space-y-5">
                            <div className="flex items-center gap-3">
                                <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400">
                                    <FileText size={18} />
                                </div>
                                <h3 className="text-base font-bold text-white">Dokumen Legal & Kontak Dukungan</h3>
                            </div>

                            <div className="space-y-4">
                                <div className="space-y-1.5">
                                    <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                        URL Syarat & Ketentuan
                                    </label>
                                    <div className="flex gap-2">
                                        <input
                                            type="url"
                                            value={settings.termsUrl}
                                            onChange={(e) => updateSetting("termsUrl", e.target.value)}
                                            placeholder="https://api.shortlovers.id/terms"
                                            className="flex-1 min-w-0 rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        />
                                        {settings.termsUrl && (
                                            <a
                                                href={settings.termsUrl}
                                                target="_blank"
                                                rel="noreferrer"
                                                className="px-3.5 rounded-xl bg-white/[0.05] hover:bg-white/[0.1] border border-white/[0.08] flex items-center text-zinc-300"
                                                title="Buka URL"
                                            >
                                                <ExternalLink size={15} />
                                            </a>
                                        )}
                                    </div>
                                </div>

                                <div className="space-y-1.5">
                                    <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                        URL Kebijakan Privasi
                                    </label>
                                    <div className="flex gap-2">
                                        <input
                                            type="url"
                                            value={settings.privacyUrl}
                                            onChange={(e) => updateSetting("privacyUrl", e.target.value)}
                                            placeholder="https://api.shortlovers.id/privacy"
                                            className="flex-1 min-w-0 rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        />
                                        {settings.privacyUrl && (
                                            <a
                                                href={settings.privacyUrl}
                                                target="_blank"
                                                rel="noreferrer"
                                                className="px-3.5 rounded-xl bg-white/[0.05] hover:bg-white/[0.1] border border-white/[0.08] flex items-center text-zinc-300"
                                                title="Buka URL"
                                            >
                                                <ExternalLink size={15} />
                                            </a>
                                        )}
                                    </div>
                                </div>

                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-3 border-t border-white/[0.06]">
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                            Email Dukungan
                                        </label>
                                        <input
                                            type="email"
                                            value={settings.contactEmail}
                                            onChange={(e) => updateSetting("contactEmail", e.target.value)}
                                            placeholder="support@kingshort.id"
                                            className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        />
                                    </div>
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                            Telepon / WhatsApp Dukungan
                                        </label>
                                        <input
                                            type="text"
                                            value={settings.contactPhone}
                                            onChange={(e) => updateSetting("contactPhone", e.target.value)}
                                            placeholder="+62 xxx"
                                            className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        />
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* === TAB PROFIL & PASSWORD ADMIN === */}
                    {activeTab === "profile" && (
                        <div className="space-y-5">
                            {/* Profile Summary */}
                            <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-5 sm:p-6 flex items-center gap-4">
                                <div className="h-14 w-14 rounded-2xl bg-gradient-to-br from-amber-400 to-yellow-600 flex items-center justify-center text-black font-bold text-lg flex-shrink-0 shadow-lg shadow-amber-500/20">
                                    {initials}
                                </div>
                                <div className="min-w-0">
                                    <div className="flex items-center gap-2 flex-wrap">
                                        <h3 className="text-base sm:text-lg font-bold text-white truncate">
                                            {adminInfo.name}
                                        </h3>
                                        <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-400 border border-amber-500/25">
                                            Super Admin
                                        </span>
                                    </div>
                                    <p className="text-xs sm:text-sm text-zinc-400 truncate mt-0.5">
                                        {adminInfo.email}
                                    </p>
                                </div>
                            </div>

                            {/* Change Password Form */}
                            <form
                                onSubmit={handleChangePassword}
                                className="rounded-2xl border border-white/[0.07] bg-[#111114] p-5 sm:p-6 space-y-5"
                            >
                                <div className="flex items-center justify-between gap-2">
                                    <div className="flex items-center gap-3">
                                        <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400">
                                            <Lock size={18} />
                                        </div>
                                        <div>
                                            <h3 className="text-base font-bold text-white">Ubah Password Admin</h3>
                                            <p className="text-xs text-zinc-500">
                                                Gunakan kombinasi huruf, angka, dan simbol minimal 8 karakter.
                                            </p>
                                        </div>
                                    </div>
                                    <button
                                        type="button"
                                        onClick={() => setShowPwd(!showPwd)}
                                        className="p-2 rounded-lg text-zinc-400 hover:text-white hover:bg-white/[0.05] transition-colors"
                                        aria-label="Tampilkan password"
                                    >
                                        {showPwd ? <EyeOff size={17} /> : <Eye size={17} />}
                                    </button>
                                </div>

                                <div className="space-y-4">
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                            Password Saat Ini
                                        </label>
                                        <input
                                            type={showPwd ? "text" : "password"}
                                            value={currentPassword}
                                            onChange={(e) => setCurrentPassword(e.target.value)}
                                            required
                                            placeholder="Masukkan password lama"
                                            className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        />
                                    </div>

                                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                                        <div className="space-y-1.5">
                                            <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                                Password Baru
                                            </label>
                                            <input
                                                type={showPwd ? "text" : "password"}
                                                value={newPassword}
                                                onChange={(e) => setNewPassword(e.target.value)}
                                                required
                                                minLength={8}
                                                placeholder="Minimal 8 karakter"
                                                className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                            />
                                        </div>
                                        <div className="space-y-1.5">
                                            <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                                Konfirmasi Password Baru
                                            </label>
                                            <input
                                                type={showPwd ? "text" : "password"}
                                                value={confirmPassword}
                                                onChange={(e) => setConfirmPassword(e.target.value)}
                                                required
                                                minLength={8}
                                                placeholder="Ulangi password baru"
                                                className="w-full rounded-xl bg-black/50 border border-white/[0.08] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                            />
                                        </div>
                                    </div>
                                </div>

                                <button
                                    type="submit"
                                    disabled={changingPwd}
                                    className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black font-bold px-6 py-2.5 text-sm shadow-lg shadow-amber-500/20 disabled:opacity-60 transition-all cursor-pointer"
                                >
                                    {changingPwd ? <Loader2 size={16} className="animate-spin" /> : <Lock size={15} />}
                                    <span>Perbarui Password</span>
                                </button>
                            </form>
                        </div>
                    )}
                </div>

                {/* Right Sidebar — Live Health Status */}
                <div className="lg:col-span-4 space-y-5">
                    <div className="rounded-2xl border border-amber-500/20 bg-gradient-to-br from-amber-500/[0.06] via-[#111114] to-[#111114] p-5 space-y-4">
                        <div className="flex items-center gap-3">
                            <div className="h-10 w-10 rounded-xl bg-amber-500/15 border border-amber-500/25 flex items-center justify-center text-amber-400">
                                <Shield size={20} />
                            </div>
                            <div>
                                <h3 className="text-sm font-bold text-white">Status Sistem Live</h3>
                                <p className="text-xs text-zinc-400">Pengecekan langsung ke database</p>
                            </div>
                        </div>

                        <div className="pt-3 border-t border-white/[0.07] space-y-2.5 text-xs">
                            <div className="flex items-center justify-between">
                                <span className="text-zinc-400 flex items-center gap-1.5">
                                    <Database size={13} /> Database Supabase
                                </span>
                                {dbConnected ? (
                                    <span className="inline-flex items-center gap-1 font-semibold text-emerald-400">
                                        <CheckCircle2 size={13} /> Online
                                    </span>
                                ) : (
                                    <span className="inline-flex items-center gap-1 font-semibold text-rose-400">
                                        <AlertCircle size={13} /> Offline
                                    </span>
                                )}
                            </div>
                            {health?.database?.latency !== undefined && (
                                <div className="flex items-center justify-between">
                                    <span className="text-zinc-400 flex items-center gap-1.5">
                                        <Zap size={13} /> Latensi Query
                                    </span>
                                    <span className="font-mono font-semibold text-amber-400">
                                        {health.database.latency} ms
                                    </span>
                                </div>
                            )}
                            <div className="flex items-center justify-between">
                                <span className="text-zinc-400">Mode Maintenance</span>
                                <span className={`font-semibold ${settings.maintenanceMode ? "text-amber-400" : "text-emerald-400"}`}>
                                    {settings.maintenanceMode ? "AKTIF" : "NONAKTIF"}
                                </span>
                            </div>
                            <div className="flex items-center justify-between">
                                <span className="text-zinc-400">Registrasi Publik</span>
                                <span className={`font-semibold ${settings.registrationsOpen ? "text-emerald-400" : "text-rose-400"}`}>
                                    {settings.registrationsOpen ? "TERBUKA" : "DITUTUP"}
                                </span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
