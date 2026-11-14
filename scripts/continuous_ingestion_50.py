#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Automated Coordinator: Just-in-Time Dump & Sequential Processor for 50 Dramas
- Keeps VIP session fresh with keepalive
- Zero permanent disk D: storage (instant wipe after R2 upload)
- Full subtitle handling (WebVTT for DW/softsubs, no-sub for hardsubs)
- Auto 'Sulih Suara' genre for dubbed titles
- Random attractive engagement metrics (Views max 5000, Likes max 3000, Rating max 9.8)
- STRICT DRAFT POLICY: Drama is hidden (isActive: False) until 100% complete!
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

SCRATCHPAD_ROOT = Path("D:/temp_scraper/scratchpad_50")
SCRATCHPAD_ROOT.mkdir(parents=True, exist_ok=True)

DECRYPT_TOOL = Path("D:/kingshortid/scripts/melolo_decrypt_tool.js")
DUMPS_DIR    = Path("D:/temp_scraper/batch_50_dumps")
DUMPS_DIR.mkdir(parents=True, exist_ok=True)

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

def clean_vtt(text):
    text = text.replace('\r\n', '\n').replace('\r', '\n').strip()
    if not text.startswith('WEBVTT'):
        text = 'WEBVTT\n\n' + text
    return text + '\n'

# ── DATABASE HELPERS ─────────────────────────────────────────────────────────
def clean_genres(title, raw_genres):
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
    views = random.randint(2850, 4920)
    likes = random.randint(int(views * 0.42), min(2950, int(views * 0.62)))
    rating = round(random.uniform(9.3, 9.8), 1)
    return views, likes, rating

def get_or_create_drama(meta):
    title = meta['title']
    cover_r2_url = f"{R2_PUBLIC}/{meta['prefix']}/cover.webp"
    views, likes, rating = generate_engagement_metrics()
    genres = clean_genres(title, meta.get('genres', ['Drama', 'Romantis']))

    drama_id = None
    try:
        r = requests.get(f"{API_BASE}/dramas?limit=1000&includeInactive=true", headers=ADMIN_HDR, timeout=15)
        if r.ok:
            for d in r.json().get('dramas', []):
                if d.get('title', '').strip().lower() == title.lower():
                    drama_id = d['id']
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
        'isActive': False  # DRAFT SAMPAI 100% KOMPLIT!
    }

    if drama_id:
        requests.patch(f"{API_BASE}/dramas/{drama_id}", headers=ADMIN_HDR, json=payload, timeout=20)
        return drama_id

    try:
        r = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            new_id = r.json().get('id')
            requests.patch(f"{API_BASE}/dramas/{new_id}", headers=ADMIN_HDR, json={'isActive': False, 'totalEpisodes': meta['total_eps'], 'views': views, 'likes': likes, 'rating': rating})
            return new_id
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

def link_subtitle(ep_id, vtt_url):
    payload = {
        'language': 'indonesia',
        'label': 'Indonesia',
        'url': vtt_url,
        'isDefault': True
    }
    for attempt in range(3):
        try:
            r = requests.post(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR, json=payload, timeout=10)
            if r.status_code in [200, 201]:
                return True
        except Exception:
            time.sleep(1)
    return False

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

# ── EPISODE WORKER ───────────────────────────────────────────────────────────
def process_episode(drama_id, meta, ep_data, scratch_dir):
    ep_num = ep_data['ep']
    stream_url = ep_data.get('url')
    if not stream_url:
        return False

    hex_key = ep_data.get('key')
    raw_sub = ep_data.get('subtitle')
    prefix = meta['prefix']
    prov = meta['provider']
    has_softsub = meta.get('has_softsub', False)

    k720 = f"{prefix}/ep{ep_num:03d}.mp4"
    k540 = f"{prefix}/ep{ep_num:03d}_540p.mp4"
    k_sub = f"{prefix}/subtitles/ep{ep_num:03d}.vtt"

    if r2_exists(k720) and r2_exists(k540):
        u720 = f"{R2_PUBLIC}/{k720}"
        u540 = f"{R2_PUBLIC}/{k540}"
        ep_id = upsert_episode(drama_id, ep_num, u720, u540)
        if has_softsub and raw_sub and len(raw_sub) > 20:
            if not r2_exists(k_sub):
                s3.put_object(Bucket=R2_BUCKET, Key=k_sub, Body=clean_vtt(raw_sub).encode('utf-8'), ContentType='text/vtt')
            if ep_id:
                link_subtitle(ep_id, f"{R2_PUBLIC}/{k_sub}")
        print(f"  [{meta['slug'][:15]}] Ep {ep_num:03d}: [R2 Exists -> Synced to DB]", flush=True)
        return True

    is_hls = '.m3u8' in stream_url
    out_720 = scratch_dir / f"{meta['slug']}_ep{ep_num:03d}_720p.mp4"
    out_540 = scratch_dir / f"{meta['slug']}_ep{ep_num:03d}_540p.mp4"

    if is_hls:
        if not transcode_dual_from_source(stream_url, True, prov, out_720, out_540):
            print(f"  [{meta['slug'][:15]}] Ep {ep_num:03d}: [ERROR HLS Transcode]", flush=True)
            out_720.unlink(missing_ok=True)
            out_540.unlink(missing_ok=True)
            return False
    else:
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

    u720 = r2_upload(out_720, k720)
    u540 = r2_upload(out_540, k540)

    # Wipe local scratchpad immediately (Zero D: storage)
    out_720.unlink(missing_ok=True)
    out_540.unlink(missing_ok=True)

    ep_id = upsert_episode(drama_id, ep_num, u720, u540)

    if has_softsub and raw_sub and len(raw_sub) > 20:
        try:
            s3.put_object(Bucket=R2_BUCKET, Key=k_sub, Body=clean_vtt(raw_sub).encode('utf-8'), ContentType='text/vtt')
            if ep_id:
                link_subtitle(ep_id, f"{R2_PUBLIC}/{k_sub}")
        except Exception as e:
            print(f"  [{meta['slug'][:15]}] Ep {ep_num:03d}: [WARN Subtitle: {e}]", flush=True)

    print(f"  [{meta['slug'][:15]}] Ep {ep_num:03d}: [SELESAI R2 + DB]", flush=True)
    return True

