"""장비 시스템 테이블 재생성"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database

def fix_tables():
    """기존 장비 테이블 삭제 후 재생성"""
    db = Database()
    
    if not db.connect():
        print("✗ 데이터베이스 연결 실패")
        return
    
    try:
        cursor = db.connection.cursor()
        
        # 1. 외래 키 제약이 있는 테이블부터 역순으로 DROP
        print("기존 테이블 삭제 중...")
        tables_to_drop = [
            'equipment_stat_templates',
            'equipment_set_items', 
            'equipment_set_bonuses',
            'equipment_sets',
            'equipment_name_affixes',
            'equipment_rarities'
        ]
        
        for table in tables_to_drop:
            try:
                cursor.execute(f"DROP TABLE IF EXISTS {table}")
                db.connection.commit()
                print(f"  ✓ {table} 삭제 완료")
            except Exception as e:
                print(f"  ⚠ {table} 삭제 실패: {e}")
        
        cursor.close()
        print("\n테이블 삭제 완료!")
        print("이제 equipment_system_migration.py를 실행하세요.")
        
    except Exception as e:
        print(f"✗ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.disconnect()

if __name__ == '__main__':
    fix_tables()
