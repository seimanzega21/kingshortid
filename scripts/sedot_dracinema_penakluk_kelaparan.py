#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quick ingestion: Penakluk Kelaparan - Episode 1-5 (FREE)
Download → Encode 720p/540p → R2 → KingShort DB
"""
import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import os, json, base64, time, subprocess, requests, urllib3, boto3
from pathlib import Path
from botocore.config import Config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ── CONFIG ────────────────────────────────────────────────────────────────────
API_BASE    = 'https://api.shortlovers.id/api'
ADMIN_KEY   = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR   = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

DRACINEMA_API_KEY = 'xb3MdwdLrZrpaDXvrLLwfP=='
MOVIE_KEY   = 'penakluk-kelaparan-mr_122807414'
TITLE       = 'Penakluk Kelaparan'
SLUG        = 'penakluk-kelaparan'
TOTAL_EPS   = 93
PREFIX      = f"dracinema/{SLUG}"
COVER_URL   = 'https://img.mebilu.com/Hbgf8tkD9_jqs2xcrrpHVDKsGJBXJCpE370I4c8Vyhr9uSJJux31-gMaWNiI9lbo.webp'
DESCRIPTION = ('Pada masa lampau yang penuh tantangan, seorang pemuda modern '
               'bernama Roger mendapati dirinya terlahir kembali. Dengan sistem '
               'dan kemampuan istimewanya, ia berjuang untuk bertahan hidup dan '
               'menghidupi desa di tengah kelaparan hebat.')
GENRES      = ['Bangkit Kembali', 'Sistem', 'Pedesaan']

TEMP_DIR = Path("D:/temp_scraper") / SLUG
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# ── R2 CLIENT ─────────────────────────────────────────────────────────────────
s3 = boto3.client('s3', endpoint_url=R2_ENDPOINT,
                  aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
                  config=Config(signature_version='s3v4', retries={'max_attempts': 3}),
                  region_name='auto')

def r2_exists(key):
    try:
        s3.head_object(Bucket=R2_BUCKET, Key=key)
        return True
    except: return False

def r2_upload(local_path, key, ct='video/mp4'):
    s3.upload_file(str(local_path), R2_BUCKET, key,
                   ExtraArgs={'ContentType': ct},
                   Config=boto3.s3.transfer.TransferConfig(
                       multipart_threshold=30*1024*1024, multipart_chunksize=10*1024*1024))
    return f"{R2_PUBLIC}/{key}"

# ── PLAYBACK ──────────────────────────────────────────────────────────────────
def decode_jwt(t):
    p = t.split('.')[1].replace('-','+').replace('_','/')
    pad = 4 - len(p) % 4
    if pad != 4: p += '=' * pad
    return json.loads(base64.b64decode(p).decode('utf-8', errors='replace'))

def get_playback(ep, cookies=None):
    hdrs = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'X-API-Key': DRACINEMA_API_KEY,
        'Content-Type': 'application/json',
        'Origin': 'https://www.dracinema.com',
        'Referer': f'https://www.dracinema.com/play/{MOVIE_KEY}'
    }
    for att in range(3):
        try:
            r = requests.post('https://www.dracinema.com/api/playback',
                json={'movieKey': MOVIE_KEY, 'episode': ep},
                headers=hdrs, cookies=cookies or {}, timeout=20)
            if not r.ok: time.sleep(2); continue
            d = r.json()
            if 'token' not in d: return None
            payload = decode_jwt(d['token'])
            if payload.get('kind') == 'ok': return payload
            print(f"  [{payload.get('kind')}]", end='', flush=True)
            return None
        except Exception as e:
            print(f"  [err:{e}]", end='', flush=True)
            time.sleep(3)
    return None

# ── COVER ─────────────────────────────────────────────────────────────────────
def ensure_cover():
    cover_key = f"{PREFIX}/cover.jpg"
    if r2_exists(cover_key):
        print(f"[COVER] Already on R2")
        return f"{R2_PUBLIC}/{cover_key}"
    print(f"[COVER] Downloading & converting...")
    raw = TEMP_DIR / "raw_cover.tmp"
    clean = TEMP_DIR / "cover_clean.jpg"
    try:
        r = requests.get(COVER_URL, timeout=20)
        raw.write_bytes(r.content)
        subprocess.run(['ffmpeg','-y','-i',str(raw),'-update','1','-q:v','2',str(clean)],
                        capture_output=True, timeout=30)
        if clean.exists():
            r2_upload(clean, cover_key, 'image/jpeg')
            clean.unlink(missing_ok=True)
        else:
            r2_upload(raw, cover_key, 'image/jpeg')
        raw.unlink(missing_ok=True)
        print(f"[COVER] Uploaded!")
        return f"{R2_PUBLIC}/{cover_key}"
    except Exception as e:
        print(f"[COVER] Error: {e}")
        return f"{R2_PUBLIC}/{cover_key}"

# ── DB ────────────────────────────────────────────────────────────────────────
def get_or_create_drama(cover_url):
    print(f"\n[DB] Checking '{TITLE}'...")
    try:
        r = requests.get(f"{API_BASE}/dramas?limit=2000&includeInactive=true",
                         headers=ADMIN_HDR, timeout=20)
        if r.ok:
            for d in r.json().get('dramas', []):
                if d.get('title','').strip().lower() == TITLE.lower():
                    print(f"  -> Exists (ID: {d['id']})")
                    return d['id']
    except Exception as e:
        print(f"  [WARN] {e}")
    payload = {
        'title': TITLE, 'description': DESCRIPTION,
        'cover': cover_url, 'genres': GENRES,
        'totalEpisodes': TOTAL_EPS, 'country': 'China',
        'language': 'Indonesia', 'status': 'completed', 'isActive': False
    }
    try:
        r = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            nid = r.json().get('id')
            print(f"  -> Created (ID: {nid})")
            return nid
        print(f"  [ERROR] {r.status_code} {r.text[:200]}")
    except Exception as e:
        print(f"  [ERROR] {e}")
    return None

def upsert_episode(drama_id, ep, u720, u540=None):
    payload = {'episodeNumber': ep, 'title': f'Episode {ep}',
               'videoUrl': u720, 'isActive': True, 'isVip': False, 'coinPrice': 0}
    if u540: payload['videoUrl540p'] = u540
    try:
        r = requests.post(f"{API_BASE}/admin/dramas/{drama_id}/episodes",
                          headers=ADMIN_HDR, json=payload, timeout=20)
        return r.json().get('id') if r.ok else None
    except: return None

def link_subtitle(ep_id, url):
    try:
        sr = requests.get(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR, timeout=10)
        if sr.ok and any(s.get('language') in ('id','indonesia') for s in sr.json().get('subtitles',[])):
            return
        requests.post(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR,
                       json={'language':'id','label':'Indonesian','url':url,'isDefault':True}, timeout=10)
    except: pass

# ── VIDEO ─────────────────────────────────────────────────────────────────────
def download_mp4(url, out):
    r = subprocess.run([
        'ffmpeg','-y','-headers',
        'User-Agent: Mozilla/5.0\r\nReferer: https://www.dracinema.com/\r\nOrigin: https://www.dracinema.com\r\n',
        '-i', url, '-c', 'copy', '-movflags', '+faststart', '-loglevel', 'error', str(out)
    ], timeout=600)
    return r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 100*1024

def encode_720p(inp, out):
    r = subprocess.run([
        'ffmpeg','-y','-i',str(inp),'-vf','scale=720:-2',
        '-c:v','libx264','-crf','23','-preset','fast',
        '-maxrate','1500k','-bufsize','3000k',
        '-c:a','aac','-b:a','128k','-movflags','+faststart',
        '-loglevel','error',str(out)
    ], timeout=600)
    return r.returncode == 0 and os.path.exists(out)

def encode_540p(inp, out):
    r = subprocess.run([
        'ffmpeg','-y','-i',str(inp),'-vf','scale=540:-2',
        '-c:v','libx264','-crf','26','-preset','fast',
        '-maxrate','1000k','-bufsize','2000k',
        '-c:a','aac','-b:a','96k','-movflags','+faststart',
        '-loglevel','error',str(out)
    ], timeout=600)
    return r.returncode == 0 and os.path.exists(out)

# ── PROCESS ───────────────────────────────────────────────────────────────────
def process_ep(drama_id, ep, cookies=None):
    k720 = f"{PREFIX}/ep{ep:03d}.mp4"
    k540 = f"{PREFIX}/ep{ep:03d}_540p.mp4"
    kvtt = f"{PREFIX}/ep{ep:03d}_id.vtt"

    if r2_exists(k720) and r2_exists(k540):
        print(f"  Ep {ep:03d}: Already on R2. DB link...", end='', flush=True)
        eid = upsert_episode(drama_id, ep, f"{R2_PUBLIC}/{k720}", f"{R2_PUBLIC}/{k540}")
        if eid and r2_exists(kvtt): link_subtitle(eid, f"{R2_PUBLIC}/{kvtt}")
        print(" [OK]")
        return True

    print(f"  Ep {ep:03d}: Getting URL...", end='', flush=True)
    pb = get_playback(ep, cookies)
    if not pb:
        print(" [SKIP]")
        return False

    vids = pb['data']['detail'].get('videoUrls', [])
    if not vids:
        print(" [NO VIDEO]")
        return False
    vid_url = max(vids, key=lambda v: v.get('quality', 0))['url']
    subtitle = pb.get('subtitle', '')

    raw  = TEMP_DIR / f"raw_{ep:03d}.mp4"
    o720 = TEMP_DIR / f"ep{ep:03d}_720p.mp4"
    o540 = TEMP_DIR / f"ep{ep:03d}_540p.mp4"
    vtt  = TEMP_DIR / f"ep{ep:03d}_id.vtt"

    print(" DL...", end='', flush=True)
    if not download_mp4(vid_url, raw):
        print(" [DL FAIL]"); raw.unlink(missing_ok=True); return False
    mb = raw.stat().st_size / (1024*1024)
    print(f" ({mb:.1f}MB) 720p...", end='', flush=True)

    if not encode_720p(raw, o720):
        print(" [720 FAIL]"); raw.unlink(missing_ok=True); return False

    print(" 540p...", end='', flush=True)
    if not encode_540p(o720, o540):
        print(" [540 FAIL]"); raw.unlink(missing_ok=True); o720.unlink(missing_ok=True); return False

    print(" R2...", end='', flush=True)
    u720 = r2_upload(o720, k720)
    u540 = r2_upload(o540, k540)

    r2_vtt = None
    if subtitle and len(subtitle) > 50:
        try:
            with open(vtt, 'w', encoding='utf-8') as f: f.write(subtitle)
            s3.upload_file(str(vtt), R2_BUCKET, kvtt, ExtraArgs={'ContentType':'text/vtt'})
            r2_vtt = f"{R2_PUBLIC}/{kvtt}"
            print(" [+VTT]", end='', flush=True)
        except: pass

    eid = upsert_episode(drama_id, ep, u720, u540)
    if eid and r2_vtt: link_subtitle(eid, r2_vtt)

    raw.unlink(missing_ok=True); o720.unlink(missing_ok=True)
    o540.unlink(missing_ok=True); vtt.unlink(missing_ok=True)
    print(" [DONE]")
    return True

# ── MAIN ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    START_EP = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    END_EP   = int(sys.argv[2]) if len(sys.argv) > 2 else 5

    # Cookie file (optional, for VIP eps)
    COOKIE_FILE = Path("D:/temp_scraper/dracinema_session.json")
    cookies = None
    if COOKIE_FILE.exists():
        with open(COOKIE_FILE, 'r') as f:
            raw = json.load(f)
        if isinstance(raw, list):
            cookies = {c['name']: c['value'] for c in raw if 'dracinema' in c.get('domain','')}
        else:
            cookies = raw
        print(f"[AUTH] Loaded {len(cookies)} cookies")

    print("=" * 60)
    print(f"SEDOT: {TITLE} (Ep {START_EP}-{END_EP})")
    print("=" * 60)

    cover_url = ensure_cover()
    drama_id = get_or_create_drama(cover_url)
    if not drama_id:
        print("[FATAL] No drama ID"); sys.exit(1)

    ok = 0
    for ep in range(START_EP, END_EP + 1):
        if process_ep(drama_id, ep, cookies): ok += 1
        time.sleep(1.5)

    print(f"\n[RESULT] {ok}/{END_EP - START_EP + 1} episodes done")
    print(f"[R2] {R2_PUBLIC}/{PREFIX}/")
