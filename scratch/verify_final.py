import requests, json

API_BASE = 'https://api.shortlovers.id/api'
drama_id = 'lsl925kzt53eiqxi7hjhbiub'

r = requests.get(f'{API_BASE}/dramas/{drama_id}')
data = r.json()

print("=" * 70)
print("DRAMA VERIFICATION REPORT")
print("=" * 70)
print(f"ID:             {data['id']}")
print(f"Title:          {data['title']}")
print(f"Cover:          {data['cover']}")
print(f"Genres:         {data['genres']}")
print(f"Status:         {data['status']}")
print(f"Active:         {data['isActive']}")
print(f"Total Episodes: {data['totalEpisodes']}")
print("=" * 70)

episodes = data.get('episodes', [])
print(f"Total episodes in DB: {len(episodes)}")

# Sort by episodeNumber
episodes.sort(key=lambda x: x['episodeNumber'])

all_valid = True
gaps = []

for ep in episodes:
    ep_num = ep['episodeNumber']
    v720 = ep.get('videoUrl')
    v540 = ep.get('videoUrl540p')
    
    # Check HEAD for 720p and 540p
    r720 = requests.head(v720, timeout=10)
    r540 = requests.head(v540, timeout=10)
    
    s720_ok = r720.status_code == 200
    s540_ok = r540.status_code == 200
    
    if not (s720_ok and s540_ok):
        all_valid = False
        gaps.append(ep_num)
        print(f"✗ EP {ep_num:02d} - 720p: {r720.status_code} | 540p: {r540.status_code}")
    else:
        sz720 = int(r720.headers.get('content-length', 0)) / (1024*1024)
        sz540 = int(r540.headers.get('content-length', 0)) / (1024*1024)
        print(f"✓ EP {ep_num:02d} [{ep['title']}] | 720p: {sz720:.1f} MB | 540p: {sz540:.1f} MB | Active: {ep.get('isActive')}")

print("=" * 70)
if len(episodes) == 25 and not gaps:
    print("🎉 ALL 25/25 EPISODES VERIFIED 100% COMPLETE WITH ZERO GAPS!")
else:
    print(f"❌ Missing / Failed episodes: {gaps}")
