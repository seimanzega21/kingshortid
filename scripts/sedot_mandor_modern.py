#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sedot Mandor Modern Bangun Kerajaan - Provider pd_ (PineDrama / Playlet)
- Direct MP4 stream dari TikTok CDN
- Dual transcode: 720p H.264 faststart + 540p faststart
- Official hardsub sudah menyatu di video (tanpa softsub VTT)
- Upload ke Cloudflare R2: stream.shortlovers.id/dracinema/mandor-modern-bangun-kerajaan/
- Single storage location: D:\\Video Drama\\Facebook\\Mandor Modern Bangun Kerajaan\\
- Registrasi ke KingShort Database (api.shortlovers.id)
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

TEMP_ROOT   = Path("D:/temp_scraper/mandor_modern")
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
        'genres': meta.get('genres', ['Drama', 'Perjalanan Waktu']),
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
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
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
        except Exception as e:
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
        print(f"  -> [R2] Cover sudah ada di R2.")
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
    prefix = meta['prefix']
    k720 = f"{prefix}/ep{ep_num:03d}.mp4"
    k540 = f"{prefix}/ep{ep_num:03d}_540p.mp4"

    local_file = meta['local_dir'] / f"ep{ep_num:03d}.mp4"

    # 1. Cek apakah video sudah lengkap di R2
    if r2_exists(k720) and r2_exists(k540):
        u720 = f"{R2_PUBLIC}/{k720}"
        u540 = f"{R2_PUBLIC}/{k540}"
        upsert_episode(drama_id, ep_num, u720, u540)
        if not local_file.exists():
            download_stream(u720, local_file)
        print(f"  -> Ep {ep_num:02d}: [R2 Exists -> Synced to DB & Local]", flush=True)
        return True

    # 2. Unduh raw stream
    raw_path = temp_dir / f"raw_{ep_num:03d}.mp4"
    print(f"  -> Ep {ep_num:02d}: Mengunduh raw MP4...", flush=True)
    if not download_stream(stream_url, raw_path):
        print(f"  -> Ep {ep_num:02d}: [ERROR] Gagal download raw stream!", flush=True)
        raw_path.unlink(missing_ok=True)
        return False

    # 3. Transcode dual (720p universal + 540p faststart)
    out_720 = temp_dir / f"ep{ep_num:03d}_720p.mp4"
    out_540 = temp_dir / f"ep{ep_num:03d}_540p.mp4"
    print(f"  -> Ep {ep_num:02d}: Transcoding dual 720p/540p faststart...", flush=True)
    if not transcode_dual(raw_path, out_720, out_540):
        print(f"  -> Ep {ep_num:02d}: [ERROR] Transcode gagal!", flush=True)
        raw_path.unlink(missing_ok=True)
        out_720.unlink(missing_ok=True)
        out_540.unlink(missing_ok=True)
        return False

    raw_path.unlink(missing_ok=True)

    # 4. Upload ke Cloudflare R2
    u720 = r2_upload(out_720, k720)
    u540 = r2_upload(out_540, k540)

    # 5. Simpan lokal (Single Storage Location)
    try:
        shutil.copy2(out_720, local_file)
    except Exception as e:
        print(f"  -> Ep {ep_num:02d}: [WARN local copy: {e}]", flush=True)

    out_720.unlink(missing_ok=True)
    out_540.unlink(missing_ok=True)

    # 6. Upsert ke Database KingShort
    upsert_episode(drama_id, ep_num, u720, u540)
    print(f"  -> Ep {ep_num:02d}: [SELESAI - R2 + Local + DB]", flush=True)
    return True

