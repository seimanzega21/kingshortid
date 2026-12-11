/**
 * KingShort Official Landing Page & Dynamic Drama Share Page
 * Served directly on https://shortlovers.id/ and https://shortlovers.id/drama/:id
 * Obsidian & Gold luxury cinema aesthetic — responsive across PC, iPad, and Smartphone.
 */

export interface LandingDrama {
    id: string;
    title: string;
    description: string;
    cover: string;
    totalEpisodes: number;
    views: number;
    rating: number;
    genres: string[];
    ep1VideoUrl?: string | null;
}

const PLAY_STORE_URL = 'https://play.google.com/store/apps/details?id=id.kingshort.mobile';
const QR_IMAGE_URL = `https://api.qrserver.com/v1/create-qr-code/?size=160x160&bgcolor=0c0c0f&color=f59e0b&margin=6&data=${encodeURIComponent(PLAY_STORE_URL)}`;

function escapeHtml(str: string): string {
    return String(str || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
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
    background: var(--bg);
    color: var(--text);
    line-height: 1.6;
    overflow-x: hidden;
    -webkit-font-smoothing: antialiased;
  }
  a { color: inherit; text-decoration: none; }
  .container { width: 100%; max-width: 1180px; margin: 0 auto; padding: 0 20px; }

  /* Ambient Glow */
  .glow-bg {
    position: fixed; inset: 0; pointer-events: none; z-index: 0; overflow: hidden;
  }
  .glow-bg::before {
    content: ""; position: absolute; top: -180px; left: -120px;
    width: 520px; height: 520px; border-radius: 999px;
    background: radial-gradient(circle, rgba(245,158,11,0.14), transparent 70%);
    filter: blur(40px);
  }
  .glow-bg::after {
    content: ""; position: absolute; bottom: -200px; right: -120px;
    width: 520px; height: 520px; border-radius: 999px;
    background: radial-gradient(circle, rgba(234,179,8,0.09), transparent 70%);
    filter: blur(40px);
  }

  /* Navbar */
  .nav {
    position: sticky; top: 0; z-index: 40;
    background: rgba(9,9,11,0.82); backdrop-filter: blur(18px);
    border-bottom: 1px solid var(--border);
  }
  .nav-inner {
    height: 68px; display: flex; align-items: center; justify-content: space-between; gap: 16px;
  }
  .brand { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 19px; letter-spacing: -0.02em; }
  .brand-badge {
    width: 36px; height: 36px; border-radius: 10px;
    background: linear-gradient(135deg, #f59e0b, #eab308);
    color: #09090b; display: flex; align-items: center; justify-content: center;
    font-weight: 900; font-size: 18px; box-shadow: 0 6px 20px rgba(245,158,11,0.3);
  }
  .nav-links { display: none; gap: 28px; font-size: 14px; color: var(--muted); font-weight: 500; }
  .nav-links a:hover { color: var(--gold-light); }
  @media (min-width: 768px) { .nav-links { display: flex; } }

  /* Buttons */
  .btn-gold {
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    background: linear-gradient(135deg, #f59e0b, #facc15);
    color: #09090b; font-weight: 800; font-size: 14px;
    padding: 12px 22px; border-radius: 12px; border: none; cursor: pointer;
    box-shadow: 0 10px 28px rgba(245,158,11,0.28);
    transition: transform .15s ease, filter .15s ease;
  }
  .btn-gold:hover { transform: translateY(-1px); filter: brightness(1.06); }
  .btn-ghost {
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    background: rgba(255,255,255,0.05); color: #fff; font-weight: 600; font-size: 14px;
    padding: 12px 20px; border-radius: 12px; border: 1px solid var(--border); cursor: pointer;
    transition: background .15s ease, border-color .15s ease;
  }
  .btn-ghost:hover { background: rgba(255,255,255,0.1); border-color: rgba(245,158,11,0.35); }

  /* Hero */
  .hero { position: relative; z-index: 1; padding: 48px 0 64px; }
  @media (min-width: 960px) { .hero { padding: 76px 0 88px; } }
  .hero-grid { display: grid; grid-template-columns: 1fr; gap: 40px; align-items: center; }
  @media (min-width: 960px) { .hero-grid { grid-template-columns: 1.15fr 0.85fr; gap: 56px; } }
  .pill {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 6px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
    background: rgba(245,158,11,0.12); color: var(--gold-light);
    border: 1px solid rgba(245,158,11,0.28); margin-bottom: 18px;
  }
  .hero h1 {
    font-size: clamp(32px, 5vw, 54px); font-weight: 900; line-height: 1.08;
    letter-spacing: -0.03em; margin-bottom: 18px;
  }
  .hero h1 span {
    background: linear-gradient(135deg, #fde68a, #f59e0b);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .hero p.lead { font-size: 16px; color: var(--muted); max-width: 520px; margin-bottom: 28px; }
  .hero-cta { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; }
  .qr-card {
    display: none; align-items: center; gap: 14px; margin-top: 28px;
    background: var(--surface); border: 1px solid var(--border);
    padding: 12px 16px; border-radius: 16px; width: fit-content;
  }
  @media (min-width: 960px) { .qr-card { display: flex; } }
  .qr-card img { width: 76px; height: 76px; border-radius: 10px; border: 1px solid rgba(245,158,11,0.25); }
  .qr-card .qr-title { font-size: 13px; font-weight: 700; color: #fff; }
  .qr-card .qr-sub { font-size: 12px; color: var(--muted); }

  /* Phone Mockup */
  .phone-wrap { display: flex; justify-content: center; }
  .phone-frame {
    width: 270px; aspect-ratio: 9 / 17.5; border-radius: 36px;
    background: #0c0c0f; padding: 10px;
    border: 2px solid rgba(245,158,11,0.3);
    box-shadow: 0 30px 80px rgba(0,0,0,0.85), 0 0 60px rgba(245,158,11,0.12);
    position: relative;
  }
  @media (min-width: 640px) { .phone-frame { width: 295px; } }
  .phone-screen {
    width: 100%; height: 100%; border-radius: 26px; overflow: hidden;
    position: relative; background: #141418;
  }
  .phone-screen img { width: 100%; height: 100%; object-fit: cover; }
  .phone-overlay {
    position: absolute; inset: 0;
    background: linear-gradient(to top, rgba(0,0,0,0.95) 0%, rgba(0,0,0,0.2) 50%, rgba(0,0,0,0.35) 100%);
    display: flex; flex-direction: column; justify-content: space-between; padding: 18px 16px;
  }
  .phone-top { display: flex; justify-content: space-between; align-items: center; font-size: 11px; font-weight: 700; }
  .phone-tag { background: rgba(245,158,11,0.9); color: #09090b; padding: 3px 9px; border-radius: 999px; font-size: 10px; font-weight: 800; }
  .phone-title { font-size: 17px; font-weight: 800; line-height: 1.25; margin-bottom: 6px; }
  .phone-meta { font-size: 12px; color: #d4d4d8; margin-bottom: 12px; }

  /* Sections */
  section.block { position: relative; z-index: 1; padding: 56px 0; }
  .sec-head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 12px; margin-bottom: 28px; }
  .sec-head h2 { font-size: clamp(22px, 3.2vw, 32px); font-weight: 800; letter-spacing: -0.02em; }
  .sec-head p { color: var(--muted); font-size: 14px; margin-top: 4px; }

  /* Drama Grid */
  .drama-grid {
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px;
  }
  @media (min-width: 640px) { .drama-grid { grid-template-columns: repeat(3, 1fr); gap: 18px; } }
  @media (min-width: 1024px) { .drama-grid { grid-template-columns: repeat(4, 1fr); gap: 20px; } }
  .drama-card {
    position: relative; border-radius: 16px; overflow: hidden;
    background: var(--surface); border: 1px solid var(--border);
    transition: transform .2s ease, border-color .2s ease; cursor: pointer;
    display: block;
  }
  .drama-card:hover { transform: translateY(-4px); border-color: rgba(245,158,11,0.45); }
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
  .feat-card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 18px; padding: 24px;
  }
  .feat-icon {
    width: 44px; height: 44px; border-radius: 12px;
    background: rgba(245,158,11,0.12); border: 1px solid rgba(245,158,11,0.25);
    display: flex; align-items: center; justify-content: center;
    font-size: 20px; margin-bottom: 16px;
  }
  .feat-card h3 { font-size: 16px; font-weight: 700; margin-bottom: 6px; }
  .feat-card p { font-size: 13px; color: var(--muted); }

  /* FAQ */
  .faq-list { display: grid; gap: 12px; max-width: 820px; }
  details.faq {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 14px; padding: 16px 20px;
  }
  details.faq summary { font-weight: 700; font-size: 15px; cursor: pointer; list-style: none; display: flex; justify-content: space-between; align-items: center; }
  details.faq summary::after { content: "+"; color: var(--gold); font-size: 20px; font-weight: 400; }
  details.faq[open] summary::after { content: "−"; }
  details.faq p { margin-top: 10px; font-size: 14px; color: var(--muted); }

  /* CTA Banner */
  .cta-box {
    background: linear-gradient(135deg, rgba(245,158,11,0.14), rgba(17,17,21,0.95));
    border: 1px solid rgba(245,158,11,0.3); border-radius: 24px;
    padding: 36px 24px; text-align: center;
  }
  @media (min-width: 768px) { .cta-box { padding: 52px 40px; } }
  .cta-box h2 { font-size: clamp(24px, 3.5vw, 36px); font-weight: 900; margin-bottom: 12px; }
  .cta-box p { color: var(--muted); max-width: 540px; margin: 0 auto 24px; font-size: 15px; }

  /* Footer */
  footer {
    position: relative; z-index: 1; margin-top: 40px;
    border-top: 1px solid var(--border); padding: 36px 0 48px; color: var(--muted); font-size: 13px;
  }
  .foot-inner { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; }
  .foot-links { display: flex; flex-wrap: wrap; gap: 20px; }
  .foot-links a:hover { color: var(--gold-light); }

  /* Video Preview Modal */
  .modal-backdrop {
    position: fixed; inset: 0; z-index: 80;
    background: rgba(0,0,0,0.88); backdrop-filter: blur(10px);
    display: none; align-items: center; justify-content: center; padding: 16px;
  }
  .modal-backdrop.open { display: flex; }
  .modal-box {
    background: var(--surface); border: 1px solid rgba(255,255,255,0.12);
    border-radius: 20px; overflow: hidden; width: 100%; max-width: 390px;
    box-shadow: 0 30px 90px rgba(0,0,0,0.9);
  }
  .modal-head {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 12px 16px; border-bottom: 1px solid var(--border);
  }
  .modal-head h4 { font-size: 14px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .modal-close {
    background: rgba(255,255,255,0.08); border: none; color: #fff;
    width: 30px; height: 30px; border-radius: 999px; cursor: pointer; font-size: 16px;
  }
  .modal-video-wrap { background: #000; aspect-ratio: 9 / 15; max-height: 62dvh; width: 100%; display: flex; align-items: center; justify-content: center; }
  .modal-video-wrap video { width: 100%; height: 100%; object-fit: contain; }
  .modal-foot { padding: 14px 16px; text-align: center; background: #0d0d11; border-top: 1px solid var(--border); }
  .modal-foot p { font-size: 12px; color: var(--muted); margin-bottom: 10px; }
`;

export function renderLandingPageHtml(dramas: LandingDrama[]): string {
    const heroDrama = dramas[0];
    const dramaCardsHtml = dramas
        .map((d, idx) => {
            const safeTitle = escapeHtml(d.title);
            const safeCover = escapeHtml(d.cover);
            const safeEp1 = escapeHtml(d.ep1VideoUrl || '');
            return `
            <div class="drama-card" data-id="${escapeHtml(d.id)}" data-title="${safeTitle}" data-video="${safeEp1}" onclick="openDramaPreview(this)">
              <div class="drama-poster">
                ${d.cover ? `<img src="${safeCover}" alt="${safeTitle}" loading="lazy" referrerpolicy="no-referrer" />` : ''}
                <div class="drama-grad"></div>
                <span class="drama-rank">#${idx + 1}</span>
                <span class="drama-ep">${d.totalEpisodes || 0} Eps</span>
                <div class="drama-info">
                  <h3>${safeTitle}</h3>
                  <div class="drama-stats">
                    <span>👁 ${formatViews(d.views)}</span>
                    <span>▶ Tonton Ep 1</span>
                  </div>
                </div>
              </div>
            </div>`;
        })
        .join('');

    return `<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>KingShort — Nonton Drama Pendek HD Subtitle Indonesia</title>
  <meta name="description" content="Tonton ratusan drama pendek vertikal HD 1–2 menit dengan subtitle Indonesia di KingShort. Gratis di Google Play!" />
  <meta property="og:title" content="KingShort — Drama Pendek Seru dalam Genggaman" />
  <meta property="og:description" content="Ratusan judul drama pendek romantis, CEO, aksi, dan fantasi dengan subtitle Indonesia. Download gratis sekarang!" />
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
        <span class="brand-badge">K</span>
        <span>KingShort</span>
      </a>
      <nav class="nav-links">
        <a href="#trending">Drama Trending</a>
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
          <div class="pill">✦ Platform Drama Pendek Vertikal #1</div>
          <h1>Drama Pendek Seru <span>dalam Genggaman</span></h1>
          <p class="lead">
            Nikmati ratusan cerita romantis, CEO, pembalasan dendam, hingga fantasi dalam format vertikal HD 1–2 menit per episode — lengkap dengan Subtitle Indonesia.
          </p>
          <div class="hero-cta">
            <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-gold">
              ▶ Download di Google Play
            </a>
            <a href="#trending" class="btn-ghost">
              Lihat Drama Trending ↓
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
                  <span style="color:#fbbf24">KingShort</span>
                  <span class="phone-tag">🔥 TRENDING #1</span>
                </div>
                <div>
                  <div class="phone-title">${escapeHtml(heroDrama?.title || 'Drama Pendek Pilihan')}</div>
                  <div class="phone-meta">${heroDrama ? `${heroDrama.totalEpisodes} Episode · 👁 ${formatViews(heroDrama.views)}` : 'HD · Subtitle Indonesia'}</div>
                  <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-gold" style="width:100%; padding:10px 14px; font-size:13px;">
                    ▶ Tonton Sekarang
                  </a>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="trending" class="block">
      <div class="container">
        <div class="sec-head">
          <div>
            <h2>Drama Terpopuler Saat Ini</h2>
            <p>Klik poster untuk intip Episode 1 gratis langsung di browser, lalu lanjutkan di aplikasi.</p>
          </div>
          <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-ghost">
            Lihat Semua di Aplikasi →
          </a>
        </div>
        <div class="drama-grid">
          ${dramaCardsHtml || '<p style="color:var(--muted)">Katalog drama sedang dimuat...</p>'}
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
            <summary>Apakah aplikasi KingShort gratis diunduh?</summary>
            <p>Ya! KingShort 100% gratis diunduh di Google Play Store. Kamu juga bisa mengumpulkan koin gratis setiap hari untuk menonton episode.</p>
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
          <p>Install KingShort sekarang di Android dan nikmati ratusan judul drama pendek terbaru langsung dari genggamanmu.</p>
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

  <!-- Web Episode 1 Preview Modal -->
  <div id="previewModal" class="modal-backdrop" onclick="closeDramaPreview()">
    <div class="modal-box" onclick="event.stopPropagation()">
      <div class="modal-head">
        <h4 id="modalTitle">Preview Episode 1</h4>
        <button class="modal-close" onclick="closeDramaPreview()" aria-label="Tutup">×</button>
      </div>
      <div class="modal-video-wrap">
        <video id="modalVideo" controls playsinline></video>
      </div>
      <div class="modal-foot">
        <p>Suka ceritanya? Lanjutkan Episode 2 sampai tamat gratis di aplikasi KingShort!</p>
        <div style="display:flex;gap:8px;justify-content:center;">
          <a id="modalDetailLink" href="#" class="btn-ghost" style="padding:9px 14px;font-size:12px;">Detail Drama</a>
          <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-gold" style="padding:9px 16px;font-size:12px;">▶ Buka di Google Play</a>
        </div>
      </div>
    </div>
  </div>

  <script>
    function openDramaPreview(el) {
      var id = el.getAttribute('data-id');
      var title = el.getAttribute('data-title');
      var video = el.getAttribute('data-video');
      if (!video) {
        window.location.href = '/drama/' + encodeURIComponent(id);
        return;
      }
      var modal = document.getElementById('previewModal');
      var vid = document.getElementById('modalVideo');
      document.getElementById('modalTitle').textContent = title + ' — Ep 1';
      document.getElementById('modalDetailLink').href = '/drama/' + encodeURIComponent(id);
      vid.src = video;
      modal.classList.add('open');
      vid.play().catch(function(){});
    }
    function closeDramaPreview() {
      var modal = document.getElementById('previewModal');
      var vid = document.getElementById('modalVideo');
      vid.pause();
      vid.removeAttribute('src');
      vid.load();
      modal.classList.remove('open');
    }
    document.addEventListener('keydown', function(e) {
      if (e.key === 'Escape') closeDramaPreview();
    });
  </script>
</body>
</html>`;
}

export function renderDramaSharePageHtml(drama: LandingDrama): string {
    const safeTitle = escapeHtml(drama.title);
    const safeDesc = escapeHtml(
        (drama.description || 'Tonton drama pendek seru dengan Subtitle Indonesia di KingShort!').slice(0, 220)
    );
    const safeCover = escapeHtml(drama.cover || '');
    const deepLink = `kingshort://drama/${encodeURIComponent(drama.id)}`;

    return `<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${safeTitle} — Nonton di KingShort</title>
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
        <span class="brand-badge">K</span>
        <span>KingShort</span>
      </a>
      <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-gold">
        ▶ Download Aplikasi
      </a>
    </div>
  </header>

  <main class="hero">
    <div class="container hero-grid">
      <div>
        <div class="pill">🎬 ${drama.totalEpisodes || 0} Episode · 👁 ${formatViews(drama.views)} Views</div>
        <h1>${safeTitle}</h1>
        <p class="lead">${escapeHtml(drama.description || 'Tonton kisah lengkapnya hanya di aplikasi KingShort dengan Subtitle Indonesia.')}</p>
        <div class="hero-cta">
          <a href="${deepLink}" class="btn-gold">▶ Buka di Aplikasi KingShort</a>
          <a href="${PLAY_STORE_URL}" target="_blank" rel="noopener noreferrer" class="btn-ghost">Download di Google Play</a>
        </div>
      </div>
      <div class="phone-wrap">
        <div class="phone-frame">
          <div class="phone-screen" style="background:#000;display:flex;align-items:center;justify-content:center;">
            ${
                drama.ep1VideoUrl
                    ? `<video src="${escapeHtml(drama.ep1VideoUrl)}" poster="${safeCover}" controls playsinline style="width:100%;height:100%;object-fit:contain;"></video>`
                    : safeCover
                    ? `<img src="${safeCover}" alt="${safeTitle}" referrerpolicy="no-referrer" />`
                    : ''
            }
          </div>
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
      </div>
    </div>
  </footer>
</body>
</html>`;
}
