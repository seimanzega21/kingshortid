import os, re

for fname in os.listdir('scratch/chunks'):
    if not fname.endswith('.js'): continue
    p = os.path.join('scratch/chunks', fname)
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    if '9305398' in content:
        print(f'{fname} has 9305398!')
        for m in re.finditer(r'9305398', content):
            idx = m.start()
            print(content[max(0, idx-100):min(len(content), idx+200)])
