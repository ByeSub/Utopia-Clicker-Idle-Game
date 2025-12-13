"""
포션 자동 사용 임계값 컬럼 추가 마이그레이션
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database

def add_potion_threshold_column():
    """player_stats 테이블에 potion_auto_use_threshold 컬럼 추가"""
    db = Database()
    db.connect()
    
    try:
        cursor = db.connection.cursor()
        
        # 컬럼 존재 여부 확인
        cursor.execute("""
            SELECT COUNT(*) 
            FROM information_schema.COLUMNS 
            WHERE TABLE_SCHEMA = 'clicker_game' 
            AND TABLE_NAME = 'player_stats' 
            AND COLUMN_NAME = 'potion_auto_use_threshold'
        """)
        
        exists = cursor.fetchone()[0]
        
        if exists:
            print("✅ potion_auto_use_threshold 컬럼이 이미 존재합니다.")
        else:
            # 컬럼 추가
            cursor.execute("""
                ALTER TABLE player_stats 
                ADD COLUMN potion_auto_use_threshold DECIMAL(3, 2) DEFAULT 0.30 
                COMMENT '포션 자동 사용 임계값 (0.1~0.9)'
            """)
            db.connection.commit()
            print("✅ potion_auto_use_threshold 컬럼 추가 완료!")
        
        cursor.close()
        
    except Exception as e:
        print(f"❌ 마이그레이션 실패: {e}")
        db.connection.rollback()
    finally:
        db.disconnect()

if __name__ == "__main__":
    add_potion_threshold_column()
