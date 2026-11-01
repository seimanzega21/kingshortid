#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KingShort Vidrama Scraper for melolov3 Provider (Unencrypted)
==================================================
Downloads dramas from melolov2 provider on vidrama.asia,
transcodes each episode to 720p and 540p with faststart,
uploads to Cloudflare R2, and registers to database with status Pending.
"""
import requests
import boto3
import shutil
import subprocess
import time
import tempfile
import urllib3
import re
import os
import sys
import urllib.parse
from pathlib import Path
from botocore.config import Config

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
sys.stdout.reconfigure(encoding='utf-8')

# ── CONFIG ───────────────────────────────────────────────────────────────────
API_BASE    = 'https://api.shortlovers.id/api'
ADMIN_KEY   = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR   = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

WEB_HDRS    = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Referer': 'https://vidrama.asia/',
}

TEMP_DIR = Path('D:/temp_scraper')
TEMP_DIR.mkdir(exist_ok=True)

# ── HELPERS ──────────────────────────────────────────────────────────────────
def get_r2():
    return boto3.client('s3', endpoint_url=R2_ENDPOINT,
                        aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
                        config=Config(signature_version='s3v4'), region_name='auto')

def r2_exists(r2, key):
    try:
        r2.head_object(Bucket=R2_BUCKET, Key=key)
        return True
    except:
        return False

def r2_upload(r2, local_path, key, content_type='video/mp4'):
    r2.upload_file(str(local_path), R2_BUCKET, key, ExtraArgs={'ContentType': content_type},
                    Config=boto3.s3.transfer.TransferConfig(multipart_threshold=30*1024*1024, multipart_chunksize=10*1024*1024))
    return f"{R2_PUBLIC}/{key}"

def check_duplicate_in_db(title):
    try:
        r = requests.get(f"{API_BASE}/dramas/search?q={title}", timeout=10)
        dramas = r.json().get('dramas', [])
        for d in dramas:
            if d['title'].lower().strip() == title.lower().strip():
                return d['id']
                
        # Fallback to check inactive dramas
        r_all = requests.get(f"{API_BASE}/dramas?limit=1000&includeInactive=true", timeout=15)
        if r_all.ok:
            all_dramas = r_all.json()
            if isinstance(all_dramas, dict):
                all_dramas = all_dramas.get('dramas', [])
            for d in all_dramas:
                if d['title'].lower().strip() == title.lower().strip():
                    return d['id']
    except Exception as e:
        print(f"Error checking duplicate for '{title}': {e}")
    return None

def slugify(text):
    text = text.lower()
    slug = re.sub(r'[\W_]+', '-', text).strip('-')
    return slug

def srt_to_vtt(srt_content):
    if srt_content.strip().startswith("WEBVTT"):
        return srt_content
        
    lines = srt_content.replace('\r\n', '\n').split('\n')
    vtt_lines = ["WEBVTT\n"]
    
    timestamp_re = re.compile(r'(\d{2}:\d{2}:\d{2}),(\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}),(\d{3})')
    
    for line in lines:
        match = timestamp_re.search(line)
        if match:
            new_line = timestamp_re.sub(r'\1.\2 --> \3.\4', line)
            vtt_lines.append(new_line)
        else:
            vtt_lines.append(line)
            
    return "\n".join(vtt_lines)

def sanitize_vtt(vtt_content):
    # Remove absolute font-size styling from ::cue styles
    sanitized = re.sub(r'font-size\s*:\s*\d+px\s*;?', '', vtt_content, flags=re.IGNORECASE)
    return sanitized

def extract_raw_url(url):
    if not url:
        return url
    if 'url=' in url:
        try:
            parsed = urllib.parse.urlparse(url)
            params = urllib.parse.parse_qs(parsed.query)
            if 'url' in params:
                return params['url'][0]
        except Exception as e:
            print(f"[WARN] Failed to parse URL: {e}")
    if url.startswith('/'):
        return f"https://vidrama.asia{url}"
    return url

def api_get_or_create_drama(detail, slug, cover_url):
    title = detail.get('title') or detail.get('name') or 'Unknown Title'
    payload = {
        'title': title,
        'description': detail.get('description') or detail.get('introduction') or title,
        'cover': cover_url,
        'genres': detail.get('tags', ['Drama']) or ['Drama'],
        'totalEpisodes': detail.get('chapterCount', 0),
        'isComplete': True if detail.get('bookStatus') == 1 else False,
        'country': 'China', 
        'language': 'Indonesia',
        'status': 'completed' if detail.get('bookStatus') == 1 else 'ongoing',
        'isActive': False, # Pending!
    }
    try:
        r = requests.post(f"{API_BASE}/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=20)
        if r.ok:
            return r.json().get('id')
        else:
            print(f"      [ERROR] Failed to create drama in DB. Status: {r.status_code}, Body: {r.text}")
    except Exception as e:
        print(f"      [ERROR] Exception creating drama in DB: {e}")
    return None

def api_upsert_episode(drama_db_id, ep_no, url_720, url_540=None, sub_url=None):
    payload = {
        'episodeNumber': ep_no,
        'title': f'Episode {ep_no}',
        'videoUrl': url_720,
        'isActive': True
    }
    if url_540:
        payload['videoUrl540p'] = url_540

    for attempt in range(4):
        try:
            r = requests.post(f"{API_BASE}/admin/dramas/{drama_db_id}/episodes", headers=ADMIN_HDR, json=payload, timeout=25)
            if r.ok:
                ep_id = r.json().get('id')
                if ep_id and sub_url:
                    sub_payload = {
                        'language': 'indonesia',
                        'label': 'Indonesia',
                        'url': sub_url,
                        'isDefault': True
                    }
                    try:
                        requests.post(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR, json=sub_payload, timeout=10)
                    except Exception:
                        pass
                return ep_id
            else:
                print(f"      [WARN] DB Episode upsert failed (attempt {attempt+1}): Status {r.status_code}")
        except Exception as e:
            print(f"      [WARN] DB Episode upsert exception (attempt {attempt+1}): {e}")
        time.sleep(2)
    return None

def fix_mp4_mvhd_if_needed(file_path):
    try:
        with open(file_path, 'r+b') as f:
            header = f.read(128)
            if len(header) < 40:
                return
            if header[4:8] == b'ftyp':
                ftyp_len = int.from_bytes(header[0:4], 'big')
                if ftyp_len < len(header) - 16 and header[ftyp_len+4:ftyp_len+8] == b'moov':
                    mvhd_tag = header[ftyp_len+12:ftyp_len+16]
                    if mvhd_tag == b'mvhd':
                        mvhd_len = int.from_bytes(header[ftyp_len+8:ftyp_len+12], 'big')
                        if mvhd_len != 108:
                            f.seek(ftyp_len + 8)
                            f.write((108).to_bytes(4, 'big'))
    except Exception:
        pass

def encode_720_and_540(inp, out_720, out_540):
    fix_mp4_mvhd_if_needed(inp)
    cmd_720 = [
        'ffmpeg', '-y', '-i', str(inp),
        '-c:v', 'libx264', '-crf', '26', '-maxrate', '1500k', '-bufsize', '3000k',
        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart',
        '-loglevel', 'error', str(out_720)
    ]
    res_720 = subprocess.run(cmd_720, timeout=600)
    if not (out_720.exists() and out_720.stat().st_size > 50*1024):
        return False

    cmd_540 = [
        'ffmpeg', '-y', '-i', str(out_720),
        '-vf', 'scale=-2:540',
        '-c:v', 'libx264', '-crf', '28', '-preset', 'fast',
        '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart',
        '-loglevel', 'error', str(out_540)
    ]
    res_540 = subprocess.run(cmd_540, timeout=600)
    return out_540.exists() and out_540.stat().st_size > 50*1024

def scrape_single_drama(r2, movie_id, is_test_run=False, save_local=None):
    if save_local is None:
        save_local = os.getenv('SAVE_LOCAL', 'false').lower() in ('1', 'true', 'yes')
    # 1. Fetch details from API with retry
    url = f"https://vidrama.asia/api/melolov3/multi-video?id={movie_id}&lang=id"
    print(f"Fetching details from API: {url}")
    detail = {}
    eps = []
    for attempt in range(10):
        try:
            r = requests.get(url, headers=WEB_HDRS, timeout=30, verify=False)
            if r.ok:
                res_json = r.json()
                detail = res_json.get('series', {})
                eps = res_json.get('episodes', [])
                if eps:
                    break
                else:
                    print(f"[WARN] Empty episodes on attempt {attempt+1}. Retrying...")
            elif r.status_code == 429:
                print(f"[WARN] HTTP 429 (Rate Limit) on attempt {attempt+1}. Waiting 30s before retry...")
                time.sleep(25)
            else:
                print(f"[WARN] HTTP {r.status_code} on attempt {attempt+1}. Retrying...")
        except Exception as e:
            print(f"[WARN] Error on attempt {attempt+1}: {e}. Retrying...")
        time.sleep(5)

    if not eps:
        print(f"[ERROR] Failed to fetch drama details after 10 attempts.")
        return False
        
    title = detail.get('title') or 'Unknown Title'
    
    # We must remap detail to match api_get_or_create_drama format expected from melolov2
    detail_remapped = {
        'title': title,
        'description': detail.get('intro'),
        'cover': detail.get('cover'),
        'chapterCount': detail.get('episode_count'),
        'bookStatus': 1 # Assume completed if episodes are available
    }
    
    slug = slugify(title)
    prefix = f"melolov3/{slug}"

    if save_local:
        local_save_dir = Path("D:/Video Drama/Facebook") / title.replace(":", " ").replace("/", " ")
        local_save_dir.mkdir(parents=True, exist_ok=True)
    else:
        local_save_dir = None
    
    print(f"\nProcessing drama: '{title}' (ID: {movie_id}, Slug: {slug})")
    
    db_id = None
    newly_created = False
    
    try:
        # Check duplicate in database
        db_id = check_duplicate_in_db(title)
        if db_id:
            print(f"  -> Title already exists in database (ID: {db_id}). Skipping creation.")
        else:
            # Create cover WebP URL
            cover_key = f"{prefix}/cover.webp"
            r2_cover_url = f"{R2_PUBLIC}/{cover_key}"
            
            # Register in database
            db_id = api_get_or_create_drama(detail_remapped, slug, r2_cover_url)
            if not db_id:
                print("  -> [ERROR] Failed to register drama in DB.")
                return False
            newly_created = True
            print(f"  -> [DB] Created drama entry (ID: {db_id}, status: Pending)")
            
            # Upload Cover to R2
            if not r2_exists(r2, cover_key):
                try:
                    cover_src = detail.get('cover')
                    cov_bytes = None
                    if cover_src:
                        try:
                            cov_res = requests.get(cover_src, timeout=20, verify=False)
                            if cov_res.ok and len(cov_res.content) > 1000:
                                cov_bytes = cov_res.content
                        except Exception:
                            pass

                    # Fallback to movie webpage if cover_src failed (e.g. unsigned ibyteimg url)
                    if not cov_bytes:
                        try:
                            page_url = f"https://vidrama.asia/movie/{slug}--{movie_id}?provider=melolov3&lang=id"
                            r_page = requests.get(page_url, headers=WEB_HDRS, timeout=15, verify=False)
                            if r_page.ok:
                                m = re.search(r'url=(https%3A%2F%2Fp\d+-novel-sign\.fizzopic\.org%2F[^&"\']+)', r_page.text)
                                if m:
                                    signed_url = urllib.parse.unquote(m.group(1))
                                    r_cov = requests.get(signed_url, headers=WEB_HDRS, timeout=15, verify=False)
                                    if r_cov.ok and len(r_cov.content) > 1000:
                                        cov_bytes = r_cov.content
                                if not cov_bytes:
                                    m2 = re.search(r'(https://p\d+-novel-sign\.fizzopic\.org/[^"\'>\s]+)', r_page.text)
                                    if m2:
                                        r_cov2 = requests.get(m2.group(1), headers=WEB_HDRS, timeout=15, verify=False)
                                        if r_cov2.ok and len(r_cov2.content) > 1000:
                                            cov_bytes = r_cov2.content
                        except Exception as pe:
                            print(f"  -> [WARN] Webpage cover fallback error: {pe}")

                    if cov_bytes:
                        p = TEMP_DIR / f"{slug}_cover_raw.tmp"
                        p.write_bytes(cov_bytes)

                        # Convert and upscale to HD webp using ffmpeg lanczos
                        p_webp = TEMP_DIR / f"{slug}_cover.webp"
                        cmd = ['ffmpeg', '-y', '-i', str(p), '-vf', 'scale=720:-1:flags=lanczos', '-qscale', '90', '-loglevel', 'error', str(p_webp)]
                        if subprocess.run(cmd).returncode == 0:
                            r2_upload(r2, p_webp, cover_key, 'image/webp')
                            print("  -> [R2] Cover uploaded successfully (HD WebP 720px)")
                            if save_local and local_save_dir:
                                try:
                                    shutil.copy2(p_webp, local_save_dir / "cover.webp")
                                    print(f"  -> [Local] Saved cover to {local_save_dir / 'cover.webp'}")
                                except Exception as e:
                                    print(f"  -> [WARN] Failed saving local cover: {e}")
                            p_webp.unlink()
                        else:
                            # Fallback direct upload if webp conversion fails
                            r2_upload(r2, p, cover_key, 'image/jpeg')
                            print("  -> [R2] Cover uploaded successfully (fallback raw)")
                            if save_local and local_save_dir:
                                try:
                                    shutil.copy2(p, local_save_dir / "cover.jpg")
                                except:
                                    pass
                        p.unlink()
                except Exception as e:
                    print(f"  -> [WARN] Failed to upload cover to R2: {e}")
                    
        # Process episodes
        # eps already extracted above
        if not eps:
            print("  -> [WARN] No episodes found in detail list.")
            if newly_created and db_id:
                print(f"  -> [DB] Cleaning up empty drama (ID: {db_id})...")
                requests.delete(f"{API_BASE}/dramas/{db_id}", headers=ADMIN_HDR, timeout=20)
            return False
            
        if is_test_run:
            print("  -> TEST RUN: Processing Episode 1 only.")
            eps = eps[:1]
            
        total_eps = len(eps)
        print(f"  -> Total Episodes to process: {total_eps}")
        
        success_count = 0
        failed_count = 0
        skipped_count = 0
        
        for ep in eps:
            ep_no = ep.get('index')
            if ep_no is None:
                continue
                
            k720 = f"{prefix}/ep{ep_no:03d}.mp4"
            k540 = f"{prefix}/ep{ep_no:03d}_540p.mp4"
            ksub = f"{prefix}/ep{ep_no:03d}.vtt"
            
            # If both 720p and 540p exist in R2, skip download/transcode
            if r2_exists(r2, k720) and r2_exists(r2, k540):
                print(f"    ep{ep_no:03d}: already exists in R2. Linking to DB...", end="", flush=True)
                u720 = f"{R2_PUBLIC}/{k720}"
                u540 = f"{R2_PUBLIC}/{k540}"
                
                # We can skip downloading if subtitle also exists
                sub_url = None
                if r2_exists(r2, ksub):
                    sub_url = f"{R2_PUBLIC}/{ksub}"
                    
                api_upsert_episode(db_id, ep_no, u720, u540, sub_url)
                
                # Cek apakah file 720p sudah ada di lokal, jika belum, download dari R2 (hanya jika save_local aktif)
                if save_local and local_save_dir:
                    local_file = local_save_dir / f"ep{ep_no:03d}.mp4"
                    if not local_file.exists():
                        try:
                            print(f" [INFO] Mengunduh ulang ep{ep_no:03d} dari R2 ke lokal...", end="", flush=True)
                            r_dl = requests.get(u720, stream=True, timeout=60)
                            if r_dl.ok:
                                with open(local_file, 'wb') as f:
                                    for chunk in r_dl.iter_content(chunk_size=1024*1024):
                                        if chunk: f.write(chunk)
                        except Exception as e:
                            print(f" [WARN] Gagal download ke lokal: {e}", end="")
                        
                print(" LINKED")
                success_count += 1
                continue
                
            print(f"    ep{ep_no:03d}: processing... ", end="", flush=True)
            
            # Stream URL is directly available in the episode object from multi-video API
            vurl = ep.get('stream_url')
            subtitles = ep.get('subtitles', [])
                
            if not vurl:
                print("SKIPPED (No video path)")
                skipped_count += 1
                continue
                
            # Extract raw URL to bypass proxy if possible
            raw_vurl = extract_raw_url(vurl)
            
            # Extract Indonesian subtitle (.vtt or .srt)
            id_sub_url = None
            
            # Search for id-ID or id_ID subtitle
            for s in subtitles:
                lang = s.get('language', '').lower()
                if lang in ['id-id', 'id_id', 'id']:
                    id_sub_url = s.get('url')
                    if id_sub_url and id_sub_url.startswith('/'):
                        id_sub_url = f"https://vidrama.asia{id_sub_url}"
                    break
                    
            # Download and upload subtitle if exists
            final_sub_r2 = None
            if id_sub_url:
                try:
                    sub_res = requests.get(id_sub_url, headers=WEB_HDRS, timeout=10, verify=False)
                    if sub_res.ok:
                        content = sub_res.content.decode('utf-8', errors='ignore')
                        # Convert to VTT if needed
                        content = srt_to_vtt(content)
                        content = sanitize_vtt(content)
                        
                        # Save subtitle locally for ffmpeg hardsubbing
                        local_sub_path = TEMP_DIR / f"{slug}_sub_{ep_no}.vtt"
                        with open(local_sub_path, 'w', encoding='utf-8') as f:
                            f.write(content)
                            
                        r2.put_object(Bucket=R2_BUCKET, Key=ksub, Body=content.encode('utf-8'), ContentType='text/vtt')
                        final_sub_r2 = f"{R2_PUBLIC}/{ksub}"
                except Exception as e:
                    print(f"(Subtitle error: {e}) ", end="")
                    
            # Download video files
            raw_path = TEMP_DIR / f"{slug}_raw_{ep_no}.mp4"
            o720_path = TEMP_DIR / f"{slug}_720_{ep_no}.mp4"
            o540_path = TEMP_DIR / f"{slug}_540_{ep_no}.mp4"
            o720_hardsub_path = TEMP_DIR / f"{slug}_720_hardsub_{ep_no}.mp4"
            local_sub_path = TEMP_DIR / f"{slug}_sub_{ep_no}.vtt"
            
            download_success = False
            headers_str = "Referer: https://mydramawave.com/\r\n"
            cmd = [
                'yt-dlp',
                '--quiet',
                '--no-warnings',
                '--socket-timeout', '60',
                '--retries', '10',
                '--fragment-retries', '10',
                '--retry-sleep', '5',
                '-o', str(raw_path),
                raw_vurl
            ]
            download_success = False
            for attempt in range(4):
                try:
                    if raw_path.exists():
                        raw_path.unlink()
                    res = subprocess.run(cmd, timeout=300)
                    if res.returncode == 0 and raw_path.exists() and raw_path.stat().st_size > 50*1024:
                        download_success = True
                        break
                    else:
                        print(f" [Attempt {attempt+1}] Download failed or file too small. Retrying...")
                        time.sleep(5)
                except Exception as e:
                    print(f" [Attempt {attempt+1}] Error: {e}. Retrying...")
                    time.sleep(5)               
            if not download_success:
                # Fallback to direct requests stream download
                try:
                    if raw_path.exists():
                        raw_path.unlink()
                    r_dl = requests.get(raw_vurl, headers={'User-Agent': 'Mozilla/5.0'}, stream=True, timeout=60)
                    if r_dl.ok:
                        with open(raw_path, 'wb') as f:
                            for chunk in r_dl.iter_content(chunk_size=1024*1024):
                                if chunk: f.write(chunk)
                        if raw_path.exists() and raw_path.stat().st_size > 50*1024:
                            download_success = True
                except Exception:
                    pass

            if not download_success:
                print("ERROR (Download failed)")
                failed_count += 1
                if raw_path.exists():
                    raw_path.unlink()
                continue
                
            # Transcode & Upload
            try:
                if encode_720_and_540(raw_path, o720_path, o540_path):
                    u720 = r2_upload(r2, o720_path, k720)
                    u540 = r2_upload(r2, o540_path, k540)
                    api_upsert_episode(db_id, ep_no, u720, u540, final_sub_r2)
                    
                    if save_local and local_save_dir:
                        try:
                            shutil.copy2(o720_path, local_save_dir / f"ep{ep_no:03d}.mp4")
                        except Exception as e:
                            print(f" [WARN] Gagal simpan lokal: {e}", end="")
                        
                    print("SUCCESS")
                    success_count += 1
                else:
                    print("ERROR (Transcode failed)")
                    failed_count += 1
            except Exception as e:
                print(f"ERROR ({e})")
                failed_count += 1
            finally:
                for p in [raw_path, o720_path, o540_path, o720_hardsub_path, local_sub_path]:
                    if p.exists():
                        p.unlink()
                        
            time.sleep(2)
            
        print(f"  -> Scrape results for '{title}': {success_count} success, {failed_count} failed, {skipped_count} skipped.")

        # Sync totalEpisodes in DB to match actual count
        try:
            requests.post(f"{API_BASE}/dramas", headers=ADMIN_HDR, json={'title': title, 'totalEpisodes': total_eps}, timeout=15)
        except Exception:
            pass

        # Auto-delete logic removed to allow resuming on failure
        if failed_count > 0 and not is_test_run:
            print(f"  -> [ERROR] Drama '{title}' has {failed_count} failed episodes. Progress saved for resume.")
            return False
            
        return True
        
    except (Exception, KeyboardInterrupt) as e:
        print(f"\n  -> [ERROR] Aborting/Error processing drama '{title}': {e}")
        if newly_created and db_id and not is_test_run:
            print(f"  -> [DB] Deleting incomplete newly created drama entry (ID: {db_id})...")
            r_del = requests.delete(f"{API_BASE}/dramas/{db_id}", headers=ADMIN_HDR, timeout=20)
            if r_del.ok:
                print(f"  -> [DB] Deleted incomplete drama entry (ID: {db_id})")
            else:
                print(f"  -> [DB] Failed to delete drama entry (Status: {r_del.status_code})")
        if isinstance(e, KeyboardInterrupt):
            print("  -> Interrupted by user. Exiting.")
            raise e
        return False

# ── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    r2 = get_r2()
    
    movie_id = "3phYJSO5pU"
    is_test_run = False
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--test':
            is_test_run = True
        else:
            movie_id = sys.argv[1]
            if len(sys.argv) > 2 and sys.argv[2] == '--test':
                is_test_run = True
                
    scrape_single_drama(r2, movie_id, is_test_run=is_test_run)

if __name__ == "__main__":
    main()
