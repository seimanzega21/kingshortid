import os, sys, time, requests, urllib3, subprocess, shutil, json, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from botocore.config import Config
import boto3

urllib3.disable_warnings()
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

API_BASE  = 'https://api.shortlovers.id'
R2_PUBLIC = 'https://stream.shortlovers.id'

ADMIN_KEY = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}
WEB_HDRS  = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Referer': 'https://vidrama.asia/'
}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
BUCKET      = 'shortlovers'

TEMP_DIR    = 'D:/temp_global_scraper'
os.makedirs(TEMP_DIR, exist_ok=True)

LOCAL_BASE_DIR = r"D:\Video Drama\Facebook\Terbaru"
os.makedirs(LOCAL_BASE_DIR, exist_ok=True)

log_lock = threading.Lock()
completed_count = 0
total_tasks = 0

def safe_log(msg):
    with log_lock:
        print(msg, flush=True)

def get_r2_client():
    return boto3.client(
        's3',
        endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_KEY_ID,
        aws_secret_access_key=R2_SECRET,
        config=Config(signature_version='s3v4', retries={'max_attempts': 3, 'mode': 'standard'}),
        region_name='auto'
    )

def fetch_stream_url(vid_id, ep_no):
    url = f"https://vidrama.asia/api/melolo/watch?id={vid_id}&ep={ep_no}"
    for attempt in range(5):
        try:
            r = requests.get(url, headers=WEB_HDRS, verify=False, timeout=20)
            if r.ok:
                data = r.json()
                v_url = data.get('episode', {}).get('videoUrl')
                if v_url:
                    return v_url
            time.sleep(2 + attempt)
        except Exception:
            time.sleep(2 + attempt)
    return None

def download_video_stream(v_url, dest_path):
    headers = {'Referer': 'https://vidrama.asia/', 'User-Agent': WEB_HDRS['User-Agent']}
    for attempt in range(5):
        try:
            with requests.get(v_url, headers=headers, stream=True, timeout=30) as resp:
                if resp.status_code == 200:
                    with open(dest_path, 'wb') as f:
                        for chunk in resp.iter_content(chunk_size=65536):
                            if chunk:
                                f.write(chunk)
                    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 100000:
                        return True
                elif resp.status_code == 500:
                    time.sleep(4 + attempt * 2)
                else:
                    time.sleep(2)
        except Exception:
            time.sleep(3 + attempt)
    return False

