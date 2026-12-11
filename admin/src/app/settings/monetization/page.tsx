"use client";

import { useState, useEffect } from "react";
import {
    Save,
    Megaphone,
    Crown,
    Coins,
    Loader2,
    Timer,
    Eye,
    Gift,
    Smartphone,
    Copy,
    Check,
    Info,
    ExternalLink,
    ShieldCheck,
    Users,
} from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";

interface MonetizationSettings {
    adsEnabled: boolean;
    adsBannerEnabled: boolean;
    adsInterstitialEnabled: boolean;
    adsRewardedEnabled: boolean;
    adsFrequency: number;
    maxDailyAds: number;
    interstitialCloseDelay: number;
    rewardedCoinsAmount: number;
    bannerPosition: string;
    adUnitBanner: string;
    adUnitInterstitial: string;
    adUnitRewarded: string;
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

export default function MonetizationPage() {
    const [activeTab, setActiveTab] = useState<"ads" | "billing">("ads");
    const [settings, setSettings] = useState<MonetizationSettings | null>(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [copied, setCopied] = useState<string | null>(null);

    useEffect(() => {
        const loadData = async () => {
            try {
                const res = await fetch("/api/settings");
                const data = await res.json();
                setSettings({
                    adsEnabled: data.adsEnabled ?? true,
                    adsBannerEnabled: data.adsBannerEnabled ?? true,
                    adsInterstitialEnabled: data.adsInterstitialEnabled ?? true,
                    adsRewardedEnabled: data.adsRewardedEnabled ?? true,
                    adsFrequency: data.adsFrequency ?? 5,
                    maxDailyAds: data.maxDailyAds ?? 10,
                    interstitialCloseDelay: data.interstitialCloseDelay ?? 5,
                    rewardedCoinsAmount: data.rewardedCoinsAmount ?? 10,
                    bannerPosition: data.bannerPosition || "bottom",
                    adUnitBanner: data.adUnitBanner || "ca-app-pub-6488135194537188/9618189192",
                    adUnitInterstitial: data.adUnitInterstitial || "ca-app-pub-6488135194537188/4043621823",
                    adUnitRewarded: data.adUnitRewarded || "ca-app-pub-6488135194537188/1033626745",
                });
            } catch {
                toast.error("Gagal memuat pengaturan monetisasi");
            } finally {
                setLoading(false);
            }
        };
        loadData();
    }, []);

    const updateSetting = <K extends keyof MonetizationSettings>(key: K, value: MonetizationSettings[K]) => {
        if (settings) {
            setSettings({ ...settings, [key]: value });
        }
    };

    const handleSave = async () => {
        if (!settings) return;
        setSaving(true);
        const toastId = toast.loading("Menyimpan pengaturan iklan...");
        try {
            const res = await fetch("/api/settings", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(settings),
            });
            if (!res.ok) throw new Error("Gagal menyimpan");
            toast.success("Pengaturan monetisasi tersimpan & aktif di mobile!", { id: toastId });
        } catch {
            toast.error("Gagal menyimpan perubahan", { id: toastId });
        } finally {
            setSaving(false);
        }
    };

    const handleCopy = (value: string, key: string) => {
        navigator.clipboard.writeText(value);
        setCopied(key);
        toast.success("Ad Unit ID disalin");
        setTimeout(() => setCopied(null), 2000);
    };

    if (loading || !settings) {
        return (
            <div className="p-8 flex justify-center items-center min-h-[50vh]">
                <Loader2 className="animate-spin text-amber-500" size={36} />
            </div>
        );
    }

    const adUnits = [
        { key: "adUnitBanner" as const, label: "Banner Ad Unit ID", dot: "bg-sky-400" },
        { key: "adUnitInterstitial" as const, label: "Interstitial Ad Unit ID", dot: "bg-amber-400" },
        { key: "adUnitRewarded" as const, label: "Rewarded Ad Unit ID", dot: "bg-emerald-400" },
    ];

    return (
        <div className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-5xl mx-auto">
            {/* Header */}
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                    <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">Monetisasi</h1>
                    <p className="text-xs sm:text-sm text-zinc-400 mt-0.5">
                        Atur konfigurasi iklan AdMob dan pantau sistem langganan VIP Google Play.
                    </p>
                </div>
                {activeTab === "ads" && (
                    <button
                        onClick={handleSave}
                        disabled={saving}
                        className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black font-bold px-5 py-2.5 text-sm shadow-lg shadow-amber-500/20 disabled:opacity-60 transition-all cursor-pointer"
                    >
                        {saving ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}
                        <span>Simpan Perubahan</span>
                    </button>
                )}
            </div>

            {/* Tabs */}
            <div className="flex gap-2 border-b border-white/[0.08] overflow-x-auto no-scrollbar">
                {[
                    { id: "ads" as const, label: "Iklan (AdMob)", icon: Megaphone },
                    { id: "billing" as const, label: "VIP & Pembelian", icon: Crown },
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

            {/* === TAB IKLAN === */}
            {activeTab === "ads" && (
                <div className="space-y-5">
                    {/* Master Switch */}
                    <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-4 sm:p-6 flex items-center justify-between gap-4">
                        <div className="flex items-center gap-3.5 min-w-0">
                            <div className="p-2.5 rounded-xl bg-amber-500/15 border border-amber-500/25 text-amber-400 flex-shrink-0">
                                <Megaphone size={20} />
                            </div>
                            <div className="min-w-0">
                                <h3 className="text-base font-bold text-white">Master Switch Iklan</h3>
                                <p className="text-xs sm:text-sm text-zinc-400">
                                    Aktifkan atau matikan seluruh iklan di aplikasi mobile secara instan.
                                </p>
                            </div>
                        </div>
                        <Toggle
                            enabled={settings.adsEnabled}
                            onChange={() => updateSetting("adsEnabled", !settings.adsEnabled)}
                        />
                    </div>

                    {settings.adsEnabled && (
                        <>
                            {/* Ad Types Grid */}
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                {/* Banner */}
                                <div
                                    className={`rounded-2xl border bg-[#111114] p-5 space-y-4 transition-all ${
                                        settings.adsBannerEnabled ? "border-sky-500/30" : "border-white/[0.07]"
                                    }`}
                                >
                                    <div className="flex items-center justify-between">
                                        <div className="flex items-center gap-2.5">
                                            <div className="p-2 rounded-xl bg-sky-500/10 text-sky-400">
                                                <Smartphone size={16} />
                                            </div>
                                            <h4 className="font-semibold text-white text-sm">Banner</h4>
                                        </div>
                                        <Toggle
                                            enabled={settings.adsBannerEnabled}
                                            onChange={() => updateSetting("adsBannerEnabled", !settings.adsBannerEnabled)}
                                        />
                                    </div>
                                    <p className="text-xs text-zinc-400 leading-relaxed">
                                        Iklan banner tipis saat user menjelajahi halaman katalog.
                                    </p>
                                    {settings.adsBannerEnabled && (
                                        <div className="space-y-1.5 pt-1">
                                            <label className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                                                Posisi Banner
                                            </label>
                                            <select
                                                value={settings.bannerPosition}
                                                onChange={(e) => updateSetting("bannerPosition", e.target.value)}
                                                className="w-full rounded-xl bg-black/60 border border-white/[0.1] px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                            >
                                                <option value="bottom">Bawah Layar</option>
                                                <option value="top">Atas Layar</option>
                                            </select>
                                        </div>
                                    )}
                                </div>

                                {/* Interstitial */}
                                <div
                                    className={`rounded-2xl border bg-[#111114] p-5 space-y-4 transition-all ${
                                        settings.adsInterstitialEnabled ? "border-amber-500/30" : "border-white/[0.07]"
                                    }`}
                                >
                                    <div className="flex items-center justify-between">
                                        <div className="flex items-center gap-2.5">
                                            <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400">
                                                <Eye size={16} />
                                            </div>
                                            <h4 className="font-semibold text-white text-sm">Interstitial</h4>
                                        </div>
                                        <Toggle
                                            enabled={settings.adsInterstitialEnabled}
                                            onChange={() =>
                                                updateSetting("adsInterstitialEnabled", !settings.adsInterstitialEnabled)
                                            }
                                        />
                                    </div>
                                    <p className="text-xs text-zinc-400 leading-relaxed">
                                        Iklan layar penuh yang tampil otomatis di sela perpindahan episode.
                                    </p>
                                    {settings.adsInterstitialEnabled && (
                                        <div className="grid grid-cols-2 gap-3 pt-1">
                                            <div className="space-y-1">
                                                <label className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                                                    Delay (detik)
                                                </label>
                                                <input
                                                    type="number"
                                                    min={0}
                                                    max={30}
                                                    value={settings.interstitialCloseDelay}
                                                    onChange={(e) =>
                                                        updateSetting("interstitialCloseDelay", parseInt(e.target.value, 10) || 0)
                                                    }
                                                    className="w-full rounded-xl bg-black/60 border border-white/[0.1] px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                                />
                                            </div>
                                            <div className="space-y-1">
                                                <label className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500">
                                                    Per X Episode
                                                </label>
                                                <input
                                                    type="number"
                                                    min={1}
                                                    max={20}
                                                    value={settings.adsFrequency}
                                                    onChange={(e) =>
                                                        updateSetting("adsFrequency", parseInt(e.target.value, 10) || 1)
                                                    }
                                                    className="w-full rounded-xl bg-black/60 border border-white/[0.1] px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                                />
                                            </div>
                                        </div>
                                    )}
                                </div>

                                {/* Rewarded */}
                                <div
                                    className={`rounded-2xl border bg-[#111114] p-5 space-y-4 transition-all ${
                                        settings.adsRewardedEnabled ? "border-emerald-500/30" : "border-white/[0.07]"
                                    }`}
                                >
                                    <div className="flex items-center justify-between">
                                        <div className="flex items-center gap-2.5">
                                            <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-400">
                                                <Gift size={16} />
                                            </div>
                                            <h4 className="font-semibold text-white text-sm">Rewarded</h4>
                                        </div>
                                        <Toggle
                                            enabled={settings.adsRewardedEnabled}
                                            onChange={() => updateSetting("adsRewardedEnabled", !settings.adsRewardedEnabled)}
                                        />
                                    </div>
                                    <p className="text-xs text-zinc-400 leading-relaxed">
                                        Iklan opsional di halaman Hadiah untuk mendapatkan koin gratis.
                                    </p>
                                    {settings.adsRewardedEnabled && (
                                        <div className="space-y-1 pt-1">
                                            <label className="text-[11px] font-semibold uppercase tracking-wider text-zinc-500 flex items-center gap-1">
                                                <Coins size={11} className="text-amber-400" /> Reward (Koin / Iklan)
                                            </label>
                                            <input
                                                type="number"
                                                min={1}
                                                max={100}
                                                value={settings.rewardedCoinsAmount}
                                                onChange={(e) =>
                                                    updateSetting("rewardedCoinsAmount", parseInt(e.target.value, 10) || 10)
                                                }
                                                className="w-full rounded-xl bg-black/60 border border-white/[0.1] px-3 py-2 text-sm font-bold text-amber-400 focus:outline-none focus:border-amber-500/50"
                                            />
                                        </div>
                                    )}
                                </div>
                            </div>

                            {/* Global Limits & Live Summary */}
                            <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-5 sm:p-6">
                                <h4 className="text-white font-semibold text-sm sm:text-base mb-4 flex items-center gap-2">
                                    <Timer size={17} className="text-amber-400" />
                                    <span>Batas Harian & Ringkasan</span>
                                </h4>
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                                    <div className="space-y-1.5">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                            Maksimal Iklan per Hari
                                        </label>
                                        <input
                                            type="number"
                                            min={1}
                                            max={50}
                                            value={settings.maxDailyAds}
                                            onChange={(e) =>
                                                updateSetting("maxDailyAds", parseInt(e.target.value, 10) || 10)
                                            }
                                            className="w-full rounded-xl bg-black/60 border border-white/[0.1] px-4 py-2.5 text-sm text-white focus:outline-none focus:border-amber-500/50"
                                        />
                                        <p className="text-xs text-zinc-500">
                                            Batas total tayangan iklan per pengguna setiap hari.
                                        </p>
                                    </div>
                                    <div className="rounded-xl bg-black/40 border border-white/[0.06] p-4 space-y-2 text-xs">
                                        <div className="flex justify-between">
                                            <span className="text-zinc-400">Banner</span>
                                            <span className={settings.adsBannerEnabled ? "text-sky-400 font-medium" : "text-zinc-600"}>
                                                {settings.adsBannerEnabled ? `Aktif (${settings.bannerPosition})` : "Nonaktif"}
                                            </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-zinc-400">Interstitial</span>
                                            <span className={settings.adsInterstitialEnabled ? "text-amber-400 font-medium" : "text-zinc-600"}>
                                                {settings.adsInterstitialEnabled
                                                    ? `Tiap ${settings.adsFrequency} ep · ${settings.interstitialCloseDelay}d`
                                                    : "Nonaktif"}
                                            </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-zinc-400">Rewarded</span>
                                            <span className={settings.adsRewardedEnabled ? "text-emerald-400 font-medium" : "text-zinc-600"}>
                                                {settings.adsRewardedEnabled ? `${settings.rewardedCoinsAmount} koin/iklan` : "Nonaktif"}
                                            </span>
                                        </div>
                                        <div className="flex justify-between pt-2 border-t border-white/[0.06]">
                                            <span className="text-zinc-400">Batas Global</span>
                                            <span className="text-white font-bold">{settings.maxDailyAds}x / hari</span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Ad Unit IDs */}
                            <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-5 sm:p-6 space-y-4">
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                    <h4 className="text-white font-semibold text-sm sm:text-base flex items-center gap-2">
                                        <Smartphone size={17} className="text-amber-400" />
                                        <span>Ad Unit IDs (Google AdMob)</span>
                                    </h4>
                                    <span className="text-[11px] text-zinc-400 bg-white/[0.04] px-2.5 py-1 rounded-full border border-white/[0.06]">
                                        Sinkron otomatis (cache 10 menit)
                                    </span>
                                </div>
                                <div className="space-y-3.5">
                                    {adUnits.map((unit) => {
                                        const value = settings[unit.key];
                                        return (
                                            <div key={unit.key} className="space-y-1.5">
                                                <label className="flex items-center gap-2 text-xs text-zinc-400">
                                                    <span className={`h-2 w-2 rounded-full ${unit.dot}`} />
                                                    <span>{unit.label}</span>
                                                </label>
                                                <div className="flex gap-2">
                                                    <input
                                                        value={value}
                                                        onChange={(e) => updateSetting(unit.key, e.target.value)}
                                                        className="flex-1 min-w-0 rounded-xl bg-black/60 border border-white/[0.1] px-3.5 py-2.5 text-xs text-zinc-200 font-mono focus:outline-none focus:border-amber-500/50"
                                                        placeholder="ca-app-pub-xxxxx/xxxxx"
                                                    />
                                                    <button
                                                        type="button"
                                                        onClick={() => handleCopy(value, unit.key)}
                                                        className="px-3 rounded-xl bg-white/[0.05] hover:bg-white/[0.1] border border-white/[0.08] text-zinc-300 transition-colors cursor-pointer"
                                                        title="Salin ID"
                                                    >
                                                        {copied === unit.key ? (
                                                            <Check size={15} className="text-emerald-400" />
                                                        ) : (
                                                            <Copy size={15} />
                                                        )}
                                                    </button>
                                                </div>
                                            </div>
                                        );
                                    })}
                                </div>
                                <p className="text-xs text-zinc-500 flex items-center gap-1.5">
                                    <Info size={13} className="flex-shrink-0 text-amber-400" />
                                    <span>Pastikan Ad Unit ID cocok dengan akun Google AdMob produksi KingShort.</span>
                                </p>
                            </div>
                        </>
                    )}
                </div>
            )}

            {/* === TAB VIP & PEMBELIAN === */}
            {activeTab === "billing" && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                    <div className="rounded-2xl border border-amber-500/25 bg-gradient-to-br from-amber-500/[0.07] via-[#111114] to-[#111114] p-6 space-y-4">
                        <div className="flex items-center gap-3">
                            <div className="p-2.5 rounded-xl bg-amber-500/15 text-amber-400">
                                <Crown size={20} />
                            </div>
                            <div>
                                <h3 className="text-base font-bold text-white">Google Play Billing & RevenueCat</h3>
                                <p className="text-xs text-zinc-400">Sumber resmi harga paket VIP & Top-up Koin</p>
                            </div>
                        </div>
                        <p className="text-sm text-zinc-300 leading-relaxed">
                            Harga langganan VIP dan paket koin di aplikasi Android dikelola langsung melalui{" "}
                            <strong className="text-white">Google Play Console</strong> &{" "}
                            <strong className="text-white">RevenueCat</strong> agar terverifikasi otomatis melalui webhook server.
                        </p>
                        <div className="flex flex-wrap gap-2.5 pt-1">
                            <a
                                href="https://app.revenuecat.com"
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-black font-semibold px-4 py-2.5 text-xs transition-colors"
                            >
                                <span>Buka RevenueCat</span>
                                <ExternalLink size={13} />
                            </a>
                            <a
                                href="https://play.google.com/console"
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-2 rounded-xl bg-white/[0.06] hover:bg-white/[0.1] border border-white/[0.1] text-white font-semibold px-4 py-2.5 text-xs transition-colors"
                            >
                                <span>Google Play Console</span>
                                <ExternalLink size={13} />
                            </a>
                        </div>
                    </div>

                    <div className="rounded-2xl border border-white/[0.07] bg-[#111114] p-6 space-y-4">
                        <div className="flex items-center gap-3">
                            <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-400">
                                <ShieldCheck size={20} />
                            </div>
                            <div>
                                <h3 className="text-base font-bold text-white">Aktivasi VIP Manual (Admin)</h3>
                                <p className="text-xs text-zinc-400">Berikan akses VIP atau koin ke user tertentu</p>
                            </div>
                        </div>
                        <p className="text-sm text-zinc-400 leading-relaxed">
                            Untuk memberikan hadiah VIP gratis (1 jam, 1 hari, 7 hari, 30 hari, atau 1 tahun) maupun menambah koin user secara manual, buka detail akun pada menu <strong className="text-white">Pengguna</strong>.
                        </p>
                        <Link
                            href="/users"
                            className="inline-flex items-center gap-2 rounded-xl bg-white/[0.06] hover:bg-white/[0.1] border border-white/[0.1] text-amber-400 font-semibold px-4 py-2.5 text-xs transition-colors"
                        >
                            <Users size={14} />
                            <span>Kelola VIP di Menu Pengguna</span>
                        </Link>
                    </div>
                </div>
            )}
        </div>
    );
}
