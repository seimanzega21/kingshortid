# -*- coding: utf-8 -*-
"""
Local Ingestion Pipeline for Flick3 Drama:
Pengantin Pengganti Taklukkan Bos Mafia (Dubbing) - 95 Episodes
Strictly adheres to drama-ingestion skill rules.
"""
import os
import sys
import json
import time
import subprocess
import urllib.parse
import requests
import urllib3
import boto3
from botocore.config import Config

urllib3.disable_warnings()
sys.stdout.reconfigure(encoding='utf-8')

# ─── CONFIGURATION ────────────────────────────────────────────────────────────
API_BASE     = 'https://api.shortlovers.id/api'
ADMIN_KEY    = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR    = {'X-Admin-Key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT  = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID    = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET    = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET    = 'shortlovers'
R2_PUBLIC    = 'https://stream.shortlovers.id'

FLICK3_ID    = '15491'
FLICK3_LANG  = '6'
DRAMA_SLUG   = 'pengantin-pengganti-taklukkan-bos-mafia'
DRAMA_GENRES = ['Drama', 'Romantis', 'Aksi', 'Sulih Suara', 'Eksklusif']

TEMP_DIR = os.path.join(r'D:\kingshortid\scratch', DRAMA_SLUG)
os.makedirs(TEMP_DIR, exist_ok=True)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Referer': f'https://vidrama.asia/movie/pengantin-pengganti-taklukkan-bos-mafia--{FLICK3_ID}?provider=flick3&lang={FLICK3_LANG}',
}

# ─── HELPERS ──────────────────────────────────────────────────────────────────
def get_r2():
    return boto3.client(
        's3',
        endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_KEY_ID,
        aws_secret_access_key=R2_SECRET,
        config=Config(signature_version='s3v4'),
        region_name='auto'
    )

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] [{DRAMA_SLUG}] {msg}", flush=True)

def r2_file_exists(r2, key, min_size=50000):
    try:
        res = r2.head_object(Bucket=R2_BUCKET, Key=key)
        return res.get('ContentLength', 0) >= min_size
    except Exception:
        return False

def upload_to_r2(r2, local_path, r2_key, content_type='video/mp4'):
    try:
        size_mb = os.path.getsize(local_path) / (1024 * 1024)
        with open(local_path, 'rb') as f:
            r2.upload_fileobj(
                f, R2_BUCKET, r2_key,
                ExtraArgs={'ContentType': content_type, 'CacheControl': 'public, max-age=31536000'}
            )
        log(f"  ✓ Uploaded {os.path.basename(r2_key)} ({size_mb:.1f} MB)")
        return f'{R2_PUBLIC}/{r2_key}'
    except Exception as e:
        log(f"  ✗ Upload failed for {r2_key}: {e}")
        return None

# ─── METADATA & BATCHLOAD ─────────────────────────────────────────────────────
def fetch_flick3_batchload():
    url = f'https://vidrama.asia/api/flick3/batchload/{FLICK3_ID}?lang={FLICK3_LANG}'
    for attempt in range(1, 6):
        try:
            r = requests.get(url, headers=HEADERS, timeout=25, verify=False)
            if r.ok:
                data = r.json()
                if data.get('status_code') == 1 and 'data' in data:
                    return data['data']
        except Exception as e:
            log(f"  [Warn] Batchload attempt {attempt} error: {e}")
        time.sleep(2)
    return None

# ─── COVER & DRAMA REGISTRATION ───────────────────────────────────────────────
def upload_cover(r2, cover_url):
    r2_key = f'dramas/covers/{DRAMA_SLUG}_cover_hq.jpg'
    if r2_file_exists(r2, r2_key, min_size=5000):
        log(f"  ✓ Cover already in R2: {r2_key}")
        return f'{R2_PUBLIC}/{r2_key}'

    raw_path = os.path.join(TEMP_DIR, 'raw_cover.tmp')
    jpg_path = os.path.join(TEMP_DIR, 'cover_hq.jpg')

    try:
        r = requests.get(cover_url, headers=HEADERS, timeout=30, verify=False)
        with open(raw_path, 'wb') as f:
            f.write(r.content)

        subprocess.run(['ffmpeg', '-y', '-i', raw_path, '-update', '1', '-q:v', '2', jpg_path], capture_output=True, check=True)
        with open(jpg_path, 'rb') as f:
            r2.upload_fileobj(
                f, R2_BUCKET, r2_key,
                ExtraArgs={'ContentType': 'image/jpeg', 'CacheControl': 'public, max-age=31536000'}
            )
        log(f"  ✓ Cover converted & uploaded: {R2_PUBLIC}/{r2_key}")
        return f'{R2_PUBLIC}/{r2_key}'
    except Exception as e:
        log(f"  ✗ Cover upload error: {e}")
        return cover_url
    finally:
        for p in [raw_path, jpg_path]:
            if os.path.exists(p):
                try: os.remove(p)
                except Exception: pass

