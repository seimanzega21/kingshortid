#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sedot Dokter Magang Jenius (39 Episode) - NetShort
- Video: Clean MP4 from NetShort CDN (no baked-in hardsub)
- Subtitle: Official Indonesian WebVTT subtitle from Dracinema API
  -> Uploaded to Cloudflare R2 as .vtt
  -> Linked to KingShort DB under episode subtitles
- Dual resolution: 720p Master H.264 Faststart + 540p Faststart
- Upload to Cloudflare R2: stream.shortlovers.id/dracinema/dokter-magang-jenius/
- Upsert & activate drama + episodes in KingShort DB (api.shortlovers.id)
- Single storage location strictly in D:\\Video Drama\\Facebook\\Dokter Magang Jenius\\
- Temporary files cleaned up immediately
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

TEMP_ROOT   = Path("D:/temp_scraper/dokter_magang")
TEMP_ROOT.mkdir(parents=True, exist_ok=True)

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

# ── SUBTITLE HELPER ──────────────────────────────────────────────────────────
time_re = re.compile(r'(\d{2}:)?(\d{2}:\d{2}[.,]\d{3})\s*-->\s*(\d{2}:)?(\d{2}:\d{2}[.,]\d{3})')

def clean_vtt(text):
    if not text or not text.strip():
        return ""
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    cues = []
    cur_time = None
    cur_text = []
    for line in lines:
        s = line.strip()
        if not s or s.startswith('WEBVTT') or s.startswith('NOTE') or s.startswith('Kind:') or s.startswith('Language:'):
            continue
        m = time_re.search(s)
        if m:
            if cur_time and cur_text:
                cues.append((cur_time, '\n'.join(cur_text)))
            s1 = m.group(1) or '00:'
            s2 = m.group(2).replace(',', '.')
            e1 = m.group(3) or '00:'
            e2 = m.group(4).replace(',', '.')
            cur_time = f"{s1}{s2} --> {e1}{e2}"
            cur_text = []
        elif not s.isdigit():
            clean_s = re.sub(r'line:\d+%.*$', '', s).strip()
            clean_s = re.sub(r'<[^>]+>', '', clean_s)
            if clean_s:
                cur_text.append(clean_s)
    if cur_time and cur_text:
        cues.append((cur_time, '\n'.join(cur_text)))

    out = ['WEBVTT\n']
    for i, (ctime, ctext) in enumerate(cues, 1):
        out.append(f"{i}\n{ctime}\n{ctext}\n")
    return '\n'.join(out).strip() + '\n'

def link_subtitle_to_episode(ep_id, r2_sub_url):
    try:
        sub_res = requests.get(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR, timeout=10)
        existing_subs = sub_res.json().get('subtitles', []) if sub_res.ok else []
        has_id = any(s.get('language') == 'indonesia' for s in existing_subs)
        if not has_id:
            sub_payload = {
                'language': 'indonesia',
                'label': 'Indonesia',
                'url': r2_sub_url,
                'isDefault': True
            }
            requests.post(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR, json=sub_payload, timeout=10)
    except Exception:
        pass

# ── DATABASE HELPERS ─────────────────────────────────────────────────────────
def get_or_create_drama(meta):
    title = meta['title']
    cover_r2_url = f"{R2_PUBLIC}/{meta['prefix']}/cover.webp"

    print(f"\n[DB] Memeriksa & Mendaftarkan Drama '{title}' ke KingShort...")
    try:
        r = requests.get(f"{API_BASE}/dramas?limit=1000&includeInactive=true", headers=ADMIN_HDR, timeout=15)
        if r.ok:
            for d in r.json().get('dramas', []):
                if d.get('title', '').strip().lower() == title.lower():
                    print(f"  -> Drama sudah ada di database (ID: {d['id']})")
                    requests.patch(f"{API_BASE}/dramas/{d['id']}", headers=ADMIN_HDR, json={'isActive': True, 'totalEpisodes': meta['total_eps']})
                    return d['id']
    except Exception as e:
        print(f"  [WARN] Gagal cek drama di DB: {e}")

    payload = {
        'title': title,
        'description': meta.get('desc') or title,
        'cover': cover_r2_url,
        'genres': meta.get('genres', ['Drama']),
        'totalEpisodes': meta['total_eps'],
        'country': meta.get('country', 'China'),
        'language': 'Indonesia',
        'status': 'completed',
        'isActive': True
    }
    try:
        r = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            new_id = r.json().get('id')
            print(f"  -> Berhasil membuat drama di DB (ID: {new_id})")
            requests.patch(f"{API_BASE}/dramas/{new_id}", headers=ADMIN_HDR, json={'isActive': True, 'totalEpisodes': meta['total_eps']})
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

    try:
        r = requests.post(f"{API_BASE}/admin/dramas/{drama_id}/episodes", headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            return r.json().get('id')
    except Exception as e:
        print(f"      [WARN] DB upsert ep {ep_num} error: {e}")
    return None

# ── DOWNLOAD & TRANSCODE ─────────────────────────────────────────────────────
def download_stream(url, out_path):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Origin': 'https://www.dracinema.com',
        'Referer': 'https://www.dracinema.com/'
    }
    for attempt in range(4):
        try:
            with requests.get(url, headers=headers, stream=True, timeout=45) as r:
                r.raise_for_status()
                with open(out_path, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=128 * 1024):
                        if chunk:
                            f.write(chunk)
            if out_path.exists() and out_path.stat().st_size > 50 * 1024:
                return True
        except Exception:
            time.sleep(2)
    return False

