import requests, urllib3, subprocess

urllib3.disable_warnings()

m3u8_direct = "https://akamai-static.shorttv.live/hls/ed6773b1-a59d-4105-9056-24dff2299f02_720/main.m3u8?auth_key=1795454206-0-0-9a68468d126ae7228bceb7713c4381a2-98004974"

# Let's test if segment-0.ts can be downloaded directly
seg_url = "https://akamai-static.shorttv.live/hls/ed6773b1-a59d-4105-9056-24dff2299f02_720/main/segment-0.ts?auth_key=1795454206-0-0-9a68468d126ae7228bceb7713c4381a2-98004974"
seg_no_auth = "https://akamai-static.shorttv.live/hls/ed6773b1-a59d-4105-9056-24dff2299f02_720/main/segment-0.ts"

print("Testing seg with auth:")
r1 = requests.get(seg_url, timeout=10)
print("With auth status:", r1.status_code, "len:", len(r1.content))

print("Testing seg without auth:")
r2 = requests.get(seg_no_auth, timeout=10)
print("Without auth status:", r2.status_code, "len:", len(r2.content))

# Also test proxy url
proxy_url = "https://vidrama.asia/api/shortmax/proxy?url=" + requests.utils.quote(m3u8_direct)
print("Testing proxy m3u8 in ffmpeg...")
cmd = [
    'ffmpeg', '-y',
    '-headers', 'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)\r\nReferer: https://vidrama.asia/\r\n',
    '-i', proxy_url,
    '-t', '5',
    '-c', 'copy',
    'scratch/test_clip.mp4'
]
res = subprocess.run(cmd, capture_output=True, text=True, errors='ignore', timeout=30)
print("FFmpeg returncode:", res.returncode)
print("FFmpeg stderr snippet:\n", res.stderr[-500:])
