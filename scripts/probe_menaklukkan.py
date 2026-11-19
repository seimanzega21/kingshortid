import subprocess, json

url = 'https://zshipricf.farsunpteltd.net/playlet-hls/1794577259_hls_65684.m3u8?verify=1795052437-LvzoKJKwsmV4tUwL0pIGoqx4oeXacrijdq2720H%2F%2B2k%3D'
cmd = [
    'ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams',
    '-headers', 'User-Agent: Mozilla/5.0\r\nReferer: https://freereels.com/\r\n',
    url
]
res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
streams = json.loads(res.stdout).get('streams', [])
print('Streams count:', len(streams))
for s in streams:
    print(f"codec={s.get('codec_name')}, type={s.get('codec_type')}, res={s.get('width')}x{s.get('height')}")
