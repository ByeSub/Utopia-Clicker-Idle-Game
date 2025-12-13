"""
원본 능력치 컬럼 추가 마이그레이션
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database

def add_original_stats_columns():
    """player_stats 테이블에 원본 능력치 컬럼 추가"""
    db = Database()
    db.connect()
    
    try:
        cursor = db.connection.cursor()
        
        # 각 컬럼 존재 여부 확인 및 추가
        columns_to_add = [
            ('original_max_hp', 'INT DEFAULT 100'),
            ('original_max_mp', 'INT DEFAULT 10'),
            ('original_attack', 'INT DEFAULT 1')
        ]
        
        for col_name, col_definition in columns_to_add:
            cursor.execute(f"""
                SELECT COUNT(*) 
                FROM information_schema.COLUMNS 
                WHERE TABLE_SCHEMA = 'clicker_game' 
                AND TABLE_NAME = 'player_stats' 
                AND COLUMN_NAME = '{col_name}'
            """)
            
            exists = cursor.fetchone()[0]
            
            if exists:
                print(f"✅ {col_name} 컬럼이 이미 존재합니다.")
            else:
                cursor.execute(f"""
                    ALTER TABLE player_stats 
                    ADD COLUMN {col_name} {col_definition}
                """)
                db.connection.commit()
                print(f"✅ {col_name} 컬럼 추가 완료!")
        
        cursor.close()
        
    except Exception as e:
        print(f"❌ 마이그레이션 실패: {e}")
        db.connection.rollback()
    finally:
        db.disconnect()

if __name__ == "__main__":
    add_original_stats_columns()
