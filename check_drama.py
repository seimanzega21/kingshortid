import psycopg2

try:
    conn = psycopg2.connect('postgresql://postgres:GoZViiH1AXLl73BqLdKDtpeGgwUzfW64@127.0.0.1:5435/postgres')
    cur = conn.cursor()
    cur.execute('SELECT id, title, slug FROM "Drama" WHERE id = %s OR title ILIKE %s', ('lrtv1r4utkpt9wak181eii7s', '%Sopir Truk%'))
    rows = cur.fetchall()
    print("Drama rows:", rows)
    if rows:
        drama_id = rows[0][0]
        cur.execute('SELECT episode_number, video_url_720p, video_url_540p, video_url_source, video_url FROM "Episode" WHERE drama_id = %s ORDER BY episode_number ASC', (drama_id,))
        eps = cur.fetchall()
        print(f"Total episodes found: {len(eps)}")
        if eps:
            print("First ep sample:", eps[0])
            print("Last ep sample:", eps[-1])
except Exception as e:
    print("DB error:", e)
