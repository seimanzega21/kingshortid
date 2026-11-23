import re

with open('d:/kingshortid/scratch/shortmax_watch_next_f.txt', 'r', encoding='utf-8') as f:
    text = f.read()

# search for urls (m3u8, mp4, etc.)
urls = re.findall(r'https?://[^\s",\\]+', text)
print(f"Total URLs found in watch page: {len(urls)}")
for u in set(urls):
    if any(ext in u for ext in ['m3u8', 'mp4', 'stream', 'video', 'volcengine', 'shorttv', 'shortmax']):
        print("  MATCH:", u)

# search for "videoUrl" or "src" or "playUrl" or "url"
for m in re.finditer(r'"(videoUrl|video_url|src|playUrl|streamUrl|m3u8|hls)":\s*"([^"]+)"', text):
    print(f"  Field: {m.group(1)} = {m.group(2)}")
