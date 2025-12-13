"""장비 시스템 DB 마이그레이션"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database

def run_migration():
    """장비 시스템 테이블 생성 및 데이터 삽입"""
    db = Database()
    
    if not db.connect():
        print("✗ 데이터베이스 연결 실패")
        return
    
    try:
        # SQL 파일 읽기
        sql_file_path = os.path.join(os.path.dirname(__file__), 'equipment_system.sql')
        with open(sql_file_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # SQL 문을 세미콜론으로 분리하여 실행
        statements = sql_content.split(';')
        
        cursor = db.connection.cursor()
        
        success_count = 0
        for i, statement in enumerate(statements):
            statement = statement.strip()
            # 빈 문장 건너뛰기
            if not statement:
                continue
            
            # 여러 줄 주석 제거
            lines = [line for line in statement.split('\n') if line.strip() and not line.strip().startswith('--')]
            if not lines:
                continue
            
            statement = '\n'.join(lines).strip()
            
            # 다시 한번 빈 문장 체크
            if not statement:
                continue
            
            try:
                cursor.execute(statement)
                db.connection.commit()
                success_count += 1
                print(f"✓ Statement {success_count} executed successfully")
            except Exception as e:
                if 'Duplicate entry' in str(e):
                    print(f"⚠ Statement {i+1}: Duplicate entry (skipped)")
                elif 'already exists' in str(e) or 'Duplicate column' in str(e):
                    print(f"⚠ Statement {i+1}: Already exists (skipped)")
                else:
                    print(f"✗ Statement {i+1} failed: {e}")
                    print(f"SQL: {statement[:100]}...")
        
        cursor.close()
        print("\n✓ 장비 시스템 마이그레이션 완료!")
        
    except Exception as e:
        print(f"✗ 마이그레이션 실패: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.disconnect()

if __name__ == '__main__':
    run_migration()
