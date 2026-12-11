"use client";

import { usePathname, useRouter } from "next/navigation";
import { Sidebar } from "@/components/Sidebar";
import { Toaster } from "sonner";
import { useState, useEffect, useRef } from "react";
import { Menu } from "lucide-react";

const PAGE_TITLES: Array<{ match: (p: string) => boolean; title: string }> = [
    { match: (p) => p === "/", title: "Dashboard" },
    { match: (p) => p.startsWith("/dramas"), title: "Manajemen Drama" },
    { match: (p) => p.startsWith("/categories"), title: "Genre & Kategori" },
    { match: (p) => p.startsWith("/users/online"), title: "Online Users" },
    { match: (p) => p.startsWith("/users"), title: "Pengguna" },
    { match: (p) => p.startsWith("/notifications"), title: "Notifikasi" },
    { match: (p) => p.startsWith("/analytics"), title: "Analitik" },
    { match: (p) => p.startsWith("/feedbacks"), title: "Kotak Saran" },
    { match: (p) => p.startsWith("/settings/monetization"), title: "Monetisasi" },
    { match: (p) => p.startsWith("/settings"), title: "Pengaturan" },
];

export default function ClientLayoutWrapper({
    children,
}: {
    children: React.ReactNode;
}) {
    const pathname = usePathname();
    const router = useRouter();
    const [sidebarOpen, setSidebarOpen] = useState(false);
    const [isAuthorized, setIsAuthorized] = useState(false);
    const [mounted, setMounted] = useState(false);

    const touchStartX = useRef<number | null>(null);
    const touchStartY = useRef<number | null>(null);
    const touchCurrentX = useRef<number | null>(null);

    const isAuthPage = pathname === "/login";
    const currentTitle = PAGE_TITLES.find((t) => t.match(pathname))?.title || "KingShort";

    useEffect(() => {
        setMounted(true);
        const token = localStorage.getItem("token");

        if (!token && !isAuthPage) {
            setIsAuthorized(false);
            router.push("/login");
        } else if (token && isAuthPage) {
            setIsAuthorized(true);
            router.push("/");
        } else {
            setIsAuthorized(true);
        }

        setSidebarOpen(false);
    }, [pathname, isAuthPage, router]);

    // Lock body scroll when mobile/tablet drawer is open
    useEffect(() => {
        if (sidebarOpen) {
            document.body.style.overflow = "hidden";
        } else {
            document.body.style.overflow = "";
        }
        return () => {
            document.body.style.overflow = "";
        };
    }, [sidebarOpen]);

    const handleTouchStart = (e: React.TouchEvent) => {
        const touch = e.touches[0];
        touchStartX.current = touch.clientX;
        touchStartY.current = touch.clientY;
        touchCurrentX.current = touch.clientX;
    };

    const handleTouchMove = (e: React.TouchEvent) => {
        if (touchStartX.current === null) return;
        touchCurrentX.current = e.touches[0].clientX;
    };

    const handleTouchEnd = (e: React.TouchEvent) => {
        if (touchStartX.current === null || touchCurrentX.current === null) return;

        const deltaX = touchCurrentX.current - touchStartX.current;
        const deltaY =
            touchStartY.current !== null && e.changedTouches[0]
                ? Math.abs(e.changedTouches[0].clientY - touchStartY.current)
                : 0;

        if (deltaY < Math.abs(deltaX) * 1.5) {
            if (!sidebarOpen && touchStartX.current < 40 && deltaX > 55) {
                setSidebarOpen(true);
            } else if (sidebarOpen && deltaX < -55) {
                setSidebarOpen(false);
            }
        }

        touchStartX.current = null;
        touchStartY.current = null;
        touchCurrentX.current = null;
    };

    if (!mounted && !isAuthPage) {
        return <div className="min-h-dvh bg-[#09090b]" />;
    }

    if (!isAuthorized && !isAuthPage) {
        return <div className="min-h-dvh bg-[#09090b]" />;
    }

    if (isAuthPage) {
        return (
            <main className="min-h-dvh bg-[#09090b]">
                {children}
                <Toaster richColors position="top-center" theme="dark" />
            </main>
        );
    }

    return (
        <div
            className="min-h-dvh bg-[#09090b] flex flex-col lg:flex-row relative"
            onTouchStart={handleTouchStart}
            onTouchMove={handleTouchMove}
            onTouchEnd={handleTouchEnd}
        >
            {/* Mobile & iPad Portrait Sticky Top Bar */}
            <header className="sticky top-0 z-30 flex lg:hidden items-center justify-between h-14 px-4 bg-[#0c0c0f]/90 backdrop-blur-xl border-b border-white/[0.07] w-full">
                <button
                    onClick={() => setSidebarOpen(true)}
                    className="p-2 -ml-2 text-zinc-300 hover:text-amber-400 hover:bg-white/[0.05] rounded-xl transition-colors active:scale-95"
                    aria-label="Buka Menu"
                >
                    <Menu size={22} />
                </button>

                <div className="flex items-center gap-2 min-w-0">
                    <img
                        src="/favicon.png"
                        alt="KingShort"
                        className="h-6 w-6 rounded-md object-cover ring-1 ring-amber-500/30 flex-shrink-0"
                    />
                    <span className="font-semibold text-sm text-white truncate">
                        {currentTitle}
                    </span>
                </div>

                <div className="w-8" />
            </header>

            {/* Sidebar Container (Drawer on Mobile/iPad Portrait, Sticky on Desktop/iPad Landscape) */}
            <div
                className={`fixed inset-y-0 left-0 z-50 transform transition-transform duration-300 ease-out lg:translate-x-0 lg:sticky lg:top-0 lg:h-dvh ${
                    sidebarOpen ? "translate-x-0 shadow-2xl shadow-black/90" : "-translate-x-full"
                }`}
            >
                <Sidebar onClose={() => setSidebarOpen(false)} />
            </div>

            {/* Backdrop Overlay */}
            {sidebarOpen && (
                <div
                    className="fixed inset-0 z-40 bg-black/75 lg:hidden backdrop-blur-sm transition-opacity duration-300"
                    onClick={() => setSidebarOpen(false)}
                    aria-label="Tutup Menu"
                />
            )}

            {/* Main Content Area */}
            <main className="flex-1 min-h-dvh bg-[#09090b] w-full min-w-0 overflow-x-clip">
                {children}
            </main>

            <Toaster richColors position="top-center" theme="dark" />
        </div>
    );
}
