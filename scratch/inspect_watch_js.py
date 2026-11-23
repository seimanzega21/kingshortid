import re

with open('scratch/chunks/288b9f9c1d027d0b.js', 'r', encoding='utf-8', errors='ignore') as f:
    content = f.read()

print('Length of 288b9f9c1d027d0b.js:', len(content))

# Look for 9305398
idx = content.find('9305398')
if idx != -1:
    print('Found 9305398 at', idx)
    print(content[max(0, idx-300):min(len(content), idx+500)])

# Look for fetch or api calls in 288b9f9c1d027d0b.js
for term in ['fetch(', 'getEpisode', 'videoUrl', 'episodeData_v5']:
    matches = list(re.finditer(re.escape(term), content))
    print(f'Term {term}: {len(matches)} matches')
    for m in matches[:3]:
        print('  ', content[max(0, m.start()-100):min(len(content), m.end()+150)])
