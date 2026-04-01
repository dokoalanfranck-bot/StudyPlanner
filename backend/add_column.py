import sqlite3
conn = sqlite3.connect('studyplanner.db')
c = conn.cursor()
c.execute("PRAGMA table_info(user_preferences)")
cols = [row[1] for row in c.fetchall()]
if 'available_slots' not in cols:
    print('Adding available_slots column...')
    c.execute('ALTER TABLE user_preferences ADD COLUMN available_slots TEXT DEFAULT "{}"')
    conn.commit()
    print('✓ Column added')
else:
    print('✓ Column already exists')
conn.close()