# ── MAIN DRIVER ──────────────────────────────────────────────────────────────
def main():
    meta = {
        "title": "Mandor modern bangun kerajaan",
        "slug": "mandor-modern-bangun-kerajaan",
        "movie_key": "mandor-modern-bangun-kerajaan-pd_7653822751258022919",
        "total_eps": 56,
        "cover_url": "https://img.mebilu.com/iIWiC2ZHhJbMhcYYSkDNwpiyc6B-VpLgd-a6aybpZES7_AbRbL_GqNebsZrec_zyiS43yNwe3a47ig.webp",
        "genres": ["Drama", "Perjalanan Waktu", "Dari nol jadi pahlawan"],
        "desc": "Jiwa sepasang manusia modern, Darmawan Li dan Anya Wijaya, jatuh ke zaman kuno dan merasuki tubuh sepasang suami istri di sebuah gubuk jerami. Bersama mereka, ikut mendarat pula sebuah ekskavator modern. Sejak saat itu, mereka mengandalkan mesin unik ini untuk membangun dan berkembang, mengubah kota. Pada akhirnya, mereka berhasil membangun ibu kota Dinasti Yong yang modern.",
        "country": "China",
        "prefix": "dracinema/mandor-modern-bangun-kerajaan",
        "local_dir": Path("D:/Video Drama/Facebook/Mandor Modern Bangun Kerajaan")
    }

    episodes = [
        {"ep": 1, "url": "https://v58e.tiktokcdn.com/video/tos/alisg/tos-alisg-ve-c7a081-sg/osCXz5G7AcuetX1kC2ffoUzIgcBLQGVbDIBkEq/?a=1340&bti=PDQ1NWYwLTE6&&bt=599&ft=arFfCq4fmIbPD124txkI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=ODo5N2Q7NWc0Nzs0OWg4NEBpM287dWo5cmhxZGYzODk7NEAxYjMuMWMzX2AxLWIvNWE1YSM0b3JiMmRjXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=20261103200428F3B171C57961D06443DA&VExpiration=1793794031&VSignature=7sxFPdTzQEo2isy1J3gpAg&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 2, "url": "https://v45e-eu.tiktokcdn.com/17f3f46e20346e878e84e7c63275ecdb/6aeb205a/video/tos/alisg/tos-alisg-ve-c7a081-sg/osCcrzQ0IiRNHhIALd1BBBiAQEwEqQhfwZQi6s/?a=1340&bti=PDQ1NWYwLTE6&&bt=578&ft=arFfCq4fmIbPD12RVxkI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=NTQzNGg8ZTk1ZWg7aWk6ZUBpM2tvNG05cmhxZGYzODk7NEAzLy41Li4tNTQxXjItMTM0YSNuLS41MmRjXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=20261103200657461BCFECAED0D755FCB4&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 3, "url": "https://v45e-eu.tiktokcdn.com/8ab19a3fdb683da69a2067f93a709b78/6aeb21a6/video/tos/alisg/tos-alisg-ve-c7a081-sg/o4yBkTgIE5DygUNFX0BEeqdWzTPBZDgcQJh9fj/?a=1340&bti=PDQ1NWYwLTE6&&bt=577&ft=arFfCq4fmIbPD12wGxkI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=ZTczNDlkZDw0aTQ0OTg1N0BpM3g6cnM5cmhxZGYzODk7NEBjMy0yLzQ2NjIxL2IxYjBeYSNtMGVnMmRjXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=202611032012123EAADBACE74A3DFE0B60&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 4, "url": "https://v45e-eu.tiktokcdn.com/ab20dbe2f22f349345f10200c61f0a82/6aeb218c/video/tos/alisg/tos-alisg-ve-c7a081-sg/oEEWBgUDqB7z8ejFEQdXoyQPDBTCfgHgEZIBE3/?a=1340&bti=PDQ1NWYwLTE6&&bt=636&ft=arFfCq4fmIbPD126GxkI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=OmZlZDllZDtlZTc2NTg7OUBpM3g6cnM5cmdxZGYzODk7NEAvMDEzYl4yXzQxNDMvLi02YSMuMGVnMmRzXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=202611032012193F8183C9231F0D85B4B9&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 5, "url": "https://v19e.tiktokcdn.com/9304637b4354709dad8a289859f25a49/6aeb2076/video/tos/alisg/tos-alisg-ve-c7a081-sg/ooBiLYijGA4F21BMiV5oNdau3gCQLE8PII2R9/?a=1340&bti=PDQ1NWYwLTE6&&bt=689&ft=arFfCq4fmIbPD12xVxkI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=OjM7ZTQ0aWY5Z2k2OWQ6NUBpM2Vrd3A5cmhxZGYzODk7NEA0MTReM18wNTMxMTNjL2NhYSNlL3NyMmQ0Xy1hLS1kMDFzcw%3D%3D&vvpl=1&l=202611032007040828CA81A709FA9BE557&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 6, "url": "https://v19e.tiktokcdn.com/47b7004a3bffcf299a5bf1c397e5461e/6aeb2879/video/tos/alisg/tos-alisg-ve-c7a081-sg/ooD9s2IgU2yFbEXdG9Z5egftoWDEBBJEiQhqjB/?a=1340&bti=PDQ1NWYwLTE6&&bt=671&ft=arFfCq4fmIbPD125i2kI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=ODc0NDk4OjM6ZjU4ZWU5M0BpanNwdXg5cmdxZGYzODk7NEA2YS9jMF8uXjAxYWIvNTUuYSNhMmNlMmRrXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=202611032041409F2E50A85822EE99962B&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 7, "url": "https://v19e.tiktokcdn.com/43bec55a720b3c611b4cf7138c5fa983/6aeb29f1/video/tos/alisg/tos-alisg-ve-c7a081-sg/oM1dgQFE16AyywWBA2iiwrBbBQZsHluEIZfGqL/?a=1340&bti=PDQ1NWYwLTE6&&bt=546&ft=arFfCq4fmIbPD12dX2kI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=PDxoOzg4N2Y5OGllOjY0PEBpM2pyd3A5cmdxZGYzODk7NEBhYzRhYTEuXjYxNl81My5eYSMvYV5gMmRzXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=202611032048269792EDAF5B9D090730AA&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 8, "url": "https://v19e.tiktokcdn.com/d5a62612f35c6c9b1bb82b11f4fd6630/6aeb2a22/video/tos/alisg/tos-alisg-ve-c7a081-sg/o0f1SbsiBBBQWBoiRdircImiA3JWEwA4LdQq4Z/?a=1340&bti=PDQ1NWYwLTE6&&bt=592&ft=arFfCq4fmIbPD12SX2kI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=ZDNnN2U3aTllZmg3Ozo5NUBpandzOHI5cmhxZGYzODk7NEAyLjQtMWFiXjUxNjFeX15jYSNvamZwMmRjXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=20261103204830F6D0E6A2D0C5AF998F87&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 9, "url": "https://v45e-eu.tiktokcdn.com/e54d6a70777ae198ab6cbf494fa8f963/6aeb29fc/video/tos/alisg/tos-alisg-ve-c7a081-sg/oQDi5EpQWEdg4FrDuUdfSeThmrHYBZgiBqIXyB/?a=1340&bti=PDQ1NWYwLTE6&&bt=710&ft=arFfCq4fmIbPD12JX2kI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=Mzo0Ojw0OGRnZzM1ZWk2ZkBpM2h0bm45cmhxZGYzODk7NEBiLS5fXjVhXmMxYDIxXi9gYSNga19sMmQ0Xy1hLS1kMDFzcw%3D%3D&vvpl=1&l=2026110320483255DB897866167F3FE551&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 10, "url": "https://v16m.tiktokcdn.com/a3108bc194b7a315a39989242481d336/6aeb286b/video/tos/alisg/tos-alisg-ve-c7a081-sg/ocLwQfndDBOqFntD2BEdXcIggBUE6aegjYZRWy/?a=845221&bti=PDQ1NWYwLTE6&&bt=1344&ft=EdfEXKZlg02Q12NvUtvgzIxRdw_a-Q_45SY&mime_type=video_mp4&rc=ZWlpaDNmN2k5O2g7ZTY1OkBpMzp1bWs5cmdxZGYzODk7NEA0XmI1LTE0XmExLi4yXi5hYSNhcWpyMmRrXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=202611032042127EE4F2B00F990D0AD651&btag=e00090000&sp_exp=hash_v0&shp=d05b14bd&shcp=-"},
        {"ep": 11, "url": "https://v45e-eu.tiktokcdn.com/525ce51cac376fe2b84bd1cce67562e2/6aeb2859/video/tos/alisg/tos-alisg-ve-c7a081-sg/o8vrDGeGoQ6qzfVGQ62KkAUuCCfkHIuLLgJDIB/?a=1340&bti=PDQ1NWYwLTE6&&bt=551&ft=arFfCq4fmIbPD12Bi2kI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=aTQ0N2c3Mzo1NzU3NTo7OkBpamQ5NXg5cmpxZGYzODk7NEAzL2MwMDE2XmExMC9jLjQ1YSMvc2pmMmRjXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=202611032041575D08CADD78D884A5912E&btag=e00090000&shp=d05b14bd&shcp=-"},
        {"ep": 12, "url": "https://v45e-eu.tiktokcdn.com/e3982acbf09adf356a0c7dd02bc8c3f8/6aeb2874/video/tos/alisg/tos-alisg-ve-c7a081-sg/ooAQfAmLBD6g5UyCIiFMgXIEZyyCgqCfDKBqmX/?a=1340&bti=PDQ1NWYwLTE6&&bt=598&ft=arFfCq4fmIbPD12Pi2kI3wU5vq8OMeF~O5&mime_type=video_mp4&rc=aDRkODc1NDk4OGY7OGY3ZkBpam1tNHM5cmpxZGYzODk7NEA0MmJgYjBjXzAxMjVeNWJgYSM1ZmMtMmRrXy1hLS1kMDFzcw%3D%3D&vvpl=1&l=20261103204220A2D9C20F3A3986DF63DC&btag=e00090000&shp=d05b14bd&shcp=-"}
    ]

    print("=" * 60)
    print(f"MEMULAI PROSES: {meta['title']} ({len(episodes)} dari {meta['total_eps']} Episode Tersedia)")
    print("=" * 60)

    meta['local_dir'].mkdir(parents=True, exist_ok=True)
    temp_dir = TEMP_ROOT
    ensure_cover(meta, temp_dir)

    drama_id = get_or_create_drama(meta)
    if not drama_id:
        print("[ERROR] Gagal mendapatkan drama ID!")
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
                print(f"  -> Ep {ep_no:02d}: Exception {e}")

    print("\n" + "=" * 60)
    print(f"[HASIL] Selesai: {success}/{len(episodes)} Episode berhasil diproses.")
    print(f"  - Cloudflare R2: {R2_PUBLIC}/{meta['prefix']}/")
    print(f"  - Local Storage (Single Location): {meta['local_dir']}")
    print("=" * 60)

if __name__ == '__main__':
    main()
