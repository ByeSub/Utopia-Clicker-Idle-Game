import hashlib

class ChatSystem:
    def __init__(self, game):
        self.game = game
        self.db = game.db
        self.user = game.user
        
        self.chat_messages = []  # [(username, message, id, color), ...]
        self.chat_scroll_offset = 0
        self.max_chat_messages = 100
        self.chat_timer = 0
        self.chat_interval = 5.0
        self.chat_input = ''
        self.chat_input_active = False
        self.known_online_users = set()
        self.login_logged = False  # 로그인 메시지 표시 여부
        
        # 초기화
        self.load_chat_messages()
        self.send_login_system_message()
    
    def get_user_color(self, username):
        """유저 이름 기반 색상 생성"""
        if username == '시스템':
            return (180, 180, 180)
        
        hash_value = int(hashlib.md5(username.encode()).hexdigest(), 16)
        return (
            150 + (hash_value % 106),
            150 + ((hash_value >> 8) % 106),
            150 + ((hash_value >> 16) % 106)
        )
    
    def add_chat_message(self, username, message, color=None):
        """채팅 메시지 추가"""
        if color is None:
            color = self.get_user_color(username)
        
        # ID는 로컬 메시지의 경우 -1
        self.chat_messages.append((username, message, -1, color))
        
        # 최대 개수 초과 시 오래된 메시지 제거
        if len(self.chat_messages) > self.max_chat_messages:
            self.chat_messages.pop(0)
        
        # 스크롤을 맨 아래로 (최신 메시지 표시)
        self.chat_scroll_offset = 0
    
    def load_chat_messages(self):
        """DB에서 최근 채팅 메시지 로드"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT username, message, id
                FROM chat_messages
                ORDER BY id DESC
                LIMIT 50
            """)
            messages = cursor.fetchall()
            cursor.close()
            
            messages.reverse()
            
            for msg in messages:
                color = self.get_user_color(msg['username'])
                self.chat_messages.append((msg['username'], msg['message'], msg['id'], color))
            
            # 스크롤을 맨 아래로 (최신 메시지 표시)
            self.chat_scroll_offset = 0
        except Exception as e:
            print(f"채팅 메시지 로드 실패: {e}")
    
    def refresh_chat_messages(self):
        """DB에서 새로운 채팅 메시지만 가져오기"""
        try:
            last_id = 0
            if self.chat_messages:
                last_id = max(msg[2] for msg in self.chat_messages if msg[2] > 0)
            
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT username, message, id
                FROM chat_messages
                WHERE id > %s
                ORDER BY id ASC
            """, (last_id,))
            new_messages = cursor.fetchall()
            cursor.close()
            
            for msg in new_messages:
                color = self.get_user_color(msg['username'])
                if not any(m[1] == msg['message'] and m[2] == msg['id'] for m in self.chat_messages):
                    self.chat_messages.append((msg['username'], msg['message'], msg['id'], color))
                    # 새 메시지가 추가되면 스크롤을 맨 아래로
                    self.chat_scroll_offset = 0
            
            # 온라인 유저 체크
            self.check_online_users()
        except Exception as e:
            print(f"채팅 새로고침 실패: {e}")
    
    def check_online_users(self):
        """온라인 유저 변화 감지"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT u.id, u.nickname, u.username
                FROM users u
                WHERE u.last_activity >= DATE_SUB(NOW(), INTERVAL 10 SECOND)
                AND u.id != %s
            """, (self.user['id'],))
            current_online = cursor.fetchall()
            cursor.close()
            
            current_online_ids = {user['id'] for user in current_online}
            
            for user in current_online:
                if user['id'] not in self.known_online_users:
                    nickname = user.get('nickname', user.get('username', '플레이어'))
                    self.game.add_system_log(f"{nickname} 님이 접속했습니다.")
            
            self.known_online_users = current_online_ids
            
        except Exception as e:
            print(f"온라인 유저 체크 실패: {e}")
    
    def send_login_system_message(self):
        """로그인 시스템 메시지 발송 (세션당 1번만)"""
        try:
            if not self.login_logged:
                nickname = self.user.get('nickname', self.user.get('username', '플레이어'))
                self.game.add_system_log(f"{nickname} 님이 접속했습니다.")
                self.login_logged = True
                # 자신을 known_online_users에 추가하여 중복 방지
                self.known_online_users.add(self.user['id'])
        except Exception as e:
            print(f"로그인 메시지 발송 실패: {e}")
    
    def send_chat_message(self):
        """채팅 메시지 전송"""
        if not self.chat_input.strip():
            return
        
        message = self.chat_input.strip()
        nickname = self.user.get('nickname', self.user.get('username', '플레이어'))
        color = self.get_user_color(nickname)
        
        try:
            cursor = self.db.connection.cursor()
            cursor.execute("""
                INSERT INTO chat_messages (user_id, username, message)
                VALUES (%s, %s, %s)
            """, (self.user['id'], nickname, message))
            self.db.connection.commit()
            cursor.close()
            
            self.add_chat_message(nickname, message, color)
        except Exception as e:
            print(f"채팅 전송 실패: {e}")
        
        self.chat_input = ''
