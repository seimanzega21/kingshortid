import re

with open('scratch/shortmax_watch_ep1.html', 'r', encoding='utf-8', errors='ignore') as f:
    html = f.read()

print('HTML length:', len(html))
scripts = re.findall(r'<script[^>]*src=["\']([^"\']+)["\']', html)
print('Script srcs:')
for s in scripts[:10]:
    print('  ', s)

for term in ['m3u8', 'videoUrl', 'shortmax', 'stream', 'proxy', 'auth_key', 'action']:
    matches = [m.start() for m in re.finditer(re.escape(term), html, re.I)]
    print(f'Occurrences of {term}: {len(matches)}')
    for idx in matches[:3]:
        snippet = html[max(0, idx-50):min(len(html), idx+100)].replace('\n', ' ')
        print(f'   snippet: {snippet}')
