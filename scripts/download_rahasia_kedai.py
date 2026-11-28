import os, sys, time, requests
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

API_BASE = 'https://api.shortlovers.id'
DRAMA_ID = 't68ivbtvj6lor7mhx56zlv67'
TARGET_DIR = r"D:\Video Drama\Facebook\Terbaru\Rahasia Kedai ke Zaman Purba"

os.makedirs(TARGET_DIR, exist_ok=True)

print("="*60)
print("FETCHING DRAMA DETAIL FROM KINGSHORT API")
print("="*60)

r = requests.get(f"{API_BASE}/api/dramas/{DRAMA_ID}?includeInactive=true", timeout=15)
if not r.ok:
    print(f"Error fetching drama: {r.status_code}")
    sys.exit(1)

data = r.json()
title = data.get('title', 'Rahasia Kedai ke Zaman Purba')
cover_url = data.get('cover')
episodes = data.get('episodes', [])
episodes.sort(key=lambda x: x.get('episodeNumber', 0))

print(f"Title: {title}")
print(f"Total Episodes: {len(episodes)}")
print(f"Target Directory: {TARGET_DIR}")

# 1. Download Cover
if cover_url:
    cover_dest = os.path.join(TARGET_DIR, "cover_hq.jpg")
    try:
        resp = requests.get(cover_url, timeout=20)
        if resp.ok:
            with open(cover_dest, 'wb') as f:
                f.write(resp.content)
            print(f"[+] Cover saved: cover_hq.jpg ({len(resp.content)/(1024):.1f} KB)")
        else:
            print(f"[!] Cover download failed: HTTP {resp.status_code}")
    except Exception as e:
        print(f"[!] Cover download error: {e}")

# 2. Download Episodes
def download_ep(ep):
    ep_num = ep.get('episodeNumber')
    v_url = ep.get('videoUrl')
    if not v_url:
        return ep_num, False, "No URL"
    
    filename = f"ep{ep_num:02d}.mp4"
    dest_file = os.path.join(TARGET_DIR, filename)

    # Check if already downloaded
    if os.path.exists(dest_file) and os.path.getsize(dest_file) > 1000000:
        return ep_num, True, f"Sudah ada ({os.path.getsize(dest_file)/(1024*1024):.1f} MB)"

    for attempt in range(3):
        try:
            with requests.get(v_url, stream=True, timeout=60) as resp:
                if resp.status_code == 200:
                    with open(dest_file, 'wb') as f:
                        for chunk in resp.iter_content(chunk_size=131072):
                            if chunk:
                                f.write(chunk)
                    size_mb = os.path.getsize(dest_file) / (1024*1024)
                    return ep_num, True, f"OK ({size_mb:.1f} MB)"
                else:
                    time.sleep(2)
        except Exception as e:
            time.sleep(2)

    return ep_num, False, "Download error after 3 attempts"

print("\n" + "="*60)
print(f"DOWNLOADING {len(episodes)} EPISODES PARALLEL (5 WORKERS)")
print("="*60)

completed = 0
success_count = 0
total = len(episodes)

with ThreadPoolExecutor(max_workers=5) as executor:
    futures = {executor.submit(download_ep, ep): ep for ep in episodes}
    for future in as_completed(futures):
        ep_num, ok, msg = future.result()
        completed += 1
        if ok:
            success_count += 1
            print(f"[+] [EP {ep_num:02d}] Berhasil disimpan - {msg} [{completed}/{total}]", flush=True)
        else:
            print(f"[-] [EP {ep_num:02d}] GAGAL: {msg} [{completed}/{total}]", flush=True)

print("\n" + "="*60)
print(f"DOWNLOAD FINISHED: {success_count}/{total} episodes successfully saved to:")
print(f"{TARGET_DIR}")
print("="*60)