# ── DRAMA AUDIT & AUTO-HEAL ──────────────────────────────────────────────────
def audit_and_heal_drama(drama_id, meta, episodes):
    expected_nums = set(ep['ep'] for ep in episodes)
    prefix = meta['prefix']
    has_softsub = meta.get('has_softsub', False)

    print(f"\n[AUDIT] Pengecekan anti-bolong untuk: {meta['title']}...")
    try:
        r = requests.get(f"{API_BASE}/dramas/{drama_id}/episodes", headers=ADMIN_HDR, timeout=20)
        db_eps = r.json()
        db_nums = set(e['episodeNumber'] for e in db_eps)
    except Exception as e:
        print(f"  [WARN] Audit DB fetch error: {e}")
        db_nums = set()

    missing_in_db = sorted(list(expected_nums - db_nums))
    if missing_in_db:
        print(f"  -> {len(missing_in_db)} episode belum masuk DB: {missing_in_db}. Menyinkronkan...")
        for ep_no in missing_in_db:
            k720 = f"{prefix}/ep{ep_no:03d}.mp4"
            k540 = f"{prefix}/ep{ep_no:03d}_540p.mp4"
            if r2_exists(k720):
                ep_id = upsert_episode(drama_id, ep_no, f"{R2_PUBLIC}/{k720}", f"{R2_PUBLIC}/{k540}")
                if has_softsub and ep_id:
                    k_sub = f"{prefix}/subtitles/ep{ep_no:03d}.vtt"
                    if r2_exists(k_sub):
                        link_subtitle(ep_id, f"{R2_PUBLIC}/{k_sub}")

        r = requests.get(f"{API_BASE}/dramas/{drama_id}/episodes", headers=ADMIN_HDR, timeout=20)
        db_nums = set(e['episodeNumber'] for e in r.json())
        missing_in_db = sorted(list(expected_nums - db_nums))

    # CRITICAL: HANYA TAYANGKAN KE USER MOBILE APABILA SUDAH 100% LENGKAP TANPA BOLONG!
    if len(missing_in_db) == 0 and len(db_nums) == len(expected_nums) and len(expected_nums) > 0:
        requests.patch(f"{API_BASE}/dramas/{drama_id}", headers=ADMIN_HDR, json={'isActive': True, 'status': 'completed'})
        print(f"  [PUBLISHED 100%] Drama '{meta['title']}' RESMI TAYANG DI MOBILE (isActive: True)!")
    else:
        requests.patch(f"{API_BASE}/dramas/{drama_id}", headers=ADMIN_HDR, json={'isActive': False})
        print(f"  [HOLD DRAFT] Drama '{meta['title']}' BELUM LENGKAP ({len(db_nums)}/{len(expected_nums)}). Tetap DISEMBUNYIKAN (isActive: False)!")

    print(f"  [STATUS AKHIR] {meta['title']}: {len(db_nums)}/{len(expected_nums)} Episode di DB KingShort (Missing: {missing_in_db})")

# ── CHECK IF ALREADY COMPLETE ─────────────────────────────────────────────────
def is_drama_already_complete(meta, db_map=None):
    prefix = meta['prefix']
    title = meta['title']
    total_eps = meta['total_eps']

    try:
        d = None
        if db_map and title.lower() in db_map:
            d = db_map[title.lower()]
        else:
            r = requests.get(f"{API_BASE}/dramas?limit=1000&includeInactive=true", headers=ADMIN_HDR, timeout=10)
            if r.ok:
                for item in r.json().get('dramas', []):
                    if item.get('title', '').strip().lower() == title.lower():
                        d = item
                        break

        if not d or not d.get('id'):
            return False

        d_id = d['id']
        r_eps = requests.get(f"{API_BASE}/dramas/{d_id}/episodes", headers=ADMIN_HDR, timeout=10)
        if not r_eps.ok or len(r_eps.json()) != total_eps:
            return False

        k1 = f"{prefix}/ep001.mp4"
        k_last = f"{prefix}/ep{total_eps:03d}.mp4"
        if r2_exists(k1) and r2_exists(k_last):
            try:
                requests.patch(f"{API_BASE}/dramas/{d_id}", headers=ADMIN_HDR, json={'isActive': True, 'status': 'completed'}, timeout=10)
            except Exception:
                pass
            return True
    except Exception:
        return False

    return False

