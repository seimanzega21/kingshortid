"""
Ingestion script: vibeshort provider -> Cloudflare R2 + KingShort DB
Drama: [Dubbing]Kehormatan Keluarg (ID: 58758)
Provider: vibeshort
Total Episodes: 25
Subtitle: BURNED-IN (tidak perlu upload VTT)
"""

import os, sys, json, time, subprocess, requests, boto3, re, tempfile
from pathlib import Path

# ─── CONFIG ───────────────────────────────────────────────────────────────────
DRAMA_ID_SRC   = "58758"
PROVIDER       = "vibeshort"
LANG           = "id"
API_BASE       = "https://vidrama.asia/api/vibeshort"
ADMIN_KEY      = "00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14"
DB_BASE        = "https://api.shortlovers.id"
R2_BUCKET      = "shortlovers"
R2_CDN         = "https://stream.shortlovers.id"
R2_PREFIX      = "dramas/netshort"
HEADERS        = {"x-admin-key": ADMIN_KEY, "Content-Type": "application/json"}

# R2 credentials (env vars)
R2_ENDPOINT    = "https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com"
R2_ACCESS_KEY  = "07c99c897986ea52703c1285308d5e2c"
R2_SECRET_KEY  = "44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44"

TMPDIR = Path(tempfile.gettempdir()) / "vibeshort_ingest"
TMPDIR.mkdir(exist_ok=True)

# ─── HELPERS ──────────────────────────────────────────────────────────────────
def log(msg): print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def slugify(title: str) -> str:
    s = title.lower()
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'[\s_]+', '-', s)
    s = re.sub(r'-+', '-', s).strip('-')
    return s

def get_r2_client():
    return boto3.client(
        "s3",
        endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_ACCESS_KEY,
        aws_secret_access_key=R2_SECRET_KEY,
        region_name="auto",
    )

def upload_r2(client, local_path: Path, r2_key: str, content_type: str = "video/mp4") -> str:
    log(f"  ↑ Upload R2: {r2_key}")
    client.upload_file(
        str(local_path), R2_BUCKET, r2_key,
        ExtraArgs={"ContentType": content_type, "CacheControl": "public, max-age=31536000"}
    )
    return f"{R2_CDN}/{r2_key}"

def ffmpeg(*args, **kwargs):
    cmd = ["ffmpeg"] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True, **kwargs)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{result.stderr[-2000:]}")
    return result

# ─── STEP 1: Ambil detail & episode list ─────────────────────────────────────
log("=== STEP 1: Ambil detail drama ===")
detail_resp = requests.get(f"{API_BASE}?action=detail&id={DRAMA_ID_SRC}&lang={LANG}", timeout=20)
detail = detail_resp.json()["data"]
title    = detail["title"].replace("[Dubbing]", "").strip()   # "Kehormatan Keluarg"
summary  = detail["summary"]
total    = detail["totalEpisodes"]
cover_url_raw = detail["cover"]
log(f"Judul    : {title}")
log(f"Total Ep : {total}")

log("=== STEP 1b: Ambil episode list ===")
ep_resp   = requests.get(f"{API_BASE}?action=episodes&id={DRAMA_ID_SRC}&lang={LANG}", timeout=20)
episodes  = ep_resp.json()["data"]["episodes"]
log(f"Episode ditemukan: {len(episodes)}")

# ─── STEP 2: Download & konversi cover ───────────────────────────────────────
log("=== STEP 2: Download & konversi cover ke JPEG murni ===")
drama_slug = slugify(title)
log(f"Slug: {drama_slug}")

cover_raw_path  = TMPDIR / "cover_raw"
cover_clean_path = TMPDIR / "cover_clean.jpg"

r = requests.get(cover_url_raw, timeout=30, stream=True)
with open(cover_raw_path, "wb") as f:
    for chunk in r.iter_content(8192): f.write(chunk)
log(f"Cover raw didownload ({cover_raw_path.stat().st_size} bytes)")

ffmpeg("-y", "-i", str(cover_raw_path), "-update", "1", "-q:v", "2", str(cover_clean_path), timeout=30)
log(f"Cover dikonversi ke JPEG ({cover_clean_path.stat().st_size} bytes)")

r2 = get_r2_client()
cover_r2_key = f"{R2_PREFIX}/{drama_slug}/cover.jpg"
cover_cdn_url = upload_r2(r2, cover_clean_path, cover_r2_key, "image/jpeg")
log(f"Cover URL: {cover_cdn_url}")

# ─── STEP 3: Daftarkan drama ke DB ───────────────────────────────────────────
log("=== STEP 3: Daftarkan drama ke KingShort DB ===")
drama_payload = {
    "title": title,
    "description": summary,
    "cover": cover_cdn_url,
    "genres": ["Action", "Drama"],
    "status": "completed",
    "isActive": False,
    "totalEpisodes": total,
}
r = requests.post(f"{DB_BASE}/api/admin/dramas", headers=HEADERS, json=drama_payload, timeout=15)
if not r.ok:
    log(f"ERROR daftarkan drama: {r.status_code} {r.text}")
    sys.exit(1)
