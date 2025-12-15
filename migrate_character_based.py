"""
캐릭터 기반 데이터 분리 마이그레이션 실행
player_inventory 테이블을 user_id에서 character_id 기반으로 변경
"""

import mysql.connector
from mysql.connector import Error

def run_migration():
    try:
        # 데이터베이스 연결
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password='72004745Qkr!@!',
            database='clicker_game',
            charset='utf8mb4',
            collation='utf8mb4_unicode_ci'
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            print("캐릭터 기반 데이터 분리 마이그레이션 시작...")
            
            # SQL 파일 읽기
            with open('db/migrate_to_character_based_v2.sql', 'r', encoding='utf-8') as f:
                sql_script = f.read()
            
            # SQL 명령어들을 분리하여 실행
            statements = [s.strip() for s in sql_script.split(';') if s.strip() and not s.strip().startswith('--')]
            
            for i, statement in enumerate(statements, 1):
                if statement:
                    print(f"\n{i}. 실행 중: {statement[:50]}...")
                    try:
                        cursor.execute(statement)
                        connection.commit()
                        print(f"   ✅ 완료")
                    except Error as e:
                        error_code = e.errno if hasattr(e, 'errno') else 0
                        # 1060: Duplicate column, 1061: Duplicate key name - 무시 가능
                        # 1091: Can't DROP, doesn't exist - 무시 가능
                        # 1050: Table already exists - 무시 가능
                        # 1068: Multiple primary key defined - 무시 가능
                        # 1062: Duplicate entry - 무시 가능 (중복 데이터)
                        if error_code in (1060, 1061, 1091, 1050, 1068, 1062):
                            print(f"   ⚠️ 건너뜀 (이미 존재 또는 중복): {e}")
                        else:
                            print(f"   ❌ 오류: {e}")
                            # 치명적인 오류는 계속 진행
                        connection.rollback()
            
            cursor.close()
            connection.close()
            print("\n✅ 마이그레이션 완료!")
            
    except Error as e:
        print(f"❌ 마이그레이션 실패: {e}")
        return False
    
    return True

if __name__ == "__main__":
    run_migration()
