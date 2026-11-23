import requests, urllib3

urllib3.disable_warnings()

url = 'https://vidrama.asia/_next/static/chunks/6eb395b1c3c7f30b.js'
r = requests.get(url, verify=False, timeout=15)
print('Status:', r.status_code)
if r.ok:
    with open('scratch/chunks/6eb395b1c3c7f30b.js', 'w', encoding='utf-8', errors='ignore') as f:
        f.write(r.text)
    print('Saved chunk! Length:', len(r.text))
    print('Content preview:')
    print(r.text[:2000])
