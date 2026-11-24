import requests
import json

mid = '31001881714'
watch_url = f'https://vidrama.asia/en/watch/salah-buang-anak-dewa-laut--{mid}/1?provider=goodshortv2&lang=in'

hdrs_detail = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
    'next-action': '4093b680d32eb008015a212dbebf00ebc259790d92'
}
r1 = requests.post(watch_url, headers=hdrs_detail, json=[str(mid)], timeout=15)
print("Detail Status:", r1.status_code)
print("Detail Response text:")
print(r1.text)

hdrs_ep = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
    'next-action': '603e387859baf90c8c467338cbf287257afd161e78'
}
r2 = requests.post(watch_url, headers=hdrs_ep, json=[str(mid), 1], timeout=15)
print("\nEp 1 Status:", r2.status_code)
print("Ep 1 Response text:")
print(r2.text)