def process_single_episode(task):
    global completed_count
    drama = task['drama']
    ep_no = task['ep_no']
    vid_id = drama['vid_id']
    db_id = drama['db_id']
    slug = drama['slug']
    title = drama['title']

    worker_id = f"{slug}_ep{ep_no:03d}_{int(time.time()*1000)%10000}"
    worker_dir = os.path.join(TEMP_DIR, worker_id)
    os.makedirs(worker_dir, exist_ok=True)

    raw_download = os.path.join(worker_dir, "downloaded.mp4")
    out_720 = os.path.join(worker_dir, "720p.mp4")
    out_540 = os.path.join(worker_dir, "540p.mp4")

    local_drama_dir = os.path.join(LOCAL_BASE_DIR, title)
    os.makedirs(local_drama_dir, exist_ok=True)
    local_file = os.path.join(local_drama_dir, f"ep{ep_no:02d}.mp4")

    try:
        # 1. Fetch URL
        v_url = fetch_stream_url(vid_id, ep_no)
        if not v_url:
            safe_log(f"[-] [{title}] [EP {ep_no:03d}] Gagal dapatkan stream URL dari Vidrama")
            return False

        # 2. Download raw stream via requests (resilient to 500 / shark risk)
        ok = download_video_stream(v_url, raw_download)
        if not ok:
            safe_log(f"[-] [{title}] [EP {ep_no:03d}] Gagal download stream")
            return False

        # 3. Process 720p with faststart
        cmd_720 = ['ffmpeg', '-y', '-i', raw_download, '-c', 'copy', '-movflags', '+faststart', '-loglevel', 'error', out_720]
        res_720 = subprocess.run(cmd_720, cwd=worker_dir)
        if res_720.returncode != 0 or not os.path.exists(out_720):
            # fallback if copy fails due to container issues
            cmd_720_reencode = ['ffmpeg', '-y', '-i', raw_download, '-c:v', 'libx264', '-crf', '23', '-preset', 'veryfast', '-c:a', 'aac', '-movflags', '+faststart', '-loglevel', 'error', out_720]
            subprocess.run(cmd_720_reencode, cwd=worker_dir, check=True)

        # 4. Process 540p with faststart
        cmd_540 = ['ffmpeg', '-y', '-i', out_720, '-vf', 'scale=540:-2', '-c:v', 'libx264', '-preset', 'superfast', '-crf', '25', '-c:a', 'copy', '-movflags', '+faststart', '-loglevel', 'error', out_540]
        subprocess.run(cmd_540, cwd=worker_dir, check=True)

        # 5. Upload to R2
        r2 = get_r2_client()
        key_720 = f"melolo/{slug}/ep{ep_no:03d}.mp4"
        key_540 = f"melolo/{slug}/ep{ep_no:03d}_540p.mp4"

        with open(out_720, 'rb') as f:
            r2.upload_fileobj(f, BUCKET, key_720, ExtraArgs={'ContentType': 'video/mp4', 'CacheControl': 'public, max-age=31536000'})
        
        f_540 = out_540 if os.path.exists(out_540) else out_720
        with open(f_540, 'rb') as f:
            r2.upload_fileobj(f, BUCKET, key_540, ExtraArgs={'ContentType': 'video/mp4', 'CacheControl': 'public, max-age=31536000'})

        # 6. Copy to local
        shutil.copy2(out_720, local_file)

        # 7. Register to DB
        t_buster = int(time.time())
        ep_payload = {
            'episodeNumber': ep_no,
            'title': f'Episode {ep_no}',
            'videoUrl': f"{R2_PUBLIC}/{key_720}?v={t_buster}",
            'videoUrl540p': f"{R2_PUBLIC}/{key_540}?v={t_buster}",
            'isVip': False,
            'coinPrice': 0,
            'duration': 90,
            'coverUrl': f"{R2_PUBLIC}/melolo/{slug}/cover_hq.jpg",
            'isActive': True
        }

        db_saved = False
        for attempt in range(5):
            try:
                rcr = requests.post(f"{API_BASE}/api/admin/dramas/{db_id}/episodes", headers=ADMIN_HDR, json=ep_payload, timeout=30)
                if rcr.ok:
                    db_saved = True
                    break
            except Exception:
                pass
            time.sleep(2)

        size_mb = os.path.getsize(out_720) / (1024*1024)
        with log_lock:
            completed_count += 1
            cur = completed_count
            tot = total_tasks

        if db_saved:
            safe_log(f"[+] [{title}] [EP {ep_no:03d}] Sukses ke R2, DB & Lokal ({size_mb:.1f} MB) [{cur}/{tot}]")
            return True
        else:
            safe_log(f"[!] [{title}] [EP {ep_no:03d}] Upload R2 & lokal sukses, tapi DB gagal [{cur}/{tot}]")
            return False

    except Exception as e:
        safe_log(f"[-] [{title}] [EP {ep_no:03d}] Exception: {str(e)[:100]}")
        return False
    finally:
        shutil.rmtree(worker_dir, ignore_errors=True)

def main():
    global total_tasks
    # Load missing plan
    plan_file = 'd:/kingshortid/scripts/missing_plan.json'
    if not os.path.exists(plan_file):
        print("File missing_plan.json tidak ditemukan!")
        return

    with open(plan_file, 'r') as f:
        dramas = json.load(f)

    # Re-verify against live DB to avoid duplicate work
    all_tasks = []
    print("="*70)
    print("VERIFIKASI LIVE DB SEBELUM MENJALANKAN PARALEL WORKER")
    print("="*70)

    for d in dramas:
        try:
            r = requests.get(f"{API_BASE}/api/dramas/{d['db_id']}?includeInactive=true", timeout=15)
            if r.ok:
                data = r.json()
                existing = {e['episodeNumber'] for e in data.get('episodes', [])}
                missing = [ep for ep in range(1, d['total'] + 1) if ep not in existing]
                print(f"[*] {d['title']}: {len(existing)}/{d['total']} (Kurang {len(missing)} episode)")
                for ep in missing:
                    all_tasks.append({'drama': d, 'ep_no': ep})
        except Exception as e:
            print(f"[!] Gagal verifikasi {d['title']}: {e}")

    total_tasks = len(all_tasks)
    print("="*70)
    print(f"TOTAL TUGAS PARALEL: {total_tasks} EPISODE DARI {len(dramas)} DRAMA")
    print("="*70)

    if total_tasks == 0:
        print("[*] SEMUA DRAMA SUDAH 100% LENGKAP!")
        return

    # Jalankan paralel dengan 3 worker threads
    # 3 worker threads adalah sweet spot: cepat dan tidak memicu rate-limit shark risk control
    concurrency = 3
    print(f"[*] Memulai ThreadPoolExecutor dengan {concurrency} workers paralel...\n")

    success_eps = 0
    fail_eps = 0

    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = {executor.submit(process_single_episode, task): task for task in all_tasks}
        for future in as_completed(futures):
            res = future.result()
            if res:
                success_eps += 1
            else:
                fail_eps += 1

    print("\n" + "="*70)
    print(f"PARALLEL INGESTION SELESAI!")
    print(f"Berhasil: {success_eps}/{total_tasks} episode")
    print(f"Gagal: {fail_eps}/{total_tasks} episode")
    print("="*70)

if __name__ == '__main__':
    main()
