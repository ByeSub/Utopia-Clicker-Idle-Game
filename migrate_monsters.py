# -*- coding: utf-8 -*-
"""
몬스터 테이블 마이그레이션 스크립트
"""
import mysql.connector
import os

def run_migration():
    """SQL 마이그레이션 실행"""
    try:
        # DB 연결
        connection = mysql.connector.connect(
            host='localhost',
            database='clicker_game',
            user='root',
            password='72004745Qkr!@!',
            charset='utf8mb4'
        )
        
        if connection.is_connected():
            print("✅ 데이터베이스 연결 성공")
            
            # SQL 파일 읽기
            sql_file = os.path.join('db', 'add_monster_tables.sql')
            with open(sql_file, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            # SQL 실행
            cursor = connection.cursor()
            
            # 각 명령어를 분리하여 실행
            commands = sql_content.split(';')
            for command in commands:
                command = command.strip()
                if command:
                    try:
                        cursor.execute(command)
                        print(f"✅ 실행 완료: {command[:50]}...")
                    except mysql.connector.Error as e:
                        print(f"⚠️ 경고: {e}")
            
            connection.commit()
            cursor.close()
            print("\n✅ 마이그레이션 완료!")
            
    except mysql.connector.Error as e:
        print(f"❌ 오류 발생: {e}")
    
    finally:
        if connection and connection.is_connected():
            connection.close()
            print("✅ 데이터베이스 연결 종료")

if __name__ == '__main__':
    print("=== 몬스터 테이블 마이그레이션 시작 ===\n")
    run_migration()
    print("\n=== 마이그레이션 종료 ===")
