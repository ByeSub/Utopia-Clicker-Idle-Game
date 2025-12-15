import mysql.connector
from mysql.connector import Error
import hashlib
import os
import socket

class Database:
    def __init__(self):
        # 환경 감지: 로컬이면 localhost, 아니면 scarecrow.pics
        if os.path.exists('database.py'):  # 개발 환경
            self.host = 'localhost'
        else:  # 배포 환경 (exe)
            self.host = 'scarecrow.pics'
        
        self.database = 'clicker_game'
        self.user = 'root'  # MySQL 사용자명으로 변경하세요
        self.password = '72004745Qkr!@!'  # MySQL 비밀번호로 변경하세요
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
    
    def fetch_all(self, query, params=None):
        """SELECT 쿼리 실행 후 모든 결과 반환"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            results = cursor.fetchall()
            cursor.close()
            return results
        except Error as e:
            print(f"fetch_all 오류: {e}")
            return []
    
    def hash_password(self, password):
        """비밀번호 해싱"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def register_user(self, username, password, nickname=""):
        """회원가입"""
        try:
            cursor = self.connection.cursor()
            hashed_pw = self.hash_password(password)
            
            # 사용자 생성
            cursor.execute(
                "INSERT INTO users (username, password, nickname) VALUES (%s, %s, %s)",
                (username, hashed_pw, nickname)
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
                "SELECT id, username, nickname FROM users WHERE username = %s AND password = %s",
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
    
    def update_gold(self, user_id, gold, diamond=None):
        """골드 및 다이아 업데이트"""
        try:
            cursor = self.connection.cursor()
            if diamond is not None:
                cursor.execute(
                    "UPDATE player_stats SET gold = %s, diamond = %s WHERE user_id = %s",
                    (gold, diamond, user_id)
                )
            else:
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
    
    def update_artifact_box_count(self, user_id, artifact_box_count):
        """유물상자 개수 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE player_stats SET artifact_box_open_count = %s WHERE user_id = %s",
                (artifact_box_count, user_id)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"유물상자 개수 업데이트 오류: {e}")
            return False
    
    def update_scarecrow(self, user_id, level, current_hp, max_hp, defeated_count, 
                        is_special=False, prefix='', ability='', value=0):
        """허수아비 정보 업데이트 (특수 허수아비 정보 포함)"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """UPDATE player_stats 
                SET scarecrow_level = %s, scarecrow_hp = %s, scarecrow_max_hp = %s, scarecrows_defeated = %s,
                    is_special_scarecrow = %s, scarecrow_prefix = %s, special_ability = %s, special_value = %s
                WHERE user_id = %s""",
                (level, current_hp, max_hp, defeated_count, is_special, prefix, ability, value, user_id)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"허수아비 업데이트 오류: {e}")
            return False
    
    def update_player_stats(self, user_id, hp, max_hp, mp, max_mp, attack, is_dead=False, revive_cost=1000, 
                           conqueror_hp=0, conqueror_mp=0, 
                           conqueror_strength=0, conqueror_thievery=0, conqueror_experience=0,
                           conqueror_regeneration=0, conqueror_luck=0, conqueror_credit=0,
                           conqueror_critical=0, conqueror_greed=0, conqueror_penetration=0,
                           conqueror_resistance=0,
                           available_conqueror_points=0, total_conqueror_points_earned=0,
                           original_max_hp=None, original_max_mp=None, original_attack=None):
        """플레이어 스탯 업데이트"""
        try:
            cursor = self.connection.cursor()
            
            # 원본 능력치 파라미터가 있으면 함께 업데이트
            if original_max_hp is not None and original_max_mp is not None and original_attack is not None:
                cursor.execute(
                    """UPDATE player_stats 
                    SET player_hp = %s, player_max_hp = %s, player_mp = %s, player_max_mp = %s, player_attack = %s,
                        is_dead = %s, revive_cost = %s,
                        original_max_hp = %s, original_max_mp = %s, original_attack = %s,
                        conqueror_hp = %s, conqueror_mp = %s, 
                        conqueror_strength = %s, conqueror_thievery = %s, conqueror_experience = %s,
                        conqueror_regeneration = %s, conqueror_luck = %s, conqueror_credit = %s,
                        conqueror_critical = %s, conqueror_greed = %s, conqueror_penetration = %s,
                        conqueror_resistance = %s,
                        available_conqueror_points = %s, total_conqueror_points_earned = %s
                    WHERE user_id = %s""",
                    (hp, max_hp, mp, max_mp, attack, is_dead, revive_cost,
                     original_max_hp, original_max_mp, original_attack,
                     conqueror_hp, conqueror_mp,
                     conqueror_strength, conqueror_thievery, conqueror_experience,
                     conqueror_regeneration, conqueror_luck, conqueror_credit,
                     conqueror_critical, conqueror_greed, conqueror_penetration,
                     conqueror_resistance,
                     available_conqueror_points, total_conqueror_points_earned, user_id)
                )
            else:
                cursor.execute(
                    """UPDATE player_stats 
                    SET player_hp = %s, player_max_hp = %s, player_mp = %s, player_max_mp = %s, player_attack = %s,
                        is_dead = %s, revive_cost = %s,
                        conqueror_hp = %s, conqueror_mp = %s, 
                        conqueror_strength = %s, conqueror_thievery = %s, conqueror_experience = %s,
                        conqueror_regeneration = %s, conqueror_luck = %s, conqueror_credit = %s,
                        conqueror_critical = %s, conqueror_greed = %s, conqueror_penetration = %s,
                        conqueror_resistance = %s,
                        available_conqueror_points = %s, total_conqueror_points_earned = %s
                    WHERE user_id = %s""",
                    (hp, max_hp, mp, max_mp, attack, is_dead, revive_cost,
                     conqueror_hp, conqueror_mp,
                     conqueror_strength, conqueror_thievery, conqueror_experience,
                     conqueror_regeneration, conqueror_luck, conqueror_credit,
                     conqueror_critical, conqueror_greed, conqueror_penetration,
                     conqueror_resistance,
                     available_conqueror_points, total_conqueror_points_earned, user_id)
                )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"플레이어 스탯 업데이트 오류: {e}")
            return False
    
    def add_equipment(self, user_id, slot_name, item_name, **stats):
        """장비 추가 - 가변 능력치 지원"""
        try:
            cursor = self.connection.cursor()
            
            # 기본 능력치 설정
            strength = stats.get('strength', 0)
            thievery = stats.get('thievery', 0)
            experience = stats.get('experience', 0)
            regeneration = stats.get('regeneration', 0)
            luck = stats.get('luck', 0.0)
            credit = stats.get('credit', 0)
            critical = stats.get('critical', 0)
            greed = stats.get('greed', 0)
            
            # 등급 정보 설정
            rarity_name = stats.get('rarity_name', 'uncommon')
            rarity_color = stats.get('rarity_color', (150, 150, 150))
            
            # 세트 키 설정 (세트 아이템인 경우)
            set_key = stats.get('set_key', None)
            
            cursor.execute(
                """INSERT INTO player_equipment 
                (user_id, slot_name, item_name, rarity_name, rarity_color_r, rarity_color_g, rarity_color_b,
                 strength, thievery, experience, regeneration, luck, credit, critical, greed, set_key, is_equipped) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)""",
                (user_id, slot_name, item_name, rarity_name, rarity_color[0], rarity_color[1], rarity_color[2],
                 strength, thievery, experience, regeneration, luck, credit, critical, greed, set_key)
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
            
            # 등급 색상 튜플로 변환
            for item in items:
                if 'rarity_color_r' in item:
                    item['rarity_color'] = (
                        item.get('rarity_color_r', 150),
                        item.get('rarity_color_g', 150),
                        item.get('rarity_color_b', 150)
                    )
            
            return items
        except Error as e:
            print(f"장비 조회 오류: {e}")
            return []
    
    def update_user_activity(self, user_id):
        """사용자 활동 시간 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                UPDATE users SET last_activity = NOW() WHERE id = %s
            """, (user_id,))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"활동 시간 업데이트 실패: {e}")
            return False
    
    def get_online_users_count(self):
        """온라인 유저 수 조회 (last_activity가 NULL이 아닌 유저)"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT COUNT(*) as count FROM users
                WHERE last_activity IS NOT NULL
            """)
            result = cursor.fetchone()
            cursor.close()
            return result[0] if result else 0
        except Error as e:
            print(f"온라인 유저 수 조회 실패: {e}")
            return 0
    
    def set_user_offline(self, user_id):
        """사용자를 오프라인 상태로 설정"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                UPDATE users SET last_activity = NULL WHERE id = %s
            """, (user_id,))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"오프라인 설정 실패: {e}")
            return False
    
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
    
    # 버프 관련 메서드
    def save_buff(self, user_id, buff_id, buff_name, buff_icon, expire_timestamp):
        """버프 저장 (중복 방지)"""
        try:
            cursor = self.connection.cursor()
            # 기존 버프가 있으면 업데이트, 없으면 삽입
            cursor.execute(
                """INSERT INTO player_buffs (user_id, buff_id, buff_name, buff_icon, expire_timestamp)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE 
                    buff_name = VALUES(buff_name),
                    buff_icon = VALUES(buff_icon),
                    expire_timestamp = VALUES(expire_timestamp)""",
                (user_id, buff_id, buff_name, buff_icon, expire_timestamp)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"버프 저장 오류: {e}")
            return False
    
    def load_buffs(self, user_id):
        """버프 로드 (만료되지 않은 것만)"""
        try:
            import time
            current_time = int(time.time())
            
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                """SELECT buff_id, buff_name, buff_icon, expire_timestamp
                FROM player_buffs
                WHERE user_id = %s AND expire_timestamp > %s
                ORDER BY expire_timestamp ASC""",
                (user_id, current_time)
            )
            buffs = cursor.fetchall()
            cursor.close()
            
            # 만료된 버프 삭제
            self.clean_expired_buffs(user_id)
            
            return buffs
        except Error as e:
            print(f"버프 로드 오류: {e}")
            return []
    
    def clean_expired_buffs(self, user_id):
        """만료된 버프 삭제"""
        try:
            import time
            current_time = int(time.time())
            
            cursor = self.connection.cursor()
            cursor.execute(
                "DELETE FROM player_buffs WHERE user_id = %s AND expire_timestamp <= %s",
                (user_id, current_time)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"버프 정리 오류: {e}")
            return False
    
    def remove_expired_buffs(self, user_id, current_time):
        """만료된 버프 삭제 (특정 시간 기준)"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "DELETE FROM player_buffs WHERE user_id = %s AND expire_timestamp <= %s",
                (user_id, int(current_time))
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"버프 제거 오류: {e}")
            return False
    
    def delete_all_buffs(self, user_id):
        """모든 버프 삭제"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("DELETE FROM player_buffs WHERE user_id = %s", (user_id,))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"버프 삭제 오류: {e}")
            return False
    
    def load_achievements(self, user_id):
        """업적 로드"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT achievement_id, completed, progress
                FROM player_achievements
                WHERE user_id = %s
            """, (user_id,))
            achievements = cursor.fetchall()
            cursor.close()
            return achievements
        except Error as e:
            print(f"업적 로드 오류: {e}")
            return []
    
    def save_achievement(self, user_id, achievement_id, progress, completed=False):
        """업적 저장"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO player_achievements (user_id, achievement_id, progress, completed, completed_at)
                VALUES (%s, %s, %s, %s, IF(%s, NOW(), NULL))
                ON DUPLICATE KEY UPDATE
                progress = VALUES(progress),
                completed = VALUES(completed),
                completed_at = IF(VALUES(completed) AND completed_at IS NULL, NOW(), completed_at)
            """, (user_id, achievement_id, progress, completed, completed))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"업적 저장 오류: {e}")
            return False
    
    def load_titles(self, user_id):
        """칭호 로드"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT title_id, unlocked, is_active
                FROM player_titles
                WHERE user_id = %s AND unlocked = TRUE
            """, (user_id,))
            titles = cursor.fetchall()
            cursor.close()
            return titles
        except Error as e:
            print(f"칭호 로드 오류: {e}")
            return []
    
    def unlock_title(self, user_id, title_id):
        """칭호 획득"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO player_titles (user_id, title_id, unlocked)
                VALUES (%s, %s, TRUE)
                ON DUPLICATE KEY UPDATE unlocked = TRUE
            """, (user_id, title_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"칭호 획득 오류: {e}")
            return False
    
    def set_active_title(self, user_id, title_id):
        """칭호 착용"""
        try:
            cursor = self.connection.cursor()
            # 기존 착용 해제
            cursor.execute("""
                UPDATE player_titles
                SET is_active = FALSE
                WHERE user_id = %s
            """, (user_id,))
            # 새 칭호 착용
            if title_id:
                cursor.execute("""
                    UPDATE player_titles
                    SET is_active = TRUE
                    WHERE user_id = %s AND title_id = %s
                """, (user_id, title_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"칭호 착용 오류: {e}")
            return False
    
    # ===== 게임 데이터 마스터 테이블 조회 =====
    
    def get_all_achievements(self):
        """모든 업적 정보 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, name, description, goal, goal_type,
                       reward_gold, reward_diamond, title_reward
                FROM achievements
                ORDER BY display_order
            """)
            achievements = cursor.fetchall()
            cursor.close()
            return achievements
        except Error as e:
            print(f"업적 마스터 조회 오류: {e}")
            return []
    
    def get_all_titles(self):
        """모든 칭호 정보 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, name, description, effect
                FROM titles
                ORDER BY display_order
            """)
            titles = cursor.fetchall()
            cursor.close()
            return titles
        except Error as e:
            print(f"칭호 마스터 조회 오류: {e}")
            return []
    
    def get_owned_titles(self, user_id):
        """플레이어가 보유한 칭호 목록 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT title_id
                FROM player_titles
                WHERE user_id = %s AND unlocked = TRUE
            """, (user_id,))
            titles = cursor.fetchall()
            cursor.close()
            return titles
        except Error as e:
            print(f"보유 칭호 조회 오류: {e}")
            return []
    
    def get_active_title(self, user_id):
        """플레이어의 활성 칭호 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT title_id
                FROM player_titles
                WHERE user_id = %s AND is_active = TRUE
                LIMIT 1
            """, (user_id,))
            title = cursor.fetchone()
            cursor.close()
            return title
        except Error as e:
            print(f"활성 칭호 조회 오류: {e}")
            return None
    
    def get_all_skills(self):
        """모든 스킬 정보 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, name, description, price, skill_type, icon
                FROM skills
                ORDER BY display_order
            """)
            skills = cursor.fetchall()
            cursor.close()
            return skills
        except Error as e:
            print(f"스킬 마스터 조회 오류: {e}")
            return []
    
    def get_all_items(self):
        """모든 아이템 정보 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, name, description, item_type, base_price,
                       heal_hp, heal_mp, max_stack, icon
                FROM items
            """)
            items = cursor.fetchall()
            cursor.close()
            return items
        except Error as e:
            print(f"아이템 마스터 조회 오류: {e}")
            return []
    
    # ===== 플레이어 스킬 관리 =====
    
    def load_player_skills(self, user_id):
        """플레이어 스킬 슬롯 로드"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT ps.slot_index, ps.skill_id, s.name, s.description, s.price, s.icon
                FROM player_skills ps
                JOIN skills s ON ps.skill_id = s.id
                WHERE ps.user_id = %s
                ORDER BY ps.slot_index
            """, (user_id,))
            skills = cursor.fetchall()
            cursor.close()
            return skills
        except Error as e:
            print(f"플레이어 스킬 로드 오류: {e}")
            return []
    
    def save_player_skill(self, user_id, slot_index, skill_id):
        """플레이어 스킬 저장 (최대 8개 슬롯)"""
        try:
            cursor = self.connection.cursor()
            if skill_id:
                # skills 테이블에 존재하는지 확인 (직업 패시브 스킬은 DB에 없음)
                cursor.execute("SELECT id FROM skills WHERE id = %s", (skill_id,))
                if cursor.fetchone():
                    cursor.execute("""
                        INSERT INTO player_skills (user_id, slot_index, skill_id)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE skill_id = VALUES(skill_id)
                    """, (user_id, slot_index, skill_id))
                else:
                    # DB에 없는 스킬(직업 패시브)은 저장하지 않음
                    print(f"스킬 '{skill_id}'는 DB에 없어 저장하지 않음 (직업 패시브)")
            else:
                # 슬롯 비우기
                cursor.execute("""
                    DELETE FROM player_skills
                    WHERE user_id = %s AND slot_index = %s
                """, (user_id, slot_index))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"플레이어 스킬 저장 오류: {e}")
            return False
    
    def save_owned_skills(self, user_id, skill_ids_json):
        """보유 스킬 목록 저장 (JSON 형식)"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                UPDATE player_stats
                SET owned_skills = %s
                WHERE user_id = %s
            """, (skill_ids_json, user_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"보유 스킬 저장 오류: {e}")
            return False
    
    def load_owned_skills(self, user_id):
        """보유 스킬 목록 로드"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT owned_skills
                FROM player_stats
                WHERE user_id = %s
            """, (user_id,))
            result = cursor.fetchone()
            cursor.close()
            return result[0] if result and result[0] else None
        except Error as e:
            print(f"보유 스킬 로드 오류: {e}")
            return None
    
    # ===== 플레이어 인벤토리 관리 =====
    
    def load_player_inventory(self, user_id):
        """플레이어 인벤토리 로드"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT pi.item_id, pi.count, pi.auto_use, pi.threshold,
                       i.name, i.heal_hp, i.heal_mp, i.icon
                FROM player_inventory pi
                JOIN items i ON pi.item_id = i.id
                WHERE pi.user_id = %s
            """, (user_id,))
            inventory = cursor.fetchall()
            cursor.close()
            return inventory
        except Error as e:
            print(f"인벤토리 로드 오류: {e}")
            return []
    
    def save_inventory_item(self, user_id, item_id, count, auto_use=False, threshold=0.5):
        """인벤토리 아이템 저장"""
        try:
            cursor = self.connection.cursor()
            
            # item_id가 items 테이블에 존재하는지 확인
            cursor.execute("SELECT id FROM items WHERE id = %s", (item_id,))
            if not cursor.fetchone():
                print(f"⚠️ 인벤토리 저장 실패: item_id '{item_id}'가 items 테이블에 없습니다.")
                cursor.close()
                return False
            
            if count > 0:
                cursor.execute("""
                    INSERT INTO player_inventory (user_id, item_id, count, auto_use, threshold)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                    count = VALUES(count),
                    auto_use = VALUES(auto_use),
                    threshold = VALUES(threshold)
                """, (user_id, item_id, count, auto_use, threshold))
            else:
                # 개수가 0이면 삭제
                cursor.execute("""
                    DELETE FROM player_inventory
                    WHERE user_id = %s AND item_id = %s
                """, (user_id, item_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"인벤토리 저장 오류: {e}")
            return False
    
    # ===== 장비 템플릿 관리 =====
    
    def get_equipment_templates(self, slot_name=None, rarity_name=None):
        """장비 템플릿 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            query = "SELECT * FROM equipment_templates WHERE 1=1"
            params = []
            
            if slot_name:
                query += " AND slot_name = %s"
                params.append(slot_name)
            if rarity_name:
                query += " AND rarity_name = %s"
                params.append(rarity_name)
            
            cursor.execute(query, params)
            templates = cursor.fetchall()
            cursor.close()
            return templates
        except Error as e:
            print(f"장비 템플릿 조회 오류: {e}")
            return []
    
    # ===== 강화 시스템 =====
    
    def get_enhancement_rate(self, level):
        """강화 성공률 정보 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM enhancement_rates WHERE level = %s", (level,))
            rate_info = cursor.fetchone()
            cursor.close()
            return rate_info
        except Error as e:
            print(f"강화 성공률 조회 오류: {e}")
            return None
    
    def update_equipment_enhancement(self, equipment_id, new_level):
        """장비 강화 레벨 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE player_equipment SET enhancement_level = %s WHERE id = %s",
                (new_level, equipment_id)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"장비 강화 레벨 업데이트 오류: {e}")
            self.connection.rollback()
            return False
    
    def log_enhancement_attempt(self, user_id, equipment_id, level, success, destroyed, materials):
        """강화 시도 기록"""
        try:
            cursor = self.connection.cursor()
            import json
            cursor.execute(
                """INSERT INTO enhancement_logs 
                   (user_id, equipment_id, enhancement_level, success, destroyed, materials_used)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (user_id, equipment_id, level, success, destroyed, json.dumps(materials))
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"강화 로그 기록 오류: {e}")
            self.connection.rollback()
            return False
    
    def delete_equipment(self, equipment_id):
        """장비 삭제 (강화 실패 시 파괴용)"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("DELETE FROM player_equipment WHERE id = %s", (equipment_id,))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"장비 삭제 오류: {e}")
            self.connection.rollback()
            return False
    
    def update_character_job(self, user_id, job_name, build_selection_json):
        """캐릭터 직업 및 빌드 선택 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """UPDATE player_stats 
                SET character_job = %s, build_selection = %s
                WHERE user_id = %s""",
                (job_name, build_selection_json, user_id)
            )
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"캐릭터 직업 업데이트 오류: {e}")
            return False
    
    # ===== 아이템 관리 =====
    
    def get_items_by_type(self, item_type):
        """타입별 아이템 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT * FROM items 
                WHERE item_type = %s
            """, (item_type,))
            items = cursor.fetchall()
            cursor.close()
            return items
        except Error as e:
            print(f"아이템 조회 오류: {e}")
            return []
    
    def get_item_by_id(self, item_id):
        """ID로 아이템 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT * FROM items 
                WHERE id = %s
            """, (item_id,))
            item = cursor.fetchone()
            cursor.close()
            return item
        except Error as e:
            print(f"아이템 조회 오류: {e}")
            return None
    
    def get_black_market_items(self, category=None):
        """암상인 상품 목록 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            if category:
                cursor.execute("""
                    SELECT * FROM black_market_items 
                    WHERE category = %s AND stock > 0
                    ORDER BY price DESC
                """, (category,))
            else:
                cursor.execute("""
                    SELECT * FROM black_market_items 
                    WHERE stock > 0
                    ORDER BY category, price DESC
                """)
            items = cursor.fetchall()
            cursor.close()
            return items
        except Error as e:
            print(f"암상인 상품 조회 오류: {e}")
            return []
    
    def update_black_market_stock(self, item_id, quantity_change):
        """암상인 상품 재고 업데이트"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                UPDATE black_market_items 
                SET stock = stock + %s 
                WHERE id = %s
            """, (quantity_change, item_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"재고 업데이트 오류: {e}")
            return False
    
    def save_mercenary_data(self, user_id, mercenary_data):
        """용병 데이터 저장"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                UPDATE player_stats 
                SET mercenary_data = %s 
                WHERE user_id = %s
            """, (mercenary_data, user_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"용병 데이터 저장 오류: {e}")
            return False
    
    def get_mercenary_data(self, user_id):
        """용병 데이터 로드"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT mercenary_data 
                FROM player_stats 
                WHERE user_id = %s
            """, (user_id,))
            result = cursor.fetchone()
            cursor.close()
            return result['mercenary_data'] if result else None
        except Error as e:
            print(f"용병 데이터 로드 오류: {e}")
            return None
    
    def save_first_purchase_pack_status(self, user_id, purchased):
        """첫구매 패키지 구매 상태 저장"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                UPDATE player_stats 
                SET first_purchase_pack_purchased = %s 
                WHERE user_id = %s
            """, (purchased, user_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"첫구매 패키지 상태 저장 오류: {e}")
            return False
    
    def get_first_purchase_pack_status(self, user_id):
        """첫구매 패키지 구매 상태 로드"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT first_purchase_pack_purchased 
                FROM player_stats 
                WHERE user_id = %s
            """, (user_id,))
            result = cursor.fetchone()
            cursor.close()
            return bool(result['first_purchase_pack_purchased']) if result else False
        except Error as e:
            print(f"첫구매 패키지 상태 로드 오류: {e}")
            return False
    
    def save_attendance(self, user_id, attendance_date):
        """출석체크 날짜 저장"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                UPDATE player_stats 
                SET last_attendance_date = %s 
                WHERE user_id = %s
            """, (attendance_date, user_id))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"출석 데이터 저장 오류: {e}")
            return False
    
    def get_last_attendance(self, user_id):
        """마지막 출석 날짜 로드"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT last_attendance_date 
                FROM player_stats 
                WHERE user_id = %s
            """, (user_id,))
            result = cursor.fetchone()
            cursor.close()
            if result and result['last_attendance_date']:
                # DATE 타입을 문자열로 변환
                attendance_date = result['last_attendance_date']
                if hasattr(attendance_date, 'strftime'):
                    return attendance_date.strftime('%Y-%m-%d')
                return str(attendance_date)
            return None
        except Error as e:
            print(f"출석 데이터 로드 오류: {e}")
            return None
    
    # ==================== 퀘스트 시스템 ====================
    
    def get_available_quests(self, user_id, quest_type=None):
        """사용자가 수락 가능한 퀘스트 목록 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            
            # 오늘 날짜
            today = "CURDATE()"
            
            query = """
                SELECT q.*, 
                       COALESCE(uq.status, 'available') as user_status,
                       COALESCE(uq.progress, 0) as progress
                FROM quests q
                LEFT JOIN user_quests uq ON q.id = uq.quest_id 
                    AND uq.user_id = %s
                    AND (
                        (q.quest_type IN ('sub', 'main') AND uq.status != 'completed')
                        OR (q.quest_type = 'daily' AND uq.reset_date = CURDATE())
                        OR (q.quest_type = 'weekly' AND YEARWEEK(uq.reset_date, 1) = YEARWEEK(CURDATE(), 1))
                    )
                WHERE q.required_level <= (SELECT level FROM users WHERE id = %s)
            """
            
            params = [user_id, user_id]
            
            if quest_type:
                query += " AND q.quest_type = %s"
                params.append(quest_type)
            
            query += " ORDER BY q.quest_type, q.required_level, q.id"
            
            cursor.execute(query, params)
            quests = cursor.fetchall()
            cursor.close()
            
            return quests
        except Error as e:
            print(f"퀘스트 조회 오류: {e}")
            return []
    
    def accept_quest(self, user_id, quest_id):
        """퀘스트 수락"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            
            # 퀘스트 타입 확인
            cursor.execute("SELECT quest_type FROM quests WHERE id = %s", (quest_id,))
            quest = cursor.fetchone()
            
            if not quest:
                cursor.close()
                return False, "존재하지 않는 퀘스트입니다"
            
            quest_type = quest['quest_type']
            
            # 리셋 날짜 설정
            if quest_type == 'daily':
                reset_date = "CURDATE()"
            elif quest_type == 'weekly':
                reset_date = "CURDATE()"
            else:  # sub, main
                reset_date = "NULL"
            
            # 이미 수락한 퀘스트인지 확인
            if quest_type in ('daily', 'weekly'):
                check_query = """
                    SELECT status FROM user_quests 
                    WHERE user_id = %s AND quest_id = %s 
                    AND reset_date = CURDATE()
                """
            else:
                check_query = """
                    SELECT status FROM user_quests 
                    WHERE user_id = %s AND quest_id = %s
                """
            
            cursor.execute(check_query, (user_id, quest_id))
            existing = cursor.fetchone()
            
            if existing:
                if existing['status'] in ('in_progress', 'completed'):
                    cursor.close()
                    return False, "이미 수락했거나 완료한 퀘스트입니다"
                else:
                    # abandoned 상태면 다시 진행 가능
                    cursor.execute("""
                        UPDATE user_quests 
                        SET status = 'in_progress', progress = 0, accepted_at = NOW()
                        WHERE user_id = %s AND quest_id = %s
                    """, (user_id, quest_id))
            else:
                # 새로 추가
                if quest_type in ('daily', 'weekly'):
                    cursor.execute("""
                        INSERT INTO user_quests (user_id, quest_id, status, progress, accepted_at, reset_date)
                        VALUES (%s, %s, 'in_progress', 0, NOW(), CURDATE())
                    """, (user_id, quest_id))
                else:
                    cursor.execute("""
                        INSERT INTO user_quests (user_id, quest_id, status, progress, accepted_at)
                        VALUES (%s, %s, 'in_progress', 0, NOW())
                    """, (user_id, quest_id))
            
            self.connection.commit()
            cursor.close()
            return True, "퀘스트를 수락했습니다"
        except Error as e:
            print(f"퀘스트 수락 오류: {e}")
            return False, str(e)
    
    def update_quest_progress(self, user_id, objective_type, target, count=1):
        """퀘스트 진행도 업데이트"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            
            # 진행 중인 퀘스트 중 조건에 맞는 것 찾기
            cursor.execute("""
                SELECT uq.id, uq.quest_id, uq.progress, q.objective_count, q.objective_target
                FROM user_quests uq
                JOIN quests q ON uq.quest_id = q.id
                WHERE uq.user_id = %s 
                AND uq.status = 'in_progress'
                AND q.objective_type = %s
                AND (q.objective_target = %s OR q.objective_target = 'any')
            """, (user_id, objective_type, target))
            
            quests = cursor.fetchall()
            
            for quest in quests:
                new_progress = min(quest['progress'] + count, quest['objective_count'])
                cursor.execute("""
                    UPDATE user_quests 
                    SET progress = %s
                    WHERE id = %s
                """, (new_progress, quest['id']))
            
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"퀘스트 진행도 업데이트 오류: {e}")
            return False
    
    def complete_quest(self, user_id, quest_id):
        """퀘스트 완료 및 보상 지급"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            
            # 퀘스트 정보 및 진행도 확인
            cursor.execute("""
                SELECT uq.progress, q.objective_count, q.reward_gold, q.reward_exp, q.reward_items
                FROM user_quests uq
                JOIN quests q ON uq.quest_id = q.id
                WHERE uq.user_id = %s AND uq.quest_id = %s AND uq.status = 'in_progress'
            """, (user_id, quest_id))
            
            quest_data = cursor.fetchone()
            
            if not quest_data:
                cursor.close()
                return False, "진행 중인 퀘스트가 아닙니다"
            
            if quest_data['progress'] < quest_data['objective_count']:
                cursor.close()
                return False, "퀘스트 목표를 달성하지 못했습니다"
            
            # 퀘스트 완료 처리
            cursor.execute("""
                UPDATE user_quests 
                SET status = 'completed', completed_at = NOW()
                WHERE user_id = %s AND quest_id = %s
            """, (user_id, quest_id))
            
            # 보상 지급
            reward_gold = quest_data['reward_gold'] or 0
            reward_exp = quest_data['reward_exp'] or 0
            
            cursor.execute("""
                UPDATE users 
                SET gold = gold + %s, experience = experience + %s
                WHERE id = %s
            """, (reward_gold, reward_exp, user_id))
            
            self.connection.commit()
            cursor.close()
            return True, f"퀘스트 완료! 골드 {reward_gold}, 경험치 {reward_exp} 획득"
        except Error as e:
            print(f"퀘스트 완료 오류: {e}")
            return False, str(e)
    
    def abandon_quest(self, user_id, quest_id):
        """퀘스트 포기"""
        try:
            cursor = self.connection.cursor()
            
            cursor.execute("""
                UPDATE user_quests 
                SET status = 'abandoned', progress = 0
                WHERE user_id = %s AND quest_id = %s AND status = 'in_progress'
            """, (user_id, quest_id))
            
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"퀘스트 포기 오류: {e}")
            return False
    
    def reset_daily_quests(self):
        """일일 퀘스트 자동 리셋 (00시 실행)"""
        try:
            cursor = self.connection.cursor()
            
            # 전날 완료하지 못한 일일 퀘스트 포기 처리
            cursor.execute("""
                UPDATE user_quests 
                SET status = 'abandoned'
                WHERE status = 'in_progress'
                AND reset_date < CURDATE()
                AND quest_id IN (SELECT id FROM quests WHERE quest_type = 'daily')
            """)
            
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"일일 퀘스트 리셋 오류: {e}")
            return False
    
    def get_user_quests(self, user_id, status=None):
        """사용자의 퀘스트 목록 조회 (상태별)"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            
            query = """
                SELECT q.*, uq.status, uq.progress, uq.accepted_at, uq.completed_at
                FROM user_quests uq
                JOIN quests q ON uq.quest_id = q.id
                WHERE uq.user_id = %s
            """
            
            params = [user_id]
            
            if status:
                query += " AND uq.status = %s"
                params.append(status)
            
            query += " ORDER BY q.quest_type, uq.accepted_at DESC"
            
            cursor.execute(query, params)
            quests = cursor.fetchall()
            cursor.close()
            
            return quests
        except Error as e:
            print(f"사용자 퀘스트 조회 오류: {e}")
            return []
    
    def get_set_bonuses(self, set_key, pieces_required):
        """세트 보너스 정보 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            query = """
                SELECT stat_bonuses, special_effect, bonus_description
                FROM equipment_set_bonuses
                WHERE set_key = %s AND pieces_required = %s
            """
            cursor.execute(query, (set_key, pieces_required))
            result = cursor.fetchone()
            cursor.close()
            
            if result and result['stat_bonuses']:
                import json
                # JSON 문자열을 딕셔너리로 변환
                return json.loads(result['stat_bonuses'])
            return {}
        except Error as e:
            print(f"세트 보너스 조회 오류: {e}")
            return {}
    
    def get_all_set_info(self):
        """모든 세트 정보 조회 (캐싱용)"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            query = """
                SELECT set_key, set_name
                FROM equipment_sets
            """
            cursor.execute(query)
            results = cursor.fetchall()
            cursor.close()
            return {row['set_name']: row['set_key'] for row in results}
        except Error as e:
            print(f"세트 정보 조회 오류: {e}")
            return {}
    
    def get_effect_config(self, effect_name):
        """
        효과 애니메이션 설정 조회
        
        Args:
            effect_name: 효과 이름 ('hit', 'critical' 등)
            
        Returns:
            dict: 효과 설정 또는 None
        """
        try:
            cursor = self.connection.cursor(dictionary=True)
            query = """
                SELECT id, name, description, file_path, frame_count,
                       grid_cols, grid_rows, scale_width, scale_height,
                       frame_speed, is_active
                FROM effect_animations
                WHERE name = %s AND is_active = TRUE
            """
            cursor.execute(query, (effect_name,))
            result = cursor.fetchone()
            cursor.close()
            return result
        except Error as e:
            print(f"효과 설정 조회 오류: {e}")
            return None
    
    def get_all_effects(self):
        """모든 활성화된 효과 목록 조회"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            query = """
                SELECT name, description, scale_width, scale_height
                FROM effect_animations
                WHERE is_active = TRUE
                ORDER BY name
            """
            cursor.execute(query)
            results = cursor.fetchall()
            cursor.close()
            return results
        except Error as e:
            print(f"효과 목록 조회 오류: {e}")
            return []
    
    def update_effect_config(self, effect_name, **kwargs):
        """
        효과 설정 업데이트
        
        Args:
            effect_name: 효과 이름
            **kwargs: 업데이트할 필드 (scale_width, scale_height, frame_speed 등)
            
        Returns:
            bool: 성공 여부
        """
        try:
            cursor = self.connection.cursor()
            
            # 업데이트할 필드 구성
            fields = []
            values = []
            for key, value in kwargs.items():
                if key in ['scale_width', 'scale_height', 'frame_speed', 'is_active']:
                    fields.append(f"{key} = %s")
                    values.append(value)
            
            if not fields:
                return False
            
            values.append(effect_name)
            query = f"UPDATE effect_animations SET {', '.join(fields)} WHERE name = %s"
            
            cursor.execute(query, tuple(values))
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"효과 설정 업데이트 오류: {e}")
            return False
