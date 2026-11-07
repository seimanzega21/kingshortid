# -*- coding: utf-8 -*-
"""
Scraper Drama: Mendengar Isi Hatimu (42000011676)
Pipeline:
1. Fetch metadata & cover
2. Upload cover to Cloudflare R2 S3
3. Register drama in admin panel as inactive (status pending)
4. Download episodes (720p & 540p), reprocess with ffmpeg faststart, upload to R2
5. Register episodes and subtitles in database
"""
import requests, boto3, sys, json, time, os, subprocess, io
from pathlib import Path
from botocore.config import Config
import urllib3

urllib3.disable_warnings()
sys.stdout.reconfigure(encoding='utf-8')

# ─── CONFIG ─────────────────────────────────────────────────────────────────
BOOK_ID     = '42000011676'
BOOK_SLUG   = 'mendengar-isi-hatimu'

API_BASE    = 'https://api.shortlovers.id'
ADMIN_KEY   = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR   = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

TEMP_DIR    = Path("C:/tmp/scraping_temp")
os.makedirs(TEMP_DIR, exist_ok=True)

COOKIE = '_fbp=fb.1.1770653154777.876935444165455244; _tt_enable_cookie=1; _ttp=01KH1JE0K4H648BY6E3FQ6EXRZ_.tt.1; _ga=GA1.1.1826262121.1771037718; HstCfa5004644=1772873251576; c_ref_5004644=https%3A%2F%2Fwww.google.com%2F; __dtsu=4C301774685394D291D3AB624E4AA57E; _pubcid=8a5abbf9-164b-422f-b349-0e1ba702ea69; _cc_id=a4a99f9a552125d19ea447bfafb9c63b; global_ui_lang=id; HstCmu5004644=1779384259258; vidrama_chat_anon=45cc06417e3a261dc8f368a8; HstCnv5004644=48; cf_clearance=N5A.kyHMnJ7RBK3hOyqybB6KddOTpRsZyEiE.fgp5kM-1779713242-1.2.1.1-9YHMfsNOniF6J54T1_JEaJY6mYbVJWOz8Kkm0raJacrpotGOYzyN_gG.Kxb7kfPxOO1wYdSenqFW0HIUwqQ57F5gqyjRbwvS8_r8rLFxIbYHNWMAahrr.iKy0dsa1krg8mVhzXDilHK71X.Iszvd8uo_CwVzbHiVUurJ8eF1DyguF2fK1vFa68H3Z5HFzZhBvVaIle1tEW3443.tH9TYjQX.7HKB9SBI2ZHkNto2vDQ2F77XP3cLmCp7GPXINCG8mrZf6l5xsxuh_xyqNp1bIRyxkUhz9IooxQKp3yV9Crri9TFW9II5q0M50yOlhCROGsKwa0AkIkKtWi.pNc5ATg; HstCla5004644=1779713242621; HstPn5004644=2; HstPt5004644=93; HstCns5004644=54; panoramaId_expiry=1779799644224'

VIDRAMA_HDR = {
  'accept': '*/*',
  'accept-language': 'id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7',
  'cookie': COOKIE,
  'priority': 'u=1, i',
  'referer': f'https://vidrama.asia/watch/mendengar-isi-hatimu--{BOOK_ID}/1?provider=dramabox3&lang=in',
  'user-agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Mobile Safari/537.36'
}

# ─── HELPERS ─────────────────────────────────────────────────────────────────
def get_r2():
    return boto3.client(
        's3', endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
        config=Config(signature_version='s3v4'), region_name='auto'
    )

def download_video_with_retry(url, dest_path, max_retries=3):
    """Download video stream with retry mechanism"""
    for attempt in range(1, max_retries + 1):
        try:
            print(f"      [Unduh] Percobaan {attempt}...", end='', flush=True)
            r = requests.get(url, headers=VIDRAMA_HDR, stream=True, timeout=120, verify=False)
            if not r.ok:
                print(f" Gagal HTTP {r.status_code}")
                continue
            
            size = 0
            with open(dest_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=1024*1024):  # 1MB chunks
                    if chunk:
                        f.write(chunk)
                        size += len(chunk)
            print(f" Sukses ({size/1024/1024:.2f} MB)")
            return True
        except Exception as e:
            print(f" Error: {e}")
            time.sleep(3)
    return False

