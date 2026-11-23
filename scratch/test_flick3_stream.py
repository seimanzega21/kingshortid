import requests, subprocess, urllib.parse, urllib3

urllib3.disable_warnings()

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Referer': 'https://vidrama.asia/'
}

m3u8_direct = "https://zshipricf.farsunpteltd.net/playlet-hls/1793611086_hls_16133.m3u8?verify=1795446188-mELk1yaVoQa155H4jOFTYcQnkklF%2FMdiVwTsVsoNczI%3D"
proxy_url = "https://vidrama.asia/api/flickreelsv2-hls?url=" + urllib.parse.quote(m3u8_direct)

print("Testing direct fetch:")
try:
    r = requests.get(m3u8_direct, headers=headers, timeout=10)
    print("Direct status:", r.status_code)
    print(r.text[:300])
except Exception as e:
    print("Direct error:", e)

print("\nTesting proxy fetch:")
try:
    r = requests.get(proxy_url, headers=headers, timeout=10)
    print("Proxy status:", r.status_code)
    print(r.text[:300])
except Exception as e:
    print("Proxy error:", e)

print("\nTesting 5s clip download via FFmpeg on direct URL...")
cmd = [
    'ffmpeg', '-y',
    '-headers', "User-Agent: Mozilla/5.0\r\nReferer: https://vidrama.asia/\r\n",
    '-i', m3u8_direct,
    '-t', '5',
    '-c', 'copy',
    'scratch/flick3_clip.mp4'
]
res = subprocess.run(cmd, capture_output=True, text=True, errors='ignore', timeout=30)
print("FFmpeg returncode:", res.returncode)
print("FFmpeg stderr snippet:\n", res.stderr[-400:])
