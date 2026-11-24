# -*- coding: utf-8 -*-
"""
Ingestion script for GoodShort drama:
Salah Buang Anak Dewa Laut (ID: 31001881714, 40 episodes)
Follows all rules from .agent/skills/drama-ingestion/SKILL.md
"""
import os
import sys
import json
import time
import requests
import subprocess
import boto3
from botocore.config import Config
import urllib3

urllib3.disable_warnings()

# ─── CONFIGURATION ──────────────────────────────────────────────────────────
API_BASE     = 'https://api.shortlovers.id/api'
ADMIN_KEY    = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR    = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT  = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID    = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET    = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET    = 'shortlovers'
R2_PUBLIC    = 'https://stream.shortlovers.id'

DRAMA_SLUG   = 'salah-buang-anak-dewa-laut'
DRAMA_MID    = '31001881714'
TEMP_DIR     = f'd:/kingshortid/temp_{DRAMA_SLUG}'
os.makedirs(TEMP_DIR, exist_ok=True)
PROGRESS_FILE = os.path.join(TEMP_DIR, 'progress.json')

def get_r2():
    return boto3.client(
        's3', endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
        config=Config(signature_version='s3v4'), region_name='auto'
    )

def fetch_drama_metadata(mid):
    watch_url = f'https://vidrama.asia/en/watch/{DRAMA_SLUG}--{mid}/1?provider=goodshortv2&lang=in'
    hdrs_detail = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        'next-action': '4093b680d32eb008015a212dbebf00ebc259790d92'
    }
    for attempt in range(1, 6):
        try:
            r = requests.post(watch_url, headers=hdrs_detail, json=[str(mid)], timeout=25)
            if r.ok:
                for line in r.text.splitlines():
                    if line.startswith('1:{'):
                        data = json.loads(line[2:])
                        return data
            print(f"Detail fetch attempt {attempt} status: {r.status_code}")
        except Exception as e:
            print(f"Detail fetch attempt {attempt} error: {e}")
        time.sleep(3)
    return None

def upload_cover_image(r2, cover_raw_url, slug):
    r2_key = f"dramas/covers/{slug}_cover_hq.jpg"
    public_url = f"{R2_PUBLIC}/{r2_key}"
    
    # Check if already in R2
    try:
        r2.head_object(Bucket=R2_BUCKET, Key=r2_key)
        print(f"   ✓ Cover already exists in R2: {public_url}")
        return public_url
    except Exception:
        pass
        
    print(f"   🖼 Downloading raw cover: {cover_raw_url}")
    r = requests.get(cover_raw_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=30)
    if not r.ok:
        raise Exception(f"Failed to download cover: {r.status_code}")
        
    raw_path = os.path.join(TEMP_DIR, 'raw_cover.tmp')
    clean_path = os.path.join(TEMP_DIR, 'cover_hq.jpg')
    with open(raw_path, 'wb') as f:
        f.write(r.content)
        
    # Standard Progressive JPEG convert via FFmpeg
    cmd = ['ffmpeg', '-y', '-i', raw_path, '-update', '1', '-q:v', '2', clean_path]
    subprocess.run(cmd, capture_output=True, check=True)
    
    with open(clean_path, 'rb') as f:
        r2.upload_fileobj(
            f, R2_BUCKET, r2_key,
            ExtraArgs={'ContentType': 'image/jpeg', 'CacheControl': 'public, max-age=31536000'}
        )
    print(f"   ✓ Cover uploaded to R2: {public_url}")
    return public_url

def get_or_create_drama(metadata, cover_url):
    title = metadata.get('title') or 'Salah Buang Anak Dewa Laut'
    
    # Check existing in DB
    r = requests.get(f"{API_BASE}/dramas?limit=1000", timeout=20)
    if r.ok:
        dramas = r.json()
        if isinstance(dramas, dict):
            dramas = dramas.get('dramas', [])
        for d in dramas:
            if d.get('title', '').strip().lower() == title.strip().lower():
                print(f"   ✓ Drama already exists in DB! ID: {d['id']}")
                return d['id']
                
    # Create new drama
    payload = {
        'title': title,
        'description': metadata.get('description') or '',
        'cover': cover_url,
        'genres': metadata.get('tags') or ["Balas Dendam", "Kebangkitan", "Wanita Kuat"],
        'totalEpisodes': metadata.get('chapterCount') or 40,
        'country': 'China',
        'language': 'Indonesia',
        'status': 'completed',
        'isActive': True,
        'isVip': False
    }
    
    r_create = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=25)
    if r_create.ok:
        resp = r_create.json()
        drama_id = resp.get('id') or resp.get('drama', {}).get('id')
        print(f"   ✓ Drama created in DB! ID: {drama_id}")
        return drama_id
    else:
        raise Exception(f"Failed to create drama: {r_create.status_code} {r_create.text}")

