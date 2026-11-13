#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
Sedot Drama: Penakluk Kelaparan (93 Episode)
Provider: Dracinema (dracinema.com)
MovieKey: penakluk-kelaparan-mr_122807414
Target: Cloudflare R2 + KingShort DB
=============================================================================

CARA KERJA:
  1. Ambil URL video per episode dari /api/playback (Dracinema API)
  2. Download MP4 (direct download, tidak ada enkripsi)
  3. Encode ke 720p (utama) + 540p (fallback) dengan faststart
  4. Upload ke R2
  5. Daftarkan episode + subtitle ke KingShort DB

CATATAN:
  - Episode 1-9: Gratis (no auth needed)
  - Episode 10+: Butuh session cookie VIP (dari login browser)
  - Subtitle: Ada dalam JWT response (WEBVTT), upload ke R2 dan daftarkan ke DB
=============================================================================
"""

import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import os
import json
import base64
import time
import shutil
import subprocess
import requests
import urllib3
import boto3
from pathlib import Path
from botocore.config import Config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ── CONFIGURATION ─────────────────────────────────────────────────────────────
API_BASE    = 'https://api.shortlovers.id/api'
ADMIN_KEY   = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR   = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

# ── DRAMA METADATA ─────────────────────────────────────────────────────────────
DRACINEMA_API_KEY = 'xb3MdwdLrZrpaDXvrLLwfP=='
MOVIE_KEY         = 'penakluk-kelaparan-mr_122807414'
TITLE             = 'Penakluk Kelaparan'
SLUG              = 'penakluk-kelaparan'
TOTAL_EPS         = 93
PREFIX            = f"dracinema/{SLUG}"
COVER_URL         = 'https://img.mebilu.com/Hbgf8tkD9_jqs2xcrrpHVDKsGJBXJCpE370I4c8Vyhr9uSJJux31-gMaWNiI9lbo.webp'
DESCRIPTION       = (
    'Penakluk Kelaparan: Pada masa lampau yang penuh tantangan, '
    'seorang pemuda modern bernama Roger mendapati dirinya terlahir kembali. '
    'Dengan sistem dan kemampuan istimewanya, ia berjuang untuk bertahan hidup '
    'dan menghidupi desa di tengah kelaparan hebat.'
)
GENRES            = ['Bangkit Kembali', 'Sistem', 'Pedesaan']

TEMP_DIR = Path("D:/temp_scraper") / SLUG
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# Session cookie file (dari login Playwright)
COOKIE_FILE = Path("D:/temp_scraper/dracinema_session.json")

# ── R2 CLIENT ─────────────────────────────────────────────────────────────────
s3 = boto3.client('s3', endpoint_url=R2_ENDPOINT,
                  aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
                  config=Config(signature_version='s3v4', retries={'max_attempts': 3}),
                  region_name='auto')

def r2_exists(key):
    try:
        s3.head_object(Bucket=R2_BUCKET, Key=key)
        return True
    except:
        return False

def r2_upload(local_path, key, content_type='video/mp4'):
    s3.upload_file(str(local_path), R2_BUCKET, key,
                   ExtraArgs={'ContentType': content_type},
                   Config=boto3.s3.transfer.TransferConfig(
                       multipart_threshold=30*1024*1024,
                       multipart_chunksize=10*1024*1024))
    return f"{R2_PUBLIC}/{key}"

# ── SESSION MANAGEMENT ────────────────────────────────────────────────────────
def load_session_cookies():
    """Load saved cookies dari file Playwright login."""
    if not COOKIE_FILE.exists():
        return {}
    with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
        cookies = json.load(f)
    # Convert playwright cookie format to requests dict
    if isinstance(cookies, list):
        return {c['name']: c['value'] for c in cookies if 'dracinema.com' in c.get('domain', '')}
    return cookies

# ── PLAYBACK API ──────────────────────────────────────────────────────────────
def decode_jwt(token):
    parts = token.split('.')
    if len(parts) < 2:
        return None
    p = parts[1].replace('-', '+').replace('_', '/')
    pad = 4 - len(p) % 4
    if pad != 4:
        p += '=' * pad
    try:
        return json.loads(base64.b64decode(p).decode('utf-8', errors='replace'))
    except:
        return None

def get_playback(ep_num, session_cookies=None):
    """Ambil URL video dan subtitle dari Dracinema API."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'X-API-Key': DRACINEMA_API_KEY,
        'Content-Type': 'application/json',
        'Origin': 'https://www.dracinema.com',
        'Referer': f'https://www.dracinema.com/play/{MOVIE_KEY}',
        'Accept': 'application/json'
    }

    for attempt in range(3):
        try:
            r = requests.post(
                'https://www.dracinema.com/api/playback',
                json={'movieKey': MOVIE_KEY, 'episode': ep_num},
                headers=headers,
                cookies=session_cookies or {},
                timeout=20
            )
            if not r.ok:
                print(f"      [WARN] Playback HTTP {r.status_code}: {r.text[:100]}")
                time.sleep(2)
                continue

            data = r.json()
            if 'token' not in data:
                print(f"      [WARN] No token in response: {data}")
                return None

            payload = decode_jwt(data['token'])
            if not payload:
                print(f"      [WARN] Could not decode JWT")
                return None

            kind = payload.get('kind')
            if kind == 'ok':
                return payload
            elif kind in ('login_required', 'vip_required', 'session_cut'):
                print(f"      [BLOCKED] Episode {ep_num}: {kind}")
                return None
            else:
                print(f"      [UNKNOWN] kind={kind}")
                return None

        except Exception as e:
            print(f"      [WARN] Attempt {attempt+1}: {e}")
            time.sleep(3)

    return None

