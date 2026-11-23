# -*- coding: utf-8 -*-
"""
LOCAL INGESTION & AUTO-GAP-FILLER: Kutempa Legenda Sendiri
Provider  : DramaWave v2
Upstream  : Py5EV8J4bI
Slug      : kutempa-legenda-sendiri
Episodes  : 44
"""
import requests
import boto3
import sys
import time
import os
import re
import subprocess
import urllib3
import urllib.parse
from botocore.config import Config

urllib3.disable_warnings()
sys.stdout.reconfigure(encoding='utf-8')

# ===== CONFIG =====
API_BASE    = 'https://api.shortlovers.id/api'
ADMIN_KEY   = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR   = {'X-Admin-Key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

UPSTREAM_ID = 'Py5EV8J4bI'
SLUG        = 'kutempa-legenda-sendiri'
GENRES      = ['Drama', 'Aksi', 'Fantasi']
TEMP_DIR    = 'd:/kingshortid/temp_kutempa_legenda'

PREV_DRAMA_ID   = 'cftiktpos3bt17hu07te56rf'
PREV_DRAMA_SLUG = 'gadis-tunawisma-penyelamat-miliarder'
PREV_DRAMA_EPS  = 48

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Referer': 'https://vidrama.asia/',
}

os.makedirs(TEMP_DIR, exist_ok=True)


# ===== HELPERS =====

def get_r2():
    return boto3.client(
        's3', endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
        config=Config(signature_version='s3v4'), region_name='auto'
    )


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] [{SLUG}] {msg}", flush=True)


def decode_proxy_url(url):
    """Extract real URL from /api/video-proxy-dramawavev2?url=<encoded>"""
    if '?url=' in url:
        parsed = urllib.parse.urlparse(url)
        qs = urllib.parse.parse_qs(parsed.query)
        if 'url' in qs:
            return qs['url'][0]
    return url


def srt_to_vtt(raw_bytes):
    """Convert SRT bytes to VTT string (handle already-VTT files too)."""
    try:
        text = raw_bytes.decode('utf-8', errors='ignore')
        if text.strip().startswith('WEBVTT'):
            return text
        text = re.sub(r'(\d{2}:\d{2}:\d{2}),(\d{3})', r'\1.\2', text)
        return 'WEBVTT\n\n' + text.strip() + '\n'
    except Exception as e:
        log(f"  ERROR srt_to_vtt: {e}")
        return None


def wait_for_previous_drama():
    """Wait until the previous drama (Gadis Tunawisma) completes all 48 episodes in DB."""
    log(f"Checking status of previous drama ({PREV_DRAMA_SLUG})...")
    check_interval = 20
    while True:
        try:
            r = requests.get(f'{API_BASE}/dramas/{PREV_DRAMA_ID}/episodes', timeout=15)
            if r.ok:
                eps = r.json()
                count = len(eps) if isinstance(eps, list) else len(eps.get('episodes', []))
                log(f"Previous drama progress: {count}/{PREV_DRAMA_EPS} episodes completed.")
                if count >= PREV_DRAMA_EPS:
                    log("Previous drama is 100% finished! Waiting 15s cooldown before starting...")
                    time.sleep(15)
                    break
        except Exception as e:
            log(f"Error checking previous drama: {e}")
        time.sleep(check_interval)


# ===== FETCH METADATA & STREAMS =====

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
                            sub['url'] = decode_proxy_url(sub.get('url', ''))
                            subs.append(sub)
                        return video_url, subs
            log(f"  Stream fetch ep {ep_no} attempt {attempt}/15: no valid videoUrl yet. Retrying...")
        except Exception as e:
            log(f"  Stream fetch error ep {ep_no} (attempt {attempt}): {e}")
        time.sleep(3)
    return None, []


# ===== R2 COVER & VIDEO =====

