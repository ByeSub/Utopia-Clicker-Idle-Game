"""
DB 서버 버전 업데이트 스크립트
"""
import json
import mysql.connector

try:
    # version.json 읽기
    with open('version.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
        ver = data['version']
    
    # DB 연결
    conn = mysql.connector.connect(
        host='localhost',
        database='clicker_game',
        user='root',
        password='72004745Qkr!@!',
        charset='utf8mb4'
    )
    
    cur = conn.cursor()
    
    # 서버 버전 삽입
    sql = "INSERT INTO server_version (version, min_client_version, force_update, update_message) VALUES (%s, %s, %s, %s)"
    values = (ver, ver, True, '최신 업데이트를 적용하세요.')
    
    cur.execute(sql, values)
    conn.commit()
    
    print(f'✅ DB 서버 버전 업데이트 완료: {ver}')
    
    # 확인
    cur.execute("SELECT * FROM server_version ORDER BY id DESC LIMIT 1")
    result = cur.fetchone()
    print(f'   확인: {result}')
    
    cur.close()
    conn.close()
    
except Exception as e:
    print(f'❌ 오류: {e}')
    import traceback
    traceback.print_exc()
