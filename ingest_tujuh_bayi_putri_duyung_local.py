# -*- coding: utf-8 -*-
"""
Local Ingestion Pipeline for DramaWave v2:
Tujuh Bayi Putri Duyung dan Ayah Hebat (50 Episodes)
Strictly adheres to drama-ingestion skill rules.
"""
import os
import sys
import json
import time
import re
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

UPSTREAM_ID  = 'fKv1xSOfyd'
DRAMA_SLUG   = 'tujuh-bayi-putri-duyung-dan-ayah-hebat'
DRAMA_GENRES = ['Drama', 'Romantis', 'Fantasi', 'Eksklusif']

TEMP_DIR = os.path.join(r'D:\kingshortid\scratch', DRAMA_SLUG)
os.makedirs(TEMP_DIR, exist_ok=True)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Referer': 'https://vidrama.asia/',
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

def decode_proxy_url(url):
    if '?url=' in url:
        parsed = urllib.parse.urlparse(url)
        qs = urllib.parse.parse_qs(parsed.query)
        if 'url' in qs:
            return qs['url'][0]
    return url

def srt_to_vtt(raw_bytes):
    try:
        text = raw_bytes.decode('utf-8', errors='ignore')
        if text.strip().startswith('WEBVTT'):
            return text
        text = re.sub(r'(\d{2}:\d{2}:\d{2}),(\d{3})', r'\1.\2', text)
        return 'WEBVTT\n\n' + text.strip() + '\n'
    except Exception as e:
        log(f"  ERROR srt_to_vtt: {e}")
        return None

def r2_file_exists(r2, key, min_size=1000):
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

# ─── METADATA & STREAM FETCH ──────────────────────────────────────────────────
def fetch_drama_details():
    url = f'https://vidrama.asia/api/dramawavev2?action=detail&id={UPSTREAM_ID}&lang=in'
    for attempt in range(1, 10):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
            if r.ok:
                res = r.json()
                if res.get('success'):
                    return res.get('data', {})
        except Exception as e:
            log(f"  Detail fetch error (attempt {attempt}): {e}")
        time.sleep(3)
    return None

