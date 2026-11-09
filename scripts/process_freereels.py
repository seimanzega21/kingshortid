import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import os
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

API_BASE    = 'https://api.shortlovers.id/api'
ADMIN_KEY   = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR   = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

s3 = boto3.client('s3', endpoint_url=R2_ENDPOINT,
                  aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
                  config=Config(signature_version='s3v4', retries={'max_attempts': 3}),
                  region_name='auto')

DRAMA_ID = "g7kb3q1ytw8k4rf9isud32nh"
PREFIX = "dracinema/cinta-di-usia-lima-puluh-dubbing-fr_16435"
DUMP_FILE = Path("D:/temp_scraper/batch_dumps/cinta-di-usia-lima-puluh-dubbing-fr_16435.json")
SCRATCHPAD = Path("D:/temp_scraper/scratchpad_fr")
SCRATCHPAD.mkdir(parents=True, exist_ok=True)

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

def upsert_ep(ep, u720, u540):
    payload = {
        'episodeNumber': ep,
        'title': f'Episode {ep}',
        'videoUrl': u720,
        'videoUrl540p': u540,
        'isActive': True
    }
    for attempt in range(3):
        try:
            r = requests.post(f"{API_BASE}/admin/dramas/{DRAMA_ID}/episodes", headers=ADMIN_HDR, json=payload, timeout=20)
            if r.ok:
                return True
        except Exception:
            time.sleep(1)
    return False

def transcode_dual(stream_url, out_720, out_540):
    cmd = [
        'ffmpeg', '-y', '-loglevel', 'error',
        '-i', str(stream_url),
        '-c:v', 'libx264', '-crf', '24', '-preset', 'veryfast',
        '-c:a', 'aac', '-b:a', '128k',
        '-movflags', '+faststart',
        str(out_720),
        '-vf', 'scale=-2:540',
        '-c:v', 'libx264', '-crf', '28', '-preset', 'veryfast',
        '-c:a', 'aac', '-b:a', '96k',
        '-movflags', '+faststart',
        str(out_540)
    ]
    res = subprocess.run(cmd, timeout=360)
    return res.returncode == 0 and out_720.exists() and out_540.exists() and out_720.stat().st_size > 50*1024

def process_episode(ep_data):
    ep = ep_data['ep']
    url = ep_data['url']
    k720 = f"{PREFIX}/ep{ep:03d}.mp4"
    k540 = f"{PREFIX}/ep{ep:03d}_540p.mp4"

    if r2_exists(k720) and r2_exists(k540):
        u720 = f"{R2_PUBLIC}/{k720}"
        u540 = f"{R2_PUBLIC}/{k540}"
        upsert_ep(ep, u720, u540)
        print(f"  [FR] Ep {ep:03d}: [R2 Exists -> DB Synced]", flush=True)
        return True

    out_720 = SCRATCHPAD / f"fr_ep{ep:03d}_720p.mp4"
    out_540 = SCRATCHPAD / f"fr_ep{ep:03d}_540p.mp4"

    if not transcode_dual(url, out_720, out_540):
        print(f"  [FR] Ep {ep:03d}: [ERROR Transcode]", flush=True)
        out_720.unlink(missing_ok=True)
        out_540.unlink(missing_ok=True)
        return False

    u720 = r2_upload(out_720, k720)
    u540 = r2_upload(out_540, k540)

    # Instant wipe scratchpad
    out_720.unlink(missing_ok=True)
    out_540.unlink(missing_ok=True)

    upsert_ep(ep, u720, u540)
    print(f"  [FR] Ep {ep:03d}: [SELESAI R2 + DB]", flush=True)
    return True

def main():
    with open(DUMP_FILE, 'r', encoding='utf-8') as f:
        episodes = json.load(f)

    # Ensure cover
    cover_key = f"{PREFIX}/cover.webp"
    if not r2_exists(cover_key):
        cov_url = "https://img.mebilu.com/vqdGs9OuQsCSDDI9xS53oqG2YouRCN9PfnrXoq4--ZpRAD39iXAh2BKcwmM.webp"
        r = requests.get(cov_url, timeout=15)
        if r.ok:
            tmp = SCRATCHPAD / "cover.webp"
            tmp.write_bytes(r.content)
            r2_upload(tmp, cover_key, 'image/webp')
            tmp.unlink(missing_ok=True)

    print(f"Processing {len(episodes)} episodes of Cinta di Usia Lima Puluh(Dubbing)...")
    success = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(process_episode, ep): ep['ep'] for ep in episodes}
        for future in concurrent.futures.as_completed(futures):
            ep_no = futures[future]
            try:
                if future.result():
                    success += 1
            except Exception as e:
                print(f"  [FR] Ep {ep_no:03d}: Exception {e}")

    shutil.rmtree(SCRATCHPAD, ignore_errors=True)
    print(f"Result: {success}/{len(episodes)} episodes processed!")

if __name__ == '__main__':
    main()
