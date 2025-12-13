"""
user_titles 테이블에 unlocked_at 컬럼 추가
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database

def add_unlocked_at_column():
    """user_titles 테이블에 unlocked_at 컬럼 추가"""
    db = Database()
    db.connect()
    
    try:
        cursor = db.connection.cursor()
        
        # 컬럼 존재 여부 확인
        cursor.execute("""
            SELECT COUNT(*) 
            FROM information_schema.COLUMNS 
            WHERE TABLE_SCHEMA = 'clicker_game' 
            AND TABLE_NAME = 'user_titles' 
            AND COLUMN_NAME = 'unlocked_at'
        """)
        
        exists = cursor.fetchone()[0]
        
        if exists:
            print("✅ unlocked_at 컬럼이 이미 존재합니다.")
        else:
            # 컬럼 추가
            cursor.execute("""
                ALTER TABLE user_titles 
                ADD COLUMN unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                COMMENT '칭호 획득 시각'
            """)
            db.connection.commit()
            print("✅ unlocked_at 컬럼 추가 완료!")
        
        cursor.close()
        
    except Exception as e:
        print(f"❌ 마이그레이션 실패: {e}")
        db.connection.rollback()
    finally:
        db.disconnect()

if __name__ == "__main__":
    add_unlocked_at_column()
