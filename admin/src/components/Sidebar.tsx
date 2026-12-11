"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
    LayoutDashboard,
    Film,
    Users,
    BarChart3,
    Settings,
    LogOut,
    Tags,
    DollarSign,
    Bell,
    Inbox,
    Wifi,
    X,
} from "lucide-react";
import { cn } from "@/lib/utils";

const menuItems = [
    { title: "Dashboard", icon: LayoutDashboard, href: "/" },
    { title: "Manajemen Drama", icon: Film, href: "/dramas" },
    { title: "Genre & Kategori", icon: Tags, href: "/categories" },
    { title: "Pengguna", icon: Users, href: "/users" },
    { title: "Online Users", icon: Wifi, href: "/users/online" },
    { title: "Notifikasi", icon: Bell, href: "/notifications/broadcast" },
    { title: "Analitik", icon: BarChart3, href: "/analytics" },
    { title: "Kotak Saran", icon: Inbox, href: "/feedbacks" },
];

const secondaryItems = [
    { title: "Monetisasi", icon: DollarSign, href: "/settings/monetization" },
    { title: "Pengaturan", icon: Settings, href: "/settings" },
];

interface AdminProfile {
    name?: string;
    email?: string;
}

export function Sidebar({ onClose }: { onClose?: () => void }) {
    const pathname = usePathname();
    const [admin, setAdmin] = useState<AdminProfile>({
        name: "Administrator",
        email: "admin@kingshort.id",
    });

    useEffect(() => {
        try {
            const raw = localStorage.getItem("user");
            if (raw) {
                const parsed = JSON.parse(raw);
                setAdmin({
                    name: parsed.name || "Administrator",
                    email: parsed.email || "admin@kingshort.id",
                });
            }
        } catch {
            // fallback to default
        }
    }, []);

    const isItemActive = (href: string) => {
        if (href === "/") return pathname === "/";
        if (href === "/users") {
            return pathname === "/users" || (pathname.startsWith("/users/") && !pathname.startsWith("/users/online"));
        }
        if (href === "/settings") {
            return pathname === "/settings";
        }
        return pathname === href || pathname.startsWith(`${href}/`);
    };

    const initials = (admin.name || "A")
        .split(" ")
        .map((w) => w[0])
        .join("")
        .slice(0, 2)
        .toUpperCase();

    return (
        <aside className="h-dvh w-72 max-w-[84vw] lg:w-64 border-r border-white/[0.07] bg-[#0c0c0f] text-white flex-shrink-0 flex flex-col select-none">
            {/* Brand Header */}
            <div className="flex h-16 items-center justify-between border-b border-white/[0.06] px-5">
                <Link href="/" onClick={onClose} className="flex items-center gap-3 group">
                    <div className="relative h-9 w-9 rounded-xl overflow-hidden ring-1 ring-amber-500/30 shadow-lg shadow-amber-500/10 bg-zinc-900 flex-shrink-0">
                        <img
                            src="/favicon.png"
                            alt="KingShort"
                            className="h-full w-full object-cover"
                        />
                    </div>
                    <div className="leading-tight">
                        <div className="flex items-center gap-1.5">
                            <span className="font-bold text-base tracking-tight text-white group-hover:text-amber-400 transition-colors">
                                KingShort
                            </span>
                            <span className="text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-400 border border-amber-500/25">
                                Admin
                            </span>
                        </div>
                        <p className="text-[11px] text-zinc-500">Control Panel</p>
                    </div>
                </Link>
                {onClose && (
                    <button
                        onClick={onClose}
                        className="p-2 rounded-lg text-zinc-400 hover:text-white hover:bg-white/[0.06] lg:hidden transition-colors"
                        aria-label="Tutup Menu"
                    >
                        <X size={20} />
                    </button>
                )}
            </div>

            {/* Navigation */}
            <div className="flex-1 flex flex-col justify-between overflow-y-auto py-5 px-3.5 gap-6">
                <div className="space-y-6">
                    <div>
                        <div className="mb-2 px-3 text-[10px] font-bold uppercase tracking-[0.14em] text-zinc-500">
                            Menu Utama
                        </div>
                        <nav className="space-y-1">
                            {menuItems.map((item) => {
                                const active = isItemActive(item.href);
                                return (
                                    <Link
                                        key={item.href}
                                        href={item.href}
                                        onClick={onClose}
                                        className={cn(
                                            "relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-150",
                                            active
                                                ? "bg-gradient-to-r from-amber-500/15 via-amber-500/10 to-transparent text-amber-400 shadow-[inset_0_0_0_1px_rgba(245,158,11,0.2)]"
                                                : "text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-100"
                                        )}
                                    >
                                        {active && (
                                            <span className="absolute left-0 top-1/2 -translate-y-1/2 h-5 w-1 rounded-r-full bg-amber-400" />
                                        )}
                                        <item.icon className={cn("h-[18px] w-[18px] flex-shrink-0", active ? "text-amber-400" : "text-zinc-500")} />
                                        <span className="truncate">{item.title}</span>
                                    </Link>
                                );
                            })}
                        </nav>
                    </div>

                    <div>
                        <div className="mb-2 px-3 text-[10px] font-bold uppercase tracking-[0.14em] text-zinc-500">
                            Konfigurasi
                        </div>
                        <nav className="space-y-1">
                            {secondaryItems.map((item) => {
                                const active = isItemActive(item.href);
                                return (
                                    <Link
                                        key={item.href}
                                        href={item.href}
                                        onClick={onClose}
                                        className={cn(
                                            "relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-150",
                                            active
                                                ? "bg-gradient-to-r from-amber-500/15 via-amber-500/10 to-transparent text-amber-400 shadow-[inset_0_0_0_1px_rgba(245,158,11,0.2)]"
                                                : "text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-100"
                                        )}
                                    >
                                        {active && (
                                            <span className="absolute left-0 top-1/2 -translate-y-1/2 h-5 w-1 rounded-r-full bg-amber-400" />
                                        )}
                                        <item.icon className={cn("h-[18px] w-[18px] flex-shrink-0", active ? "text-amber-400" : "text-zinc-500")} />
                                        <span className="truncate">{item.title}</span>
                                    </Link>
                                );
                            })}
                        </nav>
                    </div>
                </div>

                {/* Admin Profile & Logout */}
                <div className="space-y-2.5 pt-4 border-t border-white/[0.06]">
                    <Link
                        href="/settings"
                        onClick={onClose}
                        className="flex items-center gap-3 rounded-xl bg-white/[0.03] hover:bg-white/[0.06] p-3 border border-white/[0.06] transition-colors"
                    >
                        <div className="h-9 w-9 rounded-full bg-gradient-to-br from-amber-400 to-amber-600 flex items-center justify-center text-black font-bold text-xs flex-shrink-0 shadow-md shadow-amber-500/20">
                            {initials}
                        </div>
                        <div className="flex-1 min-w-0">
                            <p className="truncate text-sm font-semibold text-white">{admin.name}</p>
                            <p className="truncate text-[11px] text-zinc-500">{admin.email}</p>
                        </div>
                    </Link>

                    <button
                        className="flex w-full items-center justify-center gap-2 rounded-xl px-3 py-2.5 text-xs font-semibold text-rose-400 bg-rose-500/[0.07] hover:bg-rose-500/15 border border-rose-500/15 transition-colors"
                        onClick={async () => {
                            try {
                                await fetch("/api/admin/auth/logout", { method: "POST" });
                            } catch (err) {
                                console.error("Logout error:", err);
                            }
                            localStorage.removeItem("token");
                            localStorage.removeItem("user");
                            window.location.href = "/login";
                        }}
                    >
                        <LogOut className="h-4 w-4" />
                        <span>Keluar dari Panel</span>
                    </button>
                </div>
            </div>
        </aside>
    );
}