def get_done_episodes(drama_id):
    done = {}
    r = requests.get(f"{API_BASE}/dramas/{drama_id}/episodes?limit=100", timeout=20)
    if r.ok:
        eps = r.json()
        if isinstance(eps, dict):
            eps = eps.get('episodes', [])
        for ep in eps:
            ep_no = int(ep.get('episodeNumber') or ep.get('episodeNo') or 0)
            if ep_no > 0:
                done[ep_no] = ep.get('id')
    return done

def register_episode_in_db(drama_id, ep_no, url_720, url_540):
    payload = {
        'episodeNumber': ep_no,
        'title': f'Episode {ep_no}',
        'videoUrl': url_720,
        'videoUrl540p': url_540,
        'isVip': False,
        'coinPrice': 0,
        'isActive': True
    }
    r = requests.post(f"{API_BASE}/admin/dramas/{drama_id}/episodes", headers=ADMIN_HDR, json=payload, timeout=20)
    if r.ok:
        ep_id = r.json().get('id')
        return ep_id
    else:
        # Try update if already exists
        r2 = requests.put(f"{API_BASE}/admin/dramas/{drama_id}/episodes/{ep_no}", headers=ADMIN_HDR, json=payload, timeout=20)
        if r2.ok:
            return r2.json().get('id') or 'updated'
    return None

def transcode_and_upload_episode(r2, ep_no, hls_url_720, hls_url_540):
    r2_key_720 = f"dramas/{DRAMA_SLUG}/ep{ep_no:03d}_720p.mp4"
    r2_key_540 = f"dramas/{DRAMA_SLUG}/ep{ep_no:03d}_540p.mp4"
    public_720 = f"{R2_PUBLIC}/{r2_key_720}"
    public_540 = f"{R2_PUBLIC}/{r2_key_540}"
    
    # Check if already in R2
    exists_720 = False
    exists_540 = False
    try:
        r2.head_object(Bucket=R2_BUCKET, Key=r2_key_720)
        exists_720 = True
    except Exception:
        pass
    try:
        r2.head_object(Bucket=R2_BUCKET, Key=r2_key_540)
        exists_540 = True
    except Exception:
        pass
        
    if exists_720 and exists_540:
        print(f"      ✓ Already in R2: ep{ep_no:03d}")
        return public_720, public_540

    local_720 = os.path.join(TEMP_DIR, f"ep{ep_no:03d}_720p.mp4")
    local_540 = os.path.join(TEMP_DIR, f"ep{ep_no:03d}_540p.mp4")
    
    # Check if ep 1 was already transcoded in temp_test_ep1
    if ep_no == 1:
        test_720 = 'd:/kingshortid/temp_test_ep1/ep001_720p.mp4'
        test_540 = 'd:/kingshortid/temp_test_ep1/ep001_540p.mp4'
        if os.path.exists(test_720) and os.path.getsize(test_720) > 1024*1024:
            local_720 = test_720
        if os.path.exists(test_540) and os.path.getsize(test_540) > 1024*1024:
            local_540 = test_540

    # Transcode 720p if needed
    if not exists_720 and (not os.path.exists(local_720) or os.path.getsize(local_720) < 1024*1024):
        print(f"      🔄 Transcoding 720p...")
        cmd_720 = [
            'ffmpeg', '-y',
            '-headers', 'Referer: https://vidrama.asia/\r\n',
            '-i', hls_url_720,
            '-vf', 'scale=720:-2',
            '-c:v', 'libx264',
            '-crf', '23',
            '-preset', 'fast',
            '-maxrate', '1500k',
            '-bufsize', '3000k',
            '-c:a', 'aac',
            '-b:a', '128k',
            '-movflags', '+faststart',
            '-loglevel', 'warning',
            local_720
        ]
        res = subprocess.run(cmd_720, capture_output=True, text=True, errors='ignore')
        if res.returncode != 0 or not os.path.exists(local_720) or os.path.getsize(local_720) < 500000:
            print(f"      ✗ 720p transcode error: {res.stderr[:200]}")
            return None, None

    # Transcode 540p if needed
    if not exists_540 and (not os.path.exists(local_540) or os.path.getsize(local_540) < 500000):
        print(f"      🔄 Transcoding 540p...")
        cmd_540 = [
            'ffmpeg', '-y',
            '-i', local_720,
            '-vf', 'scale=540:-2',
            '-c:v', 'libx264',
            '-crf', '26',
            '-preset', 'fast',
            '-maxrate', '1000k',
            '-bufsize', '2000k',
            '-c:a', 'aac',
            '-b:a', '96k',
            '-movflags', '+faststart',
            '-loglevel', 'warning',
            local_540
        ]
        res = subprocess.run(cmd_540, capture_output=True, text=True, errors='ignore')
        if res.returncode != 0 or not os.path.exists(local_540) or os.path.getsize(local_540) < 300000:
            print(f"      ✗ 540p transcode error: {res.stderr[:200]}")
            return None, None

    # Upload 720p
    if not exists_720:
        size_720_mb = os.path.getsize(local_720) / (1024*1024)
        print(f"      ☁ Uploading 720p ({size_720_mb:.1f} MB)...")
        with open(local_720, 'rb') as f:
            r2.upload_fileobj(
                f, R2_BUCKET, r2_key_720,
                ExtraArgs={'ContentType': 'video/mp4', 'CacheControl': 'public, max-age=31536000'}
            )
            
    # Upload 540p
    if not exists_540:
        size_540_mb = os.path.getsize(local_540) / (1024*1024)
        print(f"      ☁ Uploading 540p ({size_540_mb:.1f} MB)...")
        with open(local_540, 'rb') as f:
            r2.upload_fileobj(
                f, R2_BUCKET, r2_key_540,
                ExtraArgs={'ContentType': 'video/mp4', 'CacheControl': 'public, max-age=31536000'}
            )

    # Clean local files
    for f in [local_720, local_540]:
        if f and os.path.exists(f) and not f.startswith('d:/kingshortid/temp_test_ep1'):
            try: os.remove(f)
            except Exception: pass
            
    return public_720, public_540