def upload_cover(r2, cover_url):
    """Download cover, convert to pure progressive JPEG using ffmpeg, upload to R2."""
    r2_key = f'dramas/covers/{SLUG}_cover_hq.jpg'

    try:
        r2.head_object(Bucket=R2_BUCKET, Key=r2_key)
        log(f"  Cover already in R2: {r2_key}")
        return f'{R2_PUBLIC}/{r2_key}'
    except Exception:
        pass

    raw_path = os.path.join(TEMP_DIR, f'raw_cover_{SLUG}.tmp')
    jpg_path = os.path.join(TEMP_DIR, f'cover_{SLUG}_hq.jpg')

    try:
        r = requests.get(cover_url, headers={'User-Agent': HEADERS['User-Agent']}, timeout=30, verify=False)
        if not r.ok:
            log(f"  ERROR: Cover download failed (HTTP {r.status_code})")
            return cover_url
        with open(raw_path, 'wb') as f:
            f.write(r.content)
        log(f"  Cover raw: {len(r.content)} bytes")

        # ffmpeg: pure progressive JPEG conversion (handles HEIC / WebP)
        res = subprocess.run(
            ['ffmpeg', '-y', '-i', raw_path, '-update', '1', '-q:v', '2', jpg_path],
            capture_output=True
        )
        if res.returncode != 0 or not os.path.exists(jpg_path):
            log(f"  WARNING: ffmpeg cover convert failed, uploading raw bytes")
            jpg_path = raw_path

        with open(jpg_path, 'rb') as f:
            r2.upload_fileobj(
                f, R2_BUCKET, r2_key,
                ExtraArgs={'ContentType': 'image/jpeg', 'CacheControl': 'public, max-age=31536000'}
            )
        log(f"  Cover uploaded to R2: {R2_PUBLIC}/{r2_key}")
        return f'{R2_PUBLIC}/{r2_key}'

    except Exception as e:
        log(f"  ERROR cover upload: {e}")
        return cover_url
    finally:
        for p in [raw_path, jpg_path]:
            if p and os.path.exists(p):
                try: os.remove(p)
                except: pass


def upload_to_r2(r2, local_path, r2_key, content_type='video/mp4'):
    try:
        size_mb = os.path.getsize(local_path) / (1024 * 1024)
        with open(local_path, 'rb') as f:
            r2.upload_fileobj(
                f, R2_BUCKET, r2_key,
                ExtraArgs={'ContentType': content_type, 'CacheControl': 'public, max-age=31536000'}
            )
        log(f"  Uploaded {os.path.basename(r2_key)} ({size_mb:.1f} MB)")
        return f'{R2_PUBLIC}/{r2_key}'
    except Exception as e:
        log(f"  ERROR upload {r2_key}: {e}")
        return None


# ===== DB REGISTRATION =====

