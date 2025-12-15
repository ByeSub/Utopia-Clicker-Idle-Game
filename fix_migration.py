"""
캐릭터 ID 마이그레이션 완료 - user_id는 유지
"""

import mysql.connector
from mysql.connector import Error

def fix_migration():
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
            
            print("마이그레이션 수정 시작...\n")
            
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            
            tables_config = [
                ('player_inventory', ['character_id', 'item_id']),
                ('player_equipment', ['character_id', 'equipment_slot']),
                ('player_owned_skills', ['character_id', 'skill_id']),
                ('player_skill_cooldowns', ['character_id', 'skill_id']),
                ('player_skill_counters', ['character_id', 'skill_id']),
                ('player_buffs', None),
                ('player_active_effects', None),
                ('player_achievements', ['character_id', 'achievement_id']),
                ('player_titles', ['character_id', 'title_id'])
            ]
            
            for table_name, pk_columns in tables_config:
                print(f"\n처리 중: {table_name}")
                
                # 1. character_id 값 채우기 (NULL인 경우)
                try:
                    query = f"""
                    UPDATE {table_name} t
                    JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c 
                    ON t.user_id = c.user_id 
                    SET t.character_id = c.fid 
                    WHERE t.character_id IS NULL
                    """
                    cursor.execute(query)
                    rows = cursor.rowcount
                    connection.commit()
                    if rows > 0:
                        print(f"  ✅ {rows}개 행의 character_id 업데이트")
                    else:
                        print(f"  ✓ character_id 이미 설정됨")
                except Error as e:
                    print(f"  ❌ character_id 업데이트 오류: {e}")
                    connection.rollback()
                    continue
                
                # 2. PRIMARY KEY 변경 (필요한 경우만)
                if pk_columns:
                    # 현재 PRIMARY KEY 확인
                    cursor.execute(f"""
                        SELECT COLUMN_NAME 
                        FROM information_schema.KEY_COLUMN_USAGE 
                        WHERE TABLE_SCHEMA = 'clicker_game' 
                        AND TABLE_NAME = '{table_name}' 
                        AND CONSTRAINT_NAME = 'PRIMARY'
                        ORDER BY ORDINAL_POSITION
                    """)
                    current_pk = [row[0] for row in cursor.fetchall()]
                    
                    if current_pk != pk_columns:
                        try:
                            # id 컬럼 AUTO_INCREMENT 제거 (해당 테이블만)
                            if table_name in ['player_equipment', 'player_owned_skills', 
                                             'player_skill_cooldowns', 'player_skill_counters', 'player_titles']:
                                try:
                                    cursor.execute(f"ALTER TABLE {table_name} MODIFY id INT NOT NULL")
                                except Error as e:
                                    print(f"  ⚠️ id 수정 건너뜀: {e}")
                            
                            # PRIMARY KEY 변경
                            cursor.execute(f"ALTER TABLE {table_name} DROP PRIMARY KEY")
                            pk_def = ', '.join(pk_columns)
                            cursor.execute(f"ALTER TABLE {table_name} ADD PRIMARY KEY ({pk_def})")
                            connection.commit()
                            print(f"  ✅ PRIMARY KEY 변경: {pk_def}")
                        except Error as e:
                            if e.errno == 1091:
                                try:
                                    pk_def = ', '.join(pk_columns)
                                    cursor.execute(f"ALTER TABLE {table_name} ADD PRIMARY KEY ({pk_def})")
                                    connection.commit()
                                    print(f"  ✅ PRIMARY KEY 추가: {pk_def}")
                                except Error as e2:
                                    print(f"  ❌ PRIMARY KEY 추가 오류: {e2}")
                                    connection.rollback()
                            else:
                                print(f"  ❌ PRIMARY KEY 변경 오류: {e}")
                                connection.rollback()
                    else:
                        print(f"  ✓ PRIMARY KEY 이미 올바름: {', '.join(current_pk)}")
                
                # 3. character_id NOT NULL 설정
                try:
                    cursor.execute(f"ALTER TABLE {table_name} MODIFY character_id INT NOT NULL")
                    connection.commit()
                    print(f"  ✅ character_id NOT NULL 설정")
                except Error as e:
                    if "not null" in str(e).lower():
                        print(f"  ✓ character_id 이미 NOT NULL")
                    else:
                        print(f"  ⚠️ character_id NOT NULL 설정 실패: {e}")
            
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            
            cursor.close()
            connection.close()
            print("\n✅ 마이그레이션 완료!")
            
    except Error as e:
        print(f"❌ 오류: {e}")
        return False
    
    return True

if __name__ == "__main__":
    fix_migration()
