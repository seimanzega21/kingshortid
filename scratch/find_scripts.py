import re

with open('d:/kingshortid/scratch/shortmax_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

scripts = re.findall(r'<script[^>]*src=[\'"]([^\'"]+)[\'"]', html)
print(f"Total script tags: {len(scripts)}")
for s in scripts:
    print(" ", s)