def apply_faststart(src_path, dst_path):
    """Run ffmpeg to move moov atom to the front (faststart)"""
    try:
        print("      [ffmpeg] Memproses faststart...", end='', flush=True)
        # copy codec stream, just move moov atom
        res = subprocess.run(
            ["ffmpeg", "-y", "-i", str(src_path), "-c", "copy", "-movflags", "+faststart", str(dst_path)],
            capture_output=True, timeout=120
        )
        if res.returncode == 0 and dst_path.exists() and dst_path.stat().st_size > 1000:
            print(" Sukses")
            return True
        print(f" Gagal (exit code: {res.returncode})")
        return False
    except Exception as e:
        print(f" Error: {e}")
        return False

def upload_file_to_r2(r2, local_path, r2_key, content_type='video/mp4'):
    """Upload local file to Cloudflare R2"""
    try:
        print(f"      [R2] Mengunggah {r2_key}...", end='', flush=True)
        size = local_path.stat().st_size
        with open(local_path, 'rb') as fh:
            r2.put_object(
                Bucket=R2_BUCKET,
                Key=r2_key,
                Body=fh,
                ContentType=content_type,
                CacheControl='public, max-age=31536000, immutable',
                ContentDisposition='inline',
            )
        print(f" Sukses ({size/1024/1024:.2f} MB)")
        return f"{R2_PUBLIC}/{r2_key}"
    except Exception as e:
        print(f" Gagal: {e}")
        return None

def upload_cover_to_r2(r2, cover_url):
    """Download and upload cover image to R2"""
    try:
        r = requests.get(cover_url, timeout=30, verify=False)
        if not r.ok:
            return cover_url  # fallback to original
        key = f"dramas/{BOOK_SLUG}/cover.jpg"
        r2.upload_fileobj(
            io.BytesIO(r.content), R2_BUCKET, key,
            ExtraArgs={'ContentType': 'image/jpeg', 'CacheControl': 'public, max-age=31536000'}
        )
        url = f"{R2_PUBLIC}/{key}"
        print(f"  ✓ Cover R2: {url}")
        return url
    except Exception as e:
        print(f"  ⚠ Gagal upload cover ke R2: {e}")
        return cover_url

def get_drama_metadata():
    """Get drama detail from vidrama API"""
    url = f'https://vidrama.asia/api/dramabox3/drama/{BOOK_ID}?lang=in'
    r = requests.get(url, headers=VIDRAMA_HDR, timeout=30, verify=False)
    if r.ok:
        return r.json().get('data', {})
    return {}

def get_episode_data(ep_no):
    """Get stream URLs + subtitles for an episode"""
    url = f'https://vidrama.asia/api/dramabox3/watch?bookId={BOOK_ID}&episode={ep_no}&lang=in'
    r = requests.get(url, headers=VIDRAMA_HDR, timeout=30, verify=False)
    if r.ok:
        data = r.json()
        if data.get('success'):
            urls = {}
            for q in data.get('availableQualities', []):
                if q['label'] in ['720p', '540p']:
                    urls[q['label']] = q['url']
            # Cek subtitles
            subtitles = data.get('subtitles') or data.get('availableSubtitles') or data.get('subtitlesList') or []
            return urls, subtitles
    return {}, []

