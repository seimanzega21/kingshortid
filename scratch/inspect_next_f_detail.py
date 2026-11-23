import re
import json

with open('d:/kingshortid/scratch/shortmax_next_f.txt', 'r', encoding='utf-8') as f:
    text = f.read()

# find any episode number references, chapter lists, or m3u8
print("m3u8 occurrences:", text.count('m3u8'))
print(".mp4 occurrences:", text.count('.mp4'))
print("chapter occurrences:", text.count('chapter'))
print("episode occurrences:", text.count('episode'))

# Look for all matches of m3u8 or mp4
for m in re.finditer(r'https?://[^\s",\\]+\.(?:m3u8|mp4)[^\s",\\]*', text):
    print("Video URL:", m.group(0))

# Search for JSON arrays of episodes
for m in re.finditer(r'\[\{[^{}]*\"(?:episode|episodeNo|chapterId|index)\"[^\[\]]*\}\]', text):
    print("Found episode array snippet:", m.group(0)[:300])

# Search for props passed to the player component
for m in re.finditer(r'\{[^{}]*\"(?:initialData|movie|series|episodes|chapters|drama)\"[^{}]*\}', text):
    print("Found prop snippet:", m.group(0)[:300])
