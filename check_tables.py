import mysql.connector

conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='72004745Qkr!@!',
    database='clicker_game'
)

cursor = conn.cursor()

# player_inventory 상태 확인
print("=== player_inventory ===")
cursor.execute("SHOW COLUMNS FROM player_inventory")
cols = cursor.fetchall()
for col in cols:
    print(f"  {col[0]}: {col[1]} {col[2]} {col[3]}")

cursor.execute("SHOW KEYS FROM player_inventory WHERE Key_name = 'PRIMARY'")
pk = cursor.fetchall()
print("  PRIMARY KEY:", [p[4] for p in pk] if pk else "없음")

print("\n=== player_equipment ===")
cursor.execute("SHOW COLUMNS FROM player_equipment")
cols = cursor.fetchall()
for col in cols:
    print(f"  {col[0]}: {col[1]}")

cursor.execute("SHOW KEYS FROM player_equipment WHERE Key_name = 'PRIMARY'")
pk = cursor.fetchall()
print("  PRIMARY KEY:", [p[4] for p in pk] if pk else "없음")

conn.close()
