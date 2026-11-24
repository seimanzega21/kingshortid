import requests

test_url = 'https://goodshort.goodbos.online/hls/71165084?bookId=31001881714&q=720p'

for ref in ['https://vidrama.asia/', 'https://goodshort.com/', '']:
    hdrs = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }
    if ref:
        hdrs['Referer'] = ref
    r = requests.get(test_url, headers=hdrs, timeout=10)
    print(f"Referer: '{ref}' -> Status: {r.status_code}, Length: {len(r.text)}")
    if r.ok:
        print("M3U8 preview:\n", r.text[:200])
        break