def fetch_stream_info(chapter_id, ep_no):
    url = f'https://vidrama.asia/api/dramawavev2?action=stream&id={UPSTREAM_ID}&chapterId={chapter_id}&episode={ep_no}'
    for attempt in range(1, 15):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
            if r.ok:
                res = r.json()
                if res.get('success'):
                    data = res.get('data', {})
                    video_url = decode_proxy_url(data.get('videoUrl', ''))
                    if video_url:
                        subs = []
                        for sub in data.get('subtitles', []):
                            sub_copy = dict(sub)
                            sub_copy['url'] = decode_proxy_url(sub.get('url', ''))
                            subs.append(sub_copy)
                        return video_url, subs
            log(f"  Stream fetch ep {ep_no} attempt {attempt}/15: no valid videoUrl yet. Retrying...")
        except Exception as e:
            log(f"  Stream fetch error ep {ep_no} (attempt {attempt}): {e}")
        time.sleep(3)
    return None, []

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
    title = metadata.get('title') or 'Tujuh Bayi Putri Duyung dan Ayah Hebat'
    total_eps = metadata.get('chapterCount', 50)

    # Check DB
    try:
        r = requests.get(f'{API_BASE}/dramas', params={'search': title}, timeout=15)
        if r.ok:
            data = r.json()
            dramas = data if isinstance(data, list) else data.get('dramas', [])
            for d in dramas:
                if d.get('title', '').strip().lower() == title.strip().lower() or DRAMA_SLUG in str(d.get('cover', '')):
                    log(f"  ✓ Drama already in DB: ID = {d['id']}")
                    return d['id']
    except Exception as e:
        log(f"  [Warn] Search DB failed: {e}")

    cover_r2 = upload_cover(r2, metadata.get('cover') or metadata.get('image') or '')

    payload = {
        'title': title,
        'description': metadata.get('introduction') or metadata.get('description') or title,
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
        return drama_id
    else:
        log(f"  ✗ Register drama failed: {r.status_code} - {r.text}")
        sys.exit(1)

# ─── GET DONE EPISODES FROM DB ────────────────────────────────────────────────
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

# ─── EPISODE TRANSCODE & SUBTITLES ───────────────────────────────────────────
def download_and_transcode(m3u8_url, ep_no):
    src  = os.path.join(TEMP_DIR, f'source_ep{ep_no:03d}.mp4')
    f720 = os.path.join(TEMP_DIR, f'ep{ep_no:03d}_720p.mp4')
    f540 = os.path.join(TEMP_DIR, f'ep{ep_no:03d}_540p.mp4')
    for p in [src, f720, f540]:
        if os.path.exists(p): os.remove(p)

    # 1. Download HLS stream to source MP4
    success = False
    for attempt in range(1, 4):
        res = subprocess.run(
            ['ffmpeg', '-y', '-headers', "User-Agent: Mozilla/5.0\r\nReferer: https://vidrama.asia/\r\n",
             '-i', m3u8_url, '-c', 'copy', '-loglevel', 'warning', src],
            capture_output=True, text=True, errors='ignore', timeout=360
        )
        if res.returncode == 0 and os.path.exists(src) and os.path.getsize(src) > 500 * 1024:
            success = True
            break
        log(f"  DL attempt {attempt} failed for ep {ep_no}")
        time.sleep(3)
    if not success:
        return None, None

    # 2. Transcode 720p with -movflags +faststart
    ok720 = False
    for attempt in range(1, 3):
        res = subprocess.run([
            'ffmpeg', '-y', '-i', src,
            '-vf', 'scale=720:-2',
            '-c:v', 'libx264', '-crf', '23', '-preset', 'fast',
            '-maxrate', '1500k', '-bufsize', '3000k',
            '-c:a', 'aac', '-b:a', '128k',
            '-movflags', '+faststart',
            '-loglevel', 'warning', f720
        ], capture_output=True, text=True, errors='ignore', timeout=300)
        if res.returncode == 0 and os.path.exists(f720) and os.path.getsize(f720) > 500 * 1024:
            ok720 = True
            break
        log(f"  720p attempt {attempt} failed: {res.stderr.strip()[-150:]}")
        time.sleep(3)

    if not ok720:
        if os.path.exists(src): os.remove(src)
        return None, None

    # 3. Transcode 540p from 720p with -movflags +faststart
    ok540 = False
    for attempt in range(1, 3):
        res = subprocess.run([
            'ffmpeg', '-y', '-i', f720,
            '-vf', 'scale=540:-2',
            '-c:v', 'libx264', '-crf', '26', '-preset', 'fast',
            '-maxrate', '1000k', '-bufsize', '2000k',
            '-c:a', 'aac', '-b:a', '96k',
            '-movflags', '+faststart',
            '-loglevel', 'warning', f540
        ], capture_output=True, text=True, errors='ignore', timeout=200)
        if res.returncode == 0 and os.path.exists(f540) and os.path.getsize(f540) > 500 * 1024:
            ok540 = True
            break
        log(f"  540p attempt {attempt} failed: {res.stderr.strip()[-150:]}")
        time.sleep(3)

    if os.path.exists(src):
        try: os.remove(src)
        except Exception: pass

    return f720 if ok720 else None, f540 if ok540 else None

def register_episode(drama_id, ep_no, url_720, url_540, sub_url=None):
    payload = {
        'episodeNumber': ep_no,
        'title': f'Episode {ep_no}',
        'videoUrl': url_720 or '',
        'videoUrl540p': url_540 or '',
        'isVip': False,
        'coinPrice': 0,
        'isActive': True,
    }
    if sub_url:
        payload['subtitleUrl'] = sub_url

    for attempt in range(1, 5):
        try:
            r = requests.post(f'{API_BASE}/admin/dramas/{drama_id}/episodes', headers=ADMIN_HDR, json=payload, timeout=20)
            if r.ok:
                res = r.json()
                return res.get('id') or res.get('episode', {}).get('id')
            log(f"  [Warn] Ep {ep_no} register attempt {attempt}: {r.status_code} {r.text[:150]}")
        except Exception as e:
            log(f"  [Warn] Ep {ep_no} register exception attempt {attempt}: {e}")
        time.sleep(2)
    return None

def register_subtitle(ep_db_id, r2_url):
    payload = {
        'language': 'id',
        'label': 'Indonesian',
        'url': r2_url,
        'isDefault': True
    }
    try:
        r = requests.post(f'{API_BASE}/episodes/{ep_db_id}/subtitles', headers=ADMIN_HDR, json=payload, timeout=15)
        if r.ok:
            log(f"    ✓ Subtitle registered in DB (ep DB ID: {ep_db_id})")
        else:
            log(f"    [Warn] Subtitle register failed: {r.status_code} {r.text[:100]}")
    except Exception as e:
        log(f"    [Warn] Subtitle register exception: {e}")

# ─── PROCESS SINGLE EPISODE ──────────────────────────────────────────────────
def process_single_episode(r2, drama_id, ep_no, chapter_id, total_eps):
    log(f"--- EPISODE {ep_no:02d}/{total_eps} ---")
    r2_key_720 = f'dramas/netshort/{DRAMA_SLUG}/ep{ep_no:03d}.mp4'
    r2_key_540 = f'dramas/netshort/{DRAMA_SLUG}/ep{ep_no:03d}_540p.mp4'
    r2_key_sub = f'dramas/netshort/{DRAMA_SLUG}/ep{ep_no:03d}_id.vtt'

    url_720 = f'{R2_PUBLIC}/{r2_key_720}' if r2_file_exists(r2, r2_key_720, min_size=50000) else None
    url_540 = f'{R2_PUBLIC}/{r2_key_540}' if r2_file_exists(r2, r2_key_540, min_size=50000) else None
    sub_r2_url = f'{R2_PUBLIC}/{r2_key_sub}' if r2_file_exists(r2, r2_key_sub, min_size=10) else None

    # Fetch stream info
    m3u8_url, subs_list = fetch_stream_info(chapter_id, ep_no)
    if not m3u8_url:
        log(f"  ✗ No stream URL for ep {ep_no}. Skipping.")
        return False

    # Download & Transcode if needed
    if not (url_720 and url_540):
        log(f"  Downloading & transcoding ep {ep_no}...")
        local_720, local_540 = download_and_transcode(m3u8_url, ep_no)
        if not local_720:
            log(f"  ✗ Download/transcode failed for ep {ep_no}.")
            return False

        if not url_720:
            url_720 = upload_to_r2(r2, local_720, r2_key_720)
        if not url_540 and local_540:
            url_540 = upload_to_r2(r2, local_540, r2_key_540)

        # Cleanup local files
        for p in [local_720, local_540]:
            if p and os.path.exists(p):
                try: os.remove(p)
                except Exception: pass

    # Subtitle Indonesian
    if not sub_r2_url:
        for sub in subs_list:
            lang  = sub.get('language', '')
            label = sub.get('label', '')
            if lang == 'id-ID' or 'indonesia' in label.lower():
                raw_sub_url = sub.get('url', '')
                if raw_sub_url:
                    try:
                        rs = requests.get(raw_sub_url, headers=HEADERS, timeout=20, verify=False)
                        if rs.ok and len(rs.content) > 10:
                            vtt_text = srt_to_vtt(rs.content)
                            if vtt_text:
                                r2.put_object(
                                    Bucket=R2_BUCKET, Key=r2_key_sub,
                                    Body=vtt_text.encode('utf-8'), ContentType='text/vtt'
                                )
                                sub_r2_url = f'{R2_PUBLIC}/{r2_key_sub}'
                                log(f"  ✓ Subtitle uploaded to R2: {r2_key_sub}")
                    except Exception as e:
                        log(f"  [Warn] Subtitle processing error: {e}")
                break

    # Register episode in DB
    ep_db_id = register_episode(drama_id, ep_no, url_720, url_540, sub_r2_url)
    if ep_db_id:
        log(f"  ✓ Episode {ep_no} registered in DB (ID: {ep_db_id})")
        if sub_r2_url:
            register_subtitle(ep_db_id, sub_r2_url)
        return True
    else:
        log(f"  ✗ Episode DB registration failed for ep {ep_no}")
        return False

# ─── MAIN ORCHESTRATION ───────────────────────────────────────────────────────
def main():
    log("=" * 70)
    log(f"STARTING LOCAL INGESTION PIPELINE: {DRAMA_SLUG}")
    log(f"Upstream ID: {UPSTREAM_ID} | Provider: dramawavev2")
    log("=" * 70)

    r2 = get_r2()

    # 1. Fetch metadata
    log("Fetching drama metadata from Vidrama...")
    metadata = fetch_drama_details()
    if not metadata:
        log("ERROR: Failed to fetch drama details. Aborting.")
        sys.exit(1)

    ep_list = metadata.get('list', [])
    total_eps = metadata.get('chapterCount', len(ep_list))
    log(f"Title:    {metadata.get('title')}")
    log(f"Episodes: {len(ep_list)} (chapterCount={total_eps})")

    # 2. Register drama
    drama_id = get_or_register_drama(r2, metadata)
    if not drama_id:
        log("ERROR: Drama DB registration failed. Aborting.")
        sys.exit(1)

    ep_map = {item['episodeNo']: item['chapterId'] for item in ep_list if 'episodeNo' in item and 'chapterId' in item}

    # 3. Multi-pass loop for 100% completion & ZERO GAPS
    max_passes = 5
    for pass_num in range(1, max_passes + 1):
        done_eps = get_done_episodes(drama_id)
        missing_eps = sorted(list(set(range(1, total_eps + 1)) - set(done_eps.keys())))
        log("\n" + "=" * 70)
        log(f"AUDIT & PROCESSING PASS #{pass_num}: {len(done_eps)}/{total_eps} done. Missing: {missing_eps}")
        log("=" * 70)

        if not missing_eps:
            log("🎉 ALL EPISODES COMPLETE! NO GAPS.")
            break

        for ep_no in missing_eps:
            chapter_id = ep_map.get(ep_no)
            if not chapter_id:
                log(f"No chapterId found for ep {ep_no}")
                continue
            process_single_episode(r2, drama_id, ep_no, chapter_id, total_eps)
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
