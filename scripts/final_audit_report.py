import requests

API_BASE = 'https://api.shortlovers.id'

dramas = [
    ('Raja Ikan Dari Desa', 'luw7e2f6tdkb78rz76zgiphd', 80),
    ('Botol Naga Raja Ikan', 'zwokz5say9o6aqizdqh2aoks', 80),
    ('Bertahan Di Laut Kiamat 2', 'qojwc62wapzgij9tj4jd4iea', 200),
    ('Ayah Penjinak Satwa 1', 'n39ygtq9ey4aem8h7ca4cnas', 76),
    ('Raja Pulau Terlarang', 'd60dzq16179oruj9ui10fi82', 210),
    ('Anjing Dewa Penjaga Desa', 'fe97266p5taggo9ofp8cel98', 76),
    ('Pemasok Lintas Dunia', 'x8p43eh0vkl3a4a138c12lax', 45),
    ('Kemampuan Dua Dunia Indah', 'xdrttswbwukffp2pczdltdo3', 93),
    ('Melintas Dua Dunia', 'r51md1seg20oc39aniwmib82', 62),
    ('Peluang Antara Dua Zaman 1', 'bfj3tgrzxpgqzr0tdmzzjghl', 233)
]

print('=' * 80)
print(f"{'JUDUL DRAMA':<32} | {'EPISODE':<12} | {'STATUS':<15} | {'VIEWS':<7} | {'RATING'}")
print('=' * 80)

total_eps_ingested = 0
all_full = True

for title, db_id, total in dramas:
    r = requests.get(f"{API_BASE}/api/dramas/{db_id}?includeInactive=true", timeout=15)
    data = r.json()
    eps = data.get('episodes', [])
    count = len(eps)
    total_eps_ingested += count
    status = '100% LENGKAP' if count == total else f'Kurang {total-count}'
    if count != total:
        all_full = False
    v = data.get('views', 0)
    rat = data.get('rating', 0.0)
    print(f"{title:<32} | {count:3d}/{total:3d} eps | {status:<15} | {v:<7} | {rat}")

print('=' * 80)
print(f"TOTAL AKUMULASI EPISODE TERSEDOT : {total_eps_ingested} / {sum(d[2] for d in dramas)} EPISODE")
print(f"HASIL AKHIR : {'SEMUA 10 DRAMA SUDAH 100% TERISI PENUH! 🎉' if all_full else 'MASIH ADA YANG KURANG'}")
print('=' * 80)
