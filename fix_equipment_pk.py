import mysql.connector

conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='72004745Qkr!@!',
    database='clicker_game'
)

cursor = conn.cursor()
cursor.execute('SET FOREIGN_KEY_CHECKS = 0')

# 1. 중복 데이터 확인
cursor.execute('''
    SELECT character_id, slot_name, COUNT(*) as cnt 
    FROM player_equipment 
    GROUP BY character_id, slot_name 
    HAVING cnt > 1
''')
dups = cursor.fetchall()
if dups:
    print(f'중복 데이터 발견: {dups}')
    
    # 2. 중복 데이터 정리 (id가 작은 것들 삭제)
    cursor.execute('''
        DELETE pe1 FROM player_equipment pe1
        INNER JOIN player_equipment pe2 
        WHERE pe1.character_id = pe2.character_id 
        AND pe1.slot_name = pe2.slot_name 
        AND pe1.id < pe2.id
    ''')
    deleted = cursor.rowcount
    conn.commit()
    print(f'✅ {deleted}개 중복 행 삭제됨')
else:
    print('중복 데이터 없음')

# 3. PRIMARY KEY 추가
try:
    cursor.execute('ALTER TABLE player_equipment ADD PRIMARY KEY (character_id, slot_name)')
    conn.commit()
    print('✅ player_equipment PRIMARY KEY 추가 완료')
except Exception as e:
    print(f'❌ 오류: {e}')

cursor.execute('SET FOREIGN_KEY_CHECKS = 1')
conn.close()

# 결과 확인
conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='72004745Qkr!@!',
    database='clicker_game'
)
cursor = conn.cursor()
cursor.execute("SHOW KEYS FROM player_equipment WHERE Key_name = 'PRIMARY'")
pk = cursor.fetchall()
if pk:
    print(f'✅ player_equipment PK: {[p[4] for p in pk]}')
else:
    print('❌ player_equipment: PRIMARY KEY 없음')
conn.close()
