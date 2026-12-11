/**
 * KingShort Official Landing Page & 10-Episode Web Binge Player (/drama/:id)
 * Served directly on https://shortlovers.id/ and https://shortlovers.id/drama/:id
 * Obsidian & Gold luxury cinema aesthetic — responsive across PC, iPad, and Smartphone.
 * Security: Only episodes 1..10 ever receive videoUrl; Ep 11+ are strictly locked behind Play Store app-gate.
 */

export const FREE_WEB_EPISODE_LIMIT = 10;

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
const QR_IMAGE_URL = `https://api.qrserver.com/v1/create-qr-code/?size=160x160&bgcolor=0a1930&color=38bdf8&margin=6&data=${encodeURIComponent(PLAY_STORE_URL)}`;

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
    --bg: #051020;
    --bg-deep: #07162b;
    --surface: #0b1c36;
    --surface-2: #102546;
    --border: rgba(125,211,252,0.14);
    --sky: #0ea5e9;
    --sky-light: #38bdf8;
    --sky-pale: #7dd3fc;
    --gold: #f59e0b;
    --gold-light: #fbbf24;
    --text: #f8fafc;
    --muted: #94a3b8;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html { scroll-behavior: smooth; color-scheme: dark; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    background: linear-gradient(180deg, #071830 0%, #051020 45%, #040d1a 100%);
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
    width: 600px; height: 600px; border-radius: 999px;
    background: radial-gradient(circle, rgba(14,165,233,0.22), transparent 68%);
    filter: blur(44px);
  }
  .glow-bg::after {
    content: ""; position: absolute; bottom: -200px; right: -120px;
    width: 580px; height: 580px; border-radius: 999px;
    background: radial-gradient(circle, rgba(56,189,248,0.15), transparent 68%);
    filter: blur(44px);
  }

  /* Navbar */
  .nav {
    position: sticky; top: 0; z-index: 40;
    background: rgba(5,16,32,0.82); backdrop-filter: blur(18px);
    border-bottom: 1px solid var(--border);
  }
  .nav-inner { height: 66px; display: flex; align-items: center; justify-content: space-between; gap: 14px; }
  .brand { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 19px; letter-spacing: -0.02em; }
  .brand-logo {
    width: 36px; height: 36px; border-radius: 10px; object-fit: cover;
    border: 1px solid rgba(56,189,248,0.35);
    box-shadow: 0 6px 20px rgba(14,165,233,0.28);
  }
  .nav-links { display: none; gap: 26px; font-size: 14px; color: var(--muted); font-weight: 500; }
  .nav-links a:hover { color: var(--sky-light); }
  @media (min-width: 768px) { .nav-links { display: flex; } }

  /* Buttons */
  .btn-gold {
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 55%, #38bdf8 100%);
    color: #ffffff; font-weight: 800; font-size: 14px;
    padding: 11px 22px; border-radius: 12px; border: 1px solid rgba(125,211,252,0.35); cursor: pointer;
    box-shadow: 0 10px 28px rgba(14,165,233,0.35);
    transition: transform .15s ease, filter .15s ease, box-shadow .15s ease;
  }
  .btn-gold:hover { transform: translateY(-1px); filter: brightness(1.08); box-shadow: 0 14px 32px rgba(14,165,233,0.45); }
  .btn-gold:disabled { opacity: 0.4; cursor: not-allowed; transform: none; }
  .btn-ghost {
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    background: rgba(56,189,248,0.08); color: #e0f2fe; font-weight: 600; font-size: 14px;
    padding: 11px 18px; border-radius: 12px; border: 1px solid rgba(125,211,252,0.2); cursor: pointer;
    transition: background .15s ease, border-color .15s ease;
  }
  .btn-ghost:hover { background: rgba(56,189,248,0.16); border-color: rgba(56,189,248,0.45); }
  .btn-ghost:disabled { opacity: 0.35; cursor: not-allowed; }

  /* Hero */
  .hero { position: relative; z-index: 1; padding: 44px 0 60px; }
  @media (min-width: 960px) { .hero { padding: 72px 0 84px; } }
  .hero-grid { display: grid; grid-template-columns: 1fr; gap: 38px; align-items: center; }
  @media (min-width: 960px) { .hero-grid { grid-template-columns: 1.15fr 0.85fr; gap: 56px; } }
  .pill {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 6px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
    background: rgba(14,165,233,0.14); color: var(--sky-pale);
    border: 1px solid rgba(56,189,248,0.32); margin-bottom: 18px;
  }
  .hero h1 {
    font-size: clamp(30px, 5vw, 52px); font-weight: 900; line-height: 1.08;
    letter-spacing: -0.03em; margin-bottom: 16px;
  }
  .hero h1 span {
    background: linear-gradient(135deg, #bae6fd, #38bdf8, #0ea5e9);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .hero p.lead { font-size: 15px; color: var(--muted); max-width: 520px; margin-bottom: 26px; }
  .hero-cta { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; }
  .qr-card {
    display: none; align-items: center; gap: 14px; margin-top: 26px;
    background: rgba(11,28,54,0.85); border: 1px solid var(--border);
    padding: 12px 16px; border-radius: 16px; width: fit-content;
    backdrop-filter: blur(12px);
  }
  @media (min-width: 960px) { .qr-card { display: flex; } }
  .qr-card img { width: 74px; height: 74px; border-radius: 10px; border: 1px solid rgba(56,189,248,0.3); }
  .qr-card .qr-title { font-size: 13px; font-weight: 700; color: #fff; }
  .qr-card .qr-sub { font-size: 12px; color: var(--muted); }

  /* Phone Mockup */
  .phone-wrap { display: flex; justify-content: center; }
  .phone-frame {
    width: 268px; aspect-ratio: 9 / 17.5; border-radius: 36px;
    background: #071427; padding: 10px;
    border: 2px solid rgba(56,189,248,0.38);
    box-shadow: 0 30px 80px rgba(2,8,20,0.9), 0 0 65px rgba(14,165,233,0.22);
  }
  @media (min-width: 640px) { .phone-frame { width: 292px; } }
  .phone-screen { width: 100%; height: 100%; border-radius: 26px; overflow: hidden; position: relative; background: #0b1c36; }
  .phone-screen img { width: 100%; height: 100%; object-fit: cover; }
  .phone-overlay {
    position: absolute; inset: 0;
    background: linear-gradient(to top, rgba(4,13,26,0.96) 0%, rgba(4,13,26,0.22) 50%, rgba(4,13,26,0.35) 100%);
    display: flex; flex-direction: column; justify-content: space-between; padding: 18px 16px;
  }
  .phone-top { display: flex; justify-content: space-between; align-items: center; font-size: 11px; font-weight: 700; }
  .phone-tag { background: linear-gradient(135deg, #0ea5e9, #38bdf8); color: #ffffff; padding: 3px 9px; border-radius: 999px; font-size: 10px; font-weight: 800; }
  .phone-title { font-size: 17px; font-weight: 800; line-height: 1.25; margin-bottom: 6px; }
  .phone-meta { font-size: 12px; color: #cbd5e1; margin-bottom: 12px; }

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
    transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease; display: block;
  }
  .drama-card:hover { transform: translateY(-4px); border-color: rgba(56,189,248,0.55); box-shadow: 0 14px 36px rgba(14,165,233,0.18); }
  .drama-poster { position: relative; aspect-ratio: 2 / 3; background: #0c1f3a; overflow: hidden; }
  .drama-poster img { width: 100%; height: 100%; object-fit: cover; transition: transform .35s ease; }
  .drama-card:hover .drama-poster img { transform: scale(1.06); }
  .drama-rank {
    position: absolute; top: 10px; left: 10px;
    background: rgba(5,16,32,0.84); backdrop-filter: blur(8px);
    border: 1px solid rgba(251,191,36,0.45); color: var(--gold-light);
    font-size: 10px; font-weight: 800; padding: 3px 8px; border-radius: 8px;
  }
  .drama-ep {
    position: absolute; top: 10px; right: 10px;
    background: rgba(5,16,32,0.8); color: #e0f2fe;
    font-size: 10px; font-weight: 600; padding: 3px 8px; border-radius: 8px;
  }
  .drama-grad {
    position: absolute; inset: 0;
    background: linear-gradient(to top, rgba(4,13,26,0.97) 0%, rgba(4,13,26,0.22) 45%, transparent 100%);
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
  .feat-card { background: rgba(11,28,54,0.75); border: 1px solid var(--border); border-radius: 18px; padding: 24px; }
  .feat-icon {
    width: 44px; height: 44px; border-radius: 12px;
    background: rgba(14,165,233,0.14); border: 1px solid rgba(56,189,248,0.28);
    display: flex; align-items: center; justify-content: center; font-size: 20px; margin-bottom: 16px;
  }
  .feat-card h3 { font-size: 16px; font-weight: 700; margin-bottom: 6px; }
  .feat-card p { font-size: 13px; color: var(--muted); }

  /* FAQ */
  .faq-list { display: grid; gap: 12px; max-width: 820px; }
  details.faq { background: rgba(11,28,54,0.75); border: 1px solid var(--border); border-radius: 14px; padding: 16px 20px; }
  details.faq summary { font-weight: 700; font-size: 15px; cursor: pointer; list-style: none; display: flex; justify-content: space-between; align-items: center; }
  details.faq summary::after { content: "+"; color: var(--sky-light); font-size: 20px; font-weight: 400; }
  details.faq[open] summary::after { content: "−"; }
  details.faq p { margin-top: 10px; font-size: 14px; color: var(--muted); }

  /* CTA Banner */
  .cta-box {
    background: linear-gradient(135deg, rgba(14,165,233,0.2), rgba(11,28,54,0.92));
    border: 1px solid rgba(56,189,248,0.34); border-radius: 24px;
    padding: 36px 24px; text-align: center;
    box-shadow: 0 20px 60px rgba(14,165,233,0.12);
  }
  @media (min-width: 768px) { .cta-box { padding: 52px 40px; } }
  .cta-box h2 { font-size: clamp(24px, 3.5vw, 36px); font-weight: 900; margin-bottom: 12px; }
  .cta-box p { color: #cbd5e1; max-width: 540px; margin: 0 auto 24px; font-size: 15px; }

  /* Footer */
  footer {
    position: relative; z-index: 1; margin-top: 40px;
    border-top: 1px solid var(--border); padding: 32px 0 44px; color: var(--muted); font-size: 13px;
  }
  .foot-inner { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; }
  .foot-links { display: flex; flex-wrap: wrap; gap: 20px; }
  .foot-links a:hover { color: var(--sky-light); }

  /* === WATCH PAGE (/drama/:id) === */
  .watch-wrap { position: relative; z-index: 1; padding: 20px 0 48px; }
  .watch-grid { display: grid; grid-template-columns: 1fr; gap: 20px; align-items: start; }
  @media (min-width: 900px) { .watch-grid { grid-template-columns: 380px 1fr; gap: 28px; } }
  @media (min-width: 1120px) { .watch-grid { grid-template-columns: 420px 1fr; gap: 32px; } }

  .theater {
    position: relative; width: 100%; max-width: 420px; margin: 0 auto;
    aspect-ratio: 9 / 16; max-height: 80dvh;
    background: #000; border-radius: 22px; overflow: hidden;
    border: 1px solid rgba(56,189,248,0.25);
    box-shadow: 0 28px 80px rgba(2,8,20,0.9);
  }
  .theater video { width: 100%; height: 100%; object-fit: contain; display: block; background: #000; }

  /* App-Gate Lock Overlay */
  .lock-overlay {
    position: absolute; inset: 0; z-index: 20;
    display: none; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 24px;
    background: rgba(5,16,32,0.9); backdrop-filter: blur(14px);
  }
  .lock-overlay.show { display: flex; }
  .lock-icon {
    width: 60px; height: 60px; border-radius: 18px;
    background: linear-gradient(135deg, rgba(14,165,233,0.25), rgba(56,189,248,0.1));
    border: 1px solid rgba(56,189,248,0.45);
    display: flex; align-items: center; justify-content: center;
    font-size: 28px; margin-bottom: 16px;
    box-shadow: 0 12px 32px rgba(14,165,233,0.25);
  }
  .lock-overlay h3 { font-size: 20px; font-weight: 900; line-height: 1.25; margin-bottom: 8px; }
  .lock-overlay p { font-size: 13px; color: #cbd5e1; max-width: 300px; margin-bottom: 18px; }
  .lock-actions { display: flex; flex-direction: column; gap: 10px; width: 100%; max-width: 280px; }
  .lock-qr { display: none; margin-top: 16px; }
  @media (min-width: 900px) { .lock-qr { display: flex; align-items: center; gap: 10px; background: rgba(56,189,248,0.06); border: 1px solid var(--border); padding: 8px 12px; border-radius: 12px; } }
  .lock-qr img { width: 56px; height: 56px; border-radius: 8px; }
  .lock-qr span { font-size: 11px; color: var(--muted); text-align: left; line-height: 1.35; }

  .panel-card {
    background: rgba(11,28,54,0.78); border: 1px solid var(--border);
    border-radius: 20px; padding: 20px; backdrop-filter: blur(12px);
  }
  @media (min-width: 640px) { .panel-card { padding: 24px; } }
  .ep-controls { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; margin: 16px 0; padding: 14px 0; border-top: 1px solid var(--border); border-bottom: 1px solid var(--border); }
  .ep-nav-btns { display: flex; gap: 8px; flex: 1; }
  .ep-nav-btns button { flex: 1; padding: 10px 14px; font-size: 13px; }
  .auto-next-lbl { display: inline-flex; align-items: center; gap: 7px; font-size: 12px; color: var(--muted); cursor: pointer; user-select: none; }
  .auto-next-lbl input { accent-color: var(--sky); width: 15px; height: 15px; }

  .ep-grid-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; gap: 8px; flex-wrap: wrap; }
  .ep-grid-head h4 { font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
  .ep-badge-free { font-size: 11px; font-weight: 700; color: #38bdf8; background: rgba(14,165,233,0.14); border: 1px solid rgba(56,189,248,0.3); padding: 3px 10px; border-radius: 999px; }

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
    border: 1px solid var(--border); background: rgba(56,189,248,0.06); color: #e2e8f0;
    transition: all .15s ease; display: flex; align-items: center; justify-content: center; gap: 3px;
  }
  .ep-btn:hover { background: rgba(56,189,248,0.14); border-color: rgba(56,189,248,0.45); }
  .ep-btn.active {
    background: linear-gradient(135deg, #0284c7, #0ea5e9, #38bdf8); color: #ffffff;
    border-color: transparent; box-shadow: 0 6px 16px rgba(14,165,233,0.35);
  }
  .ep-btn.locked {
    background: rgba(255,255,255,0.02); color: #64748b; border-color: rgba(125,211,252,0.08);
  }
  .ep-btn.locked:hover {
    border-color: rgba(56,189,248,0.45); color: var(--sky-light);
  }
  .ep-lock-mini { font-size: 10px; opacity: 0.85; }

  /* Catalog Filter & Search Bar */
  .catalog-bar { display: flex; flex-direction: column; gap: 14px; margin-bottom: 24px; }
  .search-wrap { position: relative; max-width: 440px; width: 100%; }
  .search-wrap input {
    width: 100%; padding: 12px 16px 12px 40px; border-radius: 14px;
    background: rgba(11,28,54,0.85); border: 1px solid var(--border);
    color: #fff; font-size: 14px; outline: none; transition: border-color .15s ease;
  }
  .search-wrap input:focus { border-color: rgba(56,189,248,0.65); }
  .search-wrap input::placeholder { color: #64748b; }
  .search-icon {
    position: absolute; left: 14px; top: 50%; transform: translateY(-50%);
    color: #64748b; font-size: 15px; pointer-events: none;
  }
  .genre-chips {
    display: flex; gap: 8px; overflow-x: auto; padding-bottom: 4px;
    scrollbar-width: none; -ms-overflow-style: none;
  }
  .genre-chips::-webkit-scrollbar { display: none; }
  .chip {
    flex-shrink: 0; padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
    background: rgba(11,28,54,0.85); border: 1px solid var(--border); color: var(--muted);
    cursor: pointer; transition: all .15s ease;
  }
  .chip:hover { color: #fff; border-color: rgba(56,189,248,0.45); }
  .chip.active {
    background: linear-gradient(135deg, #0284c7, #0ea5e9, #38bdf8); color: #ffffff; border-color: transparent;
    box-shadow: 0 4px 14px rgba(14,165,233,0.32);
  }
  .load-more-wrap { margin-top: 28px; display: flex; flex-direction: column; align-items: center; gap: 10px; }
  .catalog-count { font-size: 12px; color: var(--muted); }
`;

export function renderLandingPageHtml(dramas: LandingDrama[]): string {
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
                    <span style="color:#38bdf8;font-weight:700;">▶ Ep 1–${freeMax} Gratis</span>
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
  <style>${SHARED_STYLES}</style>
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
            <img src="${QR_IMAGE_URL}" alt="QR Code Download KingShort" />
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
                  <span style="color:#38bdf8">KingShort</span>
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
            <p>Hubungi tim dukungan kami di <strong>support@kingshort.id</strong> atau kunjungi halaman <a href="/delete-account" style="color:var(--sky-light);text-decoration:underline;">Penghapusan Akun</a>.</p>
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
                '<div class="drama-stats"><span>👁 ' + fmtViews(d.views) + '</span><span style="color:#38bdf8;font-weight:700;">▶ Ep 1–' + freeEp + ' Gratis</span></div>' +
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

export function renderDramaSharePageHtml(drama: LandingDrama, freeEpisodes: WebEpisodeItem[]): string {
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
  <style>${SHARED_STYLES}</style>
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
      <!-- Left: 9:16 Vertical Cinema Player + Ep 11 App-Gate Lock Overlay -->
      <div class="theater">
        ${
            firstEp
                ? `<video id="webPlayer" src="${escapeHtml(firstEp.videoUrl)}" poster="${safeCover}" controls autoplay playsinline></video>`
                : safeCover
                ? `<img src="${safeCover}" alt="${safeTitle}" style="width:100%;height:100%;object-fit:cover;" referrerpolicy="no-referrer" />`
                : ''
        }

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
            <a href="${deepLink}" class="btn-ghost" style="width:100%;font-size:13px;">
              Sudah Punya? Buka Aplikasi
            </a>
            <button type="button" onclick="dismissLockAndReplay()" style="background:none;border:none;color:#a1a1aa;font-size:12px;cursor:pointer;margin-top:4px;text-decoration:underline;">
              Tonton lagi Episode 1–${maxFreeEp}
            </button>
          </div>
          <div class="lock-qr">
            <img src="${QR_IMAGE_URL}" alt="QR Google Play" />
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
      <div>© ${new Date().getFullYear()} KingShort · <a href="/" style="color:var(--sky-light)">Lihat Drama Lainnya</a></div>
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

      var btns = document.querySelectorAll('#epGrid .ep-btn');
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
    }

    function findFreeEpisode(epNum) {
      for (var i = 0; i < FREE_EPS.length; i++) {
        if (FREE_EPS[i].episodeNumber === epNum) return FREE_EPS[i];
      }
      return null;
    }

    function selectEpisode(epNum) {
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
