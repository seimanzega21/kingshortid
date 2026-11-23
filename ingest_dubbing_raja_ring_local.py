# -*- coding: utf-8 -*-
"""
Local Ingestion Pipeline for ShortMax Drama:
[Dubbing] Raja Ring yang Bertopeng Jadi Si Lemah (25 Episodes)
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

DRAMA_TITLE  = '[Dubbing] Raja Ring yang Bertopeng Jadi Si Lemah'
DRAMA_SLUG   = 'dubbing-raja-ring-yang-bertopeng-jadi-si-lemah'
DRAMA_DESC   = 'Nolan, juara rahasia, mengejutkan keluarganya dengan membuka masa lalunya sebagai petarung bawah tanah saat para rival mengancam gym mereka. Di depan umum, ia melindungi bisnis keluarganya dan cintanya dengan terus menyamar.'
DRAMA_GENRES = ['Drama', 'Aksi', 'Sulih Suara', 'Eksklusif']
SHORTMAX_MID = '890117'
TOTAL_EPS    = 25
RAW_COVER    = 'https://akamai-static.shorttv.live/images/cover/2026/11/21/22ef75d80e384d9e9d2b735319b629c4.jpg?auth_key=1795374381-0-0-15fe5d65c29680eebd19179414f7fa9b&process=mediagate'

SERVER_ACTION_ID = '700507208c80c1cec20417f181cf9375e57541baaa'

WORK_DIR = os.path.join(r'D:\kingshortid\scratch', DRAMA_SLUG)
os.makedirs(WORK_DIR, exist_ok=True)

# ─── R2 CLIENT ────────────────────────────────────────────────────────────────
def get_r2():
    return boto3.client(
        's3',
        endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_KEY_ID,
        aws_secret_access_key=R2_SECRET,
        config=Config(signature_version='s3v4'),
        region_name='auto'
    )

def r2_file_exists(r2, key, min_size=50000):
    try:
        res = r2.head_object(Bucket=R2_BUCKET, Key=key)
        return res.get('ContentLength', 0) >= min_size
    except Exception:
        return False

def upload_file_to_r2(r2, local_path, r2_key, content_type='video/mp4'):
    try:
        size_mb = os.path.getsize(local_path) / (1024 * 1024)
        with open(local_path, 'rb') as f:
            r2.upload_fileobj(
                f, R2_BUCKET, r2_key,
                ExtraArgs={'ContentType': content_type, 'CacheControl': 'public, max-age=31536000'}
            )
        print(f"      ✓ Uploaded {os.path.basename(r2_key)} ({size_mb:.1f} MB)")
        return f"{R2_PUBLIC}/{r2_key}"
    except Exception as e:
        print(f"      ✗ Upload failed for {r2_key}: {e}")
        return None

# ─── VIDRAMA SHORTMAX API ─────────────────────────────────────────────────────
def fetch_shortmax_stream_info(ep_no, max_retries=5):
    watch_url = f"https://vidrama.asia/watch/dubbingraja-ring-yang-bertopeng-jadi-si-lemah--{SHORTMAX_MID}/{ep_no}?provider=shortmax&lang=id"
    hdrs = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Referer': watch_url,
        'Accept': 'text/x-component',
        'Content-Type': 'text/plain;charset=UTF-8',
        'next-action': SERVER_ACTION_ID
    }
    payload = json.dumps([SHORTMAX_MID, ep_no, "id"])

    for attempt in range(1, max_retries + 1):
        try:
            r = requests.post(watch_url, headers=hdrs, data=payload, timeout=25, verify=False)
            if r.ok:
                for line in r.text.split('\n'):
                    line = line.strip()
                    if not line or ':' not in line:
                        continue
                    try:
                        idx, content = line.split(':', 1)
                        data = json.loads(content)
                        if isinstance(data, dict):
                            qualities = data.get('qualities', {})
                            m3u8_url = qualities.get('video_720') or qualities.get('video_1080')
                            if not m3u8_url and 'videoUrl' in data:
                                raw_v = data['videoUrl']
                                if raw_v.startswith('/api/shortmax/proxy?url='):
                                    m3u8_url = 'https://vidrama.asia' + raw_v
                                else:
                                    m3u8_url = raw_v
                            if m3u8_url:
                                return m3u8_url
                    except Exception:
                        pass
        except Exception as e:
            print(f"      [Fetch Warn] EP {ep_no} attempt {attempt}: {e}")
        time.sleep(2)
    return None

# ─── DRAMA REGISTRATION ───────────────────────────────────────────────────────
def get_or_create_drama(r2):
    print("=" * 70)
    print("STEP 1: CHECKING / REGISTERING DRAMA IN KINGSHORT DB")
    print("=" * 70)

    try:
        r = requests.get(f"{API_BASE}/dramas", params={"search": DRAMA_TITLE}, timeout=15)
        if r.ok:
            data = r.json()
            dramas = data if isinstance(data, list) else data.get('dramas', [])
            for d in dramas:
                if DRAMA_TITLE.lower() in d.get('title', '').lower() or DRAMA_SLUG in str(d.get('cover', '')):
                    print(f"   ✓ Drama already registered in DB: ID = {d['id']}")
                    return d['id']
    except Exception as e:
        print(f"   [Warn] Search drama failed: {e}")

    print("   [Cover] Downloading & converting cover to pure progressive JPEG...")
    raw_cover_path = os.path.join(WORK_DIR, 'raw_cover.jpg')
    hq_cover_path  = os.path.join(WORK_DIR, 'cover_hq.jpg')

    r_cov = requests.get(RAW_COVER, headers={'User-Agent': 'Mozilla/5.0'}, timeout=30, verify=False)
    with open(raw_cover_path, 'wb') as f:
        f.write(r_cov.content)

    cmd_cov = ['ffmpeg', '-y', '-i', raw_cover_path, '-update', '1', '-q:v', '2', hq_cover_path]
    subprocess.run(cmd_cov, capture_output=True, check=True)

    r2_cover_key = f"dramas/covers/{DRAMA_SLUG}_cover_hq.jpg"
    cover_public_url = upload_file_to_r2(r2, hq_cover_path, r2_cover_key, content_type='image/jpeg')
    print(f"   ✓ Cover uploaded: {cover_public_url}")

    payload = {
        'title': DRAMA_TITLE,
        'description': DRAMA_DESC,
        'cover': cover_public_url,
        'genres': DRAMA_GENRES,
        'totalEpisodes': TOTAL_EPS,
        'status': 'completed',
        'country': 'China',
        'language': 'Indonesia',
        'isActive': True,
        'isVip': False
    }
    r = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=20)
    if r.ok:
        res = r.json()
        drama_id = res.get('id') or res.get('drama', {}).get('id')
        print(f"   ✓ Successfully registered new drama! ID = {drama_id}")
        return drama_id
    else:
        print(f"   ✗ Drama registration failed: {r.status_code} - {r.text}")
        sys.exit(1)

# ─── EPISODES DB CHECK ────────────────────────────────────────────────────────
def get_existing_db_episodes(drama_id):
    try:
        r = requests.get(f"{API_BASE}/admin/dramas/{drama_id}/episodes", headers=ADMIN_HDR, timeout=15)
        if r.ok:
            data = r.json()
            eps = data if isinstance(data, list) else data.get('episodes', [])
            return {ep.get('episodeNumber'): ep for ep in eps}
    except Exception as e:
        print(f"   [Warn] Could not fetch DB episodes: {e}")
    return {}

# ─── VIDEO ENCODING & UPLOAD ──────────────────────────────────────────────────
def process_episode(r2, drama_id, ep_no, existing_eps):
    r2_key_720 = f"dramas/netshort/{DRAMA_SLUG}/ep{ep_no:03d}.mp4"
    r2_key_540 = f"dramas/netshort/{DRAMA_SLUG}/ep{ep_no:03d}_540p.mp4"

    has_r2_720 = r2_file_exists(r2, r2_key_720)
    has_r2_540 = r2_file_exists(r2, r2_key_540)
    has_db     = ep_no in existing_eps

    if has_r2_720 and has_r2_540 and has_db:
        return True, "Already Complete"

    print(f"\n[{time.strftime('%H:%M:%S')}] Processing Episode {ep_no:02d}/{TOTAL_EPS}...")

    local_720 = os.path.join(WORK_DIR, f"ep{ep_no:03d}_720p.mp4")
    local_540 = os.path.join(WORK_DIR, f"ep{ep_no:03d}_540p.mp4")

    # 1. 720p Check / Encode
    if not has_r2_720:
        if os.path.exists(local_720) and os.path.getsize(local_720) > 50000:
            print(f"   [720p] Using existing local file ({os.path.getsize(local_720)/(1024*1024):.1f} MB)...")
        else:
            m3u8_url = fetch_shortmax_stream_info(ep_no)
            if not m3u8_url:
                print(f"   ✗ Could not get stream URL for EP {ep_no}")
                return False, "Stream URL fetch failed"

            stream_input = m3u8_url
            if 'akamai-static.shorttv.live' in m3u8_url and not m3u8_url.startswith('https://vidrama.asia'):
                stream_input = "https://vidrama.asia/api/shortmax/proxy?url=" + urllib.parse.quote(m3u8_url)

            print(f"   [Transcode] Encoding 720p for EP {ep_no}...")
            cmd_720 = [
                'ffmpeg', '-y',
                '-headers', "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)\r\nReferer: https://vidrama.asia/\r\n",
                '-i', stream_input,
                '-vf', 'scale=720:-2',
                '-c:v', 'libx264', '-crf', '23', '-preset', 'fast',
                '-maxrate', '1500k', '-bufsize', '3000k',
                '-c:a', 'aac', '-b:a', '128k',
                '-movflags', '+faststart',
                '-loglevel', 'warning',
                local_720
            ]
            res = subprocess.run(cmd_720, capture_output=True, text=True, errors='ignore', timeout=600)
            if res.returncode != 0 or not os.path.exists(local_720) or os.path.getsize(local_720) < 50000:
                print(f"   ✗ FFmpeg 720p failed for EP {ep_no}: {res.stderr[-300:]}")
                return False, "720p encode failed"

        # Upload 720p
        r2_url_720 = upload_file_to_r2(r2, local_720, r2_key_720)
        if not r2_url_720:
            return False, "720p upload failed"
    else:
        r2_url_720 = f"{R2_PUBLIC}/{r2_key_720}"

    # 2. 540p Check / Encode
    if not has_r2_540:
        print(f"   [Transcode] Encoding 540p for EP {ep_no}...")
        # Determine source: prefer local_720 if valid, otherwise stream from R2 720p
        if os.path.exists(local_720) and os.path.getsize(local_720) > 50000:
            source_for_540 = local_720
            is_url = False
        else:
            source_for_540 = r2_url_720
            is_url = True

        cmd_540 = ['ffmpeg', '-y']
        if is_url:
            cmd_540.extend(['-headers', "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)\r\nReferer: https://vidrama.asia/\r\n"])
        cmd_540.extend([
            '-i', source_for_540,
            '-vf', 'scale=540:-2',
            '-c:v', 'libx264', '-crf', '26', '-preset', 'fast',
            '-maxrate', '1000k', '-bufsize', '2000k',
            '-c:a', 'aac', '-b:a', '96k',
            '-movflags', '+faststart',
            '-loglevel', 'warning',
            local_540
        ])
        res540 = subprocess.run(cmd_540, capture_output=True, text=True, errors='ignore', timeout=400)
        if res540.returncode != 0 or not os.path.exists(local_540) or os.path.getsize(local_540) < 50000:
            print(f"   ✗ FFmpeg 540p failed for EP {ep_no}: {res540.stderr[-300:]}")
            return False, "540p encode failed"
        
        # Upload 540p
        r2_url_540 = upload_file_to_r2(r2, local_540, r2_key_540)
        if not r2_url_540:
            return False, "540p upload failed"
    else:
        r2_url_540 = f"{R2_PUBLIC}/{r2_key_540}"

    # 3. Register Episode to KingShort DB
    if not has_db:
        print(f"   [DB] Registering EP {ep_no} in KingShort DB...")
        ep_payload = {
            'episodeNumber': ep_no,
            'title': f"Episode {ep_no}",
            'videoUrl': r2_url_720,
            'videoUrl540p': r2_url_540,
            'isVip': False,
            'isActive': True
        }
        r_ep = requests.post(f"{API_BASE}/admin/dramas/{drama_id}/episodes", headers=ADMIN_HDR, json=ep_payload, timeout=20)
        if r_ep.ok:
            print(f"   ✓ EP {ep_no} successfully registered in DB")
            existing_eps[ep_no] = ep_payload
        else:
            print(f"   ✗ DB registration failed for EP {ep_no}: {r_ep.status_code} - {r_ep.text}")

    # 4. Clean up local video files to save disk
    for fpath in [local_720, local_540]:
        if os.path.exists(fpath):
            try:
                os.remove(fpath)
            except Exception:
                pass

    return True, "Success"

# ─── MAIN ORCHESTRATION WITH AUTO-GAP-FILLER ──────────────────────────────────
def main():
    print("=" * 70)
    print("STARTING INGESTION PIPELINE: SHORTMAX DRAMA")
    print(f"Drama: {DRAMA_TITLE}")
    print(f"Slug:  {DRAMA_SLUG}")
    print(f"Total: {TOTAL_EPS} Episodes")
    print("=" * 70)

    r2 = get_r2()
    drama_id = get_or_create_drama(r2)

    # Multi-pass loop to ensure ZERO GAPS
    for pass_num in range(1, 6):
        print("\n" + "=" * 70)
        print(f"AUDIT & PROCESSING PASS #{pass_num}")
        print("=" * 70)

        existing_eps = get_existing_db_episodes(drama_id)
        missing_eps = []

        for ep in range(1, TOTAL_EPS + 1):
            key_720 = f"dramas/netshort/{DRAMA_SLUG}/ep{ep:03d}.mp4"
            key_540 = f"dramas/netshort/{DRAMA_SLUG}/ep{ep:03d}_540p.mp4"
            if not r2_file_exists(r2, key_720) or not r2_file_exists(r2, key_540) or ep not in existing_eps:
                missing_eps.append(ep)

        print(f"Found {len(missing_eps)} episodes needing processing: {missing_eps}")
        if not missing_eps:
            print("\n🎉 ALL 25 EPISODES COMPLETE AND VERIFIED IN R2 & DB!")
            break

        for ep in missing_eps:
            success, msg = process_episode(r2, drama_id, ep, existing_eps)
            if not success:
                print(f"   [Retry Warning] EP {ep} failed: {msg}. Will retry on next pass.")
            time.sleep(1)

    # FINAL VERIFICATION
    print("\n" + "=" * 70)
    print("FINAL VERIFICATION AUDIT")
    print("=" * 70)
    existing_eps = get_existing_db_episodes(drama_id)
    final_gaps = []
    for ep in range(1, TOTAL_EPS + 1):
        key_720 = f"dramas/netshort/{DRAMA_SLUG}/ep{ep:03d}.mp4"
        key_540 = f"dramas/netshort/{DRAMA_SLUG}/ep{ep:03d}_540p.mp4"
        r2_720_ok = r2_file_exists(r2, key_720)
        r2_540_ok = r2_file_exists(r2, key_540)
        db_ok = ep in existing_eps
        if not (r2_720_ok and r2_540_ok and db_ok):
            final_gaps.append((ep, r2_720_ok, r2_540_ok, db_ok))
        else:
            print(f"✓ EP {ep:02d}: 720p [OK] | 540p [OK] | DB [OK]")

    if final_gaps:
        print(f"\n❌ AUDIT FAILED: {len(final_gaps)} episodes incomplete: {final_gaps}")
        sys.exit(1)
    else:
        print(f"\n✅ AUDIT PASSED: 100% complete! All {TOTAL_EPS}/{TOTAL_EPS} episodes verified without any gaps!")

if __name__ == '__main__':
    main()
