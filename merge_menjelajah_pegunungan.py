# -*- coding: utf-8 -*-
"""
Script to download all 89 episodes of 'Menjelajah Pegunungan' from Cloudflare R2
and merge them into a single full video using FFmpeg concat demuxer.
"""
import os
import sys
import time
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
import boto3
from botocore.config import Config

sys.stdout.reconfigure(encoding='utf-8')

# ─── CONFIGURATION ──────────────────────────────────────────────────────────
DRAMA_TITLE = "Menjelajah Pegunungan"
TOTAL_EPISODES = 89
R2_PREFIX = "dracinema/menjelajah-pegunungan-ml_7704621157290347573/"

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'

DEST_DIR = os.path.join(r"D:\Video Drama\Facebook", DRAMA_TITLE)
FULL_VIDEO_NAME = f"{DRAMA_TITLE} - Full Episode.mp4"
FULL_VIDEO_PATH_FB = os.path.join(r"D:\Video Drama\Facebook", FULL_VIDEO_NAME)
FULL_VIDEO_PATH_LOCAL = os.path.join(DEST_DIR, FULL_VIDEO_NAME)
FULL_VIDEO_PATH_D_ROOT = os.path.join(r"D:", FULL_VIDEO_NAME)

os.makedirs(DEST_DIR, exist_ok=True)

# ─── R2 CLIENT ──────────────────────────────────────────────────────────────
def get_r2_client():
    return boto3.client(
        's3',
        endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_KEY_ID,
        aws_secret_access_key=R2_SECRET,
        config=Config(signature_version='s3v4', max_pool_connections=20),
        region_name='auto'
    )

def download_single_episode(ep_num):
    r2 = get_r2_client()
    key = f"{R2_PREFIX}ep{ep_num:03d}.mp4"
    filename = f"ep{ep_num:03d}.mp4"
    dest_file = os.path.join(DEST_DIR, filename)

    try:
        # Check size if file already exists
        head = r2.head_object(Bucket=R2_BUCKET, Key=key)
        remote_size = head.get('ContentLength', 0)

        if os.path.exists(dest_file):
            local_size = os.path.getsize(dest_file)
            if local_size == remote_size and remote_size > 0:
                return ep_num, dest_file, True, "Already exists"

        r2.download_file(Bucket=R2_BUCKET, Key=key, Filename=dest_file)
        return ep_num, dest_file, True, f"Downloaded ({remote_size / (1024*1024):.1f} MB)"
    except Exception as e:
        return ep_num, dest_file, False, str(e)

def download_cover():
    r2 = get_r2_client()
    cover_key = f"{R2_PREFIX}cover.webp"
    dest_cover = os.path.join(DEST_DIR, "cover.webp")
    try:
        r2.download_file(Bucket=R2_BUCKET, Key=cover_key, Filename=dest_cover)
        print(f"Cover downloaded to {dest_cover}")
    except Exception as e:
        print(f"Cover download skipped/error: {e}")

def main():
    print("=" * 60)
    print(f"Starting Download & Merge for '{DRAMA_TITLE}'")
    print(f"Total Episodes: {TOTAL_EPISODES}")
    print(f"Target Directory: {DEST_DIR}")
    print("=" * 60)

    download_cover()

    start_time = time.time()
    print(f"\n[1/3] Downloading {TOTAL_EPISODES} episodes using 10 worker threads...")

    downloaded_files = {}
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(download_single_episode, ep): ep for ep in range(1, TOTAL_EPISODES + 1)}
        for future in as_completed(futures):
            ep_num, dest_file, success, msg = future.result()
            if success:
                downloaded_files[ep_num] = dest_file
                print(f"  [EP {ep_num:02d}/{TOTAL_EPISODES:02d}] {msg}")
            else:
                print(f"  [EP {ep_num:02d}/{TOTAL_EPISODES:02d}] FAILED: {msg}")

    if len(downloaded_files) != TOTAL_EPISODES:
        print(f"\nERROR: Only {len(downloaded_files)}/{TOTAL_EPISODES} episodes downloaded successfully!")
        sys.exit(1)

    print(f"\nAll {TOTAL_EPISODES} episodes downloaded in {time.time() - start_time:.1f}s.")

    # [2/3] Prepare concat demuxer file
    print("\n[2/3] Generating FFmpeg concat list...")
    concat_list_path = os.path.join(DEST_DIR, "concat_list.txt")
    with open(concat_list_path, 'w', encoding='utf-8') as f:
        for ep in range(1, TOTAL_EPISODES + 1):
            ep_path = downloaded_files[ep].replace('\\', '/')
            f.write(f"file '{ep_path}'\n")

    print(f"Concat list written to {concat_list_path}")

    # [3/3] Merge with FFmpeg
    print("\n[3/3] Merging episodes into a single full video...")
    print(f"Output target: {FULL_VIDEO_PATH_FB}")

    # We use concat demuxer with -c copy
    ffmpeg_cmd = [
        'ffmpeg', '-y',
        '-f', 'concat',
        '-safe', '0',
        '-i', concat_list_path,
        '-c', 'copy',
        '-movflags', '+faststart',
        '-loglevel', 'info',
        FULL_VIDEO_PATH_FB
    ]

    merge_start = time.time()
    res = subprocess.run(ffmpeg_cmd, capture_output=True, text=True, errors='ignore')

    if res.returncode != 0:
        print("FFmpeg merge failed! Stderr:")
        print(res.stderr[-2000:])
        sys.exit(1)

    merge_duration = time.time() - merge_start
    full_size_mb = os.path.getsize(FULL_VIDEO_PATH_FB) / (1024 * 1024)
    print(f"Merge completed in {merge_duration:.1f}s!")
    print(f"Full video size: {full_size_mb:.2f} MB")

    # Clean up concat list
    if os.path.exists(concat_list_path):
        os.remove(concat_list_path)

    # Hardlink to D:\ and inside drama folder
    for target_path in [FULL_VIDEO_PATH_LOCAL, FULL_VIDEO_PATH_D_ROOT]:
        try:
            if os.path.exists(target_path):
                os.remove(target_path)
            os.link(FULL_VIDEO_PATH_FB, target_path)
            print(f"Hardlink created at: {target_path}")
        except Exception as e:
            print(f"Notice creating link for {target_path}: {e}")

    # Probe full video duration
    probe_cmd = [
        'ffprobe', '-v', 'error',
        '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        FULL_VIDEO_PATH_FB
    ]
    probe_res = subprocess.run(probe_cmd, capture_output=True, text=True, errors='ignore')
    if probe_res.returncode == 0:
        try:
            total_sec = float(probe_res.stdout.strip())
            hours = int(total_sec // 3600)
            minutes = int((total_sec % 3600) // 60)
            seconds = int(total_sec % 60)
            print(f"Total video duration: {hours:02d}:{minutes:02d}:{seconds:02d} ({total_sec:.1f} seconds)")
        except Exception:
            pass

    print("\n" + "=" * 60)
    print(f"SUCCESS! Drama '{DRAMA_TITLE}' (Eps 1-{TOTAL_EPISODES}) merged successfully!")
    print(f"Saved at:")
    print(f"  1. {FULL_VIDEO_PATH_D_ROOT}")
    print(f"  2. {FULL_VIDEO_PATH_FB}")
    print(f"  3. {FULL_VIDEO_PATH_LOCAL}")
    print("=" * 60)

if __name__ == "__main__":
    main()
