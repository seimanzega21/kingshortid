with open('d:/kingshortid/scratch/shortmax_watch_next_f.txt', 'r', encoding='utf-8') as f:
    text = f.read()

for match in [m.start() for m in [re.search('farsun', text)] if m]:
    print("Match around farsun:")
    print(text[max(0, match-200):min(len(text), match+300)])

with open('d:/kingshortid/scratch/shortmax_watch_ep1.html', 'r', encoding='utf-8') as f:
    html = f.read()

import re
for m in re.finditer(r'farsun[a-zA-Z0-9_\-\.]+', html):
    pos = m.start()
    print("HTML around farsun:")
    print(html[max(0, pos-200):min(len(html), pos+300)])
