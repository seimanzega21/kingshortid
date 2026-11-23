import re

with open('d:/kingshortid/scratch/shortmax_next_f.txt', 'r', encoding='utf-8') as f:
    text = f.read()

for i, line in enumerate(text.split('\n---\n')):
    if 'episode' in line.lower():
        print(f"\n--- MATCH IN CHUNK {i} (len: {len(line)}) ---")
        try:
            clean = bytes(line, 'utf-8').decode('unicode_escape')
        except:
            clean = line
        # Print lines around 'episode'
        matches = [m.start() for m in re.finditer(r'episode', clean, re.IGNORECASE)]
        for pos in matches[:5]:
            snippet = clean[max(0, pos-100):min(len(clean), pos+200)]
            print("  ...", snippet.replace('\n', ' '), "...")
