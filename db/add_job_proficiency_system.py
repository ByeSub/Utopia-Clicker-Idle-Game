"""
직업별 숙련도 시스템 마이그레이션
"""

import sys
import os

# 프로젝트 루트 디렉터리를 sys.path에 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database

def migrate():
    """직업별 숙련도 테이블 생성"""
    db = Database()
    
    try:
        cursor = db.connection.cursor()
        
        # SQL 파일 읽기
        sql_file = os.path.join(os.path.dirname(__file__), 'job_proficiency_system.sql')
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql = f.read()
        
        # SQL 실행
        print("직업별 숙련도 테이블 생성 중...")
        cursor.execute(sql)
        db.connection.commit()
        print("✓ 직업별 숙련도 테이블 생성 완료!")
        
        cursor.close()
        db.close()
        
    except Exception as e:
        print(f"✗ 마이그레이션 실패: {e}")
        db.connection.rollback()
        db.close()
        sys.exit(1)

if __name__ == '__main__':
    migrate()
