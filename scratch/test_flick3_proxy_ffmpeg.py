import requests, subprocess, urllib.parse, urllib3

urllib3.disable_warnings()

m3u8_direct = "https://zshipricf.farsunpteltd.net/playlet-hls/1793611086_hls_16133.m3u8?verify=1795446188-mELk1yaVoQa155H4jOFTYcQnkklF%2FMdiVwTsVsoNczI%3D"
proxy_url = "https://vidrama.asia/api/flickreelsv2-hls?url=" + urllib.parse.quote(m3u8_direct)

print("Testing 5s clip download via FFmpeg on PROXY URL...")
cmd = [
    'ffmpeg', '-y',
    '-headers', "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)\r\nReferer: https://vidrama.asia/\r\n",
    '-i', proxy_url,
    '-t', '5',
    '-c', 'copy',
    'scratch/flick3_proxy_clip.mp4'
]
res = subprocess.run(cmd, capture_output=True, text=True, errors='ignore', timeout=30)
print("FFmpeg returncode:", res.returncode)
print("FFmpeg stderr snippet:\n", res.stderr[-500:])

if res.returncode == 0:
    # Probe streams
    cmd_p = ['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', 'scratch/flick3_proxy_clip.mp4']
    resp = subprocess.run(cmd_p, capture_output=True, text=True)
    print("Streams:\n", resp.stdout)