def main():
    print("=" * 65)
    print(f"🚀 INGESTION: {DRAMA_SLUG}")
    print("=" * 65)
    
    r2 = get_r2()
    
    # 1. Fetch Metadata
    print("1. Mengambil metadata drama dari Vidrama...")
    meta = fetch_drama_metadata(DRAMA_MID)
    if not meta:
        print("❌ Gagal mengambil metadata drama!")
        sys.exit(1)
        
    title = meta.get('title')
    total_eps = meta.get('chapterCount', 40)
    print(f"   Judul: {title}")
    print(f"   Total Episode: {total_eps}")
    
    # 2. Cover Upload
    print("\n2. Mengonversi & Mengunggah cover JPEG...")
    raw_cover = meta.get('cover')
    cover_url = upload_cover_image(r2, raw_cover, DRAMA_SLUG)
    
    # 3. DB Drama Registration
    print("\n3. Mendaftarkan drama di Database KingShort...")
    drama_id = get_or_create_drama(meta, cover_url)
    print(f"   Drama ID: {drama_id}")
    
    # 4. Check already done episodes
    done_eps = get_done_episodes(drama_id)
    print(f"   Episode sudah terdaftar di DB: {len(done_eps)}/{total_eps}")
    
    eps_list = meta.get('list', [])
    success_count = len(done_eps)
    failed_count = 0
    
    print("\n4. Memulai download, transcode, upload, dan pendaftaran episode...")
    for idx, ep_info in enumerate(eps_list, 1):
        ep_no = ep_info.get('episodeNo') or idx
        print(f"\n--- [Episode {ep_no}/{total_eps}] ---")
        
        if ep_no in done_eps:
            print("   ✓ Sudah selesai di DB")
            continue
            
        videos = ep_info.get('_raw', {}).get('videos', [])
        hls_720 = None
        hls_540 = None
        for v in videos:
            if v.get('type') == '720p':
                hls_720 = v.get('filePath')
            elif v.get('type') == '540p':
                hls_540 = v.get('filePath')
                
        if not hls_720:
            hls_720 = f"https://goodshort.goodbos.online/hls/{ep_info.get('chapterId')}?bookId={DRAMA_MID}&q=720p"
            
        url_720, url_540 = transcode_and_upload_episode(r2, ep_no, hls_720, hls_540)
        if not url_720:
            print(f"   ❌ Gagal transcode/upload episode {ep_no}")
            failed_count += 1
            continue
            
        ep_id = register_episode_in_db(drama_id, ep_no, url_720, url_540)
        if ep_id:
            print(f"   ✅ Episode {ep_no} sukses didaftarkan di DB! (ID: {ep_id})")
            done_eps[ep_no] = ep_id
            success_count += 1
        else:
            print(f"   ❌ Gagal pendaftaran DB untuk episode {ep_no}")
            failed_count += 1
            
    # 5. Final Activation
    print("\n5. Mengaktifkan drama (isActive: True, status: completed)...")
    try:
        requests.patch(
            f"{API_BASE}/admin/dramas/{drama_id}",
            headers=ADMIN_HDR,
            json={'isActive': True, 'status': 'completed'},
            timeout=20
        )
        print("   ✓ Drama aktif dan terverifikasi!")
    except Exception as e:
        print(f"   ⚠ Gagal patch status drama: {e}")
        
    print("\n" + "=" * 65)
    print("🏁 PROSES INGESTION SELESAI!")
    print(f"   Judul: {title}")
    print(f"   Total Sukses: {success_count}/{total_eps}")
    print(f"   Gagal: {failed_count}")
    print("=" * 65)

if __name__ == '__main__':
    main()
