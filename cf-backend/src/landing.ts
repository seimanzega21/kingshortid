/**
 * KingShort Official Landing Page & 10-Episode Web Binge Player (/drama/:id)
 * Served directly on https://shortlovers.id/ and https://shortlovers.id/drama/:id
 * Obsidian & Gold luxury cinema aesthetic — responsive across PC, iPad, and Smartphone.
 * Security: Only episodes 1..10 ever receive videoUrl; Ep 11+ are strictly locked behind Play Store app-gate.
 */

export const FREE_WEB_EPISODE_LIMIT = 10;

export type LandingTheme = 'gold' | 'ocean' | 'crimson' | 'emerald';

interface ThemeTokens {
    bg: string;
    bodyBg: string;
    surface: string;
    border: string;
    accent: string;
    accentLight: string;
    accentPale: string;
    btnGrad: string;
    btnText: string;
    btnShadow: string;
    glowA: string;
    glowB: string;
    pillBg: string;
    pillBorder: string;
    navBg: string;
    qrBg: string;
    qrColor: string;
}

const THEME_PRESETS: Record<LandingTheme, ThemeTokens> = {
    gold: {
        bg: '#09090b',
        bodyBg: 'linear-gradient(180deg, #0d0d11 0%, #09090b 50%, #060608 100%)',
        surface: '#111115',
        border: 'rgba(255,255,255,0.08)',
        accent: '#f59e0b',
        accentLight: '#fbbf24',
        accentPale: '#fde68a',
        btnGrad: 'linear-gradient(135deg, #f59e0b, #facc15)',
        btnText: '#09090b',
        btnShadow: 'rgba(245,158,11,0.30)',
        glowA: 'rgba(245,158,11,0.16)',
        glowB: 'rgba(234,179,8,0.10)',
        pillBg: 'rgba(245,158,11,0.12)',
        pillBorder: 'rgba(245,158,11,0.30)',
        navBg: 'rgba(9,9,11,0.86)',
        qrBg: '0c0c0f',
        qrColor: 'f59e0b',
    },
    ocean: {
        bg: '#051020',
        bodyBg: 'linear-gradient(180deg, #071830 0%, #051020 45%, #040d1a 100%)',
        surface: '#0b1c36',
        border: 'rgba(125,211,252,0.15)',
        accent: '#0ea5e9',
        accentLight: '#38bdf8',
        accentPale: '#bae6fd',
        btnGrad: 'linear-gradient(135deg, #0284c7, #0ea5e9, #38bdf8)',
        btnText: '#ffffff',
        btnShadow: 'rgba(14,165,233,0.36)',
        glowA: 'rgba(14,165,233,0.22)',
        glowB: 'rgba(56,189,248,0.14)',
        pillBg: 'rgba(14,165,233,0.14)',
        pillBorder: 'rgba(56,189,248,0.34)',
        navBg: 'rgba(5,16,32,0.86)',
        qrBg: '0a1930',
        qrColor: '38bdf8',
    },
    crimson: {
        bg: '#0c0709',
        bodyBg: 'linear-gradient(180deg, #16090e 0%, #0c0709 50%, #080406 100%)',
        surface: '#160d11',
        border: 'rgba(251,113,133,0.15)',
        accent: '#e11d48',
        accentLight: '#fb7185',
        accentPale: '#fecdd3',
        btnGrad: 'linear-gradient(135deg, #dc2626, #e11d48, #f43f5e)',
        btnText: '#ffffff',
        btnShadow: 'rgba(225,29,72,0.36)',
        glowA: 'rgba(225,29,72,0.20)',
        glowB: 'rgba(244,63,94,0.12)',
        pillBg: 'rgba(225,29,72,0.14)',
        pillBorder: 'rgba(251,113,133,0.34)',
        navBg: 'rgba(12,7,9,0.86)',
        qrBg: '140a0e',
        qrColor: 'fb7185',
    },
    emerald: {
        bg: '#05110d',
        bodyBg: 'linear-gradient(180deg, #071c15 0%, #05110d 50%, #030b08 100%)',
        surface: '#0a1f18',
        border: 'rgba(52,211,153,0.15)',
        accent: '#10b981',
        accentLight: '#34d399',
        accentPale: '#a7f3d0',
        btnGrad: 'linear-gradient(135deg, #059669, #10b981, #34d399)',
        btnText: '#042f2e',
        btnShadow: 'rgba(16,185,129,0.34)',
        glowA: 'rgba(16,185,129,0.20)',
        glowB: 'rgba(52,211,153,0.12)',
        pillBg: 'rgba(16,185,129,0.14)',
        pillBorder: 'rgba(52,211,153,0.32)',
        navBg: 'rgba(5,17,13,0.86)',
        qrBg: '081a14',
        qrColor: '34d399',
    },
};

export function resolveLandingTheme(raw?: string | null): LandingTheme {
    if (raw === 'ocean' || raw === 'crimson' || raw === 'emerald' || raw === 'gold') return raw;
    return 'gold';
}

export interface LandingDrama {
    id: string;
    title: string;
    description: string;
    cover: string;
    totalEpisodes: number;
    views: number;
    rating: number;
    genres: string[];
}

export interface WebEpisodeItem {
    episodeNumber: number;
    title: string;
    videoUrl: string;
}

const PLAY_STORE_URL = 'https://play.google.com/store/apps/details?id=id.kingshort.mobile';
const BRAND_LOGO_URL = 'https://admin.shortlovers.id/favicon.png';

function getQrUrl(t: ThemeTokens): string {
    return `https://api.qrserver.com/v1/create-qr-code/?size=160x160&bgcolor=${t.qrBg}&color=${t.qrColor}&margin=6&data=${encodeURIComponent(PLAY_STORE_URL)}`;
}

function buildThemeCssVars(t: ThemeTokens): string {
    return `
    :root {
      --bg: ${t.bg};
      --body-bg: ${t.bodyBg};
      --surface: ${t.surface};
      --border: ${t.border};
      --gold: ${t.accent};
      --gold-light: ${t.accentLight};
      --accent-pale: ${t.accentPale};
      --btn-grad: ${t.btnGrad};
      --btn-text: ${t.btnText};
      --btn-shadow: ${t.btnShadow};
      --glow-a: ${t.glowA};
      --glow-b: ${t.glowB};
      --pill-bg: ${t.pillBg};
      --pill-border: ${t.pillBorder};
      --nav-bg: ${t.navBg};
      --text: #fafafa;
      --muted: #a1a1aa;
    }`;
}

