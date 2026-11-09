#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auto-Sedot Batch 10 Drama Terkini Dracinema -> Cloudflare R2 & KingShort DB
- ZERO PERMANENT DISK D USAGE (hanya buffer sementara di scratchpad, langsung dihapus detik itu juga)
- Dual resolution: 720p Universal Master + 540p Faststart
- Auto Genre 'Sulih Suara' untuk judul dengan tag (DUB), (Dubbing), (Sulih Suara)
- Random natural engagement metrics: Views (max 5000), Likes (max 3000), Rating (max 9.8)
- Anti-Bolong Verification di akhir setiap drama
"""

import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import os
import re
import json
import time
import random
import shutil
import subprocess
import requests
import urllib3
import boto3
import concurrent.futures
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

SCRATCHPAD_ROOT = Path("D:/temp_scraper/scratchpad")
SCRATCHPAD_ROOT.mkdir(parents=True, exist_ok=True)

DECRYPT_TOOL = Path("D:/kingshortid/scripts/melolo_decrypt_tool.js")

# ── R2 CLIENT ─────────────────────────────────────────────────────────────────
s3 = boto3.client('s3', endpoint_url=R2_ENDPOINT,
                  aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
                  config=Config(signature_version='s3v4', retries={'max_attempts': 3}),
                  region_name='auto')

def r2_exists(key):
    try:
        s3.head_object(Bucket=R2_BUCKET, Key=key)
        return True
    except Exception:
        return False

def r2_upload(local_path, key, content_type='video/mp4'):
    s3.upload_file(str(local_path), R2_BUCKET, key, ExtraArgs={'ContentType': content_type},
                   Config=boto3.s3.transfer.TransferConfig(multipart_threshold=30*1024*1024, multipart_chunksize=10*1024*1024))
    return f"{R2_PUBLIC}/{key}"

# ── DATABASE HELPERS ─────────────────────────────────────────────────────────
def clean_genres(title, raw_genres):
    # Filter generic bloat
    allowed = []
    seen = set()
    for g in raw_genres:
        g = g.strip()
        if not g:
            continue
        g_clean = re.sub(r'\s+', ' ', g).title()
        if g_clean.lower() not in seen and g_clean.lower() != 'sulih suara':
            seen.add(g_clean.lower())
            allowed.append(g_clean)

    is_dub = any(tag in title.lower() for tag in ['(dub)', '(dubbing)', '[dubbing]', '[dub]', '(sulih suara)', '[sulih suara]', 'dubbing', 'sulih suara'])
    if is_dub:
        return ['Sulih Suara'] + allowed[:5]

    return allowed[:6]

def generate_engagement_metrics():
    # User instructions: max views 5000, max likes 3000, max rating 9.8
    views = random.randint(2850, 4920)
    likes = random.randint(int(views * 0.42), min(2950, int(views * 0.62)))
    rating = round(random.uniform(9.3, 9.8), 1)
    return views, likes, rating

def get_or_create_drama(meta):
    title = meta['title']
    cover_r2_url = f"{R2_PUBLIC}/{meta['prefix']}/cover.webp"
    views, likes, rating = generate_engagement_metrics()
    genres = clean_genres(title, meta.get('genres', ['Drama', 'Romantis']))

    print(f"\n[DB] Pendaftaran / Sinkronisasi Drama: '{title}'")
    print(f"     Genres: {genres} | Views: {views} | Likes: {likes} | Rating: {rating}")

    drama_id = None
    try:
        r = requests.get(f"{API_BASE}/dramas?limit=1000&includeInactive=true", headers=ADMIN_HDR, timeout=15)
        if r.ok:
            for d in r.json().get('dramas', []):
                if d.get('title', '').strip().lower() == title.lower():
                    drama_id = d['id']
                    print(f"  -> Drama sudah ada di database (ID: {drama_id})")
                    break
    except Exception as e:
        print(f"  [WARN] Gagal cek drama di DB: {e}")

    payload = {
        'title': title,
        'description': meta.get('desc') or title,
        'cover': cover_r2_url,
        'genres': genres,
        'totalEpisodes': meta['total_eps'],
        'country': meta.get('country', 'China'),
        'language': 'Indonesia',
        'status': 'completed',
        'views': views,
        'likes': likes,
        'rating': rating,
        'isActive': True
    }

    if drama_id:
        requests.patch(f"{API_BASE}/dramas/{drama_id}", headers=ADMIN_HDR, json=payload, timeout=20)
        return drama_id

    try:
        r = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            new_id = r.json().get('id')
            print(f"  -> Berhasil membuat drama di DB (ID: {new_id})")
            requests.patch(f"{API_BASE}/dramas/{new_id}", headers=ADMIN_HDR, json={'isActive': True, 'totalEpisodes': meta['total_eps'], 'views': views, 'likes': likes, 'rating': rating})
            return new_id
        else:
            print(f"  [ERROR] Gagal buat drama di DB: {r.status_code} {r.text}")
    except Exception as e:
        print(f"  [ERROR] Exception creating drama in DB: {e}")
    return None

def upsert_episode(drama_id, ep_num, url_720, url_540=None):
    payload = {
        'episodeNumber': ep_num,
        'title': f'Episode {ep_num}',
        'videoUrl': url_720,
        'isActive': True
    }
    if url_540:
        payload['videoUrl540p'] = url_540

    for attempt in range(3):
        try:
            r = requests.post(f"{API_BASE}/admin/dramas/{drama_id}/episodes", headers=ADMIN_HDR, json=payload, timeout=20)
            if r.ok:
                return r.json().get('id')
        except Exception:
            time.sleep(1)
    return None

# ── STREAM PROCESSING ─────────────────────────────────────────────────────────
def download_direct_or_decrypt(stream_url, hex_key, scratch_dir, ep_num):
    raw_path = scratch_dir / f"raw_ep{ep_num:03d}.mp4"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Origin': 'https://www.dracinema.com',
        'Referer': 'https://www.dracinema.com/'
    }
    for attempt in range(4):
        try:
            with requests.get(stream_url, headers=headers, stream=True, timeout=45) as r:
                r.raise_for_status()
                with open(raw_path, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=128 * 1024):
                        if chunk:
                            f.write(chunk)
            if raw_path.exists() and raw_path.stat().st_size > 50 * 1024:
                break
        except Exception:
            time.sleep(2)

    if not raw_path.exists() or raw_path.stat().st_size <= 50 * 1024:
        raw_path.unlink(missing_ok=True)
        return None

    if hex_key:
        dec_path = scratch_dir / f"dec_ep{ep_num:03d}.mp4"
        cmd = ['node', str(DECRYPT_TOOL), str(raw_path), str(dec_path), hex_key]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        raw_path.unlink(missing_ok=True)
        if res.returncode == 0 and dec_path.exists() and dec_path.stat().st_size > 50 * 1024:
            return dec_path
        dec_path.unlink(missing_ok=True)
        return None

    return raw_path

def transcode_dual_from_source(input_source, is_hls, provider, out_720, out_540):
    cmd = ['ffmpeg', '-y', '-loglevel', 'error']

    if is_hls:
        # Add provider-specific headers
        if provider == 'DW':
            cmd += ['-headers', 'Referer: https://mydramawave.com/\r\n']
        elif provider == 'RS':
            cmd += ['-headers', 'Referer: https://www.dracinema.com/\r\n']
        cmd += ['-i', str(input_source)]
    else:
        cmd += ['-i', str(input_source)]

    cmd += [
        '-c:v', 'libx264', '-crf', '24', '-preset', 'veryfast',
        '-c:a', 'aac', '-b:a', '128k',
        '-movflags', '+faststart',
        str(out_720),
        '-vf', 'scale=-2:540',
        '-c:v', 'libx264', '-crf', '28', '-preset', 'veryfast',
        '-c:a', 'aac', '-b:a', '96k',
        '-movflags', '+faststart',
        str(out_540)
    ]

    res = subprocess.run(cmd, timeout=360)
    return res.returncode == 0 and out_720.exists() and out_540.exists() and out_720.stat().st_size > 50 * 1024

def ensure_cover(meta, scratch_dir):
    cover_key = f"{meta['prefix']}/cover.webp"
    if r2_exists(cover_key):
        return
    try:
        r = requests.get(meta['cover_url'], timeout=15)
        if r.ok:
            tmp_cov = scratch_dir / "cover.webp"
            tmp_cov.write_bytes(r.content)
            r2_upload(tmp_cov, cover_key, 'image/webp')
            tmp_cov.unlink(missing_ok=True)
            print("  -> [R2] Cover uploaded successfully!")
    except Exception as e:
        print(f"  -> [WARN] Cover upload: {e}")

# ── EPISODE WORKER (ZERO DISK D PERMANENT STORAGE) ───────────────────────────
def process_episode(drama_id, meta, ep_data, scratch_dir):
    ep_num = ep_data['ep']
    stream_url = ep_data['url']
    hex_key = ep_data.get('key')
    prefix = meta['prefix']
    prov = meta['provider']

    k720 = f"{prefix}/ep{ep_num:03d}.mp4"
    k540 = f"{prefix}/ep{ep_num:03d}_540p.mp4"

    # 1. Cek jika sudah ada di R2
    if r2_exists(k720) and r2_exists(k540):
        u720 = f"{R2_PUBLIC}/{k720}"
        u540 = f"{R2_PUBLIC}/{k540}"
        upsert_episode(drama_id, ep_num, u720, u540)
        print(f"  [{meta['slug'][:15]}] Ep {ep_num:03d}: [R2 Exists -> Synced to DB]", flush=True)
        return True

    is_hls = '.m3u8' in stream_url
    out_720 = scratch_dir / f"{meta['slug']}_ep{ep_num:03d}_720p.mp4"
    out_540 = scratch_dir / f"{meta['slug']}_ep{ep_num:03d}_540p.mp4"

    # 2. Transcode
    if is_hls:
        # Transcode langsung dari HLS stream
        if not transcode_dual_from_source(stream_url, True, prov, out_720, out_540):
            print(f"  [{meta['slug'][:15]}] Ep {ep_num:03d}: [ERROR HLS Transcode]", flush=True)
            out_720.unlink(missing_ok=True)
            out_540.unlink(missing_ok=True)
            return False
    else:
        # Unduh MP4 / dekripsi AES-CTR Melolo
        local_in = download_direct_or_decrypt(stream_url, hex_key, scratch_dir, ep_num)
        if not local_in:
            print(f"  [{meta['slug'][:15]}] Ep {ep_num:03d}: [ERROR Download/Decrypt]", flush=True)
            return False
        if not transcode_dual_from_source(local_in, False, prov, out_720, out_540):
            print(f"  [{meta['slug'][:15]}] Ep {ep_num:03d}: [ERROR MP4 Transcode]", flush=True)
            local_in.unlink(missing_ok=True)
            out_720.unlink(missing_ok=True)
            out_540.unlink(missing_ok=True)
            return False
        local_in.unlink(missing_ok=True)

    # 3. Upload langsung ke R2
    u720 = r2_upload(out_720, k720)
    u540 = r2_upload(out_540, k540)

    # 4. INSTANT WIPE SCRATCHPAD (TIDAK ADA FILE TERSIMPAN DI D:)
    out_720.unlink(missing_ok=True)
    out_540.unlink(missing_ok=True)

    # 5. Registrasi ke Database KingShort
    upsert_episode(drama_id, ep_num, u720, u540)
    print(f"  [{meta['slug'][:15]}] Ep {ep_num:03d}: [SELESAI R2 + DB]", flush=True)
    return True

# ── DRAMA AUDIT & AUTO-HEAL ──────────────────────────────────────────────────
def audit_and_heal_drama(drama_id, meta, episodes):
    expected_nums = set(ep['ep'] for ep in episodes)
    prefix = meta['prefix']

    print(f"\n[AUDIT] Melakukan pengecekan anti-bolong untuk: {meta['title']}...")
    try:
        r = requests.get(f"{API_BASE}/dramas/{drama_id}/episodes", headers=ADMIN_HDR, timeout=20)
        db_eps = r.json()
        db_nums = set(e['episodeNumber'] for e in db_eps)
    except Exception as e:
        print(f"  [WARN] Audit DB fetch error: {e}")
        db_nums = set()

    missing_in_db = sorted(list(expected_nums - db_nums))
    if missing_in_db:
        print(f"  -> Terdeteksi {len(missing_in_db)} episode belum masuk DB: {missing_in_db}. Menyinkronkan ulang sekarang...")
        for ep_no in missing_in_db:
            k720 = f"{prefix}/ep{ep_no:03d}.mp4"
            k540 = f"{prefix}/ep{ep_no:03d}_540p.mp4"
            if r2_exists(k720):
                upsert_episode(drama_id, ep_no, f"{R2_PUBLIC}/{k720}", f"{R2_PUBLIC}/{k540}")
        # Re-check
        r = requests.get(f"{API_BASE}/dramas/{drama_id}/episodes", headers=ADMIN_HDR, timeout=20)
        db_nums = set(e['episodeNumber'] for e in r.json())
        missing_in_db = sorted(list(expected_nums - db_nums))

    print(f"  [STATUS AKHIR] {meta['title']}: {len(db_nums)}/{len(expected_nums)} Episode di DB KingShort (Missing: {missing_in_db})")

# ── DRAMA PIPELINE ───────────────────────────────────────────────────────────
def process_single_drama(meta):
    print("\n" + "=" * 70)
    print(f"MEMPROSES DRAMA: {meta['title']} ({meta['total_eps']} Episode) [{meta['provider']}]")
    print("=" * 70)

    dump_file = Path(meta['dump_file'])
    if not dump_file.exists():
        print(f"[ERROR] Dump file tidak ditemukan: {dump_file}")
        return False

    with open(dump_file, 'r', encoding='utf-8') as f:
        episodes = json.load(f)

    scratch_dir = SCRATCHPAD_ROOT / meta['slug']
    scratch_dir.mkdir(parents=True, exist_ok=True)

    ensure_cover(meta, scratch_dir)

    drama_id = get_or_create_drama(meta)
    if not drama_id:
        print(f"[ERROR] Gagal registrasi drama ID untuk: {meta['title']}")
        return False

    success_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(process_episode, drama_id, meta, ep, scratch_dir): ep['ep'] for ep in episodes}
        for future in concurrent.futures.as_completed(futures):
            ep_no = futures[future]
            try:
                if future.result():
                    success_count += 1
            except Exception as e:
                print(f"  -> Ep {ep_no:03d}: Exception {e}")

    # Clean up scratchpad folder completely
    shutil.rmtree(scratch_dir, ignore_errors=True)

    # Anti-bolong audit and heal
    audit_and_heal_drama(drama_id, meta, episodes)
    return True

# ── MAIN BATCH CONTROLLER ─────────────────────────────────────────────────────
def main():
    metadata_file = Path("D:/temp_scraper/batch_metadata_10.json")
    if not metadata_file.exists():
        print(f"[ERROR] File metadata tidak ditemukan: {metadata_file}")
        return

    with open(metadata_file, 'r', encoding='utf-8') as f:
        dramas = json.load(f)

    print("=" * 70)
    print(f"MEMULAI BATCH AUTO-SEDOT: {len(dramas)} DRAMA TERBARU DRACINEMA")
    print(f"ATURAN: ZERO LOCAL DISK D USAGE (R2 ONLY) + AUTO 'Sulih Suara' + RANDOM METRICS")
    print("=" * 70)

    for idx, drama in enumerate(dramas, 1):
        print(f"\n>>> [BATCH {idx}/{len(dramas)}] Memulai: {drama['title']} ({drama['total_eps']} eps)")
        process_single_drama(drama)

    print("\n" + "=" * 70)
    print("SELURUH 10 DRAMA BATCH PERTAMA BERHASIL DISELESAIKAN!")
    print("=" * 70)

if __name__ == '__main__':
    main()
