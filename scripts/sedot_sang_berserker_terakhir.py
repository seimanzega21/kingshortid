#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sedot Sang Berserker Terakhir (Sulih Suara) (55 Episode) - DramaWaveV2
=====================================================================
- Provider: dramawavev2 (Movie ID: DD5MslVITr)
- Audio: Indonesian dubbing (id-ID)
- Subtitle: Indonesian (.srt converted to WebVTT)
- Video: 720p (720x1280) & 540p (540x960) faststart
- Cloudflare R2 Upload (720p, 540p, VTT, Cover)
- Register to KingShort Database (isActive: True, status: completed)
- Single storage location strictly in: D:\\Video Drama\\Facebook\\Sang Berserker Terakhir (Sulih Suara)\\
"""

import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import os
import re
import json
import time
import shutil
import subprocess
import requests
import urllib3
import urllib.parse
import boto3
import concurrent.futures
from pathlib import Path
from botocore.config import Config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ── CONFIGURATION ─────────────────────────────────────────────────────────────
MOVIE_ID    = "DD5MslVITr"
PROVIDER    = "dramawavev2"
LANG        = "in"
TITLE       = "Sang Berserker Terakhir (Sulih Suara)"
FOLDER_NAME = "Sang Berserker Terakhir (Sulih Suara)"
SLUG        = "sang-berserker-terakhir-sulih-suara"
TOTAL_EPS   = 55
R2_PREFIX   = f"dramawavev2/{SLUG}"

API_BASE    = 'https://api.shortlovers.id/api'
ADMIN_KEY   = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR   = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

WEB_HDRS    = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Referer': 'https://vidrama.asia/',
}

# Single Storage Location as strictly mandated by user instructions
LOCAL_DIR   = Path("D:/Video Drama/Facebook") / FOLDER_NAME
TEMP_ROOT   = Path("D:/temp_scraper") / SLUG

LOCAL_DIR.mkdir(parents=True, exist_ok=True)
TEMP_ROOT.mkdir(parents=True, exist_ok=True)

# ── R2 CLIENT ─────────────────────────────────────────────────────────────────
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
    except Exception:
        return False

def r2_upload(local_path, key, content_type='video/mp4'):
    s3.upload_file(
        str(local_path), R2_BUCKET, key,
        ExtraArgs={'ContentType': content_type, 'CacheControl': 'public, max-age=31536000'},
        Config=boto3.s3.transfer.TransferConfig(multipart_threshold=30*1024*1024, multipart_chunksize=10*1024*1024)
    )
    return f"{R2_PUBLIC}/{key}"

# ── SUBTITLE HELPERS ──────────────────────────────────────────────────────────
def srt_to_vtt(srt_text):
    if not srt_text:
        return ""
    if srt_text.strip().startswith("WEBVTT"):
        return srt_text
    lines = srt_text.replace('\r\n', '\n').split('\n')
    vtt_lines = ["WEBVTT\n"]
    timestamp_re = re.compile(r'(\d{2}:\d{2}:\d{2}),(\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}),(\d{3})')
    for line in lines:
        match = timestamp_re.search(line)
        if match:
            new_line = timestamp_re.sub(r'\1.\2 --> \3.\4', line)
            vtt_lines.append(new_line)
        else:
            vtt_lines.append(line)
    return "\n".join(vtt_lines)

# ── DATABASE HELPERS ──────────────────────────────────────────────────────────
def get_or_create_drama():
    print(f"\n[DB] Memeriksa & Mendaftarkan Drama '{TITLE}' ke KingShort...", flush=True)
    cover_r2_url = f"{R2_PUBLIC}/{R2_PREFIX}/cover.webp"

    try:
        r = requests.get(f"{API_BASE}/dramas?limit=1000&includeInactive=true", headers=ADMIN_HDR, timeout=15)
        if r.ok:
            for d in r.json().get('dramas', []):
                t = d.get('title', '').strip().lower()
                if t in [TITLE.lower(), "sang berserker terakhir(sulih suara)", "sang berserker terakhir"]:
                    d_id = d['id']
                    print(f"  -> Drama sudah ada di database (ID: {d_id})", flush=True)
                    requests.patch(f"{API_BASE}/dramas/{d_id}", headers=ADMIN_HDR, json={
                        'isActive': True,
                        'totalEpisodes': TOTAL_EPS,
                        'status': 'completed',
                        'cover': cover_r2_url
                    }, timeout=10)
                    return d_id
    except Exception as e:
        print(f"  [WARN] Cek drama DB error: {e}", flush=True)

    payload = {
        'title': TITLE,
        'description': 'Haldor Ravenbound, sang Berserker Abadi yang sempat dikalahkan dan diperbudak oleh Loki di tahun 1066 M. Namun amarah dan darah prajurit sejatinya tidak pernah padam. Kini ia bangkit kembali mengerahkan seluruh kekuatan mistis Viking untuk membalas dendam, menghadapi para dewa, dan membuktikan dirinya sebagai sang Berserker terakhir yang tak terkalahkan.',
        'cover': cover_r2_url,
        'genres': ['Fantasi', 'Aksi', 'Sulih Suara', 'Drama', 'Balas Dendam'],
        'totalEpisodes': TOTAL_EPS,
        'country': 'China',
        'language': 'Indonesia',
        'status': 'completed',
        'isActive': True
    }
    try:
        r = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            new_id = r.json().get('id')
            print(f"  -> Berhasil membuat drama di DB (ID: {new_id})", flush=True)
            requests.patch(f"{API_BASE}/dramas/{new_id}", headers=ADMIN_HDR, json={'isActive': True, 'totalEpisodes': TOTAL_EPS}, timeout=10)
            return new_id
        else:
            print(f"  [ERROR] Gagal buat drama di DB: {r.status_code} {r.text}", flush=True)
    except Exception as e:
        print(f"  [ERROR] Exception saat membuat drama: {e}", flush=True)
    return None

def upsert_episode(drama_id, ep_num, url_720, url_540=None, duration=0, sub_url=None):
    payload = {
        'episodeNumber': ep_num,
        'title': f'Episode {ep_num}',
        'videoUrl': url_720,
        'isActive': True,
        'duration': duration,
        'isVip': False,
        'coinPrice': 0
    }
    if url_540:
        payload['videoUrl540p'] = url_540

    for attempt in range(1, 4):
        try:
            r = requests.post(f"{API_BASE}/admin/dramas/{drama_id}/episodes", headers=ADMIN_HDR, json=payload, timeout=20)
            if r.ok:
                ep_id = r.json().get('id')
                if ep_id and sub_url:
                    sub_payload = {
                        'language': 'id',
                        'label': 'Bahasa Indonesia',
                        'url': sub_url,
                        'isDefault': True
                    }
                    requests.post(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR, json=sub_payload, timeout=10)
                return ep_id
        except Exception:
            time.sleep(2)
    return None

# ── STREAM DETECTOR ───────────────────────────────────────────────────────────
def detect_streams(raw_url):
    """Detect stream indices for 720p, 540p video and id-ID audio."""
    cmd = [
        'ffprobe', '-v', 'error',
        '-headers', 'Referer: https://mydramawave.com/\r\n',
        '-show_streams', '-of', 'json', raw_url
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        if res.returncode == 0:
            data = json.loads(res.stdout)
            audio_idx = None
            v720_idx = None
            v540_idx = None

            # Find Indonesian audio or default first audio
            for s in data.get('streams', []):
                if s.get('codec_type') == 'audio':
                    if s.get('tags', {}).get('comment') == 'id-ID':
                        audio_idx = s['index']
                        break
            if audio_idx is None:
                for s in data.get('streams', []):
                    if s.get('codec_type') == 'audio':
                        audio_idx = s['index']
                        break

            # Find 720p and 540p video
            for s in data.get('streams', []):
                if s.get('codec_type') == 'video':
                    h = s.get('height', 0)
                    w = s.get('width', 0)
                    if h == 1280 or w == 720:
                        v720_idx = s['index']
                    elif h == 960 or w == 540:
                        v540_idx = s['index']

            return audio_idx, v720_idx, v540_idx
    except Exception as e:
        print(f"      [WARN] detect_streams error: {e}", flush=True)
    return 0, 3, 4

def get_duration(file_path):
    try:
        cmd = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(file_path)]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout.strip()
        return int(round(float(out)))
    except Exception:
        return 0

# ── COVER PROCESSING ──────────────────────────────────────────────────────────
def ensure_cover():
    cover_key = f"{R2_PREFIX}/cover.webp"
    local_cover = LOCAL_DIR / "cover.webp"

    if r2_exists(cover_key) and local_cover.exists():
        print("  -> Cover sudah lengkap di R2 dan lokal.", flush=True)
        return f"{R2_PUBLIC}/{cover_key}"

    cover_upstream = "https://static-v1.mydramawave.com/vt/prod/cover/dbe14d2b-d866-4c51-9e3e-0603c4046ad4.jpg?image_process=quality,85/resize,w_600/format,webp"
    print(f"  -> Mengunduh cover dari {cover_upstream}...", flush=True)
    try:
        r = requests.get(cover_upstream, headers={'User-Agent': 'Mozilla/5.0'}, timeout=20)
        if r.ok:
            temp_cover = TEMP_ROOT / "cover.webp"
            with open(temp_cover, 'wb') as f:
                f.write(r.content)
            # Save local
            shutil.copy2(temp_cover, local_cover)
            # Upload R2
            r2_url = r2_upload(temp_cover, cover_key, 'image/webp')
            temp_cover.unlink(missing_ok=True)
            print("  -> Cover berhasil diunggah ke R2 dan disimpan lokal.", flush=True)
            return r2_url
    except Exception as e:
        print(f"  [ERROR] Cover download/upload failed: {e}", flush=True)
    return None

# ── PROCESS SINGLE EPISODE ───────────────────────────────────────────────────
def process_episode(drama_id, ep_num):
    k720 = f"{R2_PREFIX}/ep{ep_num:03d}.mp4"
    k540 = f"{R2_PREFIX}/ep{ep_num:03d}_540p.mp4"
    ksub = f"{R2_PREFIX}/ep{ep_num:03d}.vtt"

    local_mp4 = LOCAL_DIR / f"ep{ep_num:03d}.mp4"
    local_vtt = LOCAL_DIR / f"ep{ep_num:03d}.vtt"

    # 1. Cek jika sudah lengkap di R2 dan Lokal
    if r2_exists(k720) and r2_exists(k540) and r2_exists(ksub) and local_mp4.exists() and local_vtt.exists():
        u720 = f"{R2_PUBLIC}/{k720}"
        u540 = f"{R2_PUBLIC}/{k540}"
        usub = f"{R2_PUBLIC}/{ksub}"
        dur = get_duration(local_mp4)
        upsert_episode(drama_id, ep_num, u720, u540, dur, usub)
        print(f"  -> Ep {ep_num:02d}/{TOTAL_EPS}: [OK - R2 Cache & Local]", flush=True)
        return True

    print(f"  -> Ep {ep_num:02d}/{TOTAL_EPS}: Memulai pengambilan stream & subtitle...", flush=True)

    # 2. Ambil stream URL dan Subtitle URL dari Vidrama API
    stream_api = f"https://vidrama.asia/api/dramawavev2?action=stream&id={MOVIE_ID}&episode={ep_num}&lang={LANG}"
    stream_url = None
    sub_srt_url = None

    for attempt in range(1, 8):
        try:
            r = requests.get(stream_api, headers=WEB_HDRS, timeout=30)
            if r.ok:
                res_data = r.json()
                if res_data.get('success'):
                    data = res_data.get('data', {})
                    v_proxy = data.get('videoUrl', '')
                    if '?url=' in v_proxy or '&url=' in v_proxy:
                        parsed = urllib.parse.urlparse(v_proxy)
                        qs = urllib.parse.parse_qs(parsed.query)
                        if 'url' in qs:
                            stream_url = qs['url'][0]
                    else:
                        stream_url = v_proxy

                    for s in data.get('subtitles', []):
                        if s.get('language') in ['id-ID', 'id'] or 'indonesia' in s.get('label', '').lower():
                            s_url = s.get('url', '')
                            if '?url=' in s_url or '&url=' in s_url:
                                parsed_s = urllib.parse.urlparse(s_url)
                                qs_s = urllib.parse.parse_qs(parsed_s.query)
                                if 'url' in qs_s:
                                    sub_srt_url = qs_s['url'][0]
                            else:
                                sub_srt_url = s_url
                            break
                    if stream_url:
                        break
        except Exception:
            time.sleep(2)

    if not stream_url:
        print(f"  -> Ep {ep_num:02d}/{TOTAL_EPS}: [GAGAL - Stream URL tidak ditemukan]", flush=True)
        return False

    temp_720 = TEMP_ROOT / f"ep{ep_num:03d}_720p.mp4"
    temp_540 = TEMP_ROOT / f"ep{ep_num:03d}_540p.mp4"
    temp_vtt = TEMP_ROOT / f"ep{ep_num:03d}.vtt"

    # 3. Unduh & Konversi Subtitle
    sub_vtt_content = None
    if sub_srt_url:
        try:
            r_sub = requests.get(sub_srt_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=20)
            if r_sub.ok:
                sub_vtt_content = srt_to_vtt(r_sub.text)
                with open(temp_vtt, 'w', encoding='utf-8') as f:
                    f.write(sub_vtt_content)
                shutil.copy2(temp_vtt, local_vtt)
        except Exception as e:
            print(f"      [WARN] Ep {ep_num:02d} subtitle fetch error: {e}", flush=True)

    # 4. Deteksi Stream Index untuk 720p, 540p, dan Audio id-ID
    audio_idx, v720_idx, v540_idx = detect_streams(stream_url)
    if v720_idx is None: v720_idx = 3
    if v540_idx is None: v540_idx = 4
    if audio_idx is None: audio_idx = 0

    headers_str = 'Referer: https://mydramawave.com/\r\n'

    # 5. Extract 720p via stream copy
    cmd_720 = [
        'ffmpeg', '-y',
        '-headers', headers_str,
        '-i', stream_url,
        '-map', f'0:{v720_idx}', '-map', f'0:{audio_idx}',
        '-c', 'copy',
        '-movflags', '+faststart',
        '-loglevel', 'error',
        str(temp_720)
    ]
    res_720 = subprocess.run(cmd_720, timeout=180)
    if res_720.returncode != 0 or not temp_720.exists() or temp_720.stat().st_size < 100*1024:
        # Fallback transcode if direct copy fails
        cmd_fb = [
            'ffmpeg', '-y',
            '-headers', headers_str,
            '-i', stream_url,
            '-map', '0:v:0', '-map', f'0:{audio_idx}',
            '-vf', 'scale=720:-2',
            '-c:v', 'libx264', '-crf', '24', '-preset', 'fast',
            '-c:a', 'aac', '-b:a', '128k',
            '-movflags', '+faststart',
            '-loglevel', 'error',
            str(temp_720)
        ]
        res_fb = subprocess.run(cmd_fb, timeout=300)
        if res_fb.returncode != 0 or not temp_720.exists():
            print(f"  -> Ep {ep_num:02d}/{TOTAL_EPS}: [GAGAL 720P]", flush=True)
            return False

    # 6. Extract 540p via stream copy (atau transcode dari 720p)
    cmd_540 = [
        'ffmpeg', '-y',
        '-headers', headers_str,
        '-i', stream_url,
        '-map', f'0:{v540_idx}', '-map', f'0:{audio_idx}',
        '-c', 'copy',
        '-movflags', '+faststart',
        '-loglevel', 'error',
        str(temp_540)
    ]
    res_540 = subprocess.run(cmd_540, timeout=180)
    if res_540.returncode != 0 or not temp_540.exists() or temp_540.stat().st_size < 50*1024:
        # Scale down from 720p
        cmd_540_scale = [
            'ffmpeg', '-y',
            '-i', str(temp_720),
            '-vf', 'scale=540:-2',
            '-c:v', 'libx264', '-crf', '26', '-preset', 'fast',
            '-c:a', 'copy',
            '-movflags', '+faststart',
            '-loglevel', 'error',
            str(temp_540)
        ]
        subprocess.run(cmd_540_scale, timeout=180)

    # 7. Simpan file 720p ke single local location
    try:
        shutil.copy2(temp_720, local_mp4)
    except Exception as e:
        print(f"      [WARN] Ep {ep_num:02d} local copy error: {e}", flush=True)

    # 8. Upload ke Cloudflare R2
    u720 = r2_upload(temp_720, k720)
    u540 = r2_upload(temp_540, k540) if temp_540.exists() else None
    usub = None
    if temp_vtt.exists():
        usub = r2_upload(temp_vtt, ksub, 'text/vtt')

    # 9. Get duration
    duration = get_duration(temp_720)

    # 10. Upsert ke KingShort Database
    upsert_episode(drama_id, ep_num, u720, u540, duration, usub)

    # 11. Cleanup temp
    temp_720.unlink(missing_ok=True)
    temp_540.unlink(missing_ok=True)
    temp_vtt.unlink(missing_ok=True)

    print(f"  -> Ep {ep_num:02d}/{TOTAL_EPS}: [SELESAI - 720p & 540p R2 + Local + DB]", flush=True)
    return True

# ── MAIN PIPELINE ─────────────────────────────────────────────────────────────
def main():
    print("=" * 65, flush=True)
    print(f"MEMULAI PIPELINE SEDOT DRAMAWAVE 2: {TITLE}", flush=True)
    print(f"Target Lokal: {LOCAL_DIR}", flush=True)
    print(f"Target R2   : {R2_PREFIX}/", flush=True)
    print(f"Total Eps   : {TOTAL_EPS}", flush=True)
    print("=" * 65, flush=True)

    # 1. Pastikan cover terunduh & terunggah
    ensure_cover()

    # 2. Pastikan drama terdaftar di DB
    drama_id = get_or_create_drama()
    if not drama_id:
        print("[ERROR] Gagal mendapatkan ID drama di KingShort DB. Abort.", flush=True)
        return

    # 3. Jalankan pemrosesan episode secara concurrent (2 workers optimal)
    start_time = time.time()
    success_count = 0
    episodes = list(range(1, TOTAL_EPS + 1))

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futures = {executor.submit(process_episode, drama_id, ep): ep for ep in episodes}
        for future in concurrent.futures.as_completed(futures):
            ep_num = futures[future]
            try:
                if future.result():
                    success_count += 1
            except Exception as e:
                print(f"  [ERROR] Ep {ep_num:02d} error: {e}", flush=True)

    elapsed = time.time() - start_time
    print("\n" + "=" * 65, flush=True)
    print(f"SEDOT SELESAI dalam {elapsed/60:.2f} menit!", flush=True)
    print(f"Hasil: {success_count}/{TOTAL_EPS} episode berhasil diproses.", flush=True)
    print(f"Lokasi Video Lokal: {LOCAL_DIR}", flush=True)
    print("=" * 65, flush=True)

if __name__ == "__main__":
    main()