def transcode_dual(in_file, out_720, out_540):
    cmd = [
        'ffmpeg', '-y', '-loglevel', 'error',
        '-i', str(in_file),
        '-c:v', 'libx264', '-crf', '24', '-preset', 'veryfast',
        '-c:a', 'copy',
        '-movflags', '+faststart',
        str(out_720),
        '-vf', 'scale=-2:540',
        '-c:v', 'libx264', '-crf', '28', '-preset', 'veryfast',
        '-c:a', 'copy',
        '-movflags', '+faststart',
        str(out_540)
    ]
    res = subprocess.run(cmd, timeout=300)
    return res.returncode == 0 and out_720.exists() and out_540.exists()

def ensure_cover(meta, temp_dir):
    cover_key = f"{meta['prefix']}/cover.webp"
    if r2_exists(cover_key):
        print(f"  -> [R2] Cover already exists: {cover_key}")
        return
    print(f"  -> [R2] Mengunduh dan mengupload cover...")
    try:
        r = requests.get(meta['cover_url'], timeout=15)
        if r.ok:
            tmp_cov = temp_dir / "cover.webp"
            tmp_cov.write_bytes(r.content)
            r2_upload(tmp_cov, cover_key, 'image/webp')
            tmp_cov.unlink(missing_ok=True)
            print("  -> [R2] Cover uploaded successfully!")
    except Exception as e:
        print(f"  -> [WARN] Cover error: {e}")

# ── PROCESS EPISODE ───────────────────────────────────────────────────────────
def process_episode(drama_id, meta, ep_data, temp_dir):
    ep_num = ep_data['ep']
    stream_url = ep_data['url']
    raw_sub = ep_data.get('subtitle')
    prefix = meta['prefix']
    k720 = f"{prefix}/ep{ep_num:03d}.mp4"
    k540 = f"{prefix}/ep{ep_num:03d}_540p.mp4"
    kvtt = f"{prefix}/ep{ep_num:03d}.vtt"

    local_file = meta['local_dir'] / f"ep{ep_num:03d}.mp4"

    # 1. Cek apakah video sudah lengkap di R2
    if r2_exists(k720) and r2_exists(k540) and r2_exists(kvtt):
        u720 = f"{R2_PUBLIC}/{k720}"
        u540 = f"{R2_PUBLIC}/{k540}"
        ep_id = upsert_episode(drama_id, ep_num, u720, u540)
        link_subtitle_to_episode(ep_id, f"{R2_PUBLIC}/{kvtt}")
        if not local_file.exists():
            download_stream(u720, local_file)
        print(f"  -> Ep {ep_num:03d}: [R2 Exists -> Synced to DB & Local]", flush=True)
        return True

    # 2. Upload WebVTT Subtitle ke R2
    if raw_sub:
        vtt_cleaned = clean_vtt(raw_sub)
        vtt_tmp = temp_dir / f"ep{ep_num:03d}.vtt"
        vtt_tmp.write_text(vtt_cleaned, encoding='utf-8')
        r2_upload(vtt_tmp, kvtt, 'text/vtt; charset=utf-8')
        vtt_tmp.unlink(missing_ok=True)

    # 3. Unduh raw stream
    raw_path = temp_dir / f"raw_dokter_{ep_num:03d}.mp4"
    if not download_stream(stream_url, raw_path):
        print(f"  -> Ep {ep_num:03d}: [ERROR] Gagal download raw stream!", flush=True)
        raw_path.unlink(missing_ok=True)
        return False

    # 4. Transcode dual (720p universal + 540p faststart)
    out_720 = temp_dir / f"dokter_ep{ep_num:03d}_720p.mp4"
    out_540 = temp_dir / f"dokter_ep{ep_num:03d}_540p.mp4"
    if not transcode_dual(raw_path, out_720, out_540):
        print(f"  -> Ep {ep_num:03d}: [ERROR] Transcode gagal!", flush=True)
        raw_path.unlink(missing_ok=True)
        out_720.unlink(missing_ok=True)
        out_540.unlink(missing_ok=True)
        return False

    raw_path.unlink(missing_ok=True)

    # 5. Upload ke Cloudflare R2
    u720 = r2_upload(out_720, k720)
    u540 = r2_upload(out_540, k540)

    # 6. Simpan lokal (Single Storage Location)
    try:
        shutil.copy2(out_720, local_file)
    except Exception as e:
        print(f"  -> Ep {ep_num:03d}: [WARN local copy: {e}]", flush=True)

    out_720.unlink(missing_ok=True)
    out_540.unlink(missing_ok=True)

    # 7. Upsert ke Database KingShort & link subtitle
    ep_id = upsert_episode(drama_id, ep_num, u720, u540)
    if ep_id and raw_sub:
        link_subtitle_to_episode(ep_id, f"{R2_PUBLIC}/{kvtt}")

    print(f"  -> Ep {ep_num:03d}: [SELESAI - R2 + Subtitle + Local + DB]", flush=True)
    return True

