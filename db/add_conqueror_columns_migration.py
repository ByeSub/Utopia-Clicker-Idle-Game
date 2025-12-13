"""
정복자 포인트 컬럼 추가 마이그레이션
누락된 정복자 능력치 컬럼들을 player_stats 테이블에 추가합니다.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database


def add_conqueror_columns():
    """정복자 포인트 컬럼 추가"""
    
    db = Database()
    if not db.connect():
        print("❌ 데이터베이스 연결 실패")
        return
    
    print("=" * 60)
    print("정복자 포인트 컬럼 추가 마이그레이션 시작")
    print("=" * 60)
    
    columns_to_add = [
        ("conqueror_hp", "INT DEFAULT 0 COMMENT '정복자 체력 포인트 (최대 100, 1당 +10 HP)'"),
        ("conqueror_mp", "INT DEFAULT 0 COMMENT '정복자 마력 포인트 (최대 200, 1당 +5 MP)'"),
        ("conqueror_regeneration", "INT DEFAULT 0 COMMENT '정복자 재생 포인트 (최대 10, 1당 +10 재생)'"),
        ("conqueror_luck", "INT DEFAULT 0 COMMENT '정복자 행운 포인트 (최대 10, 1당 +1%)'"),
        ("conqueror_credit", "INT DEFAULT 0 COMMENT '정복자 신용 포인트 (최대 10, 1당 +1%)'"),
        ("conqueror_critical", "INT DEFAULT 0 COMMENT '정복자 치명 포인트 (최대 10, 1당 +1%)'"),
        ("conqueror_greed", "INT DEFAULT 0 COMMENT '정복자 인색 포인트 (최대 10, 1당 +1%)'"),
        ("available_conqueror_points", "INT DEFAULT 0 COMMENT '사용 가능한 정복자 포인트'"),
        ("total_conqueror_points_earned", "INT DEFAULT 0 COMMENT '총 획득한 정복자 포인트'")
    ]
    
    success_count = 0
    skip_count = 0
    cursor = db.connection.cursor(dictionary=True)
    
    for column_name, column_def in columns_to_add:
        try:
            # 컬럼이 이미 존재하는지 확인
            check_query = """
                SELECT COUNT(*) as count 
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_SCHEMA = DATABASE()
                AND TABLE_NAME = 'player_stats' 
                AND COLUMN_NAME = %s
            """
            cursor.execute(check_query, (column_name,))
            result = cursor.fetchone()
            
            if result['count'] > 0:
                print(f"⏭️  컬럼 이미 존재: {column_name}")
                skip_count += 1
                continue
            
            # 컬럼 추가
            alter_query = f"ALTER TABLE player_stats ADD COLUMN {column_name} {column_def}"
            cursor.execute(alter_query)
            db.connection.commit()
            print(f"✅ 컬럼 추가: {column_name}")
            success_count += 1
            
        except Exception as e:
            print(f"⚠️ 컬럼 추가 실패: {column_name} - {e}")
    
    print("\n" + "=" * 60)
    print(f"마이그레이션 완료: 추가 {success_count}개, 건너뛰기 {skip_count}개")
    print("=" * 60)
    
    # 현재 player_stats 테이블 구조 확인
    print("\n📊 player_stats 테이블의 정복자 관련 컬럼:")
    print("-" * 60)
    
    try:
        columns_query = """
            SELECT COLUMN_NAME, COLUMN_TYPE, COLUMN_COMMENT
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME = 'player_stats'
            AND COLUMN_NAME LIKE 'conqueror_%'
            ORDER BY ORDINAL_POSITION
        """
        cursor.execute(columns_query)
        columns = cursor.fetchall()
        
        for col in columns:
            comment = f" -- {col['COLUMN_COMMENT']}" if col['COLUMN_COMMENT'] else ""
            print(f"  {col['COLUMN_NAME']}: {col['COLUMN_TYPE']}{comment}")
        
        # available_conqueror_points, total_conqueror_points_earned도 확인
        other_columns_query = """
            SELECT COLUMN_NAME, COLUMN_TYPE, COLUMN_COMMENT
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME = 'player_stats'
            AND (COLUMN_NAME = 'available_conqueror_points' 
                 OR COLUMN_NAME = 'total_conqueror_points_earned')
            ORDER BY ORDINAL_POSITION
        """
        cursor.execute(other_columns_query)
        other_cols = cursor.fetchall()
        
        for col in other_cols:
            comment = f" -- {col['COLUMN_COMMENT']}" if col['COLUMN_COMMENT'] else ""
            print(f"  {col['COLUMN_NAME']}: {col['COLUMN_TYPE']}{comment}")
            
    except Exception as e:
        print(f"  ⚠️ 컬럼 조회 실패: {e}")
    
    cursor.close()
    db.disconnect()
    print("-" * 60)


if __name__ == "__main__":
    add_conqueror_columns()
    print("\n✅ 마이그레이션이 완료되었습니다!")
    print("\n📝 다음 단계:")
    print("  1. 게임을 다시 실행하여 정상 작동 확인")
    print("  2. 정복자 메뉴에서 포인트 할당 테스트")
