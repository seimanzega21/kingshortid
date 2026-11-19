#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sedot Drama KingShort: Penakluk Kelaparan
Provider: Dracinema (MP4 direct + WEBVTT)
Total: 93 Episode
Target: Cloudflare R2 + KingShort DB
"""

import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import os
import json
import time
import subprocess
import requests
import urllib3
import boto3
from pathlib import Path
from botocore.config import Config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- CONFIGURATION ---
API_BASE    = 'https://api.shortlovers.id/api'
ADMIN_KEY   = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR   = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

TITLE       = 'Penakluk Kelaparan'
SLUG        = 'penakluk-kelaparan'
TOTAL_EPS   = 93
PREFIX      = f"dracinema/{SLUG}"
COVER_ORIG_URL = 'https://img.mebilu.com/Hbgf8tkD9_jqs2xcrrpHVDKsGJBXJCpE370I4c8Vyhr9uSJJux31-gMaWNiI9lbo.webp'
DESCRIPTION = (
    'Pada masa lampau yang penuh tantangan, seorang pemuda modern bernama Roger '
    'mendapati dirinya terlahir kembali. Dengan sistem dan kemampuan istimewanya, '
    'ia berjuang untuk bertahan hidup dan menghidupi desa di tengah kelaparan hebat.'
)
GENRES      = ['Bangkit Kembali', 'Sistem', 'Pedesaan']

TEMP_DIR    = Path('D:/temp_scraper') / SLUG
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# --- S3 CLIENT ---
s3 = boto3.client(
    's3',
    endpoint_url=R2_ENDPOINT,
    aws_access_key_id=R2_KEY_ID,
    aws_secret_access_key=R2_SECRET,
    config=Config(signature_version='s3v4', retries={'max_attempts': 3}),
    region_name='auto'
)

def r2_exists(key):
    try:
        s3.head_object(Bucket=R2_BUCKET, Key=key)
        return True
    except:
        return False

def r2_upload(local_path, key, content_type='video/mp4'):
    s3.upload_file(
        str(local_path),
        R2_BUCKET,
        key,
        ExtraArgs={'ContentType': content_type},
        Config=boto3.s3.transfer.TransferConfig(
            multipart_threshold=30*1024*1024,
            multipart_chunksize=10*1024*1024
        )
    )
    return f"{R2_PUBLIC}/{key}"

# --- COVER HANDLING (SOP Skill: Pure JPEG & Clean URL) ---
def ensure_cover():
    cover_key = f"{PREFIX}/cover.jpg"
    if r2_exists(cover_key):
        print(f"[COVER] Cover sudah ada di R2: {R2_PUBLIC}/{cover_key}")
        return f"{R2_PUBLIC}/{cover_key}"

    print(f"[COVER] Mengunduh dan mengonversi cover ke JPEG murni...")
    raw_path = TEMP_DIR / "raw_cover.tmp"
    clean_path = TEMP_DIR / "cover_clean.jpg"

    try:
        r = requests.get(COVER_ORIG_URL, timeout=20)
        raw_path.write_bytes(r.content)

        cmd = [
            'ffmpeg', '-y', '-i', str(raw_path),
            '-update', '1', '-q:v', '2',
            str(clean_path)
        ]
        subprocess.run(cmd, capture_output=True, timeout=30)

        if clean_path.exists():
            r2_upload(clean_path, cover_key, 'image/jpeg')
            clean_path.unlink(missing_ok=True)
        else:
            r2_upload(raw_path, cover_key, 'image/jpeg')

        raw_path.unlink(missing_ok=True)
        print(f"[COVER] Cover berhasil diupload: {R2_PUBLIC}/{cover_key}")
        return f"{R2_PUBLIC}/{cover_key}"
    except Exception as e:
        print(f"[COVER] Gagal proses cover: {e}")
        return f"{R2_PUBLIC}/{cover_key}"

# --- DATABASE MANAGEMENT ---
def get_or_create_drama(cover_url):
    print(f"[DB] Memeriksa drama di KingShort DB...")
    try:
        r = requests.get(f"{API_BASE}/dramas?limit=2000&includeInactive=true", headers=ADMIN_HDR, timeout=20)
        if r.ok:
            for d in r.json().get('dramas', []):
                if d.get('title', '').strip().lower() == TITLE.lower():
                    print(f"  -> Drama sudah ada di DB (ID: {d['id']})")
                    return d['id']
    except Exception as e:
        print(f"  [WARN] Gagal cek DB: {e}")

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
        r = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            new_id = r.json().get('id')
            print(f"  -> Berhasil membuat drama di DB (ID: {new_id})")
            return new_id
        else:
            print(f"  [ERROR] Gagal create drama: {r.status_code} {r.text[:200]}")
    except Exception as e:
        print(f"  [ERROR] DB request exception: {e}")
    return None

def upsert_episode(drama_id, ep_num, url_720, url_540=None):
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
        r = requests.post(f"{API_BASE}/admin/dramas/{drama_id}/episodes", headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            return r.json().get('id')
    except Exception as e:
        print(f"      [WARN] DB upsert ep {ep_num} error: {e}")
    return None

def link_subtitle(ep_id, r2_vtt_url):
    try:
        sub_res = requests.get(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR, timeout=10)
        existing_subs = sub_res.json().get('subtitles', []) if sub_res.ok else []
        has_id = any(s.get('language') in ('id', 'indonesia') for s in existing_subs)
        if not has_id:
            sub_payload = {
                'language': 'id',
                'label': 'Indonesian',
                'url': r2_vtt_url,
                'isDefault': True
            }
            requests.post(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR, json=sub_payload, timeout=10)
    except Exception:
        pass

def activate_drama(drama_id):
    try:
        r = requests.patch(f"{API_BASE}/admin/dramas/{drama_id}", headers=ADMIN_HDR, json={'isActive': True}, timeout=15)
        return r.ok
    except:
        return False

# --- VIDEO ENCODING (Standard SOP: faststart, 720p, 540p) ---
def download_and_encode(video_url, ep_num):
    raw_mp4  = TEMP_DIR / f"raw_{ep_num:03d}.mp4"
    out_720p = TEMP_DIR / f"ep{ep_num:03d}_720p.mp4"
    out_540p = TEMP_DIR / f"ep{ep_num:03d}_540p.mp4"

    # Step 1: Download direct MP4
    cmd_dl = [
        'ffmpeg', '-y',
        '-headers', 'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)\r\nReferer: https://www.dracinema.com/\r\n',
        '-i', video_url,
        '-c', 'copy',
        '-movflags', '+faststart',
        '-loglevel', 'error',
        str(raw_mp4)
    ]
    res_dl = subprocess.run(cmd_dl, timeout=300)
    if res_dl.returncode != 0 or not raw_mp4.exists() or raw_mp4.stat().st_size < 100 * 1024:
        raw_mp4.unlink(missing_ok=True)
        return False, None, None

    # Step 2: Encode 720p (Primary)
    cmd_720 = [
        'ffmpeg', '-y', '-i', str(raw_mp4),
        '-vf', 'scale=720:-2',
        '-c:v', 'libx264', '-crf', '23', '-preset', 'fast',
        '-maxrate', '1500k', '-bufsize', '3000k',
        '-c:a', 'aac', '-b:a', '128k',
        '-movflags', '+faststart',
        '-loglevel', 'error',
        str(out_720p)
    ]
    res_720 = subprocess.run(cmd_720, timeout=300)
    if res_720.returncode != 0 or not out_720p.exists():
        raw_mp4.unlink(missing_ok=True)
        out_720p.unlink(missing_ok=True)
        return False, None, None

    # Step 3: Encode 540p (Fallback) dari 720p
    cmd_540 = [
        'ffmpeg', '-y', '-i', str(out_720p),
        '-vf', 'scale=540:-2',
        '-c:v', 'libx264', '-crf', '26', '-preset', 'fast',
        '-maxrate', '1000k', '-bufsize', '2000k',
        '-c:a', 'aac', '-b:a', '96k',
        '-movflags', '+faststart',
        '-loglevel', 'error',
        str(out_540p)
    ]
    res_540 = subprocess.run(cmd_540, timeout=300)
    raw_mp4.unlink(missing_ok=True)

    if res_540.returncode != 0 or not out_540p.exists():
        out_720p.unlink(missing_ok=True)
        out_540p.unlink(missing_ok=True)
        return False, None, None

    return True, out_720p, out_540p

# --- PIPELINE PROCESS EPISODE ---
def process_episode(drama_id, item):
    ep = item['ep']
    video_url = item['url']
    sub_text = item.get('subtitle')

    k720 = f"{PREFIX}/ep{ep:03d}.mp4"
    k540 = f"{PREFIX}/ep{ep:03d}_540p.mp4"
    kvtt = f"{PREFIX}/ep{ep:03d}_id.vtt"

    # Cek apakah sudah ada di R2
    if r2_exists(k720) and r2_exists(k540):
        print(f"  -> Ep {ep:02d}: Sudah ada di R2. Link DB...", end="", flush=True)
        u720 = f"{R2_PUBLIC}/{k720}"
        u540 = f"{R2_PUBLIC}/{k540}"
        ep_id = upsert_episode(drama_id, ep, u720, u540)
        if ep_id and r2_exists(kvtt):
            link_subtitle(ep_id, f"{R2_PUBLIC}/{kvtt}")
        print(" [OK]")
        return True

    print(f"  -> Ep {ep:02d}: Download & Encode (720p + 540p)...", end="", flush=True)
    ok, f720, f540 = download_and_encode(video_url, ep)
    if not ok:
        print(" [GAGAL ENCODE]")
        return False

    print(" Upload R2...", end="", flush=True)
    u720 = r2_upload(f720, k720)
    u540 = r2_upload(f540, k540)

    f720.unlink(missing_ok=True)
    f540.unlink(missing_ok=True)

    ep_id = upsert_episode(drama_id, ep, u720, u540)

    # Subtitle upload jika ada
    if sub_text and ep_id:
        try:
            vtt_file = TEMP_DIR / f"ep{ep:03d}_id.vtt"
            with open(vtt_file, 'w', encoding='utf-8') as f:
                f.write(sub_text)
            r2_sub = r2_upload(vtt_file, kvtt, content_type='text/vtt')
            link_subtitle(ep_id, r2_sub)
            vtt_file.unlink(missing_ok=True)
            print(" [+VTT]", end="", flush=True)
        except Exception as e:
            print(f" [VTT ERR: {e}]", end="", flush=True)

    print(" [SELESAI]")
    return True

def main():
    print("=" * 65)
    print(f"SEDOT DRAMA: {TITLE}")
    print(f"Target: Cloudflare R2 + KingShort DB")
    print(f"Total: {TOTAL_EPS} Episode")
    print("=" * 65)

    dump_file = Path("D:/temp_scraper/penakluk-kelaparan-mr_122807414.json")
    if not dump_file.exists():
        print(f"[FATAL] File dump {dump_file} tidak ditemukan!")
        sys.exit(1)

    with open(dump_file, 'r', encoding='utf-8') as f:
        episodes_data = json.load(f)

    print(f"[INFO] Berhasil memuat {len(episodes_data)} episode dari file dump.")

    cover_url = ensure_cover()
    drama_id = get_or_create_drama(cover_url)
    if not drama_id:
        print("[FATAL] Gagal membuat atau mendapatkan drama ID!")
        sys.exit(1)

    success_count = 0
    for item in episodes_data:
        if process_episode(drama_id, item):
            success_count += 1
        time.sleep(0.5)

    print("\n" + "=" * 65)
    print(f"[HASIL] Selesai memproses {success_count}/{len(episodes_data)} episode!")

    if success_count >= TOTAL_EPS * 0.9:
        print("[AKTIVASI] Mengaktifkan drama di KingShort DB...")
        if activate_drama(drama_id):
            print("  -> Drama berhasil diaktifkan dan siap ditonton!")
        else:
            print("  -> [WARN] Gagal aktivasi otomatis, silakan aktifkan di Admin.")
    print(f"Cloudflare R2: {R2_PUBLIC}/{PREFIX}/")
    print("=" * 65)

if __name__ == '__main__':
    main()