def get_or_register_drama(r2, metadata):
    title = metadata.get('title') or 'Kutempa Legenda Sendiri'
    total_eps = metadata.get('chapterCount', 44)

    # Check existing in DB
    try:
        r = requests.get(f'{API_BASE}/dramas?limit=1000', timeout=15)
        if r.ok:
            data = r.json()
            dramas = data.get('dramas', []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
            for d in dramas:
                if d.get('title', '').lower().strip() == title.lower().strip():
                    db_id = d['id']
                    log(f"  Drama already in DB: {db_id}")
                    requests.patch(f'{API_BASE}/admin/dramas/{db_id}', headers=ADMIN_HDR, json={'isActive': True}, timeout=10)
                    return db_id
    except Exception as e:
        log(f"  WARNING: DB check failed: {e}")

    cover_r2 = upload_cover(r2, metadata.get('cover') or metadata.get('image') or '')

    payload = {
        'title': title,
        'description': metadata.get('introduction') or metadata.get('description') or title,
        'cover': cover_r2,
        'genres': GENRES,
        'totalEpisodes': total_eps,
        'status': 'completed',
        'country': 'China',
        'language': 'Indonesia',
        'isActive': True,
        'isVip': False,
    }
    try:
        r = requests.post(f'{API_BASE}/admin/dramas', headers=ADMIN_HDR, json=payload, timeout=30)
        if r.ok:
            resp = r.json()
            drama_id = resp.get('id')
            log(f"  Drama registered! DB ID: {drama_id}")
            requests.patch(f'{API_BASE}/admin/dramas/{drama_id}', headers=ADMIN_HDR, json={'isActive': True}, timeout=10)
            return drama_id
        else:
            log(f"  ERROR: Drama register failed {r.status_code}: {r.text[:200]}")
    except Exception as e:
        log(f"  ERROR: Drama register exception: {e}")
    return None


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
        log(f"  WARNING: fetch done eps failed: {e}")
    return done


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
            r = requests.post(
                f'{API_BASE}/admin/dramas/{drama_id}/episodes',
                headers=ADMIN_HDR, json=payload, timeout=20
            )
            if r.ok:
                return r.json().get('id')
            log(f"  WARNING: Ep {ep_no} register attempt {attempt}: {r.status_code} {r.text[:150]}")
        except Exception as e:
            log(f"  WARNING: Ep {ep_no} register exception attempt {attempt}: {e}")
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
        r = requests.post(
            f'{API_BASE}/episodes/{ep_db_id}/subtitles',
            headers=ADMIN_HDR, json=payload, timeout=15
        )
        if r.ok:
            log(f"    Subtitle registered in DB (ep DB ID: {ep_db_id})")
        else:
            log(f"    WARNING: Subtitle register failed {r.status_code}: {r.text[:150]}")
    except Exception as e:
        log(f"    WARNING: Subtitle register exception: {e}")


# ===== TRANSCODE PIPELINE =====

def download_and_transcode(m3u8_url, ep_no):
    src  = os.path.join(TEMP_DIR, f'source_ep{ep_no:03d}.mp4')
    f720 = os.path.join(TEMP_DIR, f'ep{ep_no:03d}_720p.mp4')
    f540 = os.path.join(TEMP_DIR, f'ep{ep_no:03d}_540p.mp4')
    for p in [src, f720, f540]:
        if os.path.exists(p): os.remove(p)

    # 1. Download HLS stream to source MP4
    success = False
    for attempt in range(1, 5):
        res = subprocess.run(
            ['ffmpeg', '-y', '-i', m3u8_url, '-c', 'copy', '-loglevel', 'warning', src],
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
    for attempt in range(1, 4):
        res = subprocess.run([
            'ffmpeg', '-y', '-i', src,
            '-vf', 'scale=720:-2',
            '-c:v', 'libx264', '-crf', '23', '-preset', 'fast',
            '-maxrate', '1500k', '-bufsize', '3000k',
            '-c:a', 'aac', '-b:a', '128k',
            '-movflags', '+faststart',
            '-loglevel', 'warning', f720
        ], capture_output=True, text=True, errors='ignore', timeout=240)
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
    for attempt in range(1, 4):
        res = subprocess.run([
            'ffmpeg', '-y', '-i', f720,
            '-vf', 'scale=540:-2',
            '-c:v', 'libx264', '-crf', '26', '-preset', 'fast',
            '-maxrate', '1000k', '-bufsize', '2000k',
            '-c:a', 'aac', '-b:a', '96k',
            '-movflags', '+faststart',
            '-loglevel', 'warning', f540
        ], capture_output=True, text=True, errors='ignore', timeout=240)
        if res.returncode == 0 and os.path.exists(f540) and os.path.getsize(f540) > 200 * 1024:
            ok540 = True
            break
        log(f"  540p attempt {attempt} failed: {res.stderr.strip()[-150:]}")
        time.sleep(3)

    if os.path.exists(src): os.remove(src)
    return f720, (f540 if ok540 else None)


def process_single_episode(r2, drama_id, ep_no, chapter_id, total_eps):
    log(f"--- Episode {ep_no}/{total_eps} (chapterId: {chapter_id}) ---")

    m3u8_url, subs_list = fetch_stream_info(chapter_id, ep_no)
    if not m3u8_url:
        log(f"  ERROR: No stream URL for ep {ep_no}. Skipping.")
        return False

    r2_key_720 = f'dramas/netshort/{SLUG}/ep{ep_no:03d}.mp4'
    r2_key_540 = f'dramas/netshort/{SLUG}/ep{ep_no:03d}_540p.mp4'
    r2_key_sub = f'dramas/netshort/{SLUG}/ep{ep_no:03d}_id.vtt'

    url_720 = None
    url_540 = None
    sub_r2_url = None

    try:
        r2.head_object(Bucket=R2_BUCKET, Key=r2_key_720)
        url_720 = f'{R2_PUBLIC}/{r2_key_720}'
        log(f'  720p already in R2.')
    except Exception:
        pass

    try:
        r2.head_object(Bucket=R2_BUCKET, Key=r2_key_540)
        url_540 = f'{R2_PUBLIC}/{r2_key_540}'
        log(f'  540p already in R2.')
    except Exception:
        pass

    try:
        r2.head_object(Bucket=R2_BUCKET, Key=r2_key_sub)
        sub_r2_url = f'{R2_PUBLIC}/{r2_key_sub}'
        log(f'  Subtitle already in R2.')
    except Exception:
        pass

    if not url_720:
        log(f'  Downloading & transcoding ep {ep_no}...')
        local_720, local_540 = download_and_transcode(m3u8_url, ep_no)
        if not local_720:
            log(f'  ERROR: Download/transcode failed for ep {ep_no}.')
            return False

        url_720 = upload_to_r2(r2, local_720, r2_key_720)
        if local_720 and os.path.exists(local_720): os.remove(local_720)

        if not url_720:
            log(f'  ERROR: Upload 720p failed for ep {ep_no}.')
            if local_540 and os.path.exists(local_540): os.remove(local_540)
            return False

        if local_540:
            url_540 = upload_to_r2(r2, local_540, r2_key_540)
            if local_540 and os.path.exists(local_540): os.remove(local_540)

    # Subtitle Indonesian
    if not sub_r2_url:
        for sub in subs_list:
            lang  = sub.get('language', '')
            label = sub.get('label', '')
            if lang == 'id-ID' or 'indonesia' in label.lower():
                raw_sub_url = sub.get('url', '')
                if raw_sub_url:
                    log(f'  Downloading Indonesian subtitle...')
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
                                log(f'  Subtitle uploaded: {r2_key_sub}')
                        else:
                            log(f'  WARNING: Subtitle download failed (HTTP {rs.status_code})')
                    except Exception as e:
                        log(f'  WARNING: Subtitle error: {e}')
                break

    # Register episode to DB
    ep_db_id = register_episode(drama_id, ep_no, url_720, url_540, sub_r2_url)
    if ep_db_id:
        log(f'  Episode registered! DB ID: {ep_db_id}')
        if sub_r2_url:
            register_subtitle(ep_db_id, sub_r2_url)
        return True
    else:
        log(f'  ERROR: Episode DB registration failed for ep {ep_no}.')
        return False


# ===== MAIN =====

def main():
    log('=' * 60)
    log(f'QUEUED LOCAL INGESTION: {SLUG}')
    log(f'Upstream ID: {UPSTREAM_ID} | Episodes: 44')
    log('=' * 60)

    # 1. Wait for previous drama to complete
    wait_for_previous_drama()

    log("\n" + "=" * 60)
    log(f"STARTING INGESTION NOW: {SLUG}")
    log("=" * 60)

    r2 = get_r2()

    # 2. Fetch metadata
    log('Fetching drama metadata from Vidrama...')
    metadata = fetch_drama_details()
    if not metadata:
        log('ERROR: Failed to fetch drama details. Aborting.')
        return

    ep_list = metadata.get('list', [])
    total_eps = metadata.get('chapterCount', len(ep_list))
    log(f"Title   : {metadata.get('title')}")
    log(f"Episodes: {len(ep_list)} (chapterCount={total_eps})")

    # 3. Get or register drama in DB
    drama_id = get_or_register_drama(r2, metadata)
    if not drama_id:
        log('ERROR: Could not register drama in DB. Aborting.')
        return

    ep_map = {item['episodeNo']: item['chapterId'] for item in ep_list if 'episodeNo' in item and 'chapterId' in item}

    # 4. Main pass + Gap filler passes
    max_passes = 5
    for pass_num in range(1, max_passes + 1):
        done_eps = get_done_episodes(drama_id)
        missing_eps = sorted(list(set(range(1, total_eps + 1)) - set(done_eps.keys())))
        log(f"\n============================================================")
        log(f"PASS {pass_num}/{max_passes}: {len(done_eps)}/{total_eps} done. Missing: {missing_eps}")
        log(f"============================================================")

        if not missing_eps:
            log("ALL EPISODES COMPLETE! NO GAPS.")
            break

        for ep_no in missing_eps:
            chapter_id = ep_map.get(ep_no)
            if not chapter_id:
                log(f"No chapterId found for ep {ep_no}")
                continue
            process_single_episode(r2, drama_id, ep_no, chapter_id, total_eps)

        time.sleep(3)

    # 5. Final verification & audit
    log("\n" + "=" * 60)
    log("FINAL AUDIT & COMPLETION REPORT")
    log("=" * 60)

    final_done = get_done_episodes(drama_id)
    final_missing = sorted(list(set(range(1, total_eps + 1)) - set(final_done.keys())))
    log(f"Total episodes in DB: {len(final_done)}/{total_eps}")
    if not final_missing:
        log("PERFECT! ALL 44/44 EPISODES 100% COMPLETE IN DB & R2 (NO GAPS / TIDAK ADA BOLONG).")
        requests.patch(f'{API_BASE}/admin/dramas/{drama_id}', headers=ADMIN_HDR, json={'isActive': True, 'totalEpisodes': total_eps, 'isVip': False}, timeout=10)
    else:
        log(f"WARNING: Still missing episodes: {final_missing}")

    # Cleanup temp
    try:
        import shutil
        shutil.rmtree(TEMP_DIR)
    except:
        pass


if __name__ == '__main__':
    main()
