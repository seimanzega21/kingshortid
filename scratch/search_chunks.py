import requests, re, urllib3, os

urllib3.disable_warnings()

with open('scratch/shortmax_watch_ep1.html', 'r', encoding='utf-8', errors='ignore') as f:
    html = f.read()

scripts = re.findall(r'<script[^>]*src=["\']([^"\']+)["\']', html)
print(f'Total scripts found: {len(scripts)}')

os.makedirs('scratch/chunks', exist_ok=True)

for s in scripts:
    name = os.path.basename(s)
    local_f = os.path.join('scratch/chunks', name)
    if not os.path.exists(local_f):
        url = 'https://vidrama.asia' + s
        try:
            r = requests.get(url, verify=False, timeout=15)
            if r.ok:
                with open(local_f, 'w', encoding='utf-8', errors='ignore') as out:
                    out.write(r.text)
        except Exception as e:
            print(f'Error fetching {s}: {e}')

# Now scan downloaded chunks
for fname in os.listdir('scratch/chunks'):
    p = os.path.join('scratch/chunks', fname)
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    
    found = []
    for term in ['shortmax', 'videoUrl', 'next-action', 'shorttv']:
        if term in content:
            found.append(term)
    if found:
        print(f'{fname}: found {found}')
        for t in found:
            for m in list(re.finditer(re.escape(t), content))[:3]:
                start = max(0, m.start() - 150)
                end = min(len(content), m.end() + 150)
                print(f'   [{t}] ...{content[start:end]}...\n')
