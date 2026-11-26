import requests, json

API_BASE = 'https://api.shortlovers.id'

dramas = [
    {
        'title': 'Raja Ikan Dari Desa',
        'vid_id': '7705253701002251269',
        'db_id': 'luw7e2f6tdkb78rz76zgiphd',
        'slug': 'raja-ikan-dari-desa',
        'total': 80
    },
    {
        'title': 'Botol Naga Raja Ikan',
        'vid_id': '7698674569636252725',
        'db_id': 'zwokz5say9o6aqizdqh2aoks',
        'slug': 'botol-naga-raja-ikan',
        'total': 80
    },
    {
        'title': 'Bertahan Di Laut Kiamat 2',
        'vid_id': '7710160034449067013',
        'db_id': 'qojwc62wapzgij9tj4jd4iea',
        'slug': 'bertahan-di-laut-kiamat-2',
        'total': 200
    },
    {
        'title': 'Raja Pulau Terlarang',
        'vid_id': '7705253549407505413',
        'db_id': 'd60dzq16179oruj9ui10fi82',
        'slug': 'raja-pulau-terlarang',
        'total': 210
    },
    {
        'title': 'Anjing Dewa Penjaga Desa',
        'vid_id': '7705253700507290677',
        'db_id': 'fe97266p5taggo9ofp8cel98',
        'slug': 'anjing-dewa-penjaga-desa',
        'total': 76
    },
    {
        'title': 'Pemasok Lintas Dunia',
        'vid_id': '7660452985444502581',
        'db_id': 'x8p43eh0vkl3a4a138c12lax',
        'slug': 'pemasok-lintas-dunia',
        'total': 45
    },
    {
        'title': 'Kemampuan Dua Dunia Indah',
        'vid_id': '7663013157635378181',
        'db_id': 'xdrttswbwukffp2pczdltdo3',
        'slug': 'kemampuan-dua-dunia-indah',
        'total': 93
    },
    {
        'title': 'Melintas Dua Dunia',
        'vid_id': '7690046529817562165',
        'db_id': 'r51md1seg20oc39aniwmib82',
        'slug': 'melintas-dua-dunia',
        'total': 62
    },
    {
        'title': 'Peluang Antara Dua Zaman 1',
        'vid_id': '7702331796158974981',
        'db_id': 'bfj3tgrzxpgqzr0tdmzzjghl',
        'slug': 'peluang-antara-dua-zaman-1',
        'total': 233
    }
]

total_missing = 0
plan = []

for d in dramas:
    try:
        r = requests.get(f"{API_BASE}/api/dramas/{d['db_id']}?includeInactive=true", timeout=15)
        if r.ok:
            data = r.json()
            existing = {e['episodeNumber'] for e in data.get('episodes', [])}
            missing = [ep for ep in range(1, d['total'] + 1) if ep not in existing]
            print(f"[*] {d['title']}: {len(existing)}/{d['total']} (Kurang {len(missing)}: {missing[:10]}{'...' if len(missing)>10 else ''})")
            d['missing'] = missing
            total_missing += len(missing)
            plan.append(d)
        else:
            print(f"[!] Error fetching {d['title']}: HTTP {r.status_code}")
    except Exception as e:
        print(f"[!] Exception {d['title']}: {e}")

print(f"\nTOTAL SEMUA EPISODE YANG HARUS DIISI: {total_missing}")
with open('d:/kingshortid/scripts/missing_plan.json', 'w') as f:
    json.dump(plan, f, indent=2)
