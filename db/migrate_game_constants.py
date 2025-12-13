"""
게임 상수 데이터를 DB로 마이그레이션하는 스크립트
기존 하드코딩된 값들을 데이터베이스에 삽입합니다.
"""
import sys
import os

# 상위 디렉토리의 database 모듈을 임포트하기 위해 경로 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import Database


def migrate_game_constants():
    """게임 상수 테이블 생성 및 데이터 마이그레이션"""
    
    db = Database()
    if not db.connect():
        print("❌ 데이터베이스 연결 실패")
        return False
    
    print("=" * 60)
    print("게임 상수 DB 마이그레이션 시작")
    print("=" * 60)
    
    # SQL 파일 읽기
    sql_file_path = os.path.join(os.path.dirname(__file__), 'game_constants.sql')
    
    try:
        with open(sql_file_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # SQL 문을 세미콜론으로 분리하여 실행
        sql_statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
        
        success_count = 0
        error_count = 0
        cursor = db.connection.cursor()
        
        for i, statement in enumerate(sql_statements, 1):
            try:
                # 주석만 있는 줄은 건너뛰기
                if statement.startswith('--') or not statement:
                    continue
                
                cursor.execute(statement)
                db.connection.commit()
                success_count += 1
                
                # 진행 상황 표시
                if 'CREATE TABLE' in statement:
                    table_name = statement.split('CREATE TABLE')[1].split('(')[0].strip().split()[0]
                    print(f"✅ 테이블 생성: {table_name}")
                elif 'INSERT INTO' in statement:
                    table_name = statement.split('INSERT INTO')[1].split('(')[0].strip().split()[0]
                    print(f"✅ 데이터 삽입: {table_name}")
                
            except Exception as e:
                error_count += 1
                print(f"⚠️ SQL 실행 실패 (문장 {i}): {e}")
                print(f"   문장: {statement[:100]}...")
        
        cursor.close()
        
        print("\n" + "=" * 60)
        print(f"마이그레이션 완료: 성공 {success_count}개, 실패 {error_count}개")
        print("=" * 60)
        
        # 데이터 확인
        verify_migration(db)
        db.disconnect()
        
    except FileNotFoundError:
        print(f"❌ SQL 파일을 찾을 수 없습니다: {sql_file_path}")
        return False
    except Exception as e:
        print(f"❌ 마이그레이션 실패: {e}")
        return False
    
    return True


def verify_migration(db):
    """마이그레이션 결과 확인"""
    print("\n📊 데이터 확인:")
    print("-" * 60)
    
    cursor = db.connection.cursor(dictionary=True)
    
    # 빌드 타입 개수 확인
    try:
        cursor.execute("SELECT COUNT(*) as count FROM build_types")
        builds = cursor.fetchone()
        print(f"  빌드 타입: {builds['count']}개")
    except Exception as e:
        print(f"  ⚠️ 빌드 타입 테이블을 확인할 수 없습니다: {e}")
    
    # 빌드 조합 개수 확인
    try:
        cursor.execute("SELECT COUNT(*) as count FROM build_combinations")
        combinations = cursor.fetchone()
        print(f"  빌드 조합: {combinations['count']}개")
    except Exception as e:
        print(f"  ⚠️ 빌드 조합 테이블을 확인할 수 없습니다: {e}")
    
    # 패시브 스킬 개수 확인
    try:
        cursor.execute("SELECT COUNT(*) as count FROM job_passive_skills")
        passive_skills = cursor.fetchone()
        print(f"  패시브 스킬: {passive_skills['count']}개")
    except Exception as e:
        print(f"  ⚠️ 패시브 스킬 테이블을 확인할 수 없습니다: {e}")
    
    # 조롱 메시지 개수 확인
    try:
        cursor.execute("SELECT COUNT(*) as count FROM taunt_messages")
        taunts = cursor.fetchone()
        print(f"  조롱 메시지: {taunts['count']}개")
    except Exception as e:
        print(f"  ⚠️ 조롱 메시지 테이블을 확인할 수 없습니다: {e}")
    
    # 게임 설정 개수 확인
    try:
        cursor.execute("SELECT COUNT(*) as count FROM game_settings")
        settings = cursor.fetchone()
        print(f"  게임 설정: {settings['count']}개")
    except Exception as e:
        print(f"  ⚠️ 게임 설정 테이블을 확인할 수 없습니다: {e}")
    
    cursor.close()
    print("-" * 60)


def rollback_migration(db):
    """마이그레이션 롤백 (테이블 삭제)"""
    print("\n⚠️ 마이그레이션 롤백 중...")
    
    if not db.connect():
        print("❌ 데이터베이스 연결 실패")
        return
    
    cursor = db.connection.cursor()
    
    tables = [
        'game_settings',
        'taunt_messages',
        'job_passive_skills',
        'build_combinations',
        'build_types'
    ]
    
    for table in tables:
        try:
            cursor.execute(f"DROP TABLE IF EXISTS {table}")
            db.connection.commit()
            print(f"  ✅ 테이블 삭제: {table}")
        except Exception as e:
            print(f"  ⚠️ 테이블 삭제 실패: {table} - {e}")
    
    cursor.close()
    db.disconnect()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='게임 상수 DB 마이그레이션')
    parser.add_argument('--rollback', action='store_true', help='마이그레이션 롤백 (테이블 삭제)')
    args = parser.parse_args()
    
    if args.rollback:
        db = Database()
        rollback_migration(db)
        print("\n✅ 롤백 완료")
    else:
        success = migrate_game_constants()
        if success:
            print("\n✅ 모든 작업이 완료되었습니다!")
            print("\n📝 다음 단계:")
            print("  1. game_screen.py가 새로운 GameDataLoader를 사용하는지 확인")
            print("  2. 게임을 실행하여 정상 작동 확인")
            print("  3. 필요시 DB에서 직접 설정값 수정 가능")
        else:
            print("\n❌ 마이그레이션 실패. 로그를 확인하세요.")
            sys.exit(1)
