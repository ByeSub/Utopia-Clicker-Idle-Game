import mysql.connector

conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='72004745Qkr!@!',
    database='clicker_game'
)

cursor = conn.cursor()

tables = [
    'player_inventory',
    'player_equipment', 
    'player_owned_skills',
    'player_skill_cooldowns',
    'player_skill_counters',
    'player_buffs',
    'player_active_effects',
    'player_achievements',
    'player_titles'
]

for table in tables:
    cursor.execute(f"SHOW KEYS FROM {table} WHERE Key_name = 'PRIMARY'")
    pk = cursor.fetchall()
    if pk:
        print(f"{table}: PK = {[p[4] for p in pk]}")
    else:
        print(f"{table}: NO PRIMARY KEY")

conn.close()
