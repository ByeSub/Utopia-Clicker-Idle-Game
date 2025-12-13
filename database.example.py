import mysql.connector
from mysql.connector import Error
import hashlib

class Database:
    def __init__(self):
        # ⚠️ 실제 사용 시 본인의 MySQL 정보로 변경하세요!
        self.host = 'localhost'
        self.database = 'clicker_game'
        self.user = 'YOUR_MYSQL_USERNAME'  # 여기에 MySQL 사용자명 입력
        self.password = 'YOUR_MYSQL_PASSWORD'  # 여기에 MySQL 비밀번호 입력
        self.connection = None
    
    def connect(self):
        """데이터베이스 연결"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                database=self.database,
                user=self.user,
                password=self.password,
                charset='utf8mb4'
            )
            if self.connection.is_connected():
                return True
        except Error as e:
            print(f"데이터베이스 연결 오류: {e}")
            return False
    
    def disconnect(self):
        """데이터베이스 연결 해제"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
    
    def hash_password(self, password):
        """비밀번호 해싱"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def register_user(self, username, password):
        """회원가입"""
        try:
            cursor = self.connection.cursor()
            hashed_pw = self.hash_password(password)
            
            # 사용자 생성
            cursor.execute(
                "INSERT INTO users (username, password) VALUES (%s, %s)",
                (username, hashed_pw)
            )
            user_id = cursor.lastrowid
            
            # 플레이어 스탯 초기화
            cursor.execute(
                "INSERT INTO player_stats (user_id) VALUES (%s)",
                (user_id,)
            )
            
            self.connection.commit()
            cursor.close()
            return True, "회원가입 성공!"
        except mysql.connector.IntegrityError:
            return False, "이미 존재하는 사용자명입니다."
        except Error as e:
            return False, f"회원가입 오류: {e}"
    
    def login_user(self, username, password):
        """로그인"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            hashed_pw = self.hash_password(password)
            
            cursor.execute(
                "SELECT id, username FROM users WHERE username = %s AND password = %s",
                (username, hashed_pw)
            )
            user = cursor.fetchone()
            cursor.close()
            
            if user:
                return True, user
            else:
                return False, None
        except Error as e:
            print(f"로그인 오류: {e}")
            return False, None
    
    def get_player_stats(self, user_id):
        """플레이어 스탯 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT * FROM player_stats WHERE user_id = %s",
                (user_id,)
            )
            stats = cursor.fetchone()
            cursor.close()
            return stats
        except Error as e:
            print(f"스탯 조회 오류: {e}")
            return None
    
    def update_gold(self, user_id, gold):
        """골드 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE player_stats SET gold = %s WHERE user_id = %s",
                (gold, user_id)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"골드 업데이트 오류: {e}")
            return False
    
    def update_clicks(self, user_id, clicks):
        """클릭 수 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE player_stats SET total_clicks = %s WHERE user_id = %s",
                (clicks, user_id)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"클릭 업데이트 오류: {e}")
            return False
    
    def update_box_price(self, user_id, box_count, next_price):
        """상자 가격 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE player_stats SET box_open_count = %s, next_box_price = %s WHERE user_id = %s",
                (box_count, next_price, user_id)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"상자 가격 업데이트 오류: {e}")
            return False
    
    def update_scarecrow(self, user_id, level, current_hp, max_hp, defeated_count):
        """허수아비 정보 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """UPDATE player_stats 
                SET scarecrow_level = %s, scarecrow_hp = %s, scarecrow_max_hp = %s, scarecrows_defeated = %s 
                WHERE user_id = %s""",
                (level, current_hp, max_hp, defeated_count, user_id)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"허수아비 업데이트 오류: {e}")
            return False
    
    def update_player_stats(self, user_id, hp, max_hp, mp, max_mp, attack):
        """플레이어 스탯 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """UPDATE player_stats 
                SET player_hp = %s, player_max_hp = %s, player_mp = %s, player_max_mp = %s, player_attack = %s 
                WHERE user_id = %s""",
                (hp, max_hp, mp, max_mp, attack, user_id)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"플레이어 스탯 업데이트 오류: {e}")
            return False
    
    def add_equipment(self, user_id, slot_name, item_name, strength, luck, experience):
        """장비 추가"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """INSERT INTO player_equipment 
                (user_id, slot_name, item_name, strength, luck, experience, is_equipped) 
                VALUES (%s, %s, %s, %s, %s, %s, FALSE)""",
                (user_id, slot_name, item_name, strength, luck, experience)
            )
            self.connection.commit()
            equipment_id = cursor.lastrowid
            cursor.close()
            return equipment_id
        except Error as e:
            print(f"장비 추가 오류: {e}")
            return None
    
    def equip_item(self, user_id, equipment_id, slot_name):
        """장비 착용"""
        try:
            cursor = self.connection.cursor()
            
            # 해당 슬롯의 기존 장착 장비 해제
            cursor.execute(
                "UPDATE player_equipment SET is_equipped = FALSE WHERE user_id = %s AND slot_name = %s",
                (user_id, slot_name)
            )
            
            # 새 장비 착용
            cursor.execute(
                "UPDATE player_equipment SET is_equipped = TRUE WHERE id = %s",
                (equipment_id,)
            )
            
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"장비 착용 오류: {e}")
            return False
    
    def delete_equipment(self, equipment_id):
        """장비 삭제"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "DELETE FROM player_equipment WHERE id = %s",
                (equipment_id,)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"장비 삭제 오류: {e}")
            return False
    
    def get_equipped_items(self, user_id):
        """착용 중인 장비 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                """SELECT * FROM player_equipment 
                WHERE user_id = %s AND is_equipped = TRUE""",
                (user_id,)
            )
            items = cursor.fetchall()
            cursor.close()
            return items
        except Error as e:
            print(f"장비 조회 오류: {e}")
            return []
    
    def add_chat_message(self, user_id, username, message):
        """채팅 메시지 추가"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "INSERT INTO chat_messages (user_id, username, message) VALUES (%s, %s, %s)",
                (user_id, username, message)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"채팅 추가 오류: {e}")
            return False
    
    def get_recent_chats(self, limit=50):
        """최근 채팅 메시지 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT username, message, created_at FROM chat_messages ORDER BY created_at DESC LIMIT %s",
                (limit,)
            )
            messages = cursor.fetchall()
            cursor.close()
            return list(reversed(messages))  # 오래된 것부터 표시
        except Error as e:
            print(f"채팅 조회 오류: {e}")
            return []