drama_db = r.json()
drama_db_id = drama_db.get("id") or drama_db.get("data", {}).get("id")
log(f"Drama berhasil didaftarkan. DB ID: {drama_db_id}")

# ─── STEP 4: Loop episode ─────────────────────────────────────────────────────
log("=== STEP 4: Proses setiap episode ===")
for ep in episodes:
    ep_no    = ep["episodeNumber"]
    ep_id_src = ep["id"]
    ep_num_str = f"{ep_no:03d}"
    log(f"\n--- Episode {ep_no}/{total} (src_id={ep_id_src}) ---")

    # 4a. Ambil stream URL
    stream_resp = requests.get(
        f"{API_BASE}?action=stream&id={DRAMA_ID_SRC}&chapterId={ep_id_src}&episode={ep_no}&lang={LANG}",
        timeout=20
    )
    stream_data = stream_resp.json().get("data", {})
    video_obj   = stream_data.get("video", {})
    # Utamakan 720p
    hls_url = video_obj.get("video_720") or video_obj.get("video_480") or video_obj.get("video_1080")
    if not hls_url:
        log(f"  SKIP: Tidak ada URL stream untuk ep {ep_no}")
        continue
    log(f"  HLS URL: {hls_url[:80]}...")

    # 4b. Download HLS -> MP4 sementara
    tmp_raw    = TMPDIR / f"ep{ep_num_str}_raw.mp4"
    tmp_720p   = TMPDIR / f"ep{ep_num_str}_720p.mp4"
    tmp_540p   = TMPDIR / f"ep{ep_num_str}_540p.mp4"

    log(f"  ↓ Download HLS ep {ep_no}...")
    ffmpeg("-y", "-i", hls_url, "-c", "copy", str(tmp_raw), timeout=180)
    log(f"  Raw MP4: {tmp_raw.stat().st_size // 1024} KB")

    # 4c. Encode 720p + faststart
    log(f"  🎬 Encode 720p...")
    ffmpeg("-y", "-i", str(tmp_raw),
           "-vf", "scale=720:-2",
           "-c:v", "libx264", "-crf", "23", "-preset", "fast",
           "-maxrate", "1500k", "-bufsize", "3000k",
           "-c:a", "aac", "-b:a", "128k",
           "-movflags", "+faststart",
           str(tmp_720p), timeout=300)
    log(f"  720p: {tmp_720p.stat().st_size // 1024} KB")

    # 4d. Encode 540p + faststart
    log(f"  🎬 Encode 540p...")
    ffmpeg("-y", "-i", str(tmp_720p),
           "-vf", "scale=540:-2",
           "-c:v", "libx264", "-crf", "26", "-preset", "fast",
           "-maxrate", "1000k", "-bufsize", "2000k",
           "-c:a", "aac", "-b:a", "96k",
           "-movflags", "+faststart",
           str(tmp_540p), timeout=300)
    log(f"  540p: {tmp_540p.stat().st_size // 1024} KB")

    # 4e. Upload ke R2
    r2_key_720 = f"{R2_PREFIX}/{drama_slug}/ep{ep_num_str}_720p.mp4"
    r2_key_540 = f"{R2_PREFIX}/{drama_slug}/ep{ep_num_str}_540p.mp4"
    url_720 = upload_r2(r2, tmp_720p, r2_key_720)
    url_540 = upload_r2(r2, tmp_540p, r2_key_540)

    # 4f. Daftarkan episode ke DB
    ep_payload = {
        "dramaId": drama_db_id,
        "episodeNumber": ep_no,
        "title": f"Episode {ep_no}",
        "videoUrl": url_720,
        "videoUrl540p": url_540,
        "isActive": True,
        "isVip": False,
        "coinPrice": 0,
    }
    r = requests.post(f"{DB_BASE}/api/admin/episodes", headers=HEADERS, json=ep_payload, timeout=15)
    if r.ok:
        log(f"  ✅ Episode {ep_no} didaftarkan ke DB")
    else:
        log(f"  ❌ Gagal daftarkan ep {ep_no}: {r.status_code} {r.text[:300]}")

    # 4g. Bersihkan file temp
    for f_tmp in [tmp_raw, tmp_720p, tmp_540p]:
        try: f_tmp.unlink()
        except: pass

# ─── STEP 5: Aktifkan drama ───────────────────────────────────────────────────
log("\n=== STEP 5: Aktifkan drama ===")
r = requests.patch(f"{DB_BASE}/api/admin/dramas/{drama_db_id}", headers=HEADERS, json={"isActive": True}, timeout=15)
if r.ok:
    log(f"✅ Drama aktif! DB ID: {drama_db_id}")
else:
    log(f"⚠️ Gagal aktifkan: {r.status_code} {r.text}")

log("\n🎉 SELESAI! Drama 'Kehormatan Keluarg' berhasil diingestion.")
log(f"   Drama DB ID : {drama_db_id}")
log(f"   Slug        : {drama_slug}")
log(f"   Total Ep    : {total}")
