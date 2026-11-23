import re

with open('d:/kingshortid/scratch/shortmax_watch_next_f.txt', 'r', encoding='utf-8') as f:
    text = f.read()

urls = re.findall(r'https?://[^\s",\\]+', text)
for u in sorted(set(urls)):
    print(" ", u)
