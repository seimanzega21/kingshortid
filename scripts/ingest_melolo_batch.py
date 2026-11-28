import os, sys, time, requests, urllib3, subprocess, shutil, argparse, re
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

def get_r2():
    return boto3.client(
        's3',
        endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_KEY_ID,
        aws_secret_access_key=R2_SECRET,
        config=Config(signature_version='s3v4', retries={'max_attempts': 3, 'mode': 'standard'}),
        region_name='auto'
    )

def ensure_drama_sop(d_info, intro, cover_url_r2):
    r = requests.get(f"{API_BASE}/api/dramas?limit=1000&includeInactive=true", timeout=15).json()
    dramas = r if isinstance(r, list) else r.get('dramas', [])
    for d in dramas:
        if d_info['slug'].lower() == d.get('slug', '').lower() or d_info['title'].lower() in d.get('title', '').lower():
            did = d['id']
            print(f"  [*] Drama sudah ada di DB! ID: {did}, memperbarui status...")
            requests.patch(f"{API_BASE}/api/admin/dramas/{did}", headers=ADMIN_HDR, json={'isActive': False, 'status': 'completed'}, timeout=10)
            return did
            
    import random
    v = random.randint(2000, 5000)
    l = random.randint(1000, 2500)
    rat = round(random.uniform(9.1, 9.8), 1)

    payload = {
        'title': d_info['title'],
        'description': intro or f"Drama seru: {d_info['title']}",
        'cover': cover_url_r2,
        'status': 'completed',
        'isActive': False, # Default pending
        'genres': d_info.get('genres', ['Drama', 'Romance'])
    }
    rc = requests.post(f"{API_BASE}/api/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=20)
    if rc.ok:
        did = rc.json().get('id')
        print(f"  [+] Berhasil membuat drama di DB! ID: {did}")
        try:
            requests.patch(f"{API_BASE}/api/dramas/{did}", headers=ADMIN_HDR, json={'views': v, 'likes': l, 'rating': rat}, timeout=10)
            print(f"  [+] Stats diatur: Views {v}, Likes {l}, Rating {rat}")
        except Exception as ex:
            print(f"  [!] Gagal set stats: {ex}")
        return did
    else:
        raise Exception(f"Gagal membuat drama: {rc.status_code} {rc.text}")

def fetch_episode_stream_url(vid_id, ep_no):
    for attempt in range(5):
        try:
            url = f"https://vidrama.asia/api/melolo/watch?id={vid_id}&ep={ep_no}"
            r = requests.get(url, headers=WEB_HDRS, verify=False, timeout=20)
            if r.ok:
                data = r.json()
                v_url = data.get('episode', {}).get('videoUrl')
                if v_url:
                    return v_url
            time.sleep(2)
        except Exception as e:
            time.sleep(3)
    return None

def download_stream_robust(v_url, dest_path):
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
                    time.sleep(3 + attempt * 2)
                else:
                    time.sleep(2)
        except Exception:
            time.sleep(2 + attempt)
    return False

def process_episode_sop(vid_id, ep_no, drama_id, slug, r2, provider, local_dir):
    v_url = fetch_episode_stream_url(vid_id, ep_no)
    if not v_url:
        return ep_no, False, None, "Gagal mendapatkan videoUrl dari Vidrama"

    key_720 = f"{provider}/{slug}/ep{ep_no:03d}.mp4"
    key_540 = f"{provider}/{slug}/ep{ep_no:03d}_540p.mp4"
    
    worker_dir = os.path.join(TEMP_DIR, f"{slug}_ep{ep_no:03d}_{int(time.time()*1000)%10000}")
    os.makedirs(worker_dir, exist_ok=True)
    raw_download = os.path.join(worker_dir, "downloaded.mp4")
    out_raw = os.path.join(worker_dir, "raw.mp4")
    out_540 = os.path.join(worker_dir, "540p.mp4")
    
    try:
        ok = download_stream_robust(v_url, raw_download)
        if not ok:
            return ep_no, False, None, "Gagal download stream dari CDN"

        # Download 720p / raw stream with faststart
        cmd_raw = ['ffmpeg', '-y', '-i', raw_download, '-c', 'copy', '-movflags', '+faststart', '-loglevel', 'error', out_raw]
        res_raw = subprocess.run(cmd_raw, cwd=worker_dir)
        if res_raw.returncode != 0 or not os.path.exists(out_raw):
            cmd_raw_reencode = ['ffmpeg', '-y', '-i', raw_download, '-c:v', 'libx264', '-crf', '23', '-preset', 'veryfast', '-c:a', 'aac', '-movflags', '+faststart', '-loglevel', 'error', out_raw]
            subprocess.run(cmd_raw_reencode, cwd=worker_dir, check=True)
        
        # 540p encode with faststart
        cmd_540 = ['ffmpeg', '-y', '-i', out_raw, '-vf', 'scale=540:-2', '-c:v', 'libx264', '-preset', 'superfast', '-crf', '25', '-c:a', 'copy', '-movflags', '+faststart', '-loglevel', 'error', out_540]
        subprocess.run(cmd_540, cwd=worker_dir, check=True)
        
        # Upload 720p to R2
        with open(out_raw, 'rb') as f:
            r2.upload_fileobj(f, BUCKET, key_720, ExtraArgs={'ContentType': 'video/mp4', 'CacheControl': 'public, max-age=31536000'})
            
        # Upload 540p to R2
        f_540 = out_540 if os.path.exists(out_540) else out_raw
        with open(f_540, 'rb') as f:
            r2.upload_fileobj(f, BUCKET, key_540, ExtraArgs={'ContentType': 'video/mp4', 'CacheControl': 'public, max-age=31536000'})
            
        # Local copy
        if local_dir:
            local_ep_path = os.path.join(local_dir, f"ep{ep_no:02d}.mp4")
            shutil.copy2(out_raw, local_ep_path)
            
        t_buster = int(time.time())
        ep_payload = {
            'episodeNumber': ep_no,
            'title': f'Episode {ep_no}',
            'videoUrl': f"{R2_PUBLIC}/{key_720}?v={t_buster}",
            'videoUrl540p': f"{R2_PUBLIC}/{key_540}?v={t_buster}",
            'isVip': False,
            'coinPrice': 0,
            'duration': 90,
            'coverUrl': f"{R2_PUBLIC}/{provider}/{slug}/cover_hq.jpg",
            'isActive': True
        }
        
        size_mb = os.path.getsize(out_raw) / (1024*1024)
        return ep_no, True, ep_payload, f"OK ({size_mb:.1f} MB)"
    except Exception as e:
        return ep_no, False, None, str(e)[:100]
    finally:
        shutil.rmtree(worker_dir, ignore_errors=True)

def process_single_drama(drama_info, provider, is_dry_run, local_base_dir):
    title = drama_info['title']
    vid_id = drama_info['id']
    slug = drama_info['slug']
    print(f"\n>> Memproses Drama: {title} (ID: {vid_id})")
    
    if is_dry_run:
        print(f"   [DRY RUN] Akan disedot jika dry-run dimatikan.")
        return True
        
    r2 = get_r2()
    
    # 1. Ambil detail awal drama dari vidrama
    initial_data = None
    for attempt in range(5):
        try:
            url_api = f"https://vidrama.asia/api/melolo/watch?id={vid_id}&ep=1"
            r = requests.get(url_api, headers=WEB_HDRS, verify=False, timeout=20)
            if r.ok:
                initial_data = r.json()
                if initial_data.get('success'):
                    break
            time.sleep(2)
        except Exception as e:
            time.sleep(3)
            
    if not initial_data or not initial_data.get('success'):
        print(f"   [!] Gagal mengambil metadata drama dari Vidrama.")
        return False
        
    drama_meta = initial_data.get('drama', {})
    if drama_meta.get('title'):
        title = drama_meta.get('title')
        drama_info['title'] = title
        
    total_episodes = drama_meta.get('totalEpisode') or 80
    desc = drama_meta.get('synopsis', f"Drama seru {title}")
    
    # Setup local directory
    if local_base_dir:
        safe_title = re.sub(r'[\\/*?:"<>|]', "", title)
        local_dir = os.path.join(local_base_dir, safe_title)
        os.makedirs(local_dir, exist_ok=True)
    else:
        local_dir = None
        
    print(f"   [*] Total {total_episodes} episode ditemukan di sumbernya.")
    
    # 2. Cover processing (HD upscale 1080p width + pure JPEG conversion)
    cover_src = drama_meta.get('cover')
    cover_r2_url = f"{R2_PUBLIC}/{provider}/{slug}/cover_hq.jpg"
    
    if cover_src:
        for attempt in range(3):
            try:
                rcov = requests.get(cover_src, headers=WEB_HDRS, verify=False, timeout=20)
                if rcov.ok:
                    raw_cov = os.path.join(TEMP_DIR, f"{slug}_cov.raw")
                    jpg_cov = os.path.join(TEMP_DIR, f"{slug}_cov.jpg")
                    with open(raw_cov, "wb") as f:
                        f.write(rcov.content)
                        
                    # Upscale ke 1080p width dan convert ke Progressive JPEG murni
                    subprocess.run(['ffmpeg', '-y', '-i', raw_cov, '-vf', 'scale=1080:-1', '-update', '1', '-q:v', '2', jpg_cov], check=True, capture_output=True)
                    with open(jpg_cov, "rb") as f:
                        r2.upload_fileobj(f, BUCKET, f"{provider}/{slug}/cover_hq.jpg", ExtraArgs={'ContentType': 'image/jpeg', 'CacheControl': 'public, max-age=31536000'})
                    
                    if local_dir:
                        local_cov_path = os.path.join(local_dir, "cover_hq.jpg")
                        shutil.copy2(jpg_cov, local_cov_path)
                        
                    for tf in [raw_cov, jpg_cov]:
                        if os.path.exists(tf): os.remove(tf)
                    print(f"   [+] Cover HD berhasil diproses & disimpan lokal + R2.")
                    break
            except Exception as e:
                time.sleep(2)
                
    # 3. Daftarkan Drama di Database
    try:
        drama_db_id = ensure_drama_sop(drama_info, desc, cover_r2_url)
    except Exception as e:
        print(f"   [!] Gagal mendaftarkan drama: {e}")
        return False
        
    # 4. Check existing episodes in DB
    d_detail = requests.get(f"{API_BASE}/api/dramas/{drama_db_id}?includeInactive=true", timeout=20).json()
    existing_eps = {e['episodeNumber'] for e in d_detail.get('episodes', [])}
    missing_eps = [ep for ep in range(1, total_episodes + 1) if ep not in existing_eps]
    
    print(f"   [*] Melanjutkan {len(missing_eps)} episode yang belum ada (dari {total_episodes})...")
    
    if not missing_eps:
        print("   [*] Selesai! Semua episode sudah ada.")
        return True

    success_count = 0
    results = []
    
    # 3 workers for optimal stability against rate limits
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(process_episode_sop, vid_id, ep, drama_db_id, slug, r2, provider, local_dir): ep for ep in missing_eps}
        for future in as_completed(futures):
            ep_no, ok, payload, msg = future.result()
            if ok:
                results.append((ep_no, payload, msg))
                print(f"      [~] [EP {ep_no:02d}] Video sukses ke R2 & Lokal, menunggu antrean DB...", flush=True)
            else:
                print(f"      [-] [EP {ep_no:02d}] Gagal ({msg})", flush=True)
                
    # 5. Simpan ke database berurutan
    results.sort(key=lambda x: x[0])
    print(f"   [*] Menyimpan {len(results)} episode ke database secara berurutan...")
    
    for ep_no, payload, msg in results:
        success = False
        for attempt in range(5):
            try:
                rcr = requests.post(f"{API_BASE}/api/admin/dramas/{drama_db_id}/episodes", headers=ADMIN_HDR, json=payload, timeout=30)
                if rcr.ok:
                    success = True
                    break
            except Exception as e:
                print(f"      [!] Error simpan ep {ep_no} ke DB (attempt {attempt+1}): {e}")
            time.sleep(2)
            
        if success:
            success_count += 1
            print(f"      [+] [EP {ep_no:02d}] Sukses disimpan di DB ({msg})", flush=True)
        else:
            print(f"      [-] [EP {ep_no:02d}] Gagal simpan ke DB", flush=True)
                
    print(f"   [*] Selesai {title}: {success_count}/{len(missing_eps)} episode diproses.")
    return True

def main():
    parser = argparse.ArgumentParser(description="Ingestion Pipeline Melolo")
    parser.add_argument('--url', type=str, nargs='*', help="URL drama Vidrama yang ingin disedot")
    args = parser.parse_args()

    if args.url:
        urls = args.url
    else:
        urls = [
            "https://vidrama.asia/movie/sensasi-nelayan-lautan-1--7704613610131082245?provider=melolo"
        ]
    
    print("="*70)
    print(f"INGESTION PIPELINE - {len(urls)} Drama")
    print("="*70)
    
    for url in urls:
        import urllib.parse
        parsed = urllib.parse.urlparse(url)
        path_parts = parsed.path.split('/')
        vid_id = path_parts[-1].split('--')[-1]
        slug = path_parts[-1].split('--')[0]
        title = slug.replace('-', ' ').title()
        
        drama_info = {
            'id': vid_id,
            'slug': slug,
            'title': title,
            'genres': ['Drama', 'Romance']
        }
        
        process_single_drama(drama_info, 'melolo', False, LOCAL_BASE_DIR)

if __name__ == '__main__':
    main()
