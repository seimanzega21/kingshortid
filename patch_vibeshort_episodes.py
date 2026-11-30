"""
Patch: Daftarkan 25 episode Kehormatan Keluarg ke DB
Video sudah ada di R2, hanya perlu daftarkan ke DB.
"""

import requests, time

ADMIN_KEY   = "00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14"
DB_BASE     = "https://api.shortlovers.id"
DRAMA_DB_ID = "usgap1q01soaoficq7nr9dei"
SLUG        = "kehormatan-keluarg"
CDN         = "https://stream.shortlovers.id"
R2_PREFIX   = f"dramas/netshort/{SLUG}"
HEADERS     = {"x-admin-key": ADMIN_KEY, "Content-Type": "application/json"}
TOTAL_EPS   = 25

def log(msg): print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

log(f"Mendaftarkan {TOTAL_EPS} episode untuk drama ID: {DRAMA_DB_ID}")

ok_count  = 0
err_count = 0

for ep_no in range(1, TOTAL_EPS + 1):
    ep_num_str = f"{ep_no:03d}"
    url_720 = f"{CDN}/{R2_PREFIX}/ep{ep_num_str}_720p.mp4"
    url_540 = f"{CDN}/{R2_PREFIX}/ep{ep_num_str}_540p.mp4"

    ep_payload = {
        "episodeNumber": ep_no,
        "title": f"Episode {ep_no}",
        "videoUrl": url_720,
        "videoUrl540p": url_540,
        "isActive": True,
        "isVip": False,
        "coinPrice": 0,
    }

    r = requests.post(
        f"{DB_BASE}/api/admin/dramas/{DRAMA_DB_ID}/episodes",
        headers=HEADERS,
        json=ep_payload,
        timeout=15
    )
    if r.ok:
        log(f"  ✅ Episode {ep_no:2d}/{TOTAL_EPS} didaftarkan")
        ok_count += 1
    else:
        log(f"  ❌ Episode {ep_no:2d}/{TOTAL_EPS} GAGAL: {r.status_code} {r.text[:200]}")
        err_count += 1

log(f"\n=== SELESAI === OK: {ok_count} | GAGAL: {err_count}")
