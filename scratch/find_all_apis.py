import requests
import re
import urllib3
urllib3.disable_warnings()

headers = {'User-Agent': 'Mozilla/5.0'}

with open('d:/kingshortid/scratch/shortmax_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

scripts = re.findall(r'<script[^>]*src=[\'"]([^\'"]+)[\'"]', html)

all_apis = set()
for s in scripts:
    if not s.startswith('/_next'): continue
    url = 'https://vidrama.asia' + s
    try:
        r = requests.get(url, headers=headers, timeout=15, verify=False)
        if r.ok:
            matches = re.findall(r'[\'"`](/api/[a-zA-Z0-9_\-\/\?&=%]+)[\'"`]', r.text)
            for m in matches:
                all_apis.add(m)
    except Exception as e:
        pass

print("APIs found in client bundles:")
for a in sorted(all_apis):
    print(" ", a)
