"""
마이그레이션 완료 스크립트
이미 character_id가 추가된 테이블들을 완료 처리
"""

import mysql.connector
from mysql.connector import Error

def complete_migration():
    try:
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
            
            print("마이그레이션 완료 처리 시작...\n")
            
            # Foreign key 체크 비활성화
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            
            tables_to_migrate = [
                ('player_inventory', ['character_id', 'item_id']),
                ('player_equipment', ['character_id', 'equipment_slot']),
                ('player_owned_skills', ['character_id', 'skill_id']),
                ('player_skill_cooldowns', ['character_id', 'skill_id']),
                ('player_skill_counters', ['character_id', 'skill_id']),
                ('player_buffs', None),  # No PK change
                ('player_active_effects', None),  # No PK change
                ('player_achievements', ['character_id', 'achievement_id']),
                ('player_titles', ['character_id', 'title_id'])
            ]
            
            for table_name, pk_columns in tables_to_migrate:
                print(f"\n처리 중: {table_name}")
                
                # 1. character_id 컬럼이 없으면 추가
                try:
                    cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN character_id INT NULL")
                    print(f"  ✅ character_id 컬럼 추가됨")
                except Error as e:
                    if e.errno == 1060:
                        print(f"  ✓ character_id 이미 존재")
                    else:
                        print(f"  ❌ 오류: {e}")
                        continue
                
                # 2. character_id 값 업데이트 (NULL인 경우만)
                try:
                    query = f"""
                    UPDATE {table_name} t
                    JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c 
                    ON t.user_id = c.user_id 
                    SET t.character_id = c.fid 
                    WHERE t.character_id IS NULL
                    """
                    cursor.execute(query)
                    rows_affected = cursor.rowcount
                    connection.commit()
                    print(f"  ✅ {rows_affected}개 행의 character_id 업데이트됨")
                except Error as e:
                    print(f"  ❌ character_id 업데이트 오류: {e}")
                    connection.rollback()
                    continue
                
                # 3. PRIMARY KEY 변경 (pk_columns가 있는 경우만)
                if pk_columns:
                    try:
                        # id 컬럼을 AUTO_INCREMENT에서 일반 INT로 변경 (player_equipment, player_owned_skills 등)
                        if table_name in ['player_equipment', 'player_owned_skills', 'player_skill_cooldowns', 
                                         'player_skill_counters', 'player_titles']:
                            try:
                                cursor.execute(f"ALTER TABLE {table_name} MODIFY id INT NOT NULL")
                                print(f"  ✅ id 컬럼 AUTO_INCREMENT 제거됨")
                            except Error as e:
                                print(f"  ⚠️ id 컬럼 수정 건너뜀: {e}")
                        
                        # 기존 PRIMARY KEY 삭제
                        cursor.execute(f"ALTER TABLE {table_name} DROP PRIMARY KEY")
                        print(f"  ✅ 기존 PRIMARY KEY 삭제됨")
                        
                        # 새 PRIMARY KEY 추가
                        pk_def = ', '.join(pk_columns)
                        cursor.execute(f"ALTER TABLE {table_name} ADD PRIMARY KEY ({pk_def})")
                        print(f"  ✅ 새 PRIMARY KEY ({pk_def}) 추가됨")
                        
                        connection.commit()
                    except Error as e:
                        if e.errno == 1091:  # Can't DROP; no PK exists
                            print(f"  ⚠️ PRIMARY KEY 없음, 추가만 시도")
                            try:
                                pk_def = ', '.join(pk_columns)
                                cursor.execute(f"ALTER TABLE {table_name} ADD PRIMARY KEY ({pk_def})")
                                connection.commit()
                                print(f"  ✅ PRIMARY KEY ({pk_def}) 추가됨")
                            except Error as e2:
                                print(f"  ❌ PRIMARY KEY 추가 오류: {e2}")
                                connection.rollback()
                        else:
                            print(f"  ❌ PRIMARY KEY 변경 오류: {e}")
                            connection.rollback()
                            continue
                
                # 4. user_id 컬럼 삭제
                try:
                    cursor.execute(f"ALTER TABLE {table_name} DROP COLUMN user_id")
                    connection.commit()
                    print(f"  ✅ user_id 컬럼 삭제됨")
                except Error as e:
                    if e.errno == 1091:  # Can't DROP; doesn't exist
                        print(f"  ✓ user_id 이미 삭제됨")
                    else:
                        print(f"  ❌ user_id 삭제 오류: {e}")
                        connection.rollback()
            
            # Foreign key 체크 재활성화
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            
            cursor.close()
            connection.close()
            print("\n✅ 마이그레이션 완료!")
            
    except Error as e:
        print(f"❌ 마이그레이션 실패: {e}")
        return False
    
    return True

if __name__ == "__main__":
    complete_migration()
