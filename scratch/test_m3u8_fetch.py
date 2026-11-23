import requests, urllib3

urllib3.disable_warnings()

m3u8_direct = "https://akamai-static.shorttv.live/hls/ed6773b1-a59d-4105-9056-24dff2299f02_720/main.m3u8?auth_key=1795454206-0-0-9a68468d126ae7228bceb7713c4381a2-98004974"
proxy_url = "https://vidrama.asia/api/shortmax/proxy?url=" + requests.utils.quote(m3u8_direct)

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Referer': 'https://vidrama.asia/'
}

print("Testing direct fetch...")
try:
    r = requests.get(m3u8_direct, headers=headers, verify=False, timeout=10)
    print("Direct status:", r.status_code)
    print("Direct content preview:\n", r.text[:300])
except Exception as e:
    print("Direct error:", e)

print("\nTesting proxy fetch...")
try:
    r = requests.get(proxy_url, headers=headers, verify=False, timeout=10)
    print("Proxy status:", r.status_code)
    print("Proxy content preview:\n", r.text[:300])
except Exception as e:
    print("Proxy error:", e)
