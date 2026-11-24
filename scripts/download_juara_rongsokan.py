import os
import sys
import requests
import time
from concurrent.futures import ThreadPoolExecutor

DRAMA_ID = "yugjfz252uxiri8vmi7aoypm"
DRAMA_NAME = "Juara_dari_Rongsokan"
BASE_DIR = r"D:\Video Drama"
TARGET_DIR = os.path.join(BASE_DIR, DRAMA_NAME)

os.makedirs(TARGET_DIR, exist_ok=True)

print(f"=== Memulai Download Episode: {DRAMA_NAME} ===")
print(f"Folder Tujuan: {TARGET_DIR}")

# 1. Ambil daftar episode dari API
API_URL = f"https://api.shortlovers.id/api/dramas/{DRAMA_ID}/episodes"
print("Mengambil daftar episode...")
resp = requests.get(API_URL, timeout=15)
if resp.status_code != 200:
    print(f"Gagal mengambil episode. HTTP {resp.status_code}")
    sys.exit(1)

episodes = resp.json()
episodes.sort(key=lambda x: x["episodeNumber"])
total_eps = len(episodes)
print(f"Total episode ditemukan: {total_eps}")

# 2. Download episode dengan multi-threading (5 worker)
def download_ep(ep):
    ep_num = ep["episodeNumber"]
    url = ep.get("videoUrl")
    if not url:
        print(f"[Error] Ep {ep_num} tidak memiliki videoUrl!")
        return None
    
    filename = f"Episode_{ep_num:02d}.mp4"
    filepath = os.path.join(TARGET_DIR, filename)

    # Cek jika file sudah ada dan valid (size > 100KB)
    if os.path.exists(filepath) and os.path.getsize(filepath) > 100000:
        print(f"[Skip] {filename} sudah ada ({os.path.getsize(filepath)//1024} KB)")
        return filepath

    for attempt in range(3):
        try:
            r = requests.get(url, stream=True, timeout=30)
            if r.status_code == 200:
                with open(filepath, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1024*1024):
                        if chunk:
                            f.write(chunk)
                print(f"[OK] {filename} berhasil diunduh ({os.path.getsize(filepath)//1024} KB)")
                return filepath
        except Exception as e:
            print(f"[Retry {attempt+1}] {filename} gagal: {e}")
            time.sleep(2)

    print(f"[FAILED] {filename} gagal setelah 3 percobaan.")
    return None

print("\n--- Mendownload Episode (5 Threads) ---")
with ThreadPoolExecutor(max_workers=5) as executor:
    downloaded_files = list(executor.map(download_ep, episodes))

failed = [f for f in downloaded_files if f is None]
if failed:
    print(f"\n[Warning] Ada {len(failed)} episode yang gagal diunduh.")
    sys.exit(1)
else:
    print(f"\n=== SUKSES ===")
    print(f"Semua {total_eps} episode drama '{DRAMA_NAME}' berhasil diunduh ke: {TARGET_DIR}")