# ── COVER MANAGEMENT ──────────────────────────────────────────────────────────
def ensure_cover():
    """Upload cover ke R2 (konversi ke JPEG murni via ffmpeg)."""
    cover_key = f"{PREFIX}/cover.jpg"
    if r2_exists(cover_key):
        print(f"  -> [R2] Cover already exists.")
        return f"{R2_PUBLIC}/{cover_key}"

    print(f"  -> [R2] Downloading & converting cover to JPEG...")
    raw_cover = TEMP_DIR / "raw_cover.tmp"
    clean_cover = TEMP_DIR / "cover_clean.jpg"

    try:
        r = requests.get(COVER_URL, timeout=20)
        if not r.ok:
            print(f"  -> [WARN] Cover download failed: {r.status_code}")
            return None
        raw_cover.write_bytes(r.content)

        # Konversi ke JPEG murni via ffmpeg
        result = subprocess.run([
            'ffmpeg', '-y', '-i', str(raw_cover),
            '-update', '1', '-q:v', '2',
            str(clean_cover)
        ], capture_output=True, text=True, timeout=30)

        if result.returncode != 0 or not clean_cover.exists():
            # Fallback: upload as-is
            print(f"  -> [WARN] ffmpeg cover fail, uploading raw...")
            r2_upload(raw_cover, cover_key, 'image/jpeg')
        else:
            r2_upload(clean_cover, cover_key, 'image/jpeg')
            clean_cover.unlink(missing_ok=True)

        raw_cover.unlink(missing_ok=True)
        print(f"  -> [R2] Cover uploaded!")
        return f"{R2_PUBLIC}/{cover_key}"
    except Exception as e:
        print(f"  -> [ERROR] Cover error: {e}")
        return None

