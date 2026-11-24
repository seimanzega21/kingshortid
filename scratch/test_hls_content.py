import requests

test_url = 'https://goodshort.goodbos.online/hls/71165084?bookId=31001881714&q=720p'
r = requests.get(test_url, timeout=10)
print('Status:', r.status_code)
print('Content-Type:', r.headers.get('Content-Type'))
print('Snippet:\n', r.text[:300])
