import pygame
import pygame_gui
import sys
import os
import time
from database import Database
from utils import get_resource_path

class LoginScreen:
    def __init__(self, width, height):
        # exe 실행 시 버전 정보 검증
        if getattr(sys, 'frozen', False):
            # 1단계: exe 파일에 버전 정보가 있는지 확인
            if not self.verify_exe_version_info():
                print("⚠️ 비공식 빌드 감지 - 프로그램 종료")
                import tkinter as tk
                from tkinter import messagebox
                root = tk.Tk()
                root.withdraw()
                messagebox.showerror(
                    "보안 오류",
                    "비공식 빌드가 감지되었습니다.\n\n"
                    "정식 버전을 다운로드하거나 관리자에게 문의하세요."
                )
                pygame.quit()
                sys.exit(1)
            
            # 2단계: 클라이언트 빌드 번호와 서버 빌드 번호 비교
            if not self.verify_build_version():
                print("⚠️ 버전 불일치 감지")
                import tkinter as tk
                from tkinter import messagebox
                root = tk.Tk()
                root.withdraw()
                
                # 업데이트 여부 확인
                result = messagebox.askyesno(
                    "버전 불일치",
                    "클라이언트 버전이 서버와 일치하지 않습니다.\n\n"
                    "업데이트를 진행하시겠습니까?",
                    icon='warning'
                )
                
                if result:  # 예 선택 - 업데이트 화면으로
                    self.show_update_screen = True
                else:  # 아니요 선택 - 종료
                    pygame.quit()
                    sys.exit(0)
        
        self.width = width
        self.height = height
        
        # 버전 불일치 시 업데이트 화면 표시 플래그
        self.show_update_screen = False
        
        # 나눔고딕 폰트 로드
        pygame.font.init()
        font_path = get_resource_path('fonts/NanumGothic.ttf')
        self.korean_font_large = pygame.font.Font(font_path, 32)
        self.korean_font_medium = pygame.font.Font(font_path, 20)
        self.korean_font_small = pygame.font.Font(font_path, 16)
        
        self.manager = pygame_gui.UIManager((width, height), 'theme.json')
        
        self.db = Database()
        self.db.connect()
        
        self.current_user = None
        self.message_text = ""
        self.is_register_mode = False  # False=로그인, True=회원가입
        
        # 커스텀 입력 필드 (한글 지원)
        self.custom_nickname_text = ""
        self.nickname_active = False
        
        # 아이디 저장 기능
        self.save_username = False
        self.saved_username_file = 'saved_username.txt'
        self.load_saved_username()
        
        # 배경 이미지 로드
        background_path = get_resource_path('images/background.png')
        self.background_image = pygame.image.load(background_path)
        # 화면 크기에 맞게 배경 이미지 스케일링
        self.background_image = pygame.transform.scale(self.background_image, (width, height))
        
        # 로그인 음악 재생
        self.play_login_music()
        
        # 손끝 애니메이션 이펙트 (흑마법사 마법)
        self.effect_x = 610
        self.effect_y = 690
        self.particles = []  # 파티클 리스트 [(x, y, vx, vy, life, size, color), ...]
        self.effect_timer = 0
        self.glow_alpha = 0
        self.glow_direction = 1
        self.lightning_timer = 0  # 번개 효과 타이머
        self.lightning_active = False
        self.ring_particles = []  # 확산되는 링 효과
        self.ring_timer = 0
        
        # UI 요소
        self.username_input = None
        self.password_input = None
        self.nickname_input = None
        self.login_button = None
        self.register_button = None
        self.switch_button = None
        self.back_button = None
        self.quit_button = None
        
        # UI 생성
        self.create_login_ui()
    
    def play_login_music(self):
        """로그인 화면 음악 재생"""
        try:
            login_music_path = get_resource_path('music/login.mp3')
            pygame.mixer.music.stop()  # 기존 음악 종료
            pygame.mixer.music.load(login_music_path)
            pygame.mixer.music.set_volume(0.3)
            pygame.mixer.music.play(-1)  # 무한 반복
            print("♫ 로그인 음악 재생")
        except Exception as e:
            print(f"⚠️ 로그인 음악을 찾을 수 없습니다: {e}")
    
    def clear_ui(self):
        """모든 UI 요소 제거"""
        if self.username_input:
            self.username_input.kill()
        if self.password_input:
            self.password_input.kill()
        if self.nickname_input:
            self.nickname_input.kill()
        if self.login_button:
            self.login_button.kill()
        if self.register_button:
            self.register_button.kill()
        if self.switch_button:
            self.switch_button.kill()
        if self.back_button:
            self.back_button.kill()
        if hasattr(self, 'quit_button') and self.quit_button:
            self.quit_button.kill()
    
    def create_login_ui(self):
        """로그인 UI 생성"""
        self.clear_ui()
        self.custom_username_text = ""
        self.custom_password_text = ""
        self.username_active = False
        self.password_active = False
        center_x = self.width // 2
        center_y = self.height // 2
        
        # 저장된 아이디 자동 입력
        if hasattr(self, 'saved_username_text') and self.saved_username_text:
            self.custom_username_text = self.saved_username_text
            self.save_username = True
        
        # 모든 입력 필드를 커스텀으로 처리
        self.username_input = None
        self.password_input = None
        
        # 로그인 버튼
        self.login_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((center_x - 100, center_y + 100), (200, 45)),
            text='LOGIN',
            manager=self.manager
        )
        
        # 회원가입 전환 버튼
        self.switch_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((center_x - 100, center_y + 158), (200, 40)),
            text='REGISTER',
            manager=self.manager
        )
        
        # 게임 종료 버튼
        self.quit_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((center_x - 100, center_y + 213), (200, 40)),
            text='EXIT GAME',
            manager=self.manager
        )
    
    def create_register_ui(self):
        """회원가입 UI 생성"""
        self.clear_ui()
        self.custom_username_text = ""
        self.custom_password_text = ""
        self.custom_nickname_text = ""
        self.username_active = False
        self.password_active = False
        self.nickname_active = False
        center_x = self.width // 2
        center_y = self.height // 2
        
        # 모든 입력 필드를 커스텀으로 처리
        self.username_input = None
        self.password_input = None
        self.nickname_input = None
        
        # 회원가입 버튼
        self.register_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((center_x - 100, center_y + 110), (200, 45)),
            text='SIGN UP',
            manager=self.manager
        )
        
        # 뒤로가기 버튼
        self.back_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((center_x - 100, center_y + 168), (200, 40)),
            text='BACK',
            manager=self.manager
        )
        
        # 게임 종료 버튼
        self.quit_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect((center_x - 100, center_y + 223), (200, 40)),
            text='EXIT GAME',
            manager=self.manager
        )
    
    def handle_event(self, event):
        """이벤트 처리"""
        # 로그인 화면에서 활성화된 필드 키보드 입력 처리
        if not self.is_register_mode and (self.username_active or self.password_active):
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_BACKSPACE:
                    if self.username_active:
                        self.custom_username_text = self.custom_username_text[:-1]
                    elif self.password_active:
                        self.custom_password_text = self.custom_password_text[:-1]
                    return
                elif event.key == pygame.K_RETURN or event.key == pygame.K_TAB:
                    return
            elif event.type == pygame.TEXTINPUT:
                if self.username_active and len(self.custom_username_text) < 20:
                    self.custom_username_text += event.text
                elif self.password_active and len(self.custom_password_text) < 30:
                    self.custom_password_text += event.text
                return
        
        # 탭 키로 입력 필드 이동 (pygame_gui에 전달하지 않음)
        if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            if not self.is_register_mode:
                # 로그인 화면: 아이디 <-> 비밀번호
                if self.username_active:
                    self.username_active = False
                    self.password_active = True
                elif self.password_active:
                    self.password_active = False
                    self.username_active = True
                else:
                    self.username_active = True
            else:
                # 회원가입 화면: 아이디 -> 비밀번호 -> 닉네임
                if self.username_active:
                    self.username_active = False
                    self.password_active = True
                elif self.password_active:
                    self.password_active = False
                    self.nickname_active = True
                elif self.nickname_active:
                    self.nickname_active = False
                    self.username_active = True
                else:
                    self.username_active = True
            return  # 탭 키는 pygame_gui에 전달하지 않음
        
        # 엔터 키로 로그인/회원가입
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            if not self.is_register_mode:
                self.handle_login()
            else:
                if self.nickname_active:
                    self.nickname_active = False
                else:
                    self.handle_register()
            return
        
        # 로그인 화면에서 입력 필드 및 체크박스 클릭 감지
        if not self.is_register_mode and event.type == pygame.MOUSEBUTTONDOWN:
            center_x = self.width // 2
            center_y = self.height // 2
            username_rect = pygame.Rect((center_x - 150, center_y - 70), (300, 40))
            password_rect = pygame.Rect((center_x - 150, center_y), (300, 40))
            checkbox_rect = pygame.Rect((center_x - 150, center_y + 55), (25, 25))
            
            if username_rect.collidepoint(event.pos):
                self.username_active = True
                self.password_active = False
            elif password_rect.collidepoint(event.pos):
                self.username_active = False
                self.password_active = True
            elif checkbox_rect.collidepoint(event.pos):
                self.save_username = not self.save_username
            else:
                self.username_active = False
                self.password_active = False
            # return 제거 - pygame_gui 버튼 이벤트 처리를 위해
        
        # 회원가입 화면 입력 필드 클릭 감지
        if self.is_register_mode and event.type == pygame.MOUSEBUTTONDOWN:
            center_x = self.width // 2
            center_y = self.height // 2
            username_rect = pygame.Rect((center_x - 150, center_y - 80), (300, 40))
            password_rect = pygame.Rect((center_x - 150, center_y - 10), (300, 40))
            nickname_rect = pygame.Rect((center_x - 150, center_y + 60), (300, 40))
            
            if username_rect.collidepoint(event.pos):
                self.username_active = True
                self.password_active = False
                self.nickname_active = False
            elif password_rect.collidepoint(event.pos):
                self.username_active = False
                self.password_active = True
                self.nickname_active = False
            elif nickname_rect.collidepoint(event.pos):
                self.username_active = False
                self.password_active = False
                self.nickname_active = True
            else:
                self.username_active = False
                self.password_active = False
                self.nickname_active = False
        
        # 회원가입 화면에서 활성화된 필드 키보드 입력 처리
        if self.is_register_mode and (self.username_active or self.password_active or self.nickname_active):
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_BACKSPACE:
                    if self.username_active:
                        self.custom_username_text = self.custom_username_text[:-1]
                    elif self.password_active:
                        self.custom_password_text = self.custom_password_text[:-1]
                    elif self.nickname_active:
                        self.custom_nickname_text = self.custom_nickname_text[:-1]
                    return
                elif event.key == pygame.K_RETURN or event.key == pygame.K_TAB:
                    return
            # TEXTINPUT 이벤트로 한글 입력 처리
            elif event.type == pygame.TEXTINPUT:
                if self.username_active and len(self.custom_username_text) < 20:
                    self.custom_username_text += event.text
                elif self.password_active and len(self.custom_password_text) < 30:
                    self.custom_password_text += event.text
                elif self.nickname_active and len(self.custom_nickname_text) < 20:
                    self.custom_nickname_text += event.text
                return
        
        # pygame_gui 이벤트 처리 (버튼 클릭 등)
        self.manager.process_events(event)
        
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.login_button:
                self.handle_login()
            elif event.ui_element == self.register_button:
                self.handle_register()
            elif event.ui_element == self.switch_button:
                self.is_register_mode = True
                self.message_text = ""
                self.create_register_ui()
            elif event.ui_element == self.back_button:
                self.is_register_mode = False
                self.message_text = ""
                self.create_login_ui()
            elif hasattr(self, 'quit_button') and event.ui_element == self.quit_button:
                # 게임 종료
                import sys
                pygame.quit()
                sys.exit()
    
    def handle_login(self):
        """로그인 처리"""
        username = self.custom_username_text.strip()
        password = self.custom_password_text.strip()
        
        if not username or not password:
            self.message_text = "사용자명과 비밀번호를 입력하세요."
            return
        
        # 클라이언트 버전 가져오기 (exe 실행 시)
        client_version = None
        if getattr(sys, 'frozen', False):
            client_version = self.get_client_version()
        
        success, user, error_msg = self.db.login_user(username, password, client_version)
        
        if success:
            self.current_user = user
            self.message_text = "로그인 성공!"
            
            # 아이디 저장 처리
            if self.save_username:
                self.save_username_to_file(username)
            else:
                self.delete_saved_username()
        else:
            if error_msg:
                self.message_text = error_msg
            else:
                self.message_text = "로그인 실패! 사용자명 또는 비밀번호를 확인하세요."
    
    def handle_register(self):
        """회원가입 처리"""
        username = self.custom_username_text.strip()
        password = self.custom_password_text.strip()
        nickname = self.custom_nickname_text.strip()
        
        if not username or not password or not nickname:
            self.message_text = "모든 항목을 입력하세요."
            return
        
        if len(username) < 3:
            self.message_text = "아이디는 3자 이상이어야 합니다."
            return
        
        if len(password) < 4:
            self.message_text = "비밀번호는 4자 이상이어야 합니다."
            return
        
        if len(nickname) < 2:
            self.message_text = "닉네임은 2자 이상이어야 합니다."
            return
        
        # 닉네임 금지어 검사
        if not self.validate_nickname(nickname):
            return
            return
        
        success, message = self.db.register_user(username, password, nickname)
        self.message_text = message
        
        if success:
            self.message_text = "회원가입 성공! 로그인하세요."
            self.is_register_mode = False
            self.create_login_ui()
    
    def update(self, time_delta):
        """업데이트"""
        self.manager.update(time_delta)
        
        # 손끝 애니메이션 업데이트
        import random
        
        # 파티클 생성 (0.02초마다 - 더 빠르게)
        self.effect_timer += time_delta
        if self.effect_timer >= 0.02:
            self.effect_timer = 0
            # 폭발적인 파티클 생성 (5개씩)
            for _ in range(5):
                angle = random.uniform(0, 6.28)
                speed = random.uniform(50, 150)  # 더 빠른 속도
                vx = speed * random.uniform(-1.5, 1.5)
                vy = speed * random.uniform(-3, -0.3)  # 더 강하게 위로
                life = random.uniform(0.8, 2.5)
                size = random.randint(4, 10)  # 더 큰 파티클
                # 보라색 공허 파티클
                color = random.choice([
                    (138, 43, 226),   # 진한 보라
                    (148, 0, 211),    # 진보라
                    (186, 85, 211),   # 미디엄 보라
                    (75, 0, 130),     # 인디고
                    (230, 230, 250),  # 라벤더
                    (255, 0, 255),    # 마젠타
                ])
                self.particles.append([self.effect_x, self.effect_y, vx, vy, life, size, color])
        
        # 번개 효과 (0.3초마다 발동)
        self.lightning_timer += time_delta
        if self.lightning_timer >= 0.3:
            self.lightning_timer = 0
            self.lightning_active = random.random() < 0.7  # 70% 확률로 번개
        
        # 링 효과 (0.4초마다)
        self.ring_timer += time_delta
        if self.ring_timer >= 0.4:
            self.ring_timer = 0
            # 확산되는 링 파티클
            for angle in range(0, 360, 15):  # 24방향
                rad = angle * 3.14159 / 180
                speed = random.uniform(80, 120)
                vx = speed * (angle / 180 - 1)
                vy = speed * random.uniform(-1, 1)
                life = 1.5
                size = random.randint(3, 6)
                color = random.choice([(138, 43, 226), (186, 85, 211), (255, 0, 255)])
                self.ring_particles.append([self.effect_x, self.effect_y, vx, vy, life, size, color])
        
        # 파티클 업데이트
        for particle in self.particles[:]:
            particle[0] += particle[2] * time_delta
            particle[1] += particle[3] * time_delta
            particle[4] -= time_delta
            if particle[4] <= 0:
                self.particles.remove(particle)
        
        # 링 파티클 업데이트
        for particle in self.ring_particles[:]:
            particle[0] += particle[2] * time_delta
            particle[1] += particle[3] * time_delta
            particle[4] -= time_delta
            if particle[4] <= 0:
                self.ring_particles.remove(particle)
        
        # 글로우 효과 (펄스)
        self.glow_alpha += self.glow_direction * 200 * time_delta
        if self.glow_alpha >= 255:
            self.glow_alpha = 255
            self.glow_direction = -1
        elif self.glow_alpha <= 100:
            self.glow_alpha = 100
            self.glow_direction = 1
    
    def draw(self, screen):
        """화면 그리기"""
        # 배경 이미지 그리기
        screen.blit(self.background_image, (0, 0))
        
        # 손끝 애니메이션 이펙트 그리기
        # 1. 글로우 효과 (보라색 공허 빛 - 더 크고 강렬하게)
        glow_surface = pygame.Surface((200, 200), pygame.SRCALPHA)
        # 외부 확산 공허 빛
        glow_color = (138, 43, 226, int(self.glow_alpha * 0.5))
        pygame.draw.circle(glow_surface, glow_color, (100, 100), 90)
        # 중간 층
        pygame.draw.circle(glow_surface, (148, 0, 211, int(self.glow_alpha * 0.7)), (100, 100), 65)
        # 내부 강렬한 빛
        pygame.draw.circle(glow_surface, (186, 85, 211, int(self.glow_alpha * 0.9)), (100, 100), 45)
        # 중심 폭발적인 빛
        pygame.draw.circle(glow_surface, (255, 0, 255, int(self.glow_alpha)), (100, 100), 25)
        screen.blit(glow_surface, (self.effect_x - 100, self.effect_y - 100))
        
        # 1.5. 번개 효과
        if self.lightning_active:
            import random
            lightning_surface = pygame.Surface((150, 150), pygame.SRCALPHA)
            # 번개 가지 3개
            for _ in range(3):
                angle = random.uniform(0, 6.28)
                length = random.randint(50, 100)
                end_x = 75 + int(length * (angle / 3.14))
                end_y = 75 + int(length * random.uniform(-1, 1))
                pygame.draw.line(lightning_surface, (230, 230, 250, 200), (75, 75), (end_x, end_y), 3)
                pygame.draw.line(lightning_surface, (255, 255, 255, 255), (75, 75), (end_x, end_y), 1)
            screen.blit(lightning_surface, (self.effect_x - 75, self.effect_y - 75))
        
        # 2. 파티클 효과
        for particle in self.particles:
            x, y, vx, vy, life, size, color = particle
            alpha = int(255 * (life / 2.5))
            particle_surface = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            particle_color = (*color, alpha)
            pygame.draw.circle(particle_surface, particle_color, (size, size), size)
            # 글로우 효과 추가
            if size > 5:
                pygame.draw.circle(particle_surface, (*color, alpha // 2), (size, size), size + 2)
            screen.blit(particle_surface, (int(x - size), int(y - size)))
        
        # 3. 링 파티클 효과
        for particle in self.ring_particles:
            x, y, vx, vy, life, size, color = particle
            alpha = int(255 * (life / 1.5))
            particle_surface = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            particle_color = (*color, alpha)
            pygame.draw.circle(particle_surface, particle_color, (size, size), size)
            screen.blit(particle_surface, (int(x - size), int(y - size)))
        
        center_x = self.width // 2
        center_y = self.height // 2
        
        if self.is_register_mode:
            # 회원가입 화면 타이틀
            title_text = self.korean_font_large.render('회원가입', True, (255, 255, 255))
            title_rect = title_text.get_rect(center=(center_x, center_y - 160))
            screen.blit(title_text, title_rect)
            
            # 안내 문구
            guide_text = self.korean_font_small.render('게임에 오신 것을 환영합니다!', True, (180, 180, 180))
            guide_rect = guide_text.get_rect(center=(center_x, center_y - 125))
            screen.blit(guide_text, guide_rect)
            
            # 아이디 입력 필드
            username_label = self.korean_font_small.render('아이디 (3자 이상)', True, (200, 200, 200))
            screen.blit(username_label, (center_x - 150, center_y - 105))
            
            username_rect = pygame.Rect((center_x - 150, center_y - 80), (300, 40))
            border_color = (138, 43, 226) if self.username_active else (80, 80, 90)
            pygame.draw.rect(screen, (30, 30, 40), username_rect)
            pygame.draw.rect(screen, border_color, username_rect, 2)
            
            if self.custom_username_text:
                username_surface = self.korean_font_medium.render(self.custom_username_text, True, (255, 255, 255))
                screen.blit(username_surface, (center_x - 140, center_y - 72))
            else:
                placeholder = self.korean_font_small.render('영문, 숫자 조합', True, (100, 100, 100))
                screen.blit(placeholder, (center_x - 140, center_y - 70))
            
            if self.username_active:
                cursor_x = center_x - 140 + self.korean_font_medium.size(self.custom_username_text)[0]
                if int(time.time() * 2) % 2 == 0:
                    pygame.draw.line(screen, (138, 43, 226), (cursor_x, center_y - 72), (cursor_x, center_y - 48), 2)
            
            # 비밀번호 입력 필드
            password_label = self.korean_font_small.render('비밀번호 (4자 이상)', True, (200, 200, 200))
            screen.blit(password_label, (center_x - 150, center_y - 35))
            
            password_rect = pygame.Rect((center_x - 150, center_y - 10), (300, 40))
            border_color = (138, 43, 226) if self.password_active else (80, 80, 90)
            pygame.draw.rect(screen, (30, 30, 40), password_rect)
            pygame.draw.rect(screen, border_color, password_rect, 2)
            
            if self.custom_password_text:
                masked_password = '●' * len(self.custom_password_text)
                password_surface = self.korean_font_medium.render(masked_password, True, (255, 200, 255))
                screen.blit(password_surface, (center_x - 140, center_y - 2))
            else:
                placeholder = self.korean_font_small.render('안전한 비밀번호를 입력하세요', True, (100, 100, 100))
                screen.blit(placeholder, (center_x - 140, center_y))
            
            if self.password_active:
                cursor_x = center_x - 140 + self.korean_font_medium.size('●' * len(self.custom_password_text))[0]
                if int(time.time() * 2) % 2 == 0:
                    pygame.draw.line(screen, (138, 43, 226), (cursor_x, center_y - 2), (cursor_x, center_y + 22), 2)
            
            # 닉네임 입력 필드
            nickname_label = self.korean_font_small.render('닉네임 (2자 이상, 게임 내 표시)', True, (200, 200, 200))
            screen.blit(nickname_label, (center_x - 150, center_y + 35))
            
            nickname_rect = pygame.Rect((center_x - 150, center_y + 60), (300, 40))
            border_color = (138, 43, 226) if self.nickname_active else (80, 80, 90)
            pygame.draw.rect(screen, (30, 30, 40), nickname_rect)
            pygame.draw.rect(screen, border_color, nickname_rect, 2)
            
            if self.custom_nickname_text:
                nickname_surface = self.korean_font_medium.render(self.custom_nickname_text, True, (255, 255, 255))
                screen.blit(nickname_surface, (center_x - 140, center_y + 68))
            else:
                placeholder = self.korean_font_small.render('한글, 영문, 숫자 사용 가능', True, (100, 100, 100))
                screen.blit(placeholder, (center_x - 140, center_y + 70))
            
            if self.nickname_active:
                cursor_x = center_x - 140 + self.korean_font_medium.size(self.custom_nickname_text)[0]
                if int(time.time() * 2) % 2 == 0:
                    pygame.draw.line(screen, (138, 43, 226), (cursor_x, center_y + 68), (cursor_x, center_y + 92), 2)
            
            # 메시지 표시 (에러/성공 메시지) - 버튼 위에 표시
            if self.message_text:
                # 메시지 색상 결정 (성공=초록, 실패=빨강)
                if '성공' in self.message_text:
                    msg_color = (100, 255, 100)
                else:
                    msg_color = (255, 100, 100)
                message_surface = self.korean_font_small.render(self.message_text, True, msg_color)
                message_rect = message_surface.get_rect(center=(center_x, center_y + 95))
                # 메시지 배경
                bg_rect = pygame.Rect(message_rect.x - 10, message_rect.y - 5, message_rect.width + 20, message_rect.height + 10)
                pygame.draw.rect(screen, (20, 20, 30, 200), bg_rect)
                pygame.draw.rect(screen, msg_color, bg_rect, 1)
                screen.blit(message_surface, message_rect)
            
            # 회원가입 버튼 한글 텍스트 오버레이
            signup_text = self.korean_font_medium.render('가입하기', True, (255, 255, 255))
            signup_rect = signup_text.get_rect(center=(center_x, center_y + 122))
            screen.blit(signup_text, signup_rect)
            
            back_text = self.korean_font_medium.render('뒤로가기', True, (255, 255, 255))
            back_rect = back_text.get_rect(center=(center_x, center_y + 180))
            screen.blit(back_text, back_rect)
            
            quit_text = self.korean_font_medium.render('게임 종료', True, (255, 255, 255))
            quit_rect = quit_text.get_rect(center=(center_x, center_y + 235))
            screen.blit(quit_text, quit_rect)
        else:
            # 로그인 화면 타이틀
            title_text = self.korean_font_large.render('허수아비 온라인', True, (138, 43, 226))
            title_rect = title_text.get_rect(center=(center_x, center_y - 160))
            screen.blit(title_text, title_rect)
            
            # 환영 문구
            welcome_text = self.korean_font_small.render('다시 오신 것을 환영합니다!', True, (180, 180, 180))
            welcome_rect = welcome_text.get_rect(center=(center_x, center_y - 125))
            screen.blit(welcome_text, welcome_rect)
            
            # 아이디 입력 필드
            username_label = self.korean_font_small.render('아이디', True, (200, 200, 200))
            screen.blit(username_label, (center_x - 150, center_y - 95))
            
            username_rect = pygame.Rect((center_x - 150, center_y - 70), (300, 40))
            border_color = (138, 43, 226) if self.username_active else (80, 80, 90)
            pygame.draw.rect(screen, (30, 30, 40), username_rect)
            pygame.draw.rect(screen, border_color, username_rect, 2)
            
            if self.custom_username_text:
                username_surface = self.korean_font_medium.render(self.custom_username_text, True, (255, 255, 255))
                screen.blit(username_surface, (center_x - 140, center_y - 62))
            else:
                placeholder = self.korean_font_small.render('아이디를 입력하세요', True, (100, 100, 100))
                screen.blit(placeholder, (center_x - 140, center_y - 60))
            
            if self.username_active:
                cursor_x = center_x - 140 + self.korean_font_medium.size(self.custom_username_text)[0]
                if int(time.time() * 2) % 2 == 0:
                    pygame.draw.line(screen, (138, 43, 226), (cursor_x, center_y - 62), (cursor_x, center_y - 38), 2)
            
            # 비밀번호 입력 필드
            password_label = self.korean_font_small.render('비밀번호', True, (200, 200, 200))
            screen.blit(password_label, (center_x - 150, center_y - 25))
            
            password_rect = pygame.Rect((center_x - 150, center_y), (300, 40))
            border_color = (138, 43, 226) if self.password_active else (80, 80, 90)
            pygame.draw.rect(screen, (30, 30, 40), password_rect)
            pygame.draw.rect(screen, border_color, password_rect, 2)
            
            if self.custom_password_text:
                masked_password = '●' * len(self.custom_password_text)
                password_surface = self.korean_font_medium.render(masked_password, True, (255, 200, 255))
                screen.blit(password_surface, (center_x - 140, center_y + 8))
            else:
                placeholder = self.korean_font_small.render('비밀번호를 입력하세요', True, (100, 100, 100))
                screen.blit(placeholder, (center_x - 140, center_y + 10))
            
            if self.password_active:
                cursor_x = center_x - 140 + self.korean_font_medium.size('●' * len(self.custom_password_text))[0]
                if int(time.time() * 2) % 2 == 0:
                    pygame.draw.line(screen, (138, 43, 226), (cursor_x, center_y + 8), (cursor_x, center_y + 32), 2)
            
            # 아이디 저장 체크박스 (더 세련되게)
            checkbox_rect = pygame.Rect((center_x - 150, center_y + 55), (25, 25))
            checkbox_color = (138, 43, 226) if self.save_username else (80, 80, 90)
            pygame.draw.rect(screen, (30, 30, 40), checkbox_rect)
            pygame.draw.rect(screen, checkbox_color, checkbox_rect, 2)
            
            if self.save_username:
                # 체크 표시 (보라색)
                pygame.draw.line(screen, (138, 43, 226), 
                                (checkbox_rect.left + 5, checkbox_rect.centery),
                                (checkbox_rect.centerx, checkbox_rect.bottom - 6), 3)
                pygame.draw.line(screen, (138, 43, 226),
                                (checkbox_rect.centerx, checkbox_rect.bottom - 6),
                                (checkbox_rect.right - 5, checkbox_rect.top + 5), 3)
            
            # 체크박스 라벨
            save_label = self.korean_font_small.render('아이디 저장', True, (200, 200, 200))
            screen.blit(save_label, (center_x - 118, center_y + 58))
            
            # 메시지 표시 (에러/성공 메시지) - 버튼 위에 표시
            if self.message_text:
                if '성공' in self.message_text:
                    msg_color = (100, 255, 100)
                else:
                    msg_color = (255, 100, 100)
                message_surface = self.korean_font_small.render(self.message_text, True, msg_color)
                message_rect = message_surface.get_rect(center=(center_x, center_y + 90))
                # 메시지 배경
                bg_rect = pygame.Rect(message_rect.x - 10, message_rect.y - 5, message_rect.width + 20, message_rect.height + 10)
                pygame.draw.rect(screen, (20, 20, 30, 200), bg_rect)
                pygame.draw.rect(screen, msg_color, bg_rect, 1)
                screen.blit(message_surface, message_rect)
            
            # 로그인 버튼 한글 텍스트 오버레이
            login_text = self.korean_font_medium.render('로그인', True, (255, 255, 255))
            login_rect = login_text.get_rect(center=(center_x, center_y + 112))
            screen.blit(login_text, login_rect)
            
            register_text = self.korean_font_medium.render('회원가입', True, (255, 255, 255))
            register_rect = register_text.get_rect(center=(center_x, center_y + 170))
            screen.blit(register_text, register_rect)
            
            quit_text = self.korean_font_medium.render('게임 종료', True, (255, 255, 255))
            quit_rect = quit_text.get_rect(center=(center_x, center_y + 225))
            screen.blit(quit_text, quit_rect)
        
        self.manager.draw_ui(screen)
    
    def is_logged_in(self):
        """로그인 상태 확인"""
        return self.current_user is not None
    
    def get_user(self):
        """현재 사용자 정보 반환"""
        return self.current_user
    
    def should_show_update(self):
        """업데이트 화면 표시 여부 반환"""
        return self.show_update_screen
    
    def validate_nickname(self, nickname):
        """닉네임 유효성 검사 (금지어 필터링)"""
        nickname_lower = nickname.lower()
        
        # GM 사칭 관련 금지어
        gm_words = ['gm', 'GM', 'Gm', 'gM', '운영자', '관리자', '마스터', 'master', 'admin', 'administrator', 
                    '어드민', '매니저', 'manager', 'staff', '스탭', '스태프']
        
        # 욕설 및 음담패설
        bad_words = ['시발', '씨발', '좆', '개새', '병신', '븅신', '니애미', '니엄마', '애미', '엄마', 
                     '좃', '지랄', '쓰레기', '쓰렉', '새끼', '색히', '섹스', '섹', '야동', '야한',
                     'sex', 'fuck', 'shit', 'bitch', '쉬발', '시팔', '씨팔', '개소리', '개년',
                     '창녀', '매춘', '성교', '강간', '씹', '보지', '자지', '고추', '보빨', '보짓',
                     '젖', '가슴', '섹파', '원나잇', '존나', '존만', 'ㅅㅂ', 'ㅆㅂ', 'ㅂㅅ']
        
        # 정치인 이름
        politicians = ['윤석열', '이재명', '김건희', '문재인', '박근혜', '이명박', '노무현', '김대중',
                      '한동훈', '추경호', '나경원', '심상정', '안철수', '홍준표', '유승민']
        
        # GM 사칭 검사
        for word in gm_words:
            if word in nickname or word in nickname_lower:
                self.message_text = "GM 관련 단어는 사용할 수 없습니다."
                return False
        
        # 욕설/음담패설 검사
        for word in bad_words:
            if word in nickname_lower:
                self.message_text = "부적절한 단어가 포함되어 있습니다."
                return False
        
        # 정치인 이름 검사
        for politician in politicians:
            if politician in nickname:
                self.message_text = "정치인 이름은 사용할 수 없습니다."
                return False
        
        return True
    
    def load_saved_username(self):
        """저장된 아이디 불러오기"""
        try:
            if os.path.exists(self.saved_username_file):
                with open(self.saved_username_file, 'r', encoding='utf-8') as f:
                    self.saved_username_text = f.read().strip()
                    if self.saved_username_text:
                        self.save_username = True
            else:
                self.saved_username_text = ""
        except:
            self.saved_username_text = ""
    
    def save_username_to_file(self, username):
        """아이디를 파일에 저장"""
        try:
            with open(self.saved_username_file, 'w', encoding='utf-8') as f:
                f.write(username)
        except Exception as e:
            print(f"아이디 저장 실패: {e}")
    
    def delete_saved_username(self):
        """저장된 아이디 삭제"""
        try:
            if os.path.exists(self.saved_username_file):
                os.remove(self.saved_username_file)
        except Exception as e:
            print(f"아이디 삭제 실패: {e}")
    
    def verify_exe_version_info(self):
        """
        exe 파일에 제품 버전 및 파일 버전이 임베드되어 있는지 확인
        
        Returns:
            bool: 버전 정보가 있으면 True, 없으면 False
        """
        try:
            import ctypes
            from ctypes import wintypes
            
            exe_path = sys.executable
            
            # GetFileVersionInfoSize - 버전 정보 크기 확인
            size = ctypes.windll.version.GetFileVersionInfoSizeW(exe_path, None)
            if size == 0:
                print("⚠️ exe에 버전 정보 없음 (비공식 빌드)")
                return False
            
            # 버전 정보 읽기
            res = ctypes.create_string_buffer(size)
            ctypes.windll.version.GetFileVersionInfoW(exe_path, None, size, res)
            
            pointer = ctypes.c_void_p()
            length = wintypes.UINT()
            
            # ProductVersion 확인
            has_product_version = False
            if ctypes.windll.version.VerQueryValueW(
                res, 
                "\\StringFileInfo\\040904B0\\ProductVersion",
                ctypes.byref(pointer),
                ctypes.byref(length)
            ):
                product_version = ctypes.wstring_at(pointer)
                if product_version and len(product_version.split('.')) >= 3:
                    print(f"✅ 제품 버전: {product_version}")
                    has_product_version = True
            
            # FileVersion 확인
            has_file_version = False
            if ctypes.windll.version.VerQueryValueW(
                res, 
                "\\StringFileInfo\\040904B0\\FileVersion",
                ctypes.byref(pointer),
                ctypes.byref(length)
            ):
                file_version = ctypes.wstring_at(pointer)
                if file_version and len(file_version.split('.')) >= 3:
                    print(f"✅ 파일 버전: {file_version}")
                    has_file_version = True
            
            # 둘 다 있어야 통과
            if has_product_version and has_file_version:
                return True
            else:
                print("⚠️ 제품 버전 또는 파일 버전 누락")
                return False
                
        except Exception as e:
            print(f"버전 정보 확인 오류: {e}")
            import traceback
            traceback.print_exc()
            # 오류 시 차단 (보안 강화)
            return False
    
    def get_client_version(self):
        """
        클라이언트 exe 파일의 제품 버전 가져오기
        
        Returns:
            str: 버전 문자열 (예: '1.1.78') 또는 None
        """
        try:
            import ctypes
            from ctypes import wintypes
            
            exe_path = sys.executable
            
            size = ctypes.windll.version.GetFileVersionInfoSizeW(exe_path, None)
            if size == 0:
                return None
            
            res = ctypes.create_string_buffer(size)
            ctypes.windll.version.GetFileVersionInfoW(exe_path, None, size, res)
            
            pointer = ctypes.c_void_p()
            length = wintypes.UINT()
            
            if ctypes.windll.version.VerQueryValueW(
                res, 
                "\\StringFileInfo\\040904B0\\ProductVersion",
                ctypes.byref(pointer),
                ctypes.byref(length)
            ):
                product_version = ctypes.wstring_at(pointer)
                return product_version
            
            return None
        except Exception as e:
            print(f"클라이언트 버전 확인 오류: {e}")
            return None
    
    def verify_build_version(self):
        """
        클라이언트 빌드 번호와 서버 빌드 번호 비교
        
        Returns:
            bool: 버전이 일치하면 True, 불일치하면 False
        """
        try:
            import json
            import requests
            
            # 로컬 version.json 읽기
            exe_dir = os.path.dirname(sys.executable)
            local_version_file = os.path.join(exe_dir, 'version.json')
            
            if not os.path.exists(local_version_file):
                print("⚠️ 로컬 version.json 없음")
                return False
            
            with open(local_version_file, 'r', encoding='utf-8') as f:
                local_data = json.load(f)
                local_version = local_data.get('version', '0.0.0')
            
            # 서버 버전 확인
            update_url = local_data.get('update_url', 'http://scarecrow.pics/updates/')
            server_version_url = update_url + 'version.json'
            
            response = requests.get(server_version_url, timeout=5)
            if response.status_code == 200:
                server_data = response.json()
                server_version = server_data.get('version', '0.0.0')
                
                print(f"버전 비교: 클라이언트={local_version}, 서버={server_version}")
                
                if local_version == server_version:
                    print("✅ 버전 일치")
                    return True
                else:
                    print(f"⚠️ 버전 불일치! 반드시 업데이트 필요")
                    return False
            else:
                print(f"⚠️ 서버 버전 확인 실패: {response.status_code} - 차단")
                # 서버 응답 실패도 차단 (빡빡한 정책)
                return False
                
        except Exception as e:
            print(f"⚠️ 빌드 버전 확인 오류: {e}")
            import traceback
            traceback.print_exc()
            # 어떤 오류든 차단 (최대한 빡빡하게)
            return False
    
    def cleanup(self):
        """정리"""
        pass
