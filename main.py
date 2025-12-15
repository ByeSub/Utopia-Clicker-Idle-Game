import pygame
import sys
import pygame_gui
import json
import os
import io

# Windows 콘솔 UTF-8 인코딩 설정 (가장 먼저 실행)
if sys.platform == 'win32':
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleOutputCP(65001)  # UTF-8
        kernel32.SetConsoleCP(65001)  # UTF-8
    except:
        pass

# 환경 변수 설정
os.environ['PYTHONIOENCODING'] = 'utf-8'

# 표준 출력/에러를 UTF-8로 강제 설정
try:
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    if sys.stderr.encoding != 'utf-8':
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
except:
    pass

# 새로운 패키지 구조의 임포트
from screens import LoadingScreen, LoginScreen, UpdateScreen, CharacterSelectionScreen
from screens.settings_screen import SettingsScreen
from game_screen import GameScreen  # 아직 리팩토링 진행 중
from database import Database
from config.constants import *
from utils import get_resource_path

class Game:
    def __init__(self):
        # 시작 시 .new 파일 확인 및 교체
        if getattr(sys, 'frozen', False):
            self.check_and_apply_update()
        
        # 버전 검증 (exe 실행 시만)
        if getattr(sys, 'frozen', False):
            if not self.verify_version():
                print("버전 불일치 감지. 최신 버전을 다운로드하세요.")
                import tkinter as tk
                from tkinter import messagebox
                root = tk.Tk()
                root.withdraw()
                messagebox.showerror(
                    "버전 오류",
                    "게임 파일의 버전이 서버와 일치하지 않습니다.\n\n"
                    "최신 버전을 다운로드하거나 게임을 재설치하세요."
                )
                sys.exit(1)
        
        # DPI 인식 설정 (Windows 고해상도 디스플레이 지원)
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except:
            pass
        
        pygame.init()
        
        # 화면 설정 (창 모드, 해상도 자동 선택)
        display_info = pygame.display.Info()
        screen_width = display_info.current_w
        screen_height = display_info.current_h
        
        # 해상도 선택: 1920x1080, 1600x1000, 1280x1024 지원
        if screen_width >= 1920 and screen_height >= 1080:
            self.width = 1600
            self.height = 1000
        elif screen_width >= 1600 and screen_height >= 1000:
            self.width = 1600
            self.height = 1000
        elif screen_width >= 1280 and screen_height >= 1024:
            self.width = 1280
            self.height = 1000
        else:
            self.width = 1280
            self.height = 1000
        
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption('허수아비 온라인')
        
        # 클라이언트 아이콘 설정
        try:
            icon = pygame.image.load(get_resource_path('images/client_icon.ico'))
            pygame.display.set_icon(icon)
        except:
            pass  # 아이콘 로드 실패해도 계속 진행
        
        # 게임 상태 초기화 (업데이트 화면에서 사용)
        self.clock = pygame.time.Clock()
        self.running = True
        
        # UI 매니저 초기화 (업데이트 화면용)
        self.ui_manager = pygame_gui.UIManager((self.width, self.height))
        
        # 업데이트 화면 먼저 표시
        self.update_screen = UpdateScreen(self.screen, self.ui_manager)
        self.current_screen = 'update'
        
        # 업데이트 확인이 완료될 때까지 대기
        self.check_for_updates()
        
        # 로딩 화면 표시 (즉시 그리기)
        loading_screen = LoadingScreen(self.width, self.height)
        loading_screen.update_progress(10, "초기화 중")
        loading_screen.draw(self.screen)
        pygame.display.flip()  # 즉시 화면에 표시
        
        # 한글 입력 활성화
        pygame.key.set_text_input_rect(pygame.Rect(0, 0, self.width, self.height))
        
        # 데이터베이스 연결
        self.db = Database()
        if not self.db.connect():
            print("데이터베이스 연결 실패! database.sql을 실행하여 데이터베이스를 생성하세요.")
            sys.exit(1)
        
        # 로그인 화면
        self.login_screen = LoginScreen(self.width, self.height)
        self.character_selection_screen = None
        self.game_screen = None
        self.settings_screen = None
        self.current_user = None
        self.selected_character = None
        
        # 로그인 화면으로 전환 (로딩 화면 생략)
        self.current_screen = 'login'
    
    def check_for_updates(self):
        """업데이트 확인 및 처리"""
        while self.current_screen == 'update':
            time_delta = self.clock.tick(60) / 1000.0
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    pygame.quit()
                    sys.exit()
                
                self.ui_manager.process_events(event)
                self.update_screen.handle_event(event)
            
            self.update_screen.update(time_delta)
            self.update_screen.draw()
            pygame.display.flip()
            
            # 사용자 선택 확인
            if self.update_screen.user_choice:
                if self.update_screen.user_choice == 'exit':
                    # 게임 종료 (업데이트 거부 or 업데이트 후 재시작)
                    print("게임을 종료합니다...")
                    self.update_screen.cleanup()
                    pygame.quit()
                    sys.exit()
                elif self.update_screen.user_choice == 'start':
                    # 게임 시작 (최신 버전 or 업데이트 건너뛰기)
                    print("게임을 시작합니다...")
                    self.update_screen.cleanup()
                    break
                elif self.update_screen.user_choice == 'restart':
                    # 업데이트 완료 후 재시작 필요
                    print("업데이트 완료. 게임을 재시작해주세요.")
                    self.update_screen.cleanup()
                    pygame.quit()
                    sys.exit()
    
    def run(self):
        """게임 메인 루프"""
        show_exit_confirm = False  # 종료 확인 팝업 표시 여부
        
        while self.running:
            # 게임 화면일 때는 설정된 FPS 사용, 그 외는 60 FPS
            target_fps = self.game_screen.fps_limit if (self.current_screen == 'game' and self.game_screen) else 60
            time_delta = self.clock.tick(target_fps) / 1000.0
            
            # 현재 FPS 계산
            current_fps = self.clock.get_fps()
            
            # 창 드래그 등으로 이벤트 큐가 블록되지 않도록 처리
            pygame.event.pump()
            
            # 이벤트 처리
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    show_exit_confirm = True
                    continue
                
                # 창 크기 변경 이벤트 처리 (최대화만 허용)
                if event.type == pygame.VIDEORESIZE:
                    # 최대화된 경우 화면 크기 업데이트
                    if event.w != self.width or event.h != self.height:
                        self.width = event.w
                        self.height = event.h
                        self.screen = pygame.display.set_mode((self.width, self.height))
                        # 게임 화면 크기 업데이트
                        if self.game_screen:
                            self.game_screen.width = self.width
                            self.game_screen.height = self.height
                            # 배경 이미지 재조정
                            if self.game_screen.background_image:
                                try:
                                    bg_img = pygame.image.load(get_resource_path('images/game_background.png')).convert()
                                    self.game_screen.background_image = pygame.transform.scale(bg_img, (self.width, self.height))
                                except:
                                    pass
                            # 허수아비 위치 재조정
                            scarecrow_x = (self.width - 250) // 2
                            scarecrow_y = (self.height - 450) // 2 + 50
                            self.game_screen.scarecrow_rect = pygame.Rect(scarecrow_x, scarecrow_y, 250, 350)
                
                if self.current_screen == 'update':
                    self.ui_manager.process_events(event)
                    self.update_screen.handle_event(event)
                
                elif self.current_screen == 'login':
                    self.login_screen.handle_event(event)
                    
                    # 업데이트 화면 전환 체크
                    if self.login_screen.should_show_update():
                        from screens.update import UpdateScreen
                        self.update_screen = UpdateScreen(self.width, self.height, self.ui_manager)
                        self.current_screen = 'update'
                    
                    # 로그인 성공 체크
                    if self.login_screen.is_logged_in():
                        self.current_user = self.login_screen.get_user()
                        self.character_selection_screen = CharacterSelectionScreen(self.width, self.height, self.current_user, self.db)
                        self.current_screen = 'character_selection'
                
                elif self.current_screen == 'character_selection':
                    result = self.character_selection_screen.handle_event(event)
                    
                    # 캐릭터 선택 완료
                    if result == 'select':
                        self.selected_character = self.character_selection_screen.get_selected_character()
                        if self.selected_character:
                            self.game_screen = GameScreen(self.width, self.height, self.current_user, self.db, self.selected_character)
                            self.current_screen = 'game'
                    
                    # 로그아웃
                    elif result == 'logout':
                        self.character_selection_screen = None
                        self.current_user = None
                        self.selected_character = None
                        self.login_screen = LoginScreen(self.width, self.height)
                        self.current_screen = 'login'
                
                elif self.current_screen == 'game':
                    # 배경음악 종료 이벤트 처리
                    if event.type == pygame.USEREVENT + 10:
                        self.game_screen.play_next_music()
                    
                    result = self.game_screen.handle_event(event)
                    
                    # 로그아웃 처리
                    if result == 'logout':
                        self.game_screen.save_and_cleanup()
                        # 게임 음악 종료
                        pygame.mixer.music.stop()
                        self.game_screen = None
                        self.current_user = None
                        # 로그인 화면 생성 시 자동으로 로그인 음악 재생됨
                        self.login_screen = LoginScreen(self.width, self.height)
                        self.current_screen = 'login'
                
                elif self.current_screen == 'settings':
                    result = self.settings_screen.handle_event(event)
                    
                    if result == 'saved':
                        # 설정 저장 후 게임 화면으로 복귀
                        # 게임 화면에 새 설정 적용
                        self.game_screen.reload_settings()
                        self.settings_screen = None
                        self.current_screen = 'game'
                    elif result == 'cancel':
                        # 취소 - 설정 저장 안함
                        self.settings_screen = None
                        self.current_screen = 'game'
            
            # 업데이트
            if self.current_screen == 'update':
                self.update_screen.update(time_delta)
            elif self.current_screen == 'login':
                self.login_screen.update(time_delta)
            elif self.current_screen == 'character_selection':
                self.character_selection_screen.update(time_delta)
            elif self.current_screen == 'game':
                self.game_screen.update(time_delta)
            elif self.current_screen == 'settings':
                pass  # 설정 화면은 업데이트 불필요
            
            # 그리기
            if self.current_screen == 'update':
                self.update_screen.draw()
            elif self.current_screen == 'login':
                self.login_screen.draw(self.screen)
            elif self.current_screen == 'character_selection':
                self.character_selection_screen.draw(self.screen)
            elif self.current_screen == 'game':
                self.game_screen.draw(self.screen)
                
                # FPS 표시 (좌하단, 버전 옆)
                fps_font = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 12)
                fps_text = fps_font.render(f' / {int(current_fps)} FPS', True, (150, 150, 150))
                # 버전 텍스트 너비 계산 (대략 v1.0.0 형태)
                version_width = 60  # 버전 텍스트 예상 너비
                self.screen.blit(fps_text, (10 + version_width, self.height - 25))
            elif self.current_screen == 'settings':
                self.settings_screen.draw()
            
            # 종료 확인 팝업
            if show_exit_confirm:
                self.draw_exit_confirm()
                pygame.display.flip()
                
                # 팝업에서 사용자 선택 대기
                waiting = True
                while waiting:
                    for event in pygame.event.get():
                        if event.type == pygame.MOUSEBUTTONDOWN:
                            mx, my = pygame.mouse.get_pos()
                            
                            # 예 버튼 (종료)
                            yes_btn = pygame.Rect(self.width // 2 - 150, self.height // 2 + 30, 120, 45)
                            if yes_btn.collidepoint(mx, my):
                                self.running = False
                                waiting = False
                            
                            # 아니오 버튼 (취소)
                            no_btn = pygame.Rect(self.width // 2 + 30, self.height // 2 + 30, 120, 45)
                            if no_btn.collidepoint(mx, my):
                                show_exit_confirm = False
                                waiting = False
                        
                        elif event.type == pygame.KEYDOWN:
                            if event.key == pygame.K_ESCAPE:
                                show_exit_confirm = False
                                waiting = False
            else:
                pygame.display.flip()
        
        # 종료 처리
        self.cleanup()
    
    def cleanup(self):
        """게임 종료 시 정리"""
        print("\n게임을 종료합니다...")
        
        if self.game_screen:
            print("게임 데이터 저장 중...")
            self.game_screen.save_and_cleanup()
        
        if self.login_screen:
            self.login_screen.cleanup()
        
        self.db.disconnect()
        print("게임이 정상적으로 종료되었습니다.")
        pygame.quit()
        sys.exit()
    
    def draw_exit_confirm(self):
        """종료 확인 팝업 그리기"""
        # 어두운 오버레이
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))
        
        # 팝업 박스
        popup_width = 400
        popup_height = 180
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(self.screen, (40, 40, 50), popup_rect, border_radius=15)
        pygame.draw.rect(self.screen, (100, 100, 120), popup_rect, 3, border_radius=15)
        
        # 폰트
        try:
            font_title = pygame.font.Font('fonts/NanumGothic.ttf', 24)
            font_text = pygame.font.Font('fonts/NanumGothic.ttf', 18)
        except:
            font_title = pygame.font.SysFont('malgungothic', 24)
            font_text = pygame.font.SysFont('malgungothic', 18)
        
        # 제목
        title_text = font_title.render('게임 종료', True, (255, 255, 255))
        self.screen.blit(title_text, (popup_x + (popup_width - title_text.get_width()) // 2, popup_y + 25))
        
        # 메시지
        msg_text = font_text.render('정말 게임을 종료하시겠습니까?', True, (200, 200, 200))
        self.screen.blit(msg_text, (popup_x + (popup_width - msg_text.get_width()) // 2, popup_y + 70))
        
        # 예 버튼
        yes_btn = pygame.Rect(popup_x + 50, popup_y + 115, 120, 45)
        pygame.draw.rect(self.screen, (180, 50, 50), yes_btn, border_radius=8)
        pygame.draw.rect(self.screen, (255, 100, 100), yes_btn, 2, border_radius=8)
        yes_text = font_text.render('예', True, (255, 255, 255))
        self.screen.blit(yes_text, (yes_btn.centerx - yes_text.get_width() // 2, 
                                    yes_btn.centery - yes_text.get_height() // 2))
        
        # 아니오 버튼
        no_btn = pygame.Rect(popup_x + 230, popup_y + 115, 120, 45)
        pygame.draw.rect(self.screen, (50, 120, 180), no_btn, border_radius=8)
        pygame.draw.rect(self.screen, (100, 180, 255), no_btn, 2, border_radius=8)
        no_text = font_text.render('아니오', True, (255, 255, 255))
        self.screen.blit(no_text, (no_btn.centerx - no_text.get_width() // 2, 
                                   no_btn.centery - no_text.get_height() // 2))
    
    def verify_version(self):
        """
        exe 파일의 버전과 서버 버전 검증
        1. exe 파일에 버전 정보가 임베드되어 있는지 확인
        2. 서버 버전과 일치하는지 확인
        
        Returns:
            bool: 버전이 일치하면 True, 아니면 False
        """
        try:
            # 1단계: exe 파일에 버전 정보 임베드 확인 (Windows만)
            exe_has_version_info = self.check_exe_version_info()
            if not exe_has_version_info:
                print("⚠️ exe 파일에 버전 정보가 없음 (비공식 빌드 감지)")
                return False
            
            # 2단계: 로컬 version.json 읽기
            exe_dir = os.path.dirname(sys.executable)
            local_version_file = os.path.join(exe_dir, 'version.json')
            
            if not os.path.exists(local_version_file):
                print("⚠️ 로컬 version.json 없음")
                return False
            
            with open(local_version_file, 'r', encoding='utf-8') as f:
                local_data = json.load(f)
                local_version = local_data.get('version', '0.0.0')
            
            # 3단계: 서버 버전 확인
            import requests
            update_url = local_data.get('update_url', 'http://scarecrow.pics/updates/')
            server_version_url = update_url + 'version.json'
            
            response = requests.get(server_version_url, timeout=5)
            if response.status_code == 200:
                server_data = response.json()
                server_version = server_data.get('version', '0.0.0')
                
                print(f"버전 검증: 로컬={local_version}, 서버={server_version}")
                
                # 버전 비교
                if local_version == server_version:
                    return True
                else:
                    print(f"⚠️ 버전 불일치 감지!")
                    return False
            else:
                print(f"서버 버전 확인 실패: {response.status_code}")
                # 네트워크 오류는 통과 (오프라인 플레이 허용)
                return True
                
        except Exception as e:
            print(f"버전 검증 오류: {e}")
            # 검증 오류 시 통과 (게임 실행 허용)
            return True
    
    def check_exe_version_info(self):
        """
        Windows exe 파일에 버전 정보가 임베드되어 있는지 확인
        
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
                print("⚠️ exe에 버전 정보 없음 (GetFileVersionInfoSize = 0)")
                return False
            
            # 버전 정보 읽기
            res = ctypes.create_string_buffer(size)
            ctypes.windll.version.GetFileVersionInfoW(exe_path, None, size, res)
            
            # ProductVersion 확인
            pointer = ctypes.c_void_p()
            length = wintypes.UINT()
            
            # \StringFileInfo\040904B0\ProductVersion 경로로 조회
            if ctypes.windll.version.VerQueryValueW(
                res, 
                "\\StringFileInfo\\040904B0\\ProductVersion",
                ctypes.byref(pointer),
                ctypes.byref(length)
            ):
                product_version = ctypes.wstring_at(pointer)
                print(f"✅ exe 제품 버전: {product_version}")
                
                # 버전 형식 검증 (x.x.x 형태)
                if len(product_version.split('.')) >= 3:
                    return True
                else:
                    print("⚠️ 버전 형식 오류")
                    return False
            else:
                print("⚠️ ProductVersion 정보 없음")
                return False
                
        except Exception as e:
            print(f"버전 정보 확인 오류: {e}")
            # Windows가 아니거나 ctypes 오류 시 통과
            return True
    
    def check_and_apply_update(self):
        """
        시작 시 .new 파일 확인 및 적용
        """
        try:
            from pathlib import Path
            import shutil
            
            exe_dir = Path(sys.executable).parent
            exe_name = Path(sys.executable).name
            new_file = exe_dir / f"{exe_name}.new"
            
            if new_file.exists():
                print(f"✅ 업데이트 파일 발견: {new_file}")
                
                # 현재 exe 백업
                current_exe = Path(sys.executable)
                backup_exe = exe_dir / f"{exe_name}.old"
                
                try:
                    # 백업 생성
                    if backup_exe.exists():
                        backup_exe.unlink()
                    shutil.copy2(current_exe, backup_exe)
                    
                    # 새 파일로 교체
                    current_exe.unlink()
                    shutil.move(str(new_file), str(current_exe))
                    
                    print(f"✅ 업데이트 적용 완료")
                    print(f"   프로그램을 재시작합니다...")
                    
                    # 재시작
                    import subprocess
                    subprocess.Popen([str(current_exe)])
                    sys.exit(0)
                    
                except Exception as e:
                    print(f"❌ 업데이트 적용 실패: {e}")
                    # 백업에서 복구
                    if backup_exe.exists():
                        shutil.copy2(backup_exe, current_exe)
                        
        except Exception as e:
            print(f"업데이트 확인 오류: {e}")

if __name__ == '__main__':
    game = Game()
    game.run()
