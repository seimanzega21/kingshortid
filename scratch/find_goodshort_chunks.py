import re
import requests

with open('debug_watch_goodshort.html', 'r', encoding='utf-8') as f:
    html = f.read()

chunks = list(set(re.findall(r'/_next/static/chunks/[^\s"\'<>]+\.js', html)))
print(f"Total unique chunks: {len(chunks)}")

hdrs = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

found = []
for idx, chunk in enumerate(chunks):
    url = "https://vidrama.asia" + chunk
    try:
        r = requests.get(url, headers=hdrs, timeout=10)
        if 'goodshort' in r.text.lower():
            print(f"\n[!] Found goodshort in {chunk}")
            found.append((chunk, r.text))
    except Exception as e:
        print(f"Error fetching {chunk}: {e}")

print(f"\nDone. Found in {len(found)} chunks.")

for chunk, text in found:
    print(f"\n--- Snippets from {chunk} ---")
    for match in re.finditer(r'(.{0,100}goodshort.{0,100})', text, re.IGNORECASE):
        print("  ...", match.group(1).replace('\n', ' '), "...")
    
    # Also find API endpoints or action IDs in this chunk
    apis = set(re.findall(r'[\'"`]/api/[^\'"`]+', text))
    if apis:
        print("  APIs in this chunk:", apis)
    
    actions = set(re.findall(r'[\'"`]([a-f0-9]{40,})[\'"`]', text))
    if actions:
        print("  Actions in this chunk:", actions)