def register_drama_in_admin(metadata, cover_r2_url):
    """Create drama entry in KingShort admin panel with status pending"""
    tags = metadata.get('tags', [])
    # Map to our known genres
    genre_map = {
        'Cinta Rahasia': 'Romantis',
        'Cinta Segitiga': 'Romantis',
        'Kesempatan Kedua': 'Romantis',
        'Gadis Naif': 'Drama',
        'Modern': 'Drama',
        'Romansa': 'Romantis',
    }
    
    genres = list(set([genre_map.get(t, 'Drama') for t in tags]))[:3]
    if not genres:
        genres = ['Romantis', 'Drama']
    
    total_eps = metadata.get('chapterCount', 66)
    
    payload = {
        'title': metadata.get('bookName', 'Mendengar Isi Hatimu'),
        'description': metadata.get('introduction', ''),
        'cover': cover_r2_url,
        'genres': genres,
        'totalEpisodes': total_eps,
        'status': 'completed' if metadata.get('bookStatus') == 2 else 'ongoing',
        'country': 'Indonesia',
        'language': 'Indonesia',
        'isActive': False,  # pending = not active yet
        'isVip': False,
    }
    
    print(f"\n📋 Menghubungi admin panel untuk register drama...")
    r = requests.post(f"{API_BASE}/api/admin/dramas", headers=ADMIN_HDR, json=payload, timeout=30)
    if r.ok:
        resp = r.json()
        drama_id = resp.get('id') or resp.get('drama', {}).get('id')
        print(f"   ✓ Drama Terdaftar! ID: {drama_id}")
        return drama_id, total_eps
    else:
        print(f"   ✗ Gagal mendaftarkan drama: {r.status_code} {r.text[:200]}")
        # Jika drama sudah ada, coba dapatkan ID dari detail / cari
        # Kita return None jika gagal total
        return None, total_eps

def register_episode(drama_id, ep_no, video_url_720, video_url_540):
    """Register episode in admin panel"""
    payload = {
        'episodeNumber': ep_no,
        'title': f'Episode {ep_no}',
        'videoUrl': video_url_720 or video_url_540 or '',
        'videoUrl540p': video_url_540 or '',
        'isVip': False,
        'coinPrice': 0,
        'isActive': True,
    }
    r = requests.post(
        f"{API_BASE}/api/admin/dramas/{drama_id}/episodes",
        headers=ADMIN_HDR, json=payload, timeout=20
    )
    if r.ok:
        resp = r.json()
        return resp.get('id')
    return None

def register_subtitles(episode_id, subtitles_list):
    """Register subtitles for an episode"""
    count = 0
    for sub in subtitles_list:
        lang = sub.get('language') or sub.get('lang', '')
        label = sub.get('label') or sub.get('languageDisplayName', lang)
        url = sub.get('url') or sub.get('src', '')
        is_default = sub.get('default', False) or sub.get('isDefault', False)
        if not url or not lang:
            continue
        payload = {'language': lang, 'label': label, 'url': url, 'isDefault': is_default}
        r = requests.post(
            f"{API_BASE}/api/episodes/{episode_id}/subtitles",
            headers=ADMIN_HDR, json=payload, timeout=15
        )
        if r.ok:
            count += 1
    return count