def get_or_register_drama(r2, metadata):
    raw_title = metadata.get('title') or 'Pengantin Pengganti Taklukkan Bos Mafia'
    # Clean title
    title = raw_title.replace('(Dubbing)', '').strip()
    title = f"{title} (Sulih Suara)"
    total_eps = int(metadata.get('upload_num') or len(metadata.get('list', [])) or 95)

    # Check existing
    try:
        r = requests.get(f'{API_BASE}/dramas', params={'search': 'Pengantin Pengganti'}, timeout=15)
        if r.ok:
            data = r.json()
            dramas = data if isinstance(data, list) else data.get('dramas', [])
            for d in dramas:
                if 'pengantin pengganti' in d.get('title', '').lower() or DRAMA_SLUG in str(d.get('cover', '')):
                    log(f"  ✓ Drama already in DB: ID = {d['id']}")
                    return d['id'], d.get('title')
    except Exception as e:
        log(f"  [Warn] Search DB error: {e}")

    cover_r2 = upload_cover(r2, metadata.get('cover', ''))

    payload = {
        'title': title,
        'description': metadata.get('introduce') or title,
        'cover': cover_r2,
        'genres': DRAMA_GENRES,
        'totalEpisodes': total_eps,
        'status': 'completed',
        'country': 'China',
        'language': 'Indonesia',
        'isActive': True,
        'isVip': False
    }
    r = requests.post(f'{API_BASE}/admin/dramas', headers=ADMIN_HDR, json=payload, timeout=20)
    if r.ok:
        res = r.json()
        drama_id = res.get('id') or res.get('drama', {}).get('id')
        log(f"  ✓ Successfully registered drama in KingShort DB! ID = {drama_id}")
        return drama_id, title
    else:
        log(f"  ✗ Register drama failed: {r.status_code} - {r.text}")
        sys.exit(1)

# ─── DB EPISODES CHECK ────────────────────────────────────────────────────────
def get_done_episodes(drama_id):
    done = {}
    try:
        r = requests.get(f'{API_BASE}/dramas/{drama_id}/episodes', timeout=15)
        if r.ok:
            eps = r.json()
            if isinstance(eps, list):
                for ep in eps:
                    done[int(ep.get('episodeNumber', 0))] = ep.get('id')
            elif isinstance(eps, dict) and 'episodes' in eps:
                for ep in eps['episodes']:
                    done[int(ep.get('episodeNumber', 0))] = ep.get('id')
    except Exception as e:
        log(f"  [Warn] Fetch done eps failed: {e}")
    return done

