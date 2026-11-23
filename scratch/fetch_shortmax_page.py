import requests
import re
import os
import json

os.makedirs('d:/kingshortid/scratch', exist_ok=True)
url = 'https://vidrama.asia/movie/dubbingraja-ring-yang-bertopeng-jadi-si-lemah--890117?provider=shortmax&lang=id'
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Referer': 'https://vidrama.asia/',
}

r = requests.get(url, headers=headers, timeout=25)
print('Status:', r.status_code)
print('Length:', len(r.text))

with open('d:/kingshortid/scratch/shortmax_page.html', 'w', encoding='utf-8') as f:
    f.write(r.text)

print('Saved HTML to d:/kingshortid/scratch/shortmax_page.html')

# Check NEXT_DATA
match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.DOTALL)
if match:
    print('Found __NEXT_DATA__!')
    data = json.loads(match.group(1))
    with open('d:/kingshortid/scratch/shortmax_next_data.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    print('Saved __NEXT_DATA__ to d:/kingshortid/scratch/shortmax_next_data.json')
else:
    print('No __NEXT_DATA__ script found.')

# Check for self.__next_f
chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', r.text)
print('self.__next_f chunks count:', len(chunks))
if chunks:
    with open('d:/kingshortid/scratch/shortmax_next_f.txt', 'w', encoding='utf-8') as f:
        for c in chunks:
            f.write(c + '\n---\n')
    print('Saved next_f chunks to d:/kingshortid/scratch/shortmax_next_f.txt')