# ─── MAIN ────────────────────────────────────────────────────────────────────
def main():
    print("=" * 60)
    print(f"MEMULAI PIPELINE SCRAPING: Mendengar Isi Hatimu")
    print(f"Book ID: {BOOK_ID} | Temp folder: {TEMP_DIR}")
    print("=" * 60)
    
    r2 = get_r2()
    
    # 1. Fetch metadata
    print("\n1. Mengambil metadata drama...")
    metadata = get_drama_metadata()
    if not metadata:
        print("✗ Gagal mengambil metadata drama dari Vidrama API!")
        return
    
    print(f"   Judul: {metadata.get('bookName')}")
    print(f"   Jumlah Episode: {metadata.get('chapterCount')}")
    
    # 2. Cover
    cover_url = metadata.get('bookCover')
    print(f"   Cover URL asli: {cover_url}")
    cover_r2_url = upload_cover_to_r2(r2, cover_url)
    
    # 3. Register Drama
    drama_id, total_eps = register_drama_in_admin(metadata, cover_r2_url)
    if not drama_id:
        print("✗ Gagal menginisialisasi drama di admin panel!")
        return
        
    # Force update the cover in database in case it was created with original URL before
    print(f"   Updating drama cover to R2 URL in database...")
    patch_res = requests.patch(
        f"{API_BASE}/api/admin/dramas/{drama_id}",
        headers=ADMIN_HDR,
        json={'cover': cover_r2_url},
        timeout=15
    )
    if patch_res.ok:
        print("   ✓ Drama cover updated to R2 successfully in database!")
    else:
        print(f"   ⚠ Failed to update drama cover: {patch_res.status_code}")
        
    print(f"\n2. Memproses {total_eps} episode...")
    success_count = 0
    fail_count = 0
    
    for ep_no in range(1, total_eps + 1):
        print(f"\n🎥 EPISODE {ep_no}/{total_eps}:")
        
        # Get URLs + subtitles
        stream_urls = {}
        subtitle_list = []
        for attempt in range(3):
            try:
                stream_urls, subtitle_list = get_episode_data(ep_no)
                if stream_urls:
                    break
            except Exception as e:
                print(f"      ⚠ Gagal mendapatkan info stream (percobaan {attempt+1}): {e}")
                time.sleep(2)
                
        if not stream_urls:
            print(f"      ✗ EP {ep_no}: URL video tidak tersedia, skip episode ini.")
            fail_count += 1
            continue
            
        video_720_r2 = None
        video_540_r2 = None
        
        # Process 720p
        if '720p' in stream_urls:
            raw_path = TEMP_DIR / f"raw_ep{ep_no}_720p.mp4"
            fast_path = TEMP_DIR / f"fast_ep{ep_no}_720p.mp4"
            r2_key = f"dramas/{BOOK_SLUG}/ep{ep_no:03d}_720p.mp4"
            
            print("   -> Memproses resolusi 720p:")
            if download_video_with_retry(stream_urls['720p'], raw_path):
                if apply_faststart(raw_path, fast_path):
                    video_720_r2 = upload_file_to_r2(r2, fast_path, r2_key)
                
                # Cleanup local temp
                for p in [raw_path, fast_path]:
                    if p.exists():
                        try: p.unlink()
                        except: pass
        
        # Process 540p
        if '540p' in stream_urls:
            raw_path = TEMP_DIR / f"raw_ep{ep_no}_540p.mp4"
            fast_path = TEMP_DIR / f"fast_ep{ep_no}_540p.mp4"
            r2_key = f"dramas/{BOOK_SLUG}/ep{ep_no:03d}_540p.mp4"
            
            print("   -> Memproses resolusi 540p:")
            if download_video_with_retry(stream_urls['540p'], raw_path):
                if apply_faststart(raw_path, fast_path):
                    video_540_r2 = upload_file_to_r2(r2, fast_path, r2_key)
                
                # Cleanup local temp
                for p in [raw_path, fast_path]:
                    if p.exists():
                        try: p.unlink()
                        except: pass
                        
        primary_url = video_720_r2 or video_540_r2
        if not primary_url:
            print(f"      ✗ EP {ep_no}: Unduhan/pengunggahan resolusi 720p dan 540p gagal.")
            fail_count += 1
            continue
            
        # Register in admin panel
        ep_id = register_episode(drama_id, ep_no, video_720_r2, video_540_r2)
        if ep_id:
            sub_count = 0
            if subtitle_list:
                sub_count = register_subtitles(ep_id, subtitle_list)
            print(f"      ✓ Berhasil terdaftar di database | Subtitel terdaftar: {sub_count}")
            success_count += 1
        else:
            print(f"      ✗ Gagal mendaftarkan episode ke database.")
            fail_count += 1
            
        time.sleep(0.5)  # rate limit
        
    print("\n" + "=" * 60)
    print(f"PROSES SELESAI!")
    print(f"Drama: Mendengar Isi Hatimu (ID: {drama_id})")
    print(f"Total Sukses: {success_count} episode")
    print(f"Total Gagal: {fail_count} episode")
    print(f"Status di Admin Panel: PENDING (isActive = False)")
    print("=" * 60)

if __name__ == "__main__":
    main()