# ─── EPISODE TRANSCODE & UPLOAD ───────────────────────────────────────────────
def download_and_transcode(proxy_url, ep_no):
    local_720 = os.path.join(TEMP_DIR, f"ep{ep_no:03d}_720p.mp4")
    local_540 = os.path.join(TEMP_DIR, f"ep{ep_no:03d}_540p.mp4")
    for p in [local_720, local_540]:
        if os.path.exists(p):
            try: os.remove(p)
            except Exception: pass

    # 1. Direct Transcode 720p from HLS with -movflags +faststart
    ok720 = False
    for attempt in range(1, 3):
        cmd_720 = [
            'ffmpeg', '-y',
            '-headers', "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)\r\nReferer: https://vidrama.asia/\r\n",
            '-i', proxy_url,
            '-vf', 'scale=720:-2',
            '-c:v', 'libx264', '-crf', '23', '-preset', 'fast',
            '-maxrate', '1500k', '-bufsize', '3000k',
            '-c:a', 'aac', '-b:a', '128k',
            '-movflags', '+faststart',
            '-loglevel', 'warning',
            local_720
        ]
        res = subprocess.run(cmd_720, capture_output=True, text=True, errors='ignore', timeout=300)
        if res.returncode == 0 and os.path.exists(local_720) and os.path.getsize(local_720) > 100 * 1024:
            ok720 = True
            break
        log(f"  [720p Warn] EP {ep_no} attempt {attempt} failed: {res.stderr[-200:]}")
        time.sleep(2)

    if not ok720:
        return None, None

    # 2. Transcode 540p from local 720p with -movflags +faststart
    ok540 = False
    for attempt in range(1, 3):
        cmd_540 = [
            'ffmpeg', '-y',
            '-i', local_720,
            '-vf', 'scale=540:-2',
            '-c:v', 'libx264', '-crf', '26', '-preset', 'fast',
            '-maxrate', '1000k', '-bufsize', '2000k',
            '-c:a', 'aac', '-b:a', '96k',
            '-movflags', '+faststart',
            '-loglevel', 'warning',
            local_540
        ]
        res540 = subprocess.run(cmd_540, capture_output=True, text=True, errors='ignore', timeout=200)
        if res540.returncode == 0 and os.path.exists(local_540) and os.path.getsize(local_540) > 100 * 1024:
            ok540 = True
            break
        log(f"  [540p Warn] EP {ep_no} attempt {attempt} failed: {res540.stderr[-200:]}")
        time.sleep(2)

    return local_720 if ok720 else None, local_540 if ok540 else None

def register_episode(drama_id, ep_no, url_720, url_540):
    payload = {
        'episodeNumber': ep_no,
        'title': f'Episode {ep_no}',
        'videoUrl': url_720 or '',
        'videoUrl540p': url_540 or '',
        'isVip': False,
        'coinPrice': 0,
        'isActive': True,
    }
    for attempt in range(1, 5):
        try:
            r = requests.post(f'{API_BASE}/admin/dramas/{drama_id}/episodes', headers=ADMIN_HDR, json=payload, timeout=20)
            if r.ok:
                res = r.json()
                return res.get('id') or res.get('episode', {}).get('id')
            log(f"  [Warn] Ep {ep_no} register attempt {attempt}: {r.status_code} {r.text[:100]}")
        except Exception as e:
            log(f"  [Warn] Ep {ep_no} register exception attempt {attempt}: {e}")
        time.sleep(2)
    return None

# ─── PROCESS SINGLE EPISODE ──────────────────────────────────────────────────
def process_single_episode(r2, drama_id, ep_no, chapter_info, total_eps):
    log(f"--- EPISODE {ep_no:02d}/{total_eps} ---")
    r2_key_720 = f'dramas/netshort/{DRAMA_SLUG}/ep{ep_no:03d}.mp4'
    r2_key_540 = f'dramas/netshort/{DRAMA_SLUG}/ep{ep_no:03d}_540p.mp4'

    url_720 = f'{R2_PUBLIC}/{r2_key_720}' if r2_file_exists(r2, r2_key_720, min_size=50000) else None
    url_540 = f'{R2_PUBLIC}/{r2_key_540}' if r2_file_exists(r2, r2_key_540, min_size=50000) else None

    # Transcode & Upload if needed
    if not (url_720 and url_540):
        hls_url = chapter_info.get('hls_url', '')
        if not hls_url:
            log(f"  ✗ No hls_url for ep {ep_no}. Skipping.")
            return False

        proxy_url = "https://vidrama.asia/api/flickreelsv2-hls?url=" + urllib.parse.quote(hls_url)
        log(f"  Downloading & transcoding ep {ep_no}...")
        local_720, local_540 = download_and_transcode(proxy_url, ep_no)
        if not local_720 or not local_540:
            log(f"  ✗ Transcode failed for ep {ep_no}.")
            return False

        if not url_720:
            url_720 = upload_to_r2(r2, local_720, r2_key_720)
        if not url_540:
            url_540 = upload_to_r2(r2, local_540, r2_key_540)

        # Cleanup local files
        for p in [local_720, local_540]:
            if p and os.path.exists(p):
                try: os.remove(p)
                except Exception: pass

    # Register episode in DB
    ep_db_id = register_episode(drama_id, ep_no, url_720, url_540)
    if ep_db_id:
        log(f"  ✓ Episode {ep_no} registered in DB (ID: {ep_db_id})")
        return True
    else:
        log(f"  ✗ Episode DB registration failed for ep {ep_no}")
        return False

