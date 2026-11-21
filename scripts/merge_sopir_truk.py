import os
import sys
import requests
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

DRAMA_ID = "lrtv1r4utkpt9wak181eii7s"
DRAMA_NAME = "Sopir_Truk_di_Jalur_Maut"
BASE_DIR = r"D:\Video Drama"
TARGET_DIR = os.path.join(BASE_DIR, DRAMA_NAME)
SEGMENTS_DIR = os.path.join(TARGET_DIR, "segments")
OUTPUT_FILE = os.path.join(TARGET_DIR, f"{DRAMA_NAME}_Full_720p.mp4")
CONCAT_LIST = os.path.join(TARGET_DIR, "concat_list.txt")

os.makedirs(SEGMENTS_DIR, exist_ok=True)

print(f"=== Memulai Proses Penggabungan: {DRAMA_NAME} ===")
print(f"Target Output: {OUTPUT_FILE}")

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
    
    filename = f"ep_{ep_num:03d}.mp4"
    filepath = os.path.join(SEGMENTS_DIR, filename)

    # Cek jika file sudah ada dan valid (size > 100KB)
    if os.path.exists(filepath) and os.path.getsize(filepath) > 100000:
        return filepath

    for attempt in range(3):
        try:
            r = requests.get(url, stream=True, timeout=30)
            if r.status_code == 200:
                with open(filepath, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1024*1024):
                        if chunk:
                            f.write(chunk)
                print(f"[OK] Ep {ep_num:03d} berhasil diunduh ({os.path.getsize(filepath)//1024} KB)")
                return filepath
        except Exception as e:
            print(f"[Retry {attempt+1}] Ep {ep_num:03d} gagal: {e}")
            time.sleep(2)

    print(f"[FAILED] Ep {ep_num:03d} gagal setelah 3 percobaan.")
    return None

print("\n--- Mendownload Episode (5 Threads) ---")
with ThreadPoolExecutor(max_workers=5) as executor:
    downloaded_files = list(executor.map(download_ep, episodes))

if any(f is None for f in downloaded_files):
    print("Ada episode yang gagal diunduh. Penggabungan dibatalkan.")
    sys.exit(1)

print("\nSemua episode berhasil diunduh!")

# 3. Buat file list untuk FFmpeg concat demuxer
with open(CONCAT_LIST, "w", encoding="utf-8") as f:
    for ep in episodes:
        ep_num = ep["episodeNumber"]
        filename = f"ep_{ep_num:03d}.mp4"
        seg_path = os.path.join(SEGMENTS_DIR, filename).replace("\\", "/")
        f.write(f"file '{seg_path}'\n")

print(f"Concat list ditulis ke: {CONCAT_LIST}")

# 4. Gabungkan menggunakan FFmpeg
# Coba concat demuxer direct stream copy terlebih dahulu
print("\n--- Menggabungkan Video menggunakan FFmpeg ---")
cmd_concat = [
    "ffmpeg", "-y",
    "-f", "concat",
    "-safe", "0",
    "-i", CONCAT_LIST,
    "-c", "copy",
    "-movflags", "+faststart",
    OUTPUT_FILE
]

print("Menjalankan direct copy concat...")
res = subprocess.run(cmd_concat, capture_output=True, text=True)

if res.returncode != 0 or not os.path.exists(OUTPUT_FILE) or os.path.getsize(OUTPUT_FILE) < 1000000:
    print("Direct copy gagal atau tidak cocok, melakukan re-encode cepat 720p...")
    cmd_reencode = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", CONCAT_LIST,
        "-vf", "scale=720:-2",
        "-c:v", "libx264",
        "-crf", "23",
        "-preset", "veryfast",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        OUTPUT_FILE
    ]
    res_re = subprocess.run(cmd_reencode, capture_output=True, text=True)
    if res_re.returncode != 0:
        print("Re-encode juga gagal:", res_re.stderr[-500:])
        sys.exit(1)

file_size_mb = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)
print(f"\n=== SUKSES ===")
print(f"File video gabungan berhasil dibuat: {OUTPUT_FILE}")
print(f"Ukuran file: {file_size_mb:.2f} MB")
