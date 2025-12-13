import mysql.connector

try:
    conn = mysql.connector.connect(
        host='localhost',
        database='clicker_game',
        user='root',
        password='72004745Qkr!@!',
        charset='utf8mb4'
    )
    cursor = conn.cursor()
    
    # users 테이블 gold 컬럼 확인
    cursor.execute("SHOW COLUMNS FROM users LIKE 'gold'")
    result = cursor.fetchone()
    print("✓ gold 컬럼 존재" if result else "✗ gold 컬럼 없음 - SQL 실행 필요")
    
    # mails 테이블 확인
    cursor.execute("SHOW TABLES LIKE 'mails'")
    result = cursor.fetchone()
    print("✓ mails 테이블 존재" if result else "✗ mails 테이블 없음 - SQL 실행 필요")
    
    # skills 테이블 확인
    cursor.execute("SHOW TABLES LIKE 'skills'")
    result = cursor.fetchone()
    print("✓ skills 테이블 존재" if result else "✗ skills 테이블 없음 - SQL 실행 필요")
    
    cursor.close()
    conn.close()
except Exception as e:
    print("오류:", e)