# ── DATABASE HELPERS ──────────────────────────────────────────────────────────
def get_or_create_drama(cover_url):
    """Cari atau buat drama di KingShort DB."""
    print(f"\n[DB] Checking drama '{TITLE}'...")
    try:
        r = requests.get(f"{API_BASE}/dramas?limit=2000&includeInactive=true",
                         headers=ADMIN_HDR, timeout=20)
        if r.ok:
            for d in r.json().get('dramas', []):
                if d.get('title', '').strip().lower() == TITLE.lower():
                    print(f"  -> Drama exists (ID: {d['id']})")
                    return d['id']
    except Exception as e:
        print(f"  [WARN] DB check: {e}")

    payload = {
        'title': TITLE,
        'description': DESCRIPTION,
        'cover': cover_url,
        'genres': GENRES,
        'totalEpisodes': TOTAL_EPS,
        'country': 'China',
        'language': 'Indonesia',
        'status': 'completed',
        'isActive': False
    }
    try:
        r = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR,
                          json=payload, timeout=20)
        if r.ok:
            new_id = r.json().get('id')
            print(f"  -> Created drama (ID: {new_id})")
            return new_id
        else:
            print(f"  [ERROR] Create drama: {r.status_code} {r.text[:200]}")
    except Exception as e:
        print(f"  [ERROR] Create drama exception: {e}")
    return None