function escapeHtml(str: string): string {
    return String(str || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function safeJsonForScript(obj: unknown): string {
    return JSON.stringify(obj)
        .replace(/</g, '\\u003c')
        .replace(/>/g, '\\u003e')
        .replace(/&/g, '\\u0026');
}

function formatViews(v: number): string {
    if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`;
    if (v >= 1_000) return `${(v / 1_000).toFixed(1)}K`;
    return String(v || 0);
}

const SHARED_STYLES = `
  :root {
    --bg: #09090b;
    --surface: #111115;
    --surface-2: #17171d;
    --border: rgba(255,255,255,0.08);
    --gold: #f59e0b;
    --gold-light: #fbbf24;
    --text: #fafafa;
    --muted: #a1a1aa;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html { scroll-behavior: smooth; color-scheme: dark; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    background: var(--body-bg, var(--bg));
    color: var(--text);
    line-height: 1.6;
    overflow-x: hidden;
    -webkit-font-smoothing: antialiased;
  }
  a { color: inherit; text-decoration: none; }
  .container { width: 100%; max-width: 1180px; margin: 0 auto; padding: 0 20px; }

  .glow-bg { position: fixed; inset: 0; pointer-events: none; z-index: 0; overflow: hidden; }
  .glow-bg::before {
    content: ""; position: absolute; top: -180px; left: -120px;
    width: 560px; height: 560px; border-radius: 999px;
    background: radial-gradient(circle, var(--glow-a), transparent 70%);
    filter: blur(42px);
  }
  .glow-bg::after {
    content: ""; position: absolute; bottom: -200px; right: -120px;
    width: 540px; height: 540px; border-radius: 999px;
    background: radial-gradient(circle, var(--glow-b), transparent 70%);
    filter: blur(42px);
  }

  /* Navbar */
  .nav {
    position: sticky; top: 0; z-index: 40;
    background: var(--nav-bg); backdrop-filter: blur(18px);
    border-bottom: 1px solid var(--border);
  }
  .nav-inner { height: 64px; display: flex; align-items: center; justify-content: space-between; gap: 14px; }
  .brand { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 18px; letter-spacing: -0.02em; }
  .brand-logo {
    width: 35px; height: 35px; border-radius: 10px; object-fit: cover;
    border: 1px solid var(--pill-border);
    box-shadow: 0 6px 20px var(--btn-shadow);
  }
  .nav-links { display: none; gap: 26px; font-size: 14px; color: var(--muted); font-weight: 500; }
  .nav-links a:hover { color: var(--gold-light); }
  @media (min-width: 768px) { .nav-links { display: flex; } }

  /* Buttons */
  .btn-gold {
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    background: var(--btn-grad);
    color: var(--btn-text); font-weight: 800; font-size: 14px;
    padding: 11px 20px; border-radius: 12px; border: none; cursor: pointer;
    box-shadow: 0 10px 28px var(--btn-shadow);
    transition: transform .15s ease, filter .15s ease;
  }
  .btn-gold:hover { transform: translateY(-1px); filter: brightness(1.06); }
  .btn-gold:disabled { opacity: 0.4; cursor: not-allowed; transform: none; }
  .btn-ghost {
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    background: rgba(255,255,255,0.05); color: #fff; font-weight: 600; font-size: 14px;
    padding: 11px 18px; border-radius: 12px; border: 1px solid var(--border); cursor: pointer;
    transition: background .15s ease, border-color .15s ease;
  }
  .btn-ghost:hover { background: rgba(255,255,255,0.1); border-color: var(--pill-border); }
  .btn-ghost:disabled { opacity: 0.35; cursor: not-allowed; }

  /* Hero */
  .hero { position: relative; z-index: 1; padding: 44px 0 60px; }
  @media (min-width: 960px) { .hero { padding: 72px 0 84px; } }
  .hero-grid { display: grid; grid-template-columns: 1fr; gap: 38px; align-items: center; }
  @media (min-width: 960px) { .hero-grid { grid-template-columns: 1.15fr 0.85fr; gap: 56px; } }
  .pill {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 6px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
    background: var(--pill-bg); color: var(--gold-light);
    border: 1px solid var(--pill-border); margin-bottom: 18px;
  }
  .hero h1 {
    font-size: clamp(30px, 5vw, 52px); font-weight: 900; line-height: 1.08;
    letter-spacing: -0.03em; margin-bottom: 16px;
  }
  .hero h1 span {
    background: linear-gradient(135deg, var(--accent-pale), var(--gold-light), var(--gold));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .hero p.lead { font-size: 15px; color: var(--muted); max-width: 520px; margin-bottom: 26px; }
  .hero-cta { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; }
  .qr-card {
    display: none; align-items: center; gap: 14px; margin-top: 26px;
    background: var(--surface); border: 1px solid var(--border);
    padding: 12px 16px; border-radius: 16px; width: fit-content;
  }
  @media (min-width: 960px) { .qr-card { display: flex; } }
  .qr-card img { width: 74px; height: 74px; border-radius: 10px; border: 1px solid rgba(245,158,11,0.25); }
  .qr-card .qr-title { font-size: 13px; font-weight: 700; color: #fff; }
  .qr-card .qr-sub { font-size: 12px; color: var(--muted); }

  /* Phone Mockup */
  .phone-wrap { display: flex; justify-content: center; }
  .phone-frame {
    width: 268px; aspect-ratio: 9 / 17.5; border-radius: 36px;
    background: var(--bg); padding: 10px;
    border: 2px solid var(--pill-border);
    box-shadow: 0 30px 80px rgba(0,0,0,0.85), 0 0 60px var(--glow-a);
  }
  @media (min-width: 640px) { .phone-frame { width: 292px; } }
  .phone-screen { width: 100%; height: 100%; border-radius: 26px; overflow: hidden; position: relative; background: #141418; }
  .phone-screen img { width: 100%; height: 100%; object-fit: cover; }
  .phone-overlay {
    position: absolute; inset: 0;
    background: linear-gradient(to top, rgba(0,0,0,0.95) 0%, rgba(0,0,0,0.2) 50%, rgba(0,0,0,0.35) 100%);
    display: flex; flex-direction: column; justify-content: space-between; padding: 18px 16px;
  }
  .phone-top { display: flex; justify-content: space-between; align-items: center; font-size: 11px; font-weight: 700; }
  .phone-tag { background: var(--btn-grad); color: var(--btn-text); padding: 3px 9px; border-radius: 999px; font-size: 10px; font-weight: 800; }
  .phone-title { font-size: 17px; font-weight: 800; line-height: 1.25; margin-bottom: 6px; }
  .phone-meta { font-size: 12px; color: #d4d4d8; margin-bottom: 12px; }

  /* Sections */
  section.block { position: relative; z-index: 1; padding: 52px 0; }
  .sec-head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 12px; margin-bottom: 26px; }
  .sec-head h2 { font-size: clamp(22px, 3.2vw, 32px); font-weight: 800; letter-spacing: -0.02em; }
  .sec-head p { color: var(--muted); font-size: 14px; margin-top: 4px; }

  /* Drama Grid */
  .drama-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }
  @media (min-width: 640px) { .drama-grid { grid-template-columns: repeat(3, 1fr); gap: 18px; } }
  @media (min-width: 1024px) { .drama-grid { grid-template-columns: repeat(4, 1fr); gap: 20px; } }
  .drama-card {
    position: relative; border-radius: 16px; overflow: hidden;
    background: var(--surface); border: 1px solid var(--border);
    transition: transform .2s ease, border-color .2s ease; display: block;
  }
  .drama-card:hover { transform: translateY(-4px); border-color: var(--pill-border); }
  .drama-poster { position: relative; aspect-ratio: 2 / 3; background: #18181b; overflow: hidden; }
  .drama-poster img { width: 100%; height: 100%; object-fit: cover; transition: transform .35s ease; }
  .drama-card:hover .drama-poster img { transform: scale(1.06); }
  .drama-rank {
    position: absolute; top: 10px; left: 10px;
    background: rgba(9,9,11,0.82); backdrop-filter: blur(8px);
    border: 1px solid rgba(245,158,11,0.35); color: var(--gold-light);
    font-size: 11px; font-weight: 800; padding: 3px 8px; border-radius: 8px;
  }
  .drama-ep {
    position: absolute; top: 10px; right: 10px;
    background: rgba(9,9,11,0.78); color: #e4e4e7;
    font-size: 10px; font-weight: 600; padding: 3px 8px; border-radius: 8px;
  }
  .drama-grad {
    position: absolute; inset: 0;
    background: linear-gradient(to top, rgba(9,9,11,0.96) 0%, rgba(9,9,11,0.2) 45%, transparent 100%);
  }
  .drama-info { position: absolute; left: 12px; right: 12px; bottom: 12px; }
  .drama-info h3 {
    font-size: 14px; font-weight: 700; line-height: 1.3;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
  }
  .drama-stats { font-size: 11px; color: var(--muted); margin-top: 5px; display: flex; justify-content: space-between; }

  /* Features Grid */
  .feat-grid { display: grid; grid-template-columns: 1fr; gap: 16px; }
  @media (min-width: 640px) { .feat-grid { grid-template-columns: repeat(2, 1fr); } }
  @media (min-width: 1024px) { .feat-grid { grid-template-columns: repeat(4, 1fr); } }
  .feat-card { background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: 24px; }
  .feat-icon {
    width: 44px; height: 44px; border-radius: 12px;
    background: var(--pill-bg); border: 1px solid var(--pill-border);
    display: flex; align-items: center; justify-content: center; font-size: 20px; margin-bottom: 16px;
  }
  .feat-card h3 { font-size: 16px; font-weight: 700; margin-bottom: 6px; }
  .feat-card p { font-size: 13px; color: var(--muted); }

  /* FAQ */
  .faq-list { display: grid; gap: 12px; max-width: 820px; }
  details.faq { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 16px 20px; }
  details.faq summary { font-weight: 700; font-size: 15px; cursor: pointer; list-style: none; display: flex; justify-content: space-between; align-items: center; }
  details.faq summary::after { content: "+"; color: var(--gold); font-size: 20px; font-weight: 400; }
  details.faq[open] summary::after { content: "−"; }
  details.faq p { margin-top: 10px; font-size: 14px; color: var(--muted); }

  /* CTA Banner */
  .cta-box {
    background: linear-gradient(135deg, var(--pill-bg), var(--surface));
    border: 1px solid var(--pill-border); border-radius: 24px;
    padding: 36px 24px; text-align: center;
  }
  @media (min-width: 768px) { .cta-box { padding: 52px 40px; } }
  .cta-box h2 { font-size: clamp(24px, 3.5vw, 36px); font-weight: 900; margin-bottom: 12px; }
  .cta-box p { color: var(--muted); max-width: 540px; margin: 0 auto 24px; font-size: 15px; }

  /* Footer */
  footer {
    position: relative; z-index: 1; margin-top: 40px;
    border-top: 1px solid var(--border); padding: 32px 0 44px; color: var(--muted); font-size: 13px;
  }
  .foot-inner { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; }
  .foot-links { display: flex; flex-wrap: wrap; gap: 20px; }
  .foot-links a:hover { color: var(--gold-light); }

  /* === WATCH PAGE (/drama/:id) === */
  .watch-wrap { position: relative; z-index: 1; padding: 20px 0 48px; }
  .watch-grid { display: grid; grid-template-columns: 1fr; gap: 20px; align-items: start; }
  @media (min-width: 900px) { .watch-grid { grid-template-columns: 380px 1fr; gap: 28px; } }
  @media (min-width: 1120px) { .watch-grid { grid-template-columns: 420px 1fr; gap: 32px; } }

  .theater {
    position: relative; width: 100%; max-width: 420px; margin: 0 auto;
    aspect-ratio: 9 / 16; max-height: 80dvh;
    background: #000; border-radius: 22px; overflow: hidden;
    border: 1px solid rgba(255,255,255,0.12);
    box-shadow: 0 28px 80px rgba(0,0,0,0.85);
  }
  .theater.is-fs, .theater:fullscreen {
    position: fixed; inset: 0; z-index: 9999; width: 100vw; height: 100dvh;
    max-width: none; max-height: none; border-radius: 0; border: none;
  }
  .theater video { width: 100%; height: 100%; object-fit: contain; display: block; background: #000; }

  /* Floating Unobtrusive Right-Edge Controls inside Theater / Fullscreen */
  .fs-ep-pill {
    position: absolute; top: 12px; left: 12px; z-index: 15; pointer-events: none;
    background: rgba(9,9,11,0.68); backdrop-filter: blur(10px);
    border: 1px solid rgba(255,255,255,0.14); color: var(--gold-light);
    font-size: 11px; font-weight: 800; padding: 4px 10px; border-radius: 999px;
    transition: opacity .25s ease;
  }
  .fs-rail {
    position: absolute; right: 10px; top: 50%; transform: translateY(-50%);
    z-index: 16; display: flex; flex-direction: column; gap: 8px;
    transition: opacity .25s ease;
  }
  .theater.fs-idle .fs-ep-pill, .theater.fs-idle .fs-rail { opacity: 0; pointer-events: none; }
  .fs-btn {
    width: 40px; height: 40px; border-radius: 999px; border: 1px solid rgba(255,255,255,0.18);
    background: rgba(9,9,11,0.68); backdrop-filter: blur(10px);
    color: #fff; font-size: 15px; font-weight: 800; cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    transition: transform .15s ease, background .15s ease;
  }
  .fs-btn:hover { background: rgba(9,9,11,0.9); transform: scale(1.06); }
  .fs-btn:disabled { opacity: 0.3; cursor: not-allowed; transform: none; }
  .fs-btn.primary {
    background: var(--btn-grad); color: var(--btn-text); border-color: transparent;
    box-shadow: 0 6px 18px var(--btn-shadow);
  }
  .fs-drawer {
    position: absolute; right: 58px; top: 50%; transform: translateY(-50%);
    z-index: 18; width: 240px; max-height: 68%;
    background: rgba(17,17,21,0.92); backdrop-filter: blur(16px);
    border: 1px solid rgba(255,255,255,0.16); border-radius: 16px;
    padding: 12px; display: none; flex-direction: column;
    box-shadow: 0 20px 50px rgba(0,0,0,0.85);
  }
  .fs-drawer.open { display: flex; }
  .fs-drawer-head {
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 8px; padding-bottom: 8px; border-bottom: 1px solid var(--border);
    font-size: 11px; font-weight: 800; color: var(--gold-light); text-transform: uppercase;
  }
  .fs-drawer-grid {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px;
    overflow-y: auto; padding-right: 2px;
  }
  .fs-drawer-grid .ep-btn { padding: 7px 2px; font-size: 12px; }

  /* App-Gate Lock Overlay */
  .lock-overlay {
    position: absolute; inset: 0; z-index: 20;
    display: none; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 24px;
    background: rgba(9,9,11,0.88); backdrop-filter: blur(14px);
  }
  .lock-overlay.show { display: flex; }
  .lock-icon {
    width: 60px; height: 60px; border-radius: 18px;
    background: linear-gradient(135deg, rgba(245,158,11,0.22), rgba(234,179,8,0.08));
    border: 1px solid rgba(245,158,11,0.45);
    display: flex; align-items: center; justify-content: center;
    font-size: 28px; margin-bottom: 16px;
    box-shadow: 0 12px 32px rgba(245,158,11,0.2);
  }
  .lock-overlay h3 { font-size: 20px; font-weight: 900; line-height: 1.25; margin-bottom: 8px; }
  .lock-overlay p { font-size: 13px; color: #d4d4d8; max-width: 300px; margin-bottom: 18px; }
  .lock-actions { display: flex; flex-direction: column; gap: 10px; width: 100%; max-width: 280px; }
  .lock-qr { display: none; margin-top: 16px; }
  @media (min-width: 900px) { .lock-qr { display: flex; align-items: center; gap: 10px; background: rgba(255,255,255,0.04); border: 1px solid var(--border); padding: 8px 12px; border-radius: 12px; } }
  .lock-qr img { width: 56px; height: 56px; border-radius: 8px; }
  .lock-qr span { font-size: 11px; color: var(--muted); text-align: left; line-height: 1.35; }

  .panel-card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 20px; padding: 20px;
  }
  @media (min-width: 640px) { .panel-card { padding: 24px; } }
  .ep-controls { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; margin: 16px 0; padding: 14px 0; border-top: 1px solid var(--border); border-bottom: 1px solid var(--border); }
  .ep-nav-btns { display: flex; gap: 8px; flex: 1; }
  .ep-nav-btns button { flex: 1; padding: 10px 14px; font-size: 13px; }
  .auto-next-lbl { display: inline-flex; align-items: center; gap: 7px; font-size: 12px; color: var(--muted); cursor: pointer; user-select: none; }
  .auto-next-lbl input { accent-color: var(--gold); width: 15px; height: 15px; }

  .ep-grid-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; gap: 8px; flex-wrap: wrap; }
  .ep-grid-head h4 { font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
  .ep-badge-free { font-size: 11px; font-weight: 700; color: #34d399; background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.28); padding: 3px 9px; border-radius: 999px; }

  .ep-grid {
    display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px;
    max-height: 320px; overflow-y: auto; padding-right: 4px;
  }
  @media (min-width: 640px) { .ep-grid { grid-template-columns: repeat(8, 1fr); } }
  @media (min-width: 900px) { .ep-grid { grid-template-columns: repeat(6, 1fr); } }
  @media (min-width: 1120px) { .ep-grid { grid-template-columns: repeat(8, 1fr); } }

  .ep-btn {
    position: relative; padding: 10px 4px; border-radius: 10px;
    font-size: 13px; font-weight: 700; cursor: pointer;
    border: 1px solid var(--border); background: rgba(255,255,255,0.04); color: #e4e4e7;
    transition: all .15s ease; display: flex; align-items: center; justify-content: center; gap: 3px;
  }
  .ep-btn:hover { background: rgba(255,255,255,0.1); border-color: rgba(245,158,11,0.35); }
  .ep-btn.active {
    background: var(--btn-grad); color: var(--btn-text);
    border-color: transparent; box-shadow: 0 6px 16px var(--btn-shadow);
  }
  .ep-btn.locked {
    background: rgba(255,255,255,0.02); color: #71717a; border-color: rgba(255,255,255,0.05);
  }
  .ep-btn.locked:hover {
    border-color: rgba(245,158,11,0.4); color: var(--gold-light);
  }
  .ep-lock-mini { font-size: 10px; opacity: 0.85; }

  /* Catalog Filter & Search Bar */
  .catalog-bar {
    display: flex; flex-direction: column; gap: 14px; margin-bottom: 24px;
  }
  .search-wrap { position: relative; max-width: 420px; width: 100%; }
  .search-wrap input {
    width: 100%; padding: 12px 16px 12px 40px; border-radius: 14px;
    background: var(--surface); border: 1px solid var(--border);
    color: #fff; font-size: 14px; outline: none; transition: border-color .15s ease;
  }
  .search-wrap input:focus { border-color: rgba(245,158,11,0.55); }
  .search-wrap input::placeholder { color: #71717a; }
  .search-icon {
    position: absolute; left: 14px; top: 50%; transform: translateY(-50%);
    color: #71717a; font-size: 15px; pointer-events: none;
  }
  .genre-chips {
    display: flex; gap: 8px; overflow-x: auto; padding-bottom: 4px;
    scrollbar-width: none; -ms-overflow-style: none;
  }
  .genre-chips::-webkit-scrollbar { display: none; }
  .chip {
    flex-shrink: 0; padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
    background: var(--surface); border: 1px solid var(--border); color: var(--muted);
    cursor: pointer; transition: all .15s ease;
  }
  .chip:hover { color: #fff; border-color: rgba(245,158,11,0.35); }
  .chip.active {
    background: var(--btn-grad); color: var(--btn-text); border-color: transparent;
  }
  .load-more-wrap {
    margin-top: 28px; display: flex; flex-direction: column; align-items: center; gap: 10px;
  }
  .catalog-count { font-size: 12px; color: var(--muted); }
`;

export function renderLandingPageHtml(dramas: LandingDrama[], themeName: LandingTheme = 'gold'): string {
    const theme = THEME_PRESETS[themeName] || THEME_PRESETS.gold;
    const qrUrl = getQrUrl(theme);
    const INITIAL_BATCH = 20;
    const heroDrama = dramas[0];
    const totalCount = dramas.length;

    // Extract top 10 genres dynamically from active catalog
    const genreCounts = new Map<string, number>();
    for (const d of dramas) {
        for (const g of d.genres || []) {
            const clean = String(g || '').trim();
            if (clean) genreCounts.set(clean, (genreCounts.get(clean) || 0) + 1);
        }
    }
    const topGenres = Array.from(genreCounts.entries())
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10)
        .map(([g]) => g);

    const genreChipsHtml = [
        `<button type="button" class="chip active" data-genre="" onclick="setGenreFilter(this)">Semua (${totalCount})</button>`,
        ...topGenres.map(
            (g) =>
                `<button type="button" class="chip" data-genre="${escapeHtml(g)}" onclick="setGenreFilter(this)">${escapeHtml(g)}</button>`
        ),
    ].join('');

    const initialDramas = dramas.slice(0, INITIAL_BATCH);
    const dramaCardsHtml = initialDramas
        .map((d, idx) => {
            const safeTitle = escapeHtml(d.title);
            const safeCover = escapeHtml(d.cover);
            const freeMax = Math.min(d.totalEpisodes || FREE_WEB_EPISODE_LIMIT, FREE_WEB_EPISODE_LIMIT);
            return `
            <a class="drama-card" href="/drama/${encodeURIComponent(d.id)}">
              <div class="drama-poster">
                ${d.cover ? `<img src="${safeCover}" alt="${safeTitle}" loading="lazy" referrerpolicy="no-referrer" />` : ''}
                <div class="drama-grad"></div>
                ${idx < 12 ? '<span class="drama-rank">BARU</span>' : ''}
                <span class="drama-ep">${d.totalEpisodes || 0} Eps</span>
                <div class="drama-info">
                  <h3>${safeTitle}</h3>
                  <div class="drama-stats">
                    <span>👁 ${formatViews(d.views)}</span>
                    <span style="color:var(--gold-light);font-weight:700;">▶ Ep 1–${freeMax} Gratis</span>
                  </div>
                </div>
              </div>
            </a>`;
        })
        .join('');

    const catalogPayload = safeJsonForScript(
        dramas.map((d) => ({
            id: d.id,
            title: d.title,
            cover: d.cover,
            eps: d.totalEpisodes || 0,
            views: d.views || 0,
            genres: d.genres || [],
        }))
    );

    return `<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="icon" href="${BRAND_LOGO_URL}" type="image/png" />
  <title>KingShort — Nonton ${totalCount}+ Drama Pendek HD Subtitle Indonesia</title>
  <meta name="description" content="Tonton 10 episode pertama gratis langsung di web! ${totalCount}+ drama pendek vertikal HD Subtitle Indonesia di KingShort." />
  <meta property="og:title" content="KingShort — ${totalCount}+ Drama Pendek Seru dalam Genggaman" />
  <meta property="og:description" content="Tonton 10 episode pertama gratis di web, lalu lanjutkan sampai tamat di aplikasi KingShort!" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="https://shortlovers.id/" />
  ${heroDrama?.cover ? `<meta property="og:image" content="${escapeHtml(heroDrama.cover)}" />` : ''}
  <style>${SHARED_STYLES}${buildThemeCssVars(theme)}</style>
</head>
<body>
  <div class="glow-bg"></div>

  <header class="nav">
    <div class="container nav-inner">
      <a href="/" class="brand">
        <img src="${BRAND_LOGO_URL}" alt="KingShort" class="brand-logo" />
        <span>KingShort</span>
      </a>
      <nav class="nav-links">
        <a href="#terbaru">Katalog (${totalCount}+)</a>
        <a href="#keunggulan">Keunggulan</a>
        <a href="#faq">FAQ</a>
        <a href="/privacy">Privasi</a>
      </nav>
      <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-gold">
        ▶ Download Aplikasi
      </a>
    </div>
  </header>

  <main>
    <section class="hero">
      <div class="container hero-grid">
        <div>
          <div class="pill">✦ ${totalCount}+ Drama Pendek Aktif · Gratis Ep 1–10 di Web</div>
          <h1>Drama Pendek Seru <span>dalam Genggaman</span></h1>
          <p class="lead">
            Nikmati ${totalCount}+ cerita romantis, CEO, pembalasan dendam, hingga fantasi dalam format vertikal HD 1–2 menit per episode — lengkap dengan Subtitle Indonesia.
          </p>
          <div class="hero-cta">
            <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-gold">
              ▶ Download di Google Play
            </a>
            <a href="#terbaru" class="btn-ghost">
              Jelajahi ${totalCount}+ Drama ↓
            </a>
          </div>
          <div class="qr-card">
            <img src="${qrUrl}" alt="QR Code Download KingShort" />
            <div>
              <div class="qr-title">Scan untuk Download di HP</div>
              <div class="qr-sub">Arahkan kamera HP Android kamu<br />langsung ke Google Play Store</div>
            </div>
          </div>
        </div>

        <div class="phone-wrap">
          <div class="phone-frame">
            <div class="phone-screen">
              ${heroDrama?.cover ? `<img src="${escapeHtml(heroDrama.cover)}" alt="${escapeHtml(heroDrama.title)}" referrerpolicy="no-referrer" />` : ''}
              <div class="phone-overlay">
                <div class="phone-top">
                  <span style="color:var(--gold-light)">KingShort</span>
                  <span class="phone-tag">✨ TERBARU</span>
                </div>
                <div>
                  <div class="phone-title">${escapeHtml(heroDrama?.title || 'Drama Pendek Pilihan')}</div>
                  <div class="phone-meta">${heroDrama ? `${heroDrama.totalEpisodes} Episode · 👁 ${formatViews(heroDrama.views)}` : 'HD · Subtitle Indonesia'}</div>
                  <a href="${heroDrama ? `/drama/${encodeURIComponent(heroDrama.id)}` : PLAY_STORE_URL}" class="btn-gold" style="width:100%; padding:10px 14px; font-size:13px;">
                    ▶ Tonton Ep 1–10 Gratis
                  </a>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="terbaru" class="block">
      <div class="container">
        <div class="sec-head">
          <div>
            <h2>Katalog Drama Terbaru (${totalCount}+ Judul)</h2>
            <p>Cari judul favoritmu — tonton Episode 1 sampai 10 gratis di web, lanjutkan sampai tamat di aplikasi!</p>
          </div>
          <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-ghost">
            Buka di Google Play →
          </a>
        </div>

        <!-- Instant Search & Genre Filter -->
        <div class="catalog-bar">
          <div class="search-wrap">
            <span class="search-icon">🔍</span>
            <input id="catalogSearch" type="search" placeholder="Cari judul drama... (misal: CEO, Menantu, Balas Dendam)" oninput="onSearchInput(this.value)" />
          </div>
          <div class="genre-chips" id="genreChips">
            ${genreChipsHtml}
          </div>
        </div>

        <div id="dramaGrid" class="drama-grid">
          ${dramaCardsHtml || '<p style="color:var(--muted)">Katalog drama sedang dimuat...</p>'}
        </div>

        <div class="load-more-wrap">
          <span id="catalogCount" class="catalog-count">Menampilkan ${Math.min(INITIAL_BATCH, totalCount)} dari ${totalCount} drama</span>
          <button type="button" id="loadMoreBtn" class="btn-ghost" onclick="loadMoreDramas()" style="${totalCount <= INITIAL_BATCH ? 'display:none;' : ''}">
            Muat Lebih Banyak Drama (+20)
          </button>
        </div>
      </div>
    </section>

    <section id="keunggulan" class="block">
      <div class="container">
        <div class="sec-head">
          <div>
            <h2>Kenapa Nonton di KingShort?</h2>
            <p>Dirancang khusus untuk hiburan cepat, nyaman, dan ringan di smartphone kamu.</p>
          </div>
        </div>
        <div class="feat-grid">
          <div class="feat-card">
            <div class="feat-icon">🎬</div>
            <h3>Format Vertikal HD</h3>
            <p>Setiap episode berdurasi 1–2 menit dengan kualitas jernih, pas ditonton kapan saja dengan satu tangan.</p>
          </div>
          <div class="feat-card">
            <div class="feat-icon">🇮🇩</div>
            <h3>Subtitle Indonesia</h3>
            <p>Terjemahan Bahasa Indonesia yang rapi dan nyaman dibaca di seluruh katalog drama pilihan.</p>
          </div>
          <div class="feat-card">
            <div class="feat-icon">🪙</div>
            <h3>Koin & Hadiah Harian</h3>
            <p>Kumpulkan koin gratis setiap hari lewat Check-in harian dan misi hadiah untuk membuka episode.</p>
          </div>
          <div class="feat-card">
            <div class="feat-icon">👑</div>
            <h3>Mode VIP Bebas Iklan</h3>
            <p>Upgrade ke VIP atau tukar koin untuk maraton tanpa gangguan iklan sama sekali.</p>
          </div>
        </div>
      </div>
    </section>

    <section id="faq" class="block">
      <div class="container">
        <div class="sec-head">
          <div>
            <h2>Pertanyaan Umum (FAQ)</h2>
            <p>Informasi cepat seputar aplikasi KingShort.</p>
          </div>
        </div>
        <div class="faq-list">
          <details class="faq" open>
            <summary>Apakah saya bisa nonton dulu sebelum install aplikasi?</summary>
            <p>Bisa! Kamu bisa menonton gratis Episode 1 hingga Episode 10 langsung di website ini. Untuk melanjutkan Episode 11 sampai tamat, cukup unduh aplikasi KingShort secara gratis di Google Play Store.</p>
          </details>
          <details class="faq">
            <summary>Apakah semua drama memiliki Subtitle Indonesia?</summary>
            <p>Ya, drama-drama pilihan di KingShort sudah dilengkapi Subtitle Bahasa Indonesia agar mudah diikuti.</p>
          </details>
          <details class="faq">
            <summary>Bagaimana cara menonton tanpa iklan?</summary>
            <p>Kamu bisa mengaktifkan paket VIP melalui Google Play Billing atau menukarkan koin yang terkumpul di dalam aplikasi.</p>
          </details>
          <details class="faq">
            <summary>Bagaimana jika butuh bantuan atau ingin menghapus akun?</summary>
            <p>Hubungi tim dukungan kami di <strong>support@kingshort.id</strong> atau kunjungi halaman <a href="/delete-account" style="color:var(--gold-light);text-decoration:underline;">Penghapusan Akun</a>.</p>
          </details>
        </div>
      </div>
    </section>

    <section class="block">
      <div class="container">
        <div class="cta-box">
          <h2>Siap Maraton Drama Seru Hari Ini?</h2>
          <p>Install KingShort sekarang di Android dan nikmati ratusan judul drama pendek terbaru sampai tamat langsung dari genggamanmu.</p>
          <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-gold">
            ▶ Download KingShort di Google Play
          </a>
        </div>
      </div>
    </section>
  </main>

  <footer>
    <div class="container foot-inner">
      <div>© ${new Date().getFullYear()} KingShort · Dhika Creative Studio. All rights reserved.</div>
      <div class="foot-links">
        <a href="/privacy">Kebijakan Privasi</a>
        <a href="/delete-account">Hapus Akun</a>
        <a href="/app-ads.txt">app-ads.txt</a>
        <a href="mailto:support@kingshort.id">support@kingshort.id</a>
      </div>
    </div>
  </footer>

  <script>
    var ALL_DRAMAS = ${catalogPayload};
    var BATCH_SIZE = ${INITIAL_BATCH};
    var FREE_MAX = ${FREE_WEB_EPISODE_LIMIT};
    var activeGenre = '';
    var searchQuery = '';
    var visibleCount = BATCH_SIZE;

    function esc(s) {
      return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
    }
    function fmtViews(v) {
      if (v >= 1000000) return (v / 1000000).toFixed(1) + 'M';
      if (v >= 1000) return (v / 1000).toFixed(1) + 'K';
      return String(v || 0);
    }

    function getFiltered() {
      var q = searchQuery.trim().toLowerCase();
      return ALL_DRAMAS.filter(function(d) {
        if (activeGenre && (!d.genres || d.genres.indexOf(activeGenre) === -1)) return false;
        if (q && d.title.toLowerCase().indexOf(q) === -1) return false;
        return true;
      });
    }

    function renderCatalog() {
      var list = getFiltered();
      var slice = list.slice(0, visibleCount);
      var grid = document.getElementById('dramaGrid');
      var countEl = document.getElementById('catalogCount');
      var btn = document.getElementById('loadMoreBtn');

      if (!slice.length) {
        grid.innerHTML = '<p style="grid-column:1/-1;text-align:center;color:var(--muted);padding:32px 0;">Tidak ada drama yang cocok dengan pencarianmu.</p>';
      } else {
        grid.innerHTML = slice.map(function(d, idx) {
          var freeEp = Math.min(d.eps || FREE_MAX, FREE_MAX);
          var badge = (!activeGenre && !searchQuery && idx < 12) ? '<span class="drama-rank">BARU</span>' : '';
          var img = d.cover ? '<img src="' + esc(d.cover) + '" alt="' + esc(d.title) + '" loading="lazy" referrerpolicy="no-referrer" />' : '';
          return '<a class="drama-card" href="/drama/' + encodeURIComponent(d.id) + '">' +
            '<div class="drama-poster">' + img +
              '<div class="drama-grad"></div>' + badge +
              '<span class="drama-ep">' + (d.eps || 0) + ' Eps</span>' +
              '<div class="drama-info">' +
                '<h3>' + esc(d.title) + '</h3>' +
                '<div class="drama-stats"><span>👁 ' + fmtViews(d.views) + '</span><span style="color:var(--gold-light);font-weight:700;">▶ Ep 1–' + freeEp + ' Gratis</span></div>' +
              '</div>' +
            '</div></a>';
        }).join('');
      }

      if (countEl) countEl.textContent = 'Menampilkan ' + slice.length + ' dari ' + list.length + ' drama';
      if (btn) {
        var remaining = list.length - slice.length;
        if (remaining > 0) {
          btn.style.display = 'inline-flex';
          btn.textContent = 'Muat Lebih Banyak Drama (+' + Math.min(BATCH_SIZE, remaining) + ')';
        } else {
          btn.style.display = 'none';
        }
      }
    }

    function onSearchInput(val) {
      searchQuery = val || '';
      visibleCount = BATCH_SIZE;
      renderCatalog();
    }

    function setGenreFilter(btn) {
      activeGenre = btn.getAttribute('data-genre') || '';
      visibleCount = BATCH_SIZE;
      var chips = document.querySelectorAll('#genreChips .chip');
      for (var i = 0; i < chips.length; i++) chips[i].classList.remove('active');
      btn.classList.add('active');
      renderCatalog();
    }

    function loadMoreDramas() {
      visibleCount += BATCH_SIZE;
      renderCatalog();
    }
  </script>
</body>
</html>`;
}

export function renderDramaSharePageHtml(drama: LandingDrama, freeEpisodes: WebEpisodeItem[], themeName: LandingTheme = 'gold'): string {
    const theme = THEME_PRESETS[themeName] || THEME_PRESETS.gold;
    const qrUrl = getQrUrl(theme);
    const safeTitle = escapeHtml(drama.title);
    const safeDesc = escapeHtml(
        (drama.description || 'Tonton drama pendek seru dengan Subtitle Indonesia di KingShort!').slice(0, 220)
    );
    const safeCover = escapeHtml(drama.cover || '');
    const deepLink = `kingshort://drama/${encodeURIComponent(drama.id)}`;
    const totalEps = Math.max(drama.totalEpisodes || 0, freeEpisodes.length);
    const maxFreeEp = Math.min(totalEps, FREE_WEB_EPISODE_LIMIT);

    // Strictly only pass episodes 1..10 to client JS — Ep 11+ URLs never exist here
    const safeFreeEpisodes = freeEpisodes
        .filter((e) => e.episodeNumber <= FREE_WEB_EPISODE_LIMIT && Boolean(e.videoUrl))
        .sort((a, b) => a.episodeNumber - b.episodeNumber);

    const firstEp = safeFreeEpisodes[0] || null;
    const episodesJson = safeJsonForScript(safeFreeEpisodes);

    // Build episode grid buttons 1..totalEps
    const epButtonsHtml = Array.from({ length: totalEps }, (_, i) => {
        const epNum = i + 1;
        const isLocked = epNum > FREE_WEB_EPISODE_LIMIT;
        const hasVideo = safeFreeEpisodes.some((e) => e.episodeNumber === epNum);
        if (isLocked) {
            return `<button type="button" class="ep-btn locked" data-ep="${epNum}" onclick="showLockGate(${epNum})" title="Lanjutkan di Aplikasi KingShort">${epNum}<span class="ep-lock-mini">🔒</span></button>`;
        }
        return `<button type="button" class="ep-btn ${epNum === firstEp?.episodeNumber ? 'active' : ''}" data-ep="${epNum}" ${hasVideo ? `onclick="selectEpisode(${epNum})"` : 'disabled'}>${epNum}</button>`;
    }).join('');

    return `<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="icon" href="${BRAND_LOGO_URL}" type="image/png" />
  <title>${safeTitle} — Nonton Gratis Ep 1–${maxFreeEp} di KingShort</title>
  <meta name="description" content="${safeDesc}" />
  <meta property="og:title" content="${safeTitle} — KingShort" />
  <meta property="og:description" content="${safeDesc}" />
  <meta property="og:type" content="video.tv_show" />
  <meta property="og:url" content="https://shortlovers.id/drama/${escapeHtml(drama.id)}" />
  ${safeCover ? `<meta property="og:image" content="${safeCover}" />` : ''}
  <meta name="twitter:card" content="summary_large_image" />
  <style>${SHARED_STYLES}${buildThemeCssVars(theme)}</style>
</head>
<body>
  <div class="glow-bg"></div>

  <header class="nav">
    <div class="container nav-inner">
      <a href="/" class="brand">
        <img src="${BRAND_LOGO_URL}" alt="KingShort" class="brand-logo" />
        <span>KingShort</span>
      </a>
      <div style="display:flex;align-items:center;gap:8px;">
        <a href="/" class="btn-ghost" style="padding:8px 14px;font-size:13px;">← Semua Drama</a>
        <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-gold" style="padding:8px 14px;font-size:13px;">
          ▶ Download App
        </a>
      </div>
    </div>
  </header>

  <main class="watch-wrap">
    <div class="container watch-grid">
      <!-- Left: 9:16 Vertical Cinema Player + Floating Fullscreen Controls + Ep 11 App-Gate Lock Overlay -->
      <div id="theaterBox" class="theater" onmousemove="bumpFsControls()" ontouchstart="bumpFsControls()">
        ${
            firstEp
                ? `<video id="webPlayer" src="${escapeHtml(firstEp.videoUrl)}" poster="${safeCover}" controls controlsList="nofullscreen" autoplay playsinline></video>`
                : safeCover
                ? `<img src="${safeCover}" alt="${safeTitle}" style="width:100%;height:100%;object-fit:cover;" referrerpolicy="no-referrer" />`
                : ''
        }

        <div id="fsEpPill" class="fs-ep-pill">Ep ${firstEp?.episodeNumber || 1} / ${totalEps}</div>

        <div class="fs-rail">
          <button type="button" id="fsPrevBtn" class="fs-btn" onclick="goPrev()" title="Episode Sebelumnya">⏮</button>
          <button type="button" id="fsNextBtn" class="fs-btn primary" onclick="goNext()" title="Episode Berikutnya">⏭</button>
          <button type="button" id="fsListBtn" class="fs-btn" onclick="toggleFsDrawer()" title="Pilih Episode">☰</button>
          <button type="button" id="fsZoomBtn" class="fs-btn" onclick="toggleWebFullscreen()" title="Fullscreen (Zoom)">⛶</button>
        </div>

        <div id="fsDrawer" class="fs-drawer">
          <div class="fs-drawer-head">
            <span>Episode (${totalEps})</span>
            <button type="button" onclick="toggleFsDrawer(false)" style="background:none;border:none;color:#a1a1aa;cursor:pointer;font-size:15px;">×</button>
          </div>
          <div id="fsDrawerGrid" class="fs-drawer-grid">
            ${epButtonsHtml}
          </div>
        </div>

        <div id="lockOverlay" class="lock-overlay">
          <div class="lock-icon">👑</div>
          <h3 id="lockHeading">Episode 11 Terkunci</h3>
          <p id="lockSub">
            Lanjutkan menonton <strong>Episode 11 sampai ${totalEps}</strong> secara gratis dengan mengunduh aplikasi <strong>KingShort</strong> di Google Play!
          </p>
          <div class="lock-actions">
            <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-gold" style="width:100%;">
              ▶ Unduh Gratis di Google Play
            </a>
            <button type="button" onclick="openInKingShortApp()" class="btn-ghost" style="width:100%;font-size:13px;">
              Sudah Punya? Buka Aplikasi
            </button>
            <button type="button" onclick="dismissLockAndReplay()" style="background:none;border:none;color:#a1a1aa;font-size:12px;cursor:pointer;margin-top:4px;text-decoration:underline;">
              Tonton lagi Episode 1–${maxFreeEp}
            </button>
          </div>
          <div class="lock-qr">
            <img src="${qrUrl}" alt="QR Google Play" />
            <span>Scan QR ini dengan HP Android kamu untuk langsung install KingShort</span>
          </div>
        </div>
      </div>

      <!-- Right: Drama Details, Controls & Episode Picker -->
      <div class="panel-card">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
          <span id="nowPlayingPill" class="pill" style="margin-bottom:0;">
            ▶ Sedang Memutar: Episode ${firstEp?.episodeNumber || 1} / ${totalEps}
          </span>
          <button type="button" onclick="shareDrama()" class="btn-ghost" style="padding:7px 12px;font-size:12px;">
            🔗 Bagikan
          </button>
        </div>

        <h1 style="font-size:clamp(22px,3vw,30px);font-weight:900;line-height:1.2;margin-bottom:8px;">${safeTitle}</h1>
        <p style="font-size:12px;color:var(--muted);margin-bottom:12px;">
          🎬 ${totalEps} Episode · 👁 ${formatViews(drama.views)} Views · 🇮🇩 Subtitle Indonesia
        </p>
        <p style="font-size:14px;color:#d4d4d8;line-height:1.6;">
          ${escapeHtml(drama.description || 'Tonton kisah lengkapnya di aplikasi KingShort dengan kualitas HD dan Subtitle Indonesia.')}
        </p>

        <!-- Prev / Next / Auto-Next -->
        <div class="ep-controls">
          <div class="ep-nav-btns">
            <button type="button" id="btnPrev" class="btn-ghost" onclick="goPrev()">⏮ Prev Ep</button>
            <button type="button" id="btnNext" class="btn-gold" onclick="goNext()">Next Ep ⏭</button>
          </div>
          <label class="auto-next-lbl">
            <input type="checkbox" id="autoNextChk" checked />
            <span>Auto-Next</span>
          </label>
        </div>

        <!-- Episode Picker -->
        <div class="ep-grid-head">
          <h4>Pilih Episode (${totalEps})</h4>
          <span class="ep-badge-free">Ep 1–${maxFreeEp} Gratis · Ep 11+ di Aplikasi</span>
        </div>

        <div id="epGrid" class="ep-grid">
          ${epButtonsHtml}
        </div>
      </div>
    </div>
  </main>

  <footer>
    <div class="container foot-inner">
      <div>© ${new Date().getFullYear()} KingShort · <a href="/" style="color:var(--gold-light)">Lihat Drama Lainnya</a></div>
      <div class="foot-links">
        <a href="/privacy">Kebijakan Privasi</a>
        <a href="/delete-account">Hapus Akun</a>
        <a href="/app-ads.txt">app-ads.txt</a>
      </div>
    </div>
  </footer>

  <script>
    var FREE_LIMIT = ${FREE_WEB_EPISODE_LIMIT};
    var TOTAL_EPS = ${totalEps};
    var FREE_EPS = ${episodesJson};
    var currentEp = ${firstEp?.episodeNumber || 1};
    var player = document.getElementById('webPlayer');
    var lockOverlay = document.getElementById('lockOverlay');

    function updateUiState() {
      var pill = document.getElementById('nowPlayingPill');
      if (pill) pill.textContent = '▶ Sedang Memutar: Episode ' + currentEp + ' / ' + TOTAL_EPS;
      var fsPill = document.getElementById('fsEpPill');
      if (fsPill) fsPill.textContent = 'Ep ' + currentEp + ' / ' + TOTAL_EPS;

      var btns = document.querySelectorAll('#epGrid .ep-btn, #fsDrawerGrid .ep-btn');
      for (var i = 0; i < btns.length; i++) {
        var epVal = parseInt(btns[i].getAttribute('data-ep'), 10);
        if (epVal === currentEp && epVal <= FREE_LIMIT) {
          btns[i].classList.add('active');
        } else {
          btns[i].classList.remove('active');
        }
      }

      var prevBtn = document.getElementById('btnPrev');
      if (prevBtn) prevBtn.disabled = currentEp <= 1;
      var fsPrevBtn = document.getElementById('fsPrevBtn');
      if (fsPrevBtn) fsPrevBtn.disabled = currentEp <= 1;
    }

    var fsIdleTimer = null;
    function bumpFsControls() {
      var box = document.getElementById('theaterBox');
      if (!box) return;
      box.classList.remove('fs-idle');
      if (fsIdleTimer) clearTimeout(fsIdleTimer);
      fsIdleTimer = setTimeout(function() {
        var drawer = document.getElementById('fsDrawer');
        var isDrawerOpen = drawer && drawer.classList.contains('open');
        var isFs = box.classList.contains('is-fs') || Boolean(document.fullscreenElement);
        if (isFs && !isDrawerOpen) box.classList.add('fs-idle');
      }, 3500);
    }

    function toggleFsDrawer(forceState) {
      var drawer = document.getElementById('fsDrawer');
      if (!drawer) return;
      var nextOpen = typeof forceState === 'boolean' ? forceState : !drawer.classList.contains('open');
      if (nextOpen) {
        drawer.classList.add('open');
        bumpFsControls();
      } else {
        drawer.classList.remove('open');
      }
    }

    function toggleWebFullscreen() {
      var box = document.getElementById('theaterBox');
      var zoomBtn = document.getElementById('fsZoomBtn');
      if (!box) return;
      var isNativeFs = Boolean(document.fullscreenElement);
      var isCssFs = box.classList.contains('is-fs');

      if (isNativeFs && document.exitFullscreen) {
        document.exitFullscreen().catch(function(){});
      } else if (isCssFs) {
        box.classList.remove('is-fs', 'fs-idle');
        if (zoomBtn) zoomBtn.textContent = '⛶';
        toggleFsDrawer(false);
      } else if (box.requestFullscreen) {
        box.requestFullscreen().then(function() {
          if (zoomBtn) zoomBtn.textContent = '✕';
          bumpFsControls();
        }).catch(function() {
          box.classList.add('is-fs');
          if (zoomBtn) zoomBtn.textContent = '✕';
          bumpFsControls();
        });
      } else {
        box.classList.add('is-fs');
        if (zoomBtn) zoomBtn.textContent = '✕';
        bumpFsControls();
      }
    }

    document.addEventListener('fullscreenchange', function() {
      var box = document.getElementById('theaterBox');
      var zoomBtn = document.getElementById('fsZoomBtn');
      var active = Boolean(document.fullscreenElement);
      if (zoomBtn) zoomBtn.textContent = active ? '✕' : '⛶';
      if (!active && box) {
        box.classList.remove('fs-idle');
        toggleFsDrawer(false);
      }
    });

    function findFreeEpisode(epNum) {
      for (var i = 0; i < FREE_EPS.length; i++) {
        if (FREE_EPS[i].episodeNumber === epNum) return FREE_EPS[i];
      }
      return null;
    }

    function selectEpisode(epNum) {
      toggleFsDrawer(false);
      if (epNum > FREE_LIMIT) {
        showLockGate(epNum);
        return;
      }
      var target = findFreeEpisode(epNum);
      if (!target || !player) return;
      currentEp = epNum;
      lockOverlay.classList.remove('show');
      player.src = target.videoUrl;
      player.play().catch(function(){});
      updateUiState();
    }

    function showLockGate(epNum) {
      toggleFsDrawer(false);
      if (player) player.pause();
      var heading = document.getElementById('lockHeading');
      var sub = document.getElementById('lockSub');
      if (heading) heading.textContent = 'Lanjut Episode ' + epNum + ' di Aplikasi!';
      if (sub) {
        sub.innerHTML = 'Kamu sudah mencapai batas gratis web (Ep 1–' + FREE_LIMIT + '). Unduh aplikasi <strong>KingShort</strong> gratis di Google Play untuk nonton <strong>Episode ' + epNum + ' sampai ' + TOTAL_EPS + '</strong>!';
      }
      lockOverlay.classList.add('show');
    }

    function dismissLockAndReplay() {
      lockOverlay.classList.remove('show');
      selectEpisode(currentEp <= FREE_LIMIT ? currentEp : 1);
    }

    function goPrev() {
      if (currentEp > 1) selectEpisode(currentEp - 1);
    }

    function goNext() {
      var nextNum = currentEp + 1;
      if (nextNum > FREE_LIMIT) {
        showLockGate(nextNum);
      } else if (nextNum <= TOTAL_EPS) {
        selectEpisode(nextNum);
      }
    }

    if (player) {
      player.addEventListener('ended', function() {
        var autoChk = document.getElementById('autoNextChk');
        if (!autoChk || !autoChk.checked) return;
        var nextNum = currentEp + 1;
        if (nextNum > FREE_LIMIT && nextNum <= TOTAL_EPS) {
          showLockGate(nextNum);
        } else if (nextNum <= FREE_LIMIT) {
          selectEpisode(nextNum);
        }
      });
    }

    function openInKingShortApp() {
      var dramaId = ${safeJsonForScript(drama.id)};
      var playUrl = ${safeJsonForScript(PLAY_STORE_URL)};
      var isAndroid = /android/i.test(navigator.userAgent || '');
      if (isAndroid) {
        window.location.href = 'intent://drama/' + encodeURIComponent(dramaId) +
          '#Intent;scheme=kingshort;package=id.kingshort.mobile;S.browser_fallback_url=' +
          encodeURIComponent(playUrl) + ';end';
        return;
      }
      var opened = false;
      var onHide = function() { opened = true; };
      document.addEventListener('visibilitychange', onHide, { once: true });
      window.location.href = 'kingshort://drama/' + encodeURIComponent(dramaId);
      setTimeout(function() {
        if (!opened) window.open(playUrl, '_blank', 'noopener,noreferrer');
      }, 1200);
    }

    function shareDrama() {
      var url = window.location.href;
      if (navigator.share) {
        navigator.share({ title: ${safeJsonForScript(drama.title + ' — KingShort')}, url: url }).catch(function(){});
      } else if (navigator.clipboard) {
        navigator.clipboard.writeText(url).then(function() {
          alert('Link drama berhasil disalin!');
        });
      }
    }

    updateUiState();
  </script>
</body>
</html>`;
}
