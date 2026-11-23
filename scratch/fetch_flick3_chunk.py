import requests, urllib3

urllib3.disable_warnings()

url = 'https://vidrama.asia/_next/static/chunks/ee23ba97f6392e67.js'
r = requests.get(url, verify=False, timeout=15)
print('Status:', r.status_code)
if r.ok:
    with open('scratch/chunks/ee23ba97f6392e67.js', 'w', encoding='utf-8', errors='ignore') as f:
        f.write(r.text)
    print('Saved flick3 chunk! Length:', len(r.text))
    print('Content preview:')
    print(r.text)