# ─── MAIN ORCHESTRATION ───────────────────────────────────────────────────────
def main():
    log("=" * 70)
    log(f"STARTING LOCAL INGESTION PIPELINE: {DRAMA_SLUG}")
    log(f"Provider: flick3 | ID: {FLICK3_ID} | Lang: {FLICK3_LANG}")
    log("=" * 70)

    r2 = get_r2()

    # 1. Fetch metadata
    log("Fetching batchload data from Vidrama flick3...")
    data = fetch_flick3_batchload()
    if not data:
        log("ERROR: Failed to fetch batchload data. Aborting.")
        sys.exit(1)

    chapters = data.get('list', [])
    total_eps = int(data.get('upload_num') or len(chapters) or 95)
    log(f"Title:    {data.get('title')}")
    log(f"Episodes: {len(chapters)} (total={total_eps})")

    # 2. Register drama
    drama_id, drama_title = get_or_register_drama(r2, data)
    if not drama_id:
        log("ERROR: Drama DB registration failed. Aborting.")
        sys.exit(1)

    # Map episodes
    ep_map = {ch['chapter_num']: ch for ch in chapters if 'chapter_num' in ch}

    # 3. Multi-pass loop for 100% completion & ZERO GAPS
    max_passes = 5
    for pass_num in range(1, max_passes + 1):
        # Refresh batchload if pass > 1 to renew verify tokens if needed
        if pass_num > 1:
            fresh_data = fetch_flick3_batchload()
            if fresh_data and 'list' in fresh_data:
                ep_map = {ch['chapter_num']: ch for ch in fresh_data['list'] if 'chapter_num' in ch}

        done_eps = get_done_episodes(drama_id)
        missing_eps = sorted(list(set(range(1, total_eps + 1)) - set(done_eps.keys())))
        log("\n" + "=" * 70)
        log(f"AUDIT & PROCESSING PASS #{pass_num}: {len(done_eps)}/{total_eps} done. Missing: {len(missing_eps)} episodes")
        log("=" * 70)

        if not missing_eps:
            log("🎉 ALL EPISODES COMPLETE! NO GAPS.")
            break

        for ep_no in missing_eps:
            ch_info = ep_map.get(ep_no)
            if not ch_info:
                log(f"No chapter info found for ep {ep_no}")
                continue
            process_single_episode(r2, drama_id, ep_no, ch_info, total_eps)
            time.sleep(1)

    # 4. Final verification
    log("\n" + "=" * 70)
    log("FINAL VERIFICATION AUDIT")
    log("=" * 70)
    done_eps = get_done_episodes(drama_id)
    final_gaps = []
    for ep in range(1, total_eps + 1):
        key_720 = f'dramas/netshort/{DRAMA_SLUG}/ep{ep:03d}.mp4'
        key_540 = f'dramas/netshort/{DRAMA_SLUG}/ep{ep:03d}_540p.mp4'
        r2_720_ok = r2_file_exists(r2, key_720, min_size=50000)
        r2_540_ok = r2_file_exists(r2, key_540, min_size=50000)
        db_ok = ep in done_eps
        if not (r2_720_ok and r2_540_ok and db_ok):
            final_gaps.append((ep, r2_720_ok, r2_540_ok, db_ok))
        else:
            print(f"✓ EP {ep:02d}: 720p [OK] | 540p [OK] | DB [OK]", flush=True)

    if final_gaps:
        log(f"\n❌ AUDIT FAILED: {len(final_gaps)} episodes incomplete: {final_gaps}")
        sys.exit(1)
    else:
        log(f"\n✅ AUDIT PASSED: 100% complete! All {total_eps}/{total_eps} episodes verified without any gaps!")

if __name__ == '__main__':
    main()
