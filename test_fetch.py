import re, requests, urllib3
urllib3.disable_warnings()

with open('watch.html', 'r', encoding='utf-8') as f:
    html = f.read()

scripts = re.findall(r'src="(/_next/static/chunks/[^"]+)"', html)
print("Found scripts:", len(scripts))

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
for s in scripts:
    url = f"https://vidrama.asia{s}"
    try:
        r = requests.get(url, headers=headers, verify=False, timeout=10)
        text = r.text
        # search for endpoints
        matches = re.findall(r'["\'](/api/[^"\']+)["\']', text)
        if matches:
            print(f"In {s}: {set(matches)}")
        # search for stream or player fetch
        for kw in ['/stream', '/video', '/episode', 'provider', 'multi-video']:
            found = re.findall(rf'["\']([^"\']*{kw}[^"\']*)["\']', text)
            if found:
                filtered = [x for x in found if len(x) < 80 and not x.endswith('.js')]
                if filtered:
                    print(f"  keywords in {s}: {filtered[:5]}")
    except Exception as e:
        print(f"Error {s}: {e}")