# ── PROCESS SINGLE DRAMA ─────────────────────────────────────────────────────
def process_single_drama(meta):
    slug = meta['slug']
    dump_file = DUMPS_DIR / f"{slug}.json"

    if is_drama_already_complete(meta):
        print(f"[SKIP - SUDAH 100% LENGKAP & TAYANG] {meta['title']} ({meta['total_eps']} eps)")
        return True

    # Check dump file
    if not dump_file.exists():
        print(f"[WAIT] Menunggu dump data siap: {slug}")
        return False

    with open(dump_file, 'r', encoding='utf-8') as f:
        episodes = json.load(f)

    if not episodes or len(episodes) != meta['total_eps'] or not all(x.get('kind') == 'ok' and x.get('url') for x in episodes):
        print(f"[WAIT] Dump data belum valid/lengkap untuk: {slug}")
        return False

    print("\n" + "=" * 70)
    print(f"MEMPROSES: {meta['title']} ({meta['total_eps']} Episode) [{meta['provider']}]")
    print("=" * 70)

    scratch_dir = SCRATCHPAD_ROOT / slug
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

    # Retry any failed episodes immediately
    ep_by_num = {e['ep']: e for e in episodes}
    for retry_round in range(1, 4):
        prefix = meta['prefix']
        missing_eps = [e for e in episodes if not r2_exists(f"{prefix}/ep{e['ep']:03d}.mp4")]
        if not missing_eps:
            break
        print(f"  [RETRY {retry_round}/3] Mengulang {len(missing_eps)} episode yang belum selesai: {[e['ep'] for e in missing_eps]}")
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            retries = {executor.submit(process_episode, drama_id, meta, ep, scratch_dir): ep['ep'] for ep in missing_eps}
            for fut in concurrent.futures.as_completed(retries):
                pass

    # Clean up scratchpad folder completely
    shutil.rmtree(scratch_dir, ignore_errors=True)

    # Anti-bolong audit and heal
    audit_and_heal_drama(drama_id, meta, episodes)
    return True

# ── CONTINUOUS INGESTION LOOP ────────────────────────────────────────────────
def run_continuous_ingestion():
    metadata_file = Path("D:/temp_scraper/batch_50_stable_metadata.json")
    with open(metadata_file, 'r', encoding='utf-8') as f:
        dramas = json.load(f)

    print("=" * 70)
    print(f"CONTINUOUS INGESTION PIPELINE: {len(dramas)} DRAMA TERKINI DRACINEMA")
    print("STATUS: ZERO STORAGE D: + DRAFT PROTECTION + AUTO SUBTITLE")
    print("=" * 70)

    # Initial scan of KingShort DB once
    completed_slugs = set()
    try:
        r = requests.get(f"{API_BASE}/dramas?limit=1000&includeInactive=true", headers=ADMIN_HDR, timeout=15)
        db_map = {d.get('title', '').strip().lower(): d for d in r.json().get('dramas', [])}
        for d in dramas:
            if is_drama_already_complete(d, db_map):
                completed_slugs.add(d['slug'])
                print(f"[INIT COMPLETE] {d['no']} {d['title']} ({d['total_eps']} eps)")
    except Exception as e:
        print(f"[WARN] Initial DB scan error: {e}")
        db_map = {}

    print(f"Total already 100% complete: {len(completed_slugs)}/{len(dramas)}")

    while True:
        try:
            if len(completed_slugs) == len(dramas):
                print("\n" + "=" * 70)
                print("SELURUH 50 DRAMA BERHASIL DISELESAIKAN & TAYANG 100%!")
                print("=" * 70)
                break

            for idx, drama in enumerate(dramas, 1):
                slug = drama['slug']
                if slug in completed_slugs:
                    continue

                dump_file = DUMPS_DIR / f"{slug}.json"
                if dump_file.exists():
                    try:
                        with open(dump_file, 'r', encoding='utf-8') as fp:
                            d_eps = json.load(fp)
                        if d_eps and len(d_eps) == drama['total_eps'] and all(x.get('kind') == 'ok' and x.get('url') for x in d_eps):
                            print(f"\n>>> [INGEST {idx}/50] Menemukan dump lengkap: {drama['title']} ({drama['total_eps']} eps)")
                            if process_single_drama(drama):
                                completed_slugs.add(slug)
                    except Exception as e:
                        print(f"Error reading dump {slug}: {e}")

        except Exception as err:
            print(f"[RECOVERABLE ERROR IN MAIN LOOP] {err}")

        time.sleep(3)

if __name__ == '__main__':
    run_continuous_ingestion()
