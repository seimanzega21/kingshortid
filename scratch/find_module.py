import requests
import re

url = "https://vidrama.asia/_next/static/chunks/288b9f9c1d027d0b.js"
text = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}).text

idx = text.find("6161440")
print("Around 6161440:")
print(text[max(0, idx-200):min(len(text), idx+300)])

# Find where e.A or module map is
# In Webpack/Turbopack, e.A(id) usually maps to chunk name or chunk ID
m = re.findall(r'(\d+):[^\}]*?6161440', text)
print("Regex match:", m)

# Let's search all chunks for '6161440'
with open('debug_watch_goodshort.html', 'r', encoding='utf-8') as f:
    html = f.read()

chunks = list(set(re.findall(r'/_next/static/chunks/[^\s"\'<>]+\.js', html)))
print(f"Searching {len(chunks)} chunks for 6161440...")
for chunk in chunks:
    c_url = "https://vidrama.asia" + chunk
    res = requests.get(c_url, headers={'User-Agent': 'Mozilla/5.0'}).text
    if '6161440' in res:
        print(f"Found 6161440 in {chunk}!")
        pos = res.find('6161440')
        print(res[max(0, pos-100):min(len(res), pos+300)])
