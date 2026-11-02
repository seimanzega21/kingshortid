#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Master Queue Automated Scraper (6 Dramas Batch):
1. Aku Bisa Memanggil Arwah (87 Episode) - Melolo AES-CTR (Local + R2)
2. Cinta Tersembunyi Dewa Laut (40 Episode) - ReelShort (R2 Only - Hardsub Indo)
3. Ratu Es Turun Timbangan (43 Episode) - NetShort (R2 Only - WebVTT Sub Indo)
4. Manusia yang Kunikahi Buat Surga Tunduk(Sulih Suara) (50 Episode) - DramaWave (R2 Only - Dubbing id-ID + WebVTT)
5. Suami Jenius Tahun 1995 (37 Episode) - NetShort (R2 Only - WebVTT Sub Indo)
6. (Sulih Suara) Jaket Lusuh, Isinya Miliarder (35 Episode) - NetShort (R2 Only - Hardsub Indo)

Features:
- Dual transcode: Master faststart + 540p faststart.
- Subtitle extraction, sanitization (clean WebVTT) and DB registration for softsub titles.
- Memory constraint handling: Immediate temp cleanup per episode.
- User constraint: Dramas 2-6 stored in R2 directly without consuming local D:\ space.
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

TEMP_ROOT   = Path("D:/temp_scraper")
TEMP_ROOT.mkdir(parents=True, exist_ok=True)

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

# ── DOWNLOAD & TRANSCODE ─────────────────────────────────────────────────────
def download_file(url, out_path, headers=None):
    hdrs = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Referer': 'https://www.dracinema.com/'
    }
    if headers:
        hdrs.update(headers)

    for attempt in range(4):
        try:
            with requests.get(url, headers=hdrs, stream=True, timeout=40) as r:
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

def decrypt_melolo(raw_path, dec_path, hex_key):
    cmd = ['node', str(DECRYPT_TOOL), str(raw_path), str(dec_path), hex_key]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return res.returncode == 0 and dec_path.exists() and dec_path.stat().st_size > 50 * 1024

def download_m3u8(url, out_path, headers=None, map_audio=False):
    cmd = ['ffmpeg', '-y']
    if headers:
        h_str = "\r\n".join([f"{k}: {v}" for k, v in headers.items()]) + "\r\n"
        cmd.extend(['-headers', h_str])
    cmd.extend(['-i', url])
    if map_audio:
        cmd.extend(['-map', '0:v:0', '-map', '0:a:0'])
    cmd.extend(['-c', 'copy', '-movflags', '+faststart', '-loglevel', 'error', str(out_path)])

    for attempt in range(4):
        res = subprocess.run(cmd, timeout=300)
        if res.returncode == 0 and out_path.exists() and out_path.stat().st_size > 100 * 1024:
            return True
        time.sleep(2)
    return False

def transcode_540p(in_file, out_file):
    cmd = [
        'ffmpeg', '-y', '-loglevel', 'error',
        '-i', str(in_file),
        '-vf', 'scale=-2:540',
        '-c:v', 'libx264', '-crf', '28', '-preset', 'veryfast',
        '-c:a', 'aac', '-b:a', '96k',
        '-movflags', '+faststart',
        str(out_file)
    ]
    res = subprocess.run(cmd, timeout=300)
    return res.returncode == 0 and out_file.exists() and out_file.stat().st_size > 50 * 1024

