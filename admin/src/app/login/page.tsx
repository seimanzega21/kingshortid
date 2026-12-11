"use client";

import { Mail, Lock, Eye, EyeOff, ArrowRight, ShieldCheck, Loader2, Sparkles } from "lucide-react";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";

export default function LoginPage() {
    const router = useRouter();
    const [showPassword, setShowPassword] = useState(false);
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [isLoading, setIsLoading] = useState(false);

    const handleLogin = async (e: React.FormEvent) => {
        e.preventDefault();
        setIsLoading(true);

        try {
            const res = await fetch("/api/admin/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email: email.trim(), password }),
            });

            const data = await res.json();

            if (!res.ok) {
                throw new Error(data.message || "Email atau password salah");
            }

            toast.success("Login berhasil!", {
                description: `Selamat datang kembali, ${data.user?.name || "Admin"}.`,
            });

            if (typeof window !== "undefined") {
                localStorage.setItem("token", data.token);
                localStorage.setItem("user", JSON.stringify(data.user));
            }

            router.push("/");
        } catch (error: any) {
            toast.error("Akses Ditolak", {
                description: error.message || "Gagal login ke panel admin",
            });
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="min-h-dvh w-full bg-[#09090b] flex flex-col lg:flex-row relative overflow-hidden">
            {/* Subtle Gold Ambient Glow */}
            <div className="pointer-events-none absolute -top-40 -left-40 h-96 w-96 rounded-full bg-amber-500/10 blur-[120px]" />
            <div className="pointer-events-none absolute -bottom-40 -right-40 h-96 w-96 rounded-full bg-yellow-600/10 blur-[120px]" />

            {/* Left Showcase Panel (Desktop) */}
            <div className="hidden lg:flex lg:w-1/2 relative flex-col justify-between p-12 border-r border-white/[0.06] bg-gradient-to-br from-[#111115] via-[#0b0b0e] to-[#09090b]">
                <div className="flex items-center gap-3">
                    <img
                        src="/favicon.png"
                        alt="KingShort"
                        className="h-10 w-10 rounded-xl object-cover ring-1 ring-amber-500/30 shadow-lg shadow-amber-500/15"
                    />
                    <div>
                        <p className="font-bold text-lg text-white tracking-tight">KingShort</p>
                        <p className="text-xs text-amber-400/80 font-medium">Admin Command Center</p>
                    </div>
                </div>

                <div className="space-y-6 max-w-md">
                    <div className="inline-flex items-center gap-2 rounded-full bg-amber-500/10 border border-amber-500/20 px-3.5 py-1.5 text-xs font-medium text-amber-400">
                        <Sparkles size={13} />
                        <span>Platform Drama Pendek #1</span>
                    </div>
                    <h2 className="text-4xl font-bold tracking-tight text-white leading-[1.15]">
                        Kelola katalog drama, pengguna, dan analitik dalam satu kendali.
                    </h2>
                    <p className="text-zinc-400 text-sm leading-relaxed">
                        Akses cepat dari PC, iPad, maupun smartphone dengan keamanan sesi terenkripsi dan sinkronisasi real-time ke aplikasi mobile KingShort.
                    </p>
                </div>

                <div className="flex items-center gap-2 text-xs text-zinc-500">
                    <ShieldCheck size={15} className="text-amber-500" />
                    <span>Protected Admin Portal · © {new Date().getFullYear()} KingShort</span>
                </div>
            </div>

            {/* Right Form Column (Mobile, iPad, Desktop) */}
            <div className="flex-1 flex flex-col justify-center items-center p-5 sm:p-8 lg:p-14 relative z-10">
                <div className="w-full max-w-md space-y-8">
                    {/* Mobile Brand Header */}
                    <div className="flex flex-col items-center lg:items-start text-center lg:text-left space-y-3">
                        <div className="lg:hidden h-14 w-14 rounded-2xl overflow-hidden ring-1 ring-amber-500/30 shadow-xl shadow-amber-500/15 bg-zinc-900">
                            <img src="/favicon.png" alt="KingShort" className="h-full w-full object-cover" />
                        </div>
                        <div>
                            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
                                Masuk ke KingShort Admin
                            </h1>
                            <p className="text-zinc-400 text-sm mt-1">
                                Masukkan kredensial administrator Anda untuk melanjutkan.
                            </p>
                        </div>
                    </div>

                    {/* Login Card */}
                    <form
                        onSubmit={handleLogin}
                        className="rounded-2xl border border-white/[0.08] bg-[#111114]/90 backdrop-blur-xl p-6 sm:p-7 space-y-5 shadow-2xl shadow-black/60"
                    >
                        <div className="space-y-1.5">
                            <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                Email Admin
                            </label>
                            <div className="relative">
                                <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 text-zinc-500" size={17} />
                                <input
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    type="email"
                                    autoComplete="email"
                                    placeholder="admin@kingshort.id"
                                    required
                                    className="w-full bg-black/60 border border-white/[0.08] rounded-xl pl-10 pr-4 py-3 text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-amber-500/60 focus:ring-2 focus:ring-amber-500/15 transition-all"
                                />
                            </div>
                        </div>

                        <div className="space-y-1.5">
                            <label className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
                                Password
                            </label>
                            <div className="relative">
                                <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 text-zinc-500" size={17} />
                                <input
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    type={showPassword ? "text" : "password"}
                                    autoComplete="current-password"
                                    placeholder="••••••••"
                                    required
                                    className="w-full bg-black/60 border border-white/[0.08] rounded-xl pl-10 pr-11 py-3 text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-amber-500/60 focus:ring-2 focus:ring-amber-500/15 transition-all"
                                />
                                <button
                                    type="button"
                                    onClick={() => setShowPassword(!showPassword)}
                                    className="absolute right-3 top-1/2 -translate-y-1/2 p-1 text-zinc-500 hover:text-zinc-300 transition-colors"
                                    aria-label={showPassword ? "Sembunyikan password" : "Lihat password"}
                                >
                                    {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                                </button>
                            </div>
                        </div>

                        <button
                            type="submit"
                            disabled={isLoading}
                            className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black font-bold py-3 px-4 text-sm shadow-lg shadow-amber-500/20 disabled:opacity-60 transition-all active:scale-[0.99] cursor-pointer"
                        >
                            {isLoading ? (
                                <>
                                    <Loader2 size={18} className="animate-spin" />
                                    <span>Memverifikasi...</span>
                                </>
                            ) : (
                                <>
                                    <span>Masuk ke Dashboard</span>
                                    <ArrowRight size={17} />
                                </>
                            )}
                        </button>
                    </form>

                    <p className="text-center text-xs text-zinc-600 lg:hidden">
                        © {new Date().getFullYear()} KingShort Admin Portal
                    </p>
                </div>
            </div>
        </div>
    );
}
