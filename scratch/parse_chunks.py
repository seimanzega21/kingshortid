import re
import json

with open('d:/kingshortid/scratch/shortmax_next_f.txt', 'r', encoding='utf-8') as f:
    raw = f.read()

print('Total length:', len(raw))

# Unescape all unicode
chunks = raw.split('\n---\n')
for i, chunk in enumerate(chunks):
    try:
        unescaped = bytes(chunk, 'utf-8').decode('unicode_escape')
    except:
        unescaped = chunk
    if '890117' in unescaped or 'Raja' in unescaped:
        print(f"\n=== CHUNK {i} (len: {len(unescaped)}) ===")
        # search for json objects or urls
        urls = re.findall(r'https?://[^\s",]+', unescaped)
        print("URLs found:", len(urls))
        for u in urls[:10]:
            print("  URL:", u)
        
        # look for title / name
        for match in re.finditer(r'"(title|name|chapterCount|totalEpisodes|cover|videoUrl|subtitles|playUrl)":\s*([^,}]+)', unescaped):
            print(f"  Field: {match.group(1)} = {match.group(2)}")
            
        # write unescaped chunk to inspection file
        with open(f'd:/kingshortid/scratch/chunk_{i}.txt', 'w', encoding='utf-8') as cf:
            cf.write(unescaped)