def transcode_dual_melolo(in_file, out_720, out_540):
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
        print(f"  -> [R2] Cover already exists.")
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
    prefix = meta['prefix']
    k720 = f"{prefix}/ep{ep_num:03d}.mp4"
    k540 = f"{prefix}/ep{ep_num:03d}_540p.mp4"
    kvtt = f"{prefix}/ep{ep_num:03d}.vtt"

    has_sub = meta.get('has_sub', False)
    save_local = meta.get('save_local', False)
    local_file = meta['local_dir'] / f"ep{ep_num:03d}.mp4" if save_local else None

    # 1. Cek apakah video sudah lengkap di R2
    if r2_exists(k720) and r2_exists(k540) and (not has_sub or r2_exists(kvtt)):
        u720 = f"{R2_PUBLIC}/{k720}"
        u540 = f"{R2_PUBLIC}/{k540}"
        ep_id = upsert_episode(drama_id, ep_num, u720, u540)
        if has_sub:
            link_subtitle_to_episode(ep_id, f"{R2_PUBLIC}/{kvtt}")
        if save_local and not local_file.exists():
            try: s3.download_file(R2_BUCKET, k720, str(local_file))
            except Exception: pass
        print(f"  -> Ep {ep_num:02d}: [OK - R2 Cache]")
        return True

    video_url = ep_data.get('url')
    if not video_url:
        print(f"  -> Ep {ep_num:02d}: [GAGAL - Tidak ada URL video]")
        return False

    raw_mp4 = temp_dir / f"raw_{ep_num:03d}.mp4"
    dec_mp4 = temp_dir / f"dec_{ep_num:03d}.mp4"
    out_720 = temp_dir / f"out720_{ep_num:03d}.mp4"
    out_540 = temp_dir / f"out540_{ep_num:03d}.mp4"
    tmp_vtt = temp_dir / f"sub_{ep_num:03d}.vtt"

    dtype = meta['type']

    # 2. Download and decode based on provider
    if dtype == 'melolo':
        hex_key = ep_data.get('key')
        if not download_file(video_url, raw_mp4):
            print(f"  -> Ep {ep_num:02d}: [GAGAL UNDUH RAW MELOLO]")
            raw_mp4.unlink(missing_ok=True)
            return False

        if hex_key:
            if not decrypt_melolo(raw_mp4, dec_mp4, hex_key):
                print(f"  -> Ep {ep_num:02d}: [GAGAL DEKRIPSI MELOLO]")
                raw_mp4.unlink(missing_ok=True)
                dec_mp4.unlink(missing_ok=True)
                return False
            raw_mp4.unlink(missing_ok=True)
            target_in = dec_mp4
        else:
            target_in = raw_mp4

        if not transcode_dual_melolo(target_in, out_720, out_540):
            print(f"  -> Ep {ep_num:02d}: [GAGAL TRANSCODE DUAL MELOLO]")
            target_in.unlink(missing_ok=True)
            out_720.unlink(missing_ok=True)
            out_540.unlink(missing_ok=True)
            return False
        target_in.unlink(missing_ok=True)

    elif dtype == 'rs':
        if not download_m3u8(video_url, out_720, headers={'Referer': 'https://www.dracinema.com/'}):
            print(f"  -> Ep {ep_num:02d}: [GAGAL UNDUH M3U8 REELSHORT]")
            out_720.unlink(missing_ok=True)
            return False
        if not transcode_540p(out_720, out_540):
            print(f"  -> Ep {ep_num:02d}: [GAGAL TRANSCODE 540P]")
            out_720.unlink(missing_ok=True)
            out_540.unlink(missing_ok=True)
            return False

    elif dtype == 'dw':
        if not download_m3u8(video_url, out_720, headers={'Referer': 'https://mydramawave.com/'}, map_audio=True):
            print(f"  -> Ep {ep_num:02d}: [GAGAL UNDUH M3U8 DRAMAWAVE]")
            out_720.unlink(missing_ok=True)
            return False
        if not transcode_540p(out_720, out_540):
            print(f"  -> Ep {ep_num:02d}: [GAGAL TRANSCODE 540P]")
            out_720.unlink(missing_ok=True)
            out_540.unlink(missing_ok=True)
            return False

    elif dtype == 'ns':
        if not download_file(video_url, raw_mp4):
            print(f"  -> Ep {ep_num:02d}: [GAGAL UNDUH MP4 NETSHORT]")
            raw_mp4.unlink(missing_ok=True)
            return False
        # Remux to faststart
        cmd_remux = ['ffmpeg', '-y', '-loglevel', 'error', '-i', str(raw_mp4), '-c', 'copy', '-movflags', '+faststart', str(out_720)]
        res_remux = subprocess.run(cmd_remux, timeout=120)
        if res_remux.returncode != 0:
            print(f"  -> Ep {ep_num:02d}: [GAGAL REMUX FASTSTART]")
            raw_mp4.unlink(missing_ok=True)
            out_720.unlink(missing_ok=True)
            return False
        if not transcode_540p(raw_mp4, out_540):
            print(f"  -> Ep {ep_num:02d}: [GAGAL TRANSCODE 540P]")
            raw_mp4.unlink(missing_ok=True)
            out_720.unlink(missing_ok=True)
            out_540.unlink(missing_ok=True)
            return False
        raw_mp4.unlink(missing_ok=True)

    # 3. Handle Subtitle if applicable
    vtt_uploaded = False
    if has_sub:
        sub_link = ep_data.get('sub_url') or ep_data.get('sub') or ep_data.get('cdn')
        if sub_link:
            try:
                r_sub = requests.get(sub_link, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
                if r_sub.ok and len(r_sub.text) > 30:
                    vtt_text = clean_vtt(r_sub.text)
                    if len(vtt_text) > 30:
                        tmp_vtt.write_text(vtt_text, encoding='utf-8')
                        s3.upload_file(str(tmp_vtt), R2_BUCKET, kvtt, ExtraArgs={'ContentType': 'text/vtt'})
                        tmp_vtt.unlink(missing_ok=True)
                        vtt_uploaded = True
            except Exception:
                pass

    # 4. Upload R2
    u720 = r2_upload(out_720, k720)
    u540 = r2_upload(out_540, k540)

    # 5. Save local copy only if save_local is True
    if save_local and local_file:
        try:
            shutil.copy2(out_720, local_file)
        except Exception as e:
            print(f"  -> Ep {ep_num:02d}: [WARN local copy: {e}]")

    out_720.unlink(missing_ok=True)
    out_540.unlink(missing_ok=True)

    # 6. Upsert DB
    ep_id = upsert_episode(drama_id, ep_num, u720, u540)
    if ep_id and vtt_uploaded:
        link_subtitle_to_episode(ep_id, f"{R2_PUBLIC}/{kvtt}")

    tag_sub = " + Sub VTT" if vtt_uploaded else ""
    tag_local = " + Local" if save_local else " (R2 Only)"
    print(f"  -> Ep {ep_num:02d}: [SELESAI - R2{tag_sub}{tag_local} + DB]")
    return True

# ── PROCESS DRAMA ────────────────────────────────────────────────────────────
def process_drama(meta):
    title = meta['title']
    total_eps = meta['total_eps']
    print("\n" + "=" * 65)
    print(f"MEMULAI SEDOT: {title} ({total_eps} Episode)")
    print(f"Provider Type: {meta['type'].upper()} | Save Local: {meta.get('save_local', False)} | Subtitle: {meta.get('has_sub', False)}")
    print("=" * 65)

    dump_file = Path(meta['dump_file'])
    if not dump_file.exists():
        print(f"[ERROR] Dump file tidak ditemukan: {dump_file}")
        return

    with open(dump_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        episodes = data.get('items', [])

    temp_dir = TEMP_ROOT / meta['slug']
    temp_dir.mkdir(parents=True, exist_ok=True)
    if meta.get('save_local'):
        meta['local_dir'].mkdir(parents=True, exist_ok=True)

    ensure_cover(meta, temp_dir)

    drama_id = get_or_create_drama(meta)
    if not drama_id:
        print(f"[ERROR] Gagal mendapatkan ID drama DB untuk {title}.")
        return

    success = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futures = {executor.submit(process_episode, drama_id, meta, ep_data, temp_dir): ep_data['ep'] for ep_data in episodes}
        for future in concurrent.futures.as_completed(futures):
            ep_no = futures[future]
            try:
                if future.result():
                    success += 1
            except Exception as e:
                print(f"  -> Ep {ep_no:02d} exception: {e}")

    # Retry jika ada episode terlewat (berdasarkan R2)
    missing = [e for e in range(1, total_eps + 1) if not r2_exists(f"{meta['prefix']}/ep{e:03d}.mp4")]
    if missing:
        print(f"\n[RETRY] Memproses episode yang belum lengkap di R2: {missing}...")
        ep_dict = {x['ep']: x for x in episodes}
        for ep in missing:
            if ep in ep_dict and process_episode(drama_id, meta, ep_dict[ep], temp_dir):
                success += 1

    # Final patch to ensure totalEpisodes and isActive are set
    requests.patch(f"{API_BASE}/dramas/{drama_id}", headers=ADMIN_HDR, json={'isActive': True, 'totalEpisodes': total_eps})

    print("\n" + "=" * 65)
    print(f"[HASIL] Selesai {title}: {success}/{total_eps} episode.")
    print(f"  - Cloudflare R2: {R2_PUBLIC}/{meta['prefix']}/")
    if meta.get('save_local'):
        print(f"  - Local Storage: {meta['local_dir']}")
    else:
        print(f"  - Local Storage: Gak disimpan di D (Cukup R2 saja sesuai permintaan)")
    print("=" * 65)

# ── MAIN PIPELINE ────────────────────────────────────────────────────────────
def main():
    dramas = [
        {
            "title": "Aku Bisa Memanggil Arwah",
            "slug": "aku-bisa-memanggil-arwah",
            "movie_key": "aku-bisa-memanggil-arwah-ml_7649690860719721477",
            "type": "melolo",
            "total_eps": 87,
            "dump_file": "D:/temp_scraper/arwah_dump.json",
            "cover_url": "https://img.mebilu.com/gqKReeST-NP54Dh8HXcQ9ONUkYEROebO44uY18bsnIcaPF12tEbk2QdFG_vvGOItQkYTWAPDeEPo4w.webp",
            "genres": ["Royalti", "Serangan balik", "Aksi", "Fantasi"],
            "desc": "Putra Mahkota Arya yang terobsesi permainan papan tiba-tiba terbangun dan menemukan kekuatan luar biasa untuk memanggil arwah leluhur legendaris. Dengan kekuatan magis ini, ia membongkar konspirasi kerajaan dan membalas dendam kepada para pengkhianat!",
            "country": "China",
            "has_sub": False, # Audio sulih suara dubbing Indonesia
            "save_local": True, # Dari request sebelumnya
            "prefix": "dracinema/aku-bisa-memanggil-arwah",
            "local_dir": Path("D:/Video Drama/Facebook/Aku Bisa Memanggil Arwah")
        },
        {
            "title": "Cinta Tersembunyi Dewa Laut",
            "slug": "cinta-tersembunyi-dewa-laut",
            "movie_key": "cinta-tersembunyi-dewa-laut-rs_6ad1ede5e9b5e18da500e0bb",
            "type": "rs",
            "total_eps": 40,
            "dump_file": "D:/temp_scraper/cinta_dump.json",
            "cover_url": "https://img.mebilu.com/QmxLp6zr0oFm9MKGvgrRVCmLAcaR497BvxOp_p7M3V0__20VyOHKKoFi9iYQQkBUiAHo0FXnQsCQ8QjE3rbm.webp",
            "genres": ["Perceraian", "Fantasi", "Romantis", "Drama"],
            "desc": "Seorang bocah pernah menyelamatkan nyawa seorang dewa laut. Enam puluh tahun kemudian, cinta sejati dan takdir misterius menyatukan mereka kembali melewati ujian waktu dan badai samudera yang mengancam dunia manusia!",
            "country": "Luar Negeri",
            "has_sub": False, # Hardsub Indo bawaan di video
            "save_local": False, # R2 Only sesuai catatan user
            "prefix": "dracinema/cinta-tersembunyi-dewa-laut",
            "local_dir": Path("D:/Video Drama/Facebook/Cinta Tersembunyi Dewa Laut")
        },
        {
            "title": "Ratu Es Turun Timbangan",
            "slug": "ratu-es-turun-timbangan",
            "movie_key": "ratu-es-turun-timbangan-ns_2109185327282671617",
            "type": "ns",
            "total_eps": 43,
            "dump_file": "D:/temp_scraper/ratu_dump.json",
            "cover_url": "https://img.mebilu.com/s6E1Yv8q2V_YMfV4WnBy4z396tRLAU_vOQtx-mSrB4uH_hEHblE0x_61349tX1EbCAqUGr0UP5NKtA.webp",
            "genres": ["Reinkarnasi", "Bangkit Kembali", "Menghukum Penjahat", "Drama"],
            "desc": "Usai tewas akibat pengkhianatan, juara seluncur es Olimpiade Jade terlahir kembali menjadi wanita biasa. Bertekad merebut kembali kejayaan dan harga dirinya, ia bangkit menghancurkan semua musuh yang telah merenggut impiannya!",
            "country": "Luar Negeri",
            "has_sub": True, # WebVTT subtitle
            "save_local": False, # R2 Only
            "prefix": "dracinema/ratu-es-turun-timbangan",
            "local_dir": Path("D:/Video Drama/Facebook/Ratu Es Turun Timbangan")
        },
        {
            "title": "Manusia yang Kunikahi Buat Surga Tunduk(Sulih Suara)",
            "slug": "manusia-yang-kunikahi-buat-surga-tunduk-sulih-suara",
            "movie_key": "manusia-yang-kunikahi-buat-surga-tunduk-sulih-suara-dw_fhU2HzaYUX",
            "type": "dw",
            "total_eps": 50,
            "dump_file": "D:/temp_scraper/manusia_dump.json",
            "cover_url": "https://img.mebilu.com/zBc4uQkFT0khgmVmKm9UP6eYmYvUyr-8XILeBBYaMXJRkDFFHowEgXNIbMHvZXG-BA.webp",
            "genres": ["Sulih Suara", "Identitas Rahasia", "Cinta Setelah Nikah", "Drama"],
            "desc": "Enam tahun lalu, Raja Iblis Diablo menyembunyikan kekuatannya dan hidup sebagai manusia biasa setelah menikahi wanita yang dicintainya. Ketika marabahaya mengancam keluarganya, ia bangkit menunjukkan kekuatan sejati yang bahkan membuat surga tunduk!",
            "country": "Luar Negeri",
            "has_sub": True, # WebVTT subtitle
            "save_local": False, # R2 Only
            "prefix": "dracinema/manusia-yang-kunikahi-buat-surga-tunduk-sulih-suara",
            "local_dir": Path("D:/Video Drama/Facebook/Manusia yang Kunikahi Buat Surga Tunduk")
        },
        {
            "title": "Suami Jenius Tahun 1995",
            "slug": "suami-jenius-tahun-1995",
            "movie_key": "suami-jenius-tahun-1995-ns_2111270990117056513",
            "type": "ns",
            "total_eps": 37,
            "dump_file": "D:/temp_scraper/suami_jenius_dump.json",
            "cover_url": "https://img.mebilu.com/LNutcIgNCoj7NP9fvRwVBKLrFeV3nQcRGN767ppryqv5skbQ9hWdtGLUeUXD0SmunvhPvg6XcpTUNQ.webp",
            "genres": ["Bangkit Kembali", "Menghukum Penjahat", "Balas Dendam", "Drama"],
            "desc": "Tewas saat uji coba mobil di tahun 2026, sang insinyur jenius supercar Ethan terlahir kembali ke tahun 1995. Membawa pengetahuan teknologi masa depan, ia mengubah nasib keluarganya dari kemiskinan menjadi imperium otomotif raksasa!",
            "country": "Luar Negeri",
            "has_sub": True, # WebVTT subtitle
            "save_local": False, # R2 Only
            "prefix": "dracinema/suami-jenius-tahun-1995",
            "local_dir": Path("D:/Video Drama/Facebook/Suami Jenius Tahun 1995")
        },
        {
            "title": "(Sulih suara) Jaket Lusuh, Isinya Miliarder",
            "slug": "sulih-suara-jaket-lusuh-isinya-miliarder",
            "movie_key": "sulih-suara-jaket-lusuh-isinya-miliarder-ns_2115333133600698369",
            "type": "ns",
            "total_eps": 35,
            "dump_file": "D:/temp_scraper/jaket_dump.json",
            "cover_url": "https://img.mebilu.com/VefFtVR04RplZXRpyvbeztmZUYg0NAySBsOguVNFW71DvFDX3RrpJ3kI5L76mUmDHtzegWDC6er8Fg.webp",
            "genres": ["Sulih Suara", "Sang Juara Kembali", "Drama Seru", "Kehidupan Urban"],
            "desc": "Menyamar dengan jaket lusuh dan hidup sederhana, seorang taipan bisnis terkuat yang dijuluki Miliarder Bayangan mengamati orang-orang di sekitarnya. Ketika mereka yang sombong mulai menghinanya, ia membuka identitas aslinya yang mengguncang seluruh kota!",
            "country": "Luar Negeri",
            "has_sub": False, # Hardsub Indo bawaan di video
            "save_local": False, # R2 Only
            "prefix": "dracinema/sulih-suara-jaket-lusuh-isinya-miliarder",
            "local_dir": Path("D:/Video Drama/Facebook/Jaket Lusuh Isinya Miliarder")
        }
    ]

    for meta in dramas:
        process_drama(meta)

    print("\n" + "=" * 65)
    print("SEMUA 6 DRAMA DALAM ANTRIAN MASTER SELESAI 100%!")
    print("=" * 65)

if __name__ == "__main__":
    main()
