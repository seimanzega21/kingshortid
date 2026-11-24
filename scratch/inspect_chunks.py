import requests
import re

for chunk in ["1cd6853e9c1378f0.js", "5b06a246b155a813.js"]:
    url = f"https://vidrama.asia/_next/static/chunks/{chunk}"
    res = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}).text
    print(f"\n=================== Chunk {chunk} (length {len(res)}) ===================")
    
    # Find all API calls, urls, next-actions
    apis = set(re.findall(r'[\'"`]/api/[^\'"`]+', res))
    print("APIs:", apis)
    
    actions = set(re.findall(r'[\'"`]([a-f0-9]{40,})[\'"`]', res))
    print("Action IDs:", actions)
    
    # Look for fetch or axios or server actions
    fetches = re.findall(r'fetch\([^\)]+\)', res)
    print("Fetches:", fetches[:5])
    
    # Save the chunk to inspect
    with open(f"scratch_{chunk}", "w", encoding="utf-8") as f:
        f.write(res)