# ── MAIN PIPELINE ─────────────────────────────────────────────────────────────
def main():
    meta = {
        "title": "Dokter Magang Jenius",
        "slug": "dokter-magang-jenius",
        "movie_key": "dokter-magang-jenius-ns_2115278767174860801",
        "total_eps": 39,
        "dump_file": "D:/temp_scraper/dokter_all_39.json",
        "cover_url": "https://img.mebilu.com/JfE3okalshDIjVspJVsXOGA3Zrq0vqkJkNyzxah1u1GLZL1ofh9ds3ckaeeBrZydecbx08ovaxIL4Q.webp",
        "genres": ["Serigala Berbulu Domba", "Identitas Rahasia", "Menghukum Penjahat", "Drama", "Kedokteran"],
        "desc": "Demi menghindari gugatan 240 juta dolar, ahli bedah elit Vera menyamar sebagai dokter magang UGD termalas. Semua orang bertaruh ia akan gagal, namun sekilas pandangannya justru menyelamatkan nyawa yang luput dari AI. Saat musuh lamanya datang membongkar kedoknya, krisis racun memaksanya memilih tetap sembunyi atau mengungkap jati dirinya.",
        "country": "China",
        "prefix": "dracinema/dokter-magang-jenius",
        "local_dir": Path("D:/Video Drama/Facebook/Dokter Magang Jenius")
    }

    print("\n" + "=" * 60)
    print(f"MEMULAI SEDOT: {meta['title']} ({meta['total_eps']} Episode)")
    print("=" * 60)

    dump_file = Path(meta['dump_file'])
    if not dump_file.exists():
        print(f"[ERROR] Dump file tidak ditemukan: {dump_file}")
        return

    with open(dump_file, 'r', encoding='utf-8') as f:
        episodes = json.load(f)

    temp_dir = TEMP_ROOT
    meta['local_dir'].mkdir(parents=True, exist_ok=True)

    ensure_cover(meta, temp_dir)

    drama_id = get_or_create_drama(meta)
    if not drama_id:
        print(f"[ERROR] Gagal mendapatkan drama ID untuk {meta['title']}")
        return

    success = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(process_episode, drama_id, meta, ep, temp_dir): ep['ep'] for ep in episodes}
        for future in concurrent.futures.as_completed(futures):
            ep_no = futures[future]
            try:
                if future.result():
                    success += 1
            except Exception as e:
                print(f"  -> Ep {ep_no:03d}: Exception {e}")

    print("\n" + "=" * 60)
    print(f"[HASIL] Selesai {meta['title']}: {success}/{meta['total_eps']} Episode berhasil diproses.")
    print(f"  - Cloudflare R2: {R2_PUBLIC}/{meta['prefix']}/")
    print(f"  - Local Storage (Single Location): {meta['local_dir']}")
    print("=" * 60)

if __name__ == '__main__':
    main()
