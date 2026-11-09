import subprocess

test_videos = [
    ("dubbing_dimanja", "https://stream.shortlovers.id/dracinema/dubbing-dimanja-lima-kakak-sm_886968/ep001.mp4"),
    ("pria_mimpiku", "https://stream.shortlovers.id/dracinema/pria-di-mimpiku-adalah-ayah-pacarku-rs_6aea8d2b0105f8798f02bbf5/ep001.mp4"),
    ("kecanduan_malam", "https://stream.shortlovers.id/dracinema/dub-kecanduan-malam-1-ml_7704874780473707525/ep001.mp4"),
    ("pewaris_mafia", "https://stream.shortlovers.id/dracinema/dubbing-pewaris-mafia-memilih-mantannya-sm_886969/ep001.mp4"),
    ("cinta_lima_puluh", "https://stream.shortlovers.id/dracinema/cinta-di-usia-lima-puluh-dubbing-fr_16435/ep001.mp4"),
    ("benci_jadi_cinta", "https://stream.shortlovers.id/dracinema/benci-jadi-cinta-terlarang-ml_7701582311187287093/ep001.mp4"),
    ("jodohkan_ayah", "https://stream.shortlovers.id/dracinema/jodohkan-ayah-dan-ibu-ml_7704959162450447413/ep001.mp4")
]

for name, url in test_videos:
    out_img = f"D:/temp_scraper/frame_{name}.jpg"
    cmd = ['ffmpeg', '-y', '-ss', '15', '-i', url, '-frames:v', '1', out_img]
    subprocess.run(cmd, capture_output=True)
    print(f"Extracted {name}")