def upsert_episode(drama_id, ep_num, url_720, url_540=None):
    """Daftarkan / update episode di KingShort DB."""
    payload = {
        'episodeNumber': ep_num,
        'title': f'Episode {ep_num}',
        'videoUrl': url_720,
        'isActive': True,
        'isVip': False,
        'coinPrice': 0
    }
    if url_540:
        payload['videoUrl540p'] = url_540

    try:
        r = requests.post(f"{API_BASE}/admin/dramas/{drama_id}/episodes",
                          headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            ep_id = r.json().get('id')
            return ep_id
        else:
            print(f"      [WARN] Upsert ep {ep_num}: {r.status_code} {r.text[:100]}")
    except Exception as e:
        print(f"      [WARN] Upsert ep {ep_num} exception: {e}")
    return None

def link_subtitle(ep_id, r2_vtt_url):
    """Daftarkan subtitle VTT ke episode di DB."""
    try:
        # Cek apakah sudah ada
        sub_r = requests.get(f"{API_BASE}/episodes/{ep_id}/subtitles",
                              headers=ADMIN_HDR, timeout=10)
        if sub_r.ok:
            existing = sub_r.json().get('subtitles', [])
            if any(s.get('language') in ('id', 'indonesia') for s in existing):
                return  # Already exists

        payload = {
            'language': 'id',
            'label': 'Indonesian',
            'url': r2_vtt_url,
            'isDefault': True
        }
        requests.post(f"{API_BASE}/episodes/{ep_id}/subtitles",
                      headers=ADMIN_HDR, json=payload, timeout=10)
    except Exception:
        pass

def activate_drama(drama_id):
    """Aktifkan drama setelah semua episode selesai."""
    try:
        r = requests.patch(f"{API_BASE}/admin/dramas/{drama_id}",
                           headers=ADMIN_HDR, json={'isActive': True}, timeout=15)
        return r.ok
    except:
        return False

# ── VIDEO PROCESSING ──────────────────────────────────────────────────────────
def download_mp4(video_url, out_path):
    """Download MP4 dari Dracinema CDN."""
    cmd = [
        'ffmpeg', '-y',
        '-headers', (
            'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36\r\n'
            'Referer: https://www.dracinema.com/\r\n'
            'Origin: https://www.dracinema.com\r\n'
        ),
        '-i', video_url,
        '-c', 'copy',
        '-movflags', '+faststart',
        '-loglevel', 'error',
        str(out_path)
    ]
    res = subprocess.run(cmd, timeout=600)
    return (res.returncode == 0 and
            os.path.exists(out_path) and
            os.path.getsize(out_path) > 100 * 1024)

def encode_720p(in_path, out_path):
    """Encode ke 720p dengan faststart."""
    cmd = [
        'ffmpeg', '-y', '-i', str(in_path),
        '-vf', 'scale=720:-2',
        '-c:v', 'libx264', '-crf', '23', '-preset', 'fast',
        '-maxrate', '1500k', '-bufsize', '3000k',
        '-c:a', 'aac', '-b:a', '128k',
        '-movflags', '+faststart',
        '-loglevel', 'error',
        str(out_path)
    ]
    res = subprocess.run(cmd, timeout=600)
    return res.returncode == 0 and os.path.exists(out_path)

def encode_540p(in_path, out_path):
    """Encode ke 540p dengan faststart."""
    cmd = [
        'ffmpeg', '-y', '-i', str(in_path),
        '-vf', 'scale=540:-2',
        '-c:v', 'libx264', '-crf', '26', '-preset', 'fast',
        '-maxrate', '1000k', '-bufsize', '2000k',
        '-c:a', 'aac', '-b:a', '96k',
        '-movflags', '+faststart',
        '-loglevel', 'error',
        str(out_path)
    ]
    res = subprocess.run(cmd, timeout=600)
    return res.returncode == 0 and os.path.exists(out_path)

# ── PROCESS EPISODE ───────────────────────────────────────────────────────────
def process_episode(drama_id, ep_num, session_cookies=None):
    """Proses 1 episode: download → encode → R2 → DB."""
    k_source = f"{PREFIX}/ep{ep_num:03d}_source.mp4"
    k720     = f"{PREFIX}/ep{ep_num:03d}.mp4"
    k540     = f"{PREFIX}/ep{ep_num:03d}_540p.mp4"
    k_vtt    = f"{PREFIX}/ep{ep_num:03d}_id.vtt"

    # Cek apakah sudah ada di R2
    if r2_exists(k720) and r2_exists(k540):
        print(f"  -> Ep {ep_num:03d}: Already on R2. Linking DB...", end="", flush=True)
        u720 = f"{R2_PUBLIC}/{k720}"
        u540 = f"{R2_PUBLIC}/{k540}"
        ep_id = upsert_episode(drama_id, ep_num, u720, u540)
        if ep_id and r2_exists(k_vtt):
            link_subtitle(ep_id, f"{R2_PUBLIC}/{k_vtt}")
        print(" [OK]")
        return True

    # Ambil URL dari Dracinema API
    print(f"  -> Ep {ep_num:03d}: Getting playback URL...", end="", flush=True)
    pb = get_playback(ep_num, session_cookies)
    if not pb:
        print(" [NO URL]")
        return False

    detail = pb['data']['detail']
    videos = detail.get('videoUrls', [])
    if not videos:
        print(" [NO VIDEOS]")
        return False

    # Ambil URL terbaik (kualitas tertinggi)
    video_url = max(videos, key=lambda v: v.get('quality', 0))['url']
    subtitle_text = pb.get('subtitle', '')

    print(f" [got url]", end="", flush=True)

    # Files temp
    raw_mp4  = TEMP_DIR / f"raw_{ep_num:03d}.mp4"
    out_720p = TEMP_DIR / f"ep{ep_num:03d}_720p.mp4"
    out_540p = TEMP_DIR / f"ep{ep_num:03d}_540p.mp4"
    vtt_file = TEMP_DIR / f"ep{ep_num:03d}_id.vtt"

    # 1. Download
    print(" Downloading...", end="", flush=True)
    if not download_mp4(video_url, raw_mp4):
        print(" [DOWNLOAD FAIL]")
        raw_mp4.unlink(missing_ok=True)
        return False
    size_mb = raw_mp4.stat().st_size / (1024 * 1024)
    print(f" ({size_mb:.1f}MB)", end="", flush=True)

    # 2. Encode 720p
    print(" 720p...", end="", flush=True)
    if not encode_720p(raw_mp4, out_720p):
        print(" [720P FAIL]")
        raw_mp4.unlink(missing_ok=True)
        return False

    # 3. Encode 540p dari 720p
    print(" 540p...", end="", flush=True)
    if not encode_540p(out_720p, out_540p):
        print(" [540P FAIL]")
        raw_mp4.unlink(missing_ok=True)
        out_720p.unlink(missing_ok=True)
        return False

    # 4. Upload ke R2
    print(" R2...", end="", flush=True)
    u720 = r2_upload(out_720p, k720)
    u540 = r2_upload(out_540p, k540)

    # 5. Simpan & upload subtitle VTT
    r2_vtt_url = None
    if subtitle_text and len(subtitle_text) > 50:
        try:
            with open(vtt_file, 'w', encoding='utf-8') as f:
                f.write(subtitle_text)
            s3.upload_file(str(vtt_file), R2_BUCKET, k_vtt,
                           ExtraArgs={'ContentType': 'text/vtt'})
            r2_vtt_url = f"{R2_PUBLIC}/{k_vtt}"
            print(" [+VTT]", end="", flush=True)
        except Exception as e:
            print(f" [VTT ERR: {e}]", end="", flush=True)

    # 6. Daftarkan ke DB
    ep_id = upsert_episode(drama_id, ep_num, u720, u540)
    if ep_id and r2_vtt_url:
        link_subtitle(ep_id, r2_vtt_url)

    # 7. Cleanup
    raw_mp4.unlink(missing_ok=True)
    out_720p.unlink(missing_ok=True)
    out_540p.unlink(missing_ok=True)
    vtt_file.unlink(missing_ok=True)

    print(" [SELESAI]")
    return True

# ── MAIN PIPELINE ─────────────────────────────────────────────────────────────
def main():
    print("=" * 65)
    print(f"SEDOT DRACINEMA: {TITLE}")
    print(f"Movie Key: {MOVIE_KEY}")
    print(f"Total Episode: {TOTAL_EPS}")
    print("=" * 65)

    # 1. Load session cookies untuk episode VIP
    session_cookies = load_session_cookies()
    if session_cookies:
        print(f"[AUTH] Loaded {len(session_cookies)} session cookies")
    else:
        print("[AUTH] No session cookies - akan skip episode yang butuh VIP")
        print(f"       (Jalankan: python dracinema_login_vip.py terlebih dahulu)")

    # 2. Upload cover
    print("\n[COVER] Memastikan cover tersedia...")
    cover_url = ensure_cover()
    if not cover_url:
        cover_url = f"{R2_PUBLIC}/{PREFIX}/cover.jpg"
        print(f"  -> Menggunakan default cover URL: {cover_url}")

    # 3. Daftarkan drama ke DB
    drama_id = get_or_create_drama(cover_url)
    if not drama_id:
        print("[ERROR] Tidak bisa lanjut tanpa drama ID")
        return

    # 4. Proses semua episode
    print(f"\n[DOWNLOAD] Memulai proses {TOTAL_EPS} episode...")
    success = 0
    failed_eps = []

    for ep in range(1, TOTAL_EPS + 1):
        ok = process_episode(drama_id, ep, session_cookies)
        if ok:
            success += 1
        else:
            failed_eps.append(ep)
        time.sleep(1.5)  # Jeda aman

    # 5. Aktifkan drama jika minimal 90% episode berhasil
    pct = (success / TOTAL_EPS) * 100
    print(f"\n[HASIL] Berhasil: {success}/{TOTAL_EPS} ({pct:.1f}%)")

    if failed_eps:
        print(f"[GAGAL] Episode: {failed_eps[:20]}{'...' if len(failed_eps) > 20 else ''}")

    if success >= TOTAL_EPS * 0.9:
        print("\n[AKTIVASI] Mengaktifkan drama di KingShort...")
        if activate_drama(drama_id):
            print("  -> Drama berhasil diaktifkan!")
        else:
            print("  -> WARN: Gagal aktivasi, aktifkan manual di admin panel")
    else:
        print(f"\n[INFO] Drama belum diaktifkan ({pct:.1f}% < 90%)")
        print("       Aktifkan manual setelah semua episode lengkap")

    print(f"\n[R2] https://stream.shortlovers.id/{PREFIX}/")
    print(f"[DB] Drama ID: {drama_id}")
    print("=" * 65)

if __name__ == "__main__":
    main()
