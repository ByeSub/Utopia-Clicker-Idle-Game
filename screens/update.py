"""
업데이트 확인 및 다운로드 UI 화면
"""

import pygame
import pygame_gui
from updater import GameUpdater
import threading
import sys
import os
from utils import get_resource_path


class UpdateScreen:
    def __init__(self, screen, manager):
        self.screen = screen
        self.manager = manager
        self.screen_width = screen.get_width()
        self.screen_height = screen.get_height()
        
        # 업데이터 인스턴스
        self.updater = GameUpdater()
        
        # 업데이트 정보
        self.update_info = None
        self.is_checking = False
        self.is_downloading = False
        self.download_progress = 0
        self.update_complete = False
        self.check_complete = False
        self.user_choice = None  # 'update', 'cancel', None
        
        # 한글 폰트
        try:
            font_path = get_resource_path('fonts/NanumGothic.ttf')
            self.title_font = pygame.font.Font(font_path, 32)
            self.normal_font = pygame.font.Font(font_path, 20)
            self.small_font = pygame.font.Font(font_path, 16)
        except Exception as e:
            print(f"한글 폰트 로드 실패: {e}")
            print("기본 폰트를 사용합니다. 한글이 깨질 수 있습니다.")
            self.title_font = pygame.font.SysFont('malgungothic,nanumgothic,applegothic', 32)
            self.normal_font = pygame.font.SysFont('malgungothic,nanumgothic,applegothic', 20)
            self.small_font = pygame.font.SysFont('malgungothic,nanumgothic,applegothic', 16)
        
        # UI 요소
        self.create_ui_elements()
        
        # 배경 스레드에서 업데이트 확인 시작
        self.start_update_check()
    
    def create_ui_elements(self):
        """UI 요소 생성"""
        center_x = self.screen_width // 2
        center_y = self.screen_height // 2
        
        # 업데이트 버튼 (처음에는 숨김)
        self.update_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(center_x - 100, center_y + 150, 200, 50),
            text='',
            manager=self.manager,
            visible=False
        )
        
        # 취소/게임 시작 버튼 (처음에는 숨김)
        self.cancel_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(center_x - 100, center_y + 220, 200, 50),
            text='',
            manager=self.manager,
            visible=False
        )
    
    def start_update_check(self):
        """백그라운드에서 업데이트 확인 및 자동 업데이트"""
        self.is_checking = True
        
        def check_updates():
            self.update_info = self.updater.check_for_updates()
            self.is_checking = False
            self.check_complete = True
            
            # 업데이트가 있으면 자동으로 다운로드 시작
            if self.update_info['update_available']:
                # 1초 후 자동 업데이트 시작
                import time
                time.sleep(1)
                self.start_update_download()
        
        thread = threading.Thread(target=check_updates, daemon=True)
        thread.start()
    
    def start_update_download(self):
        """업데이트 다운로드 시작"""
        self.is_downloading = True
        self.download_progress = 0
        self.update_button.visible = False
        self.cancel_button.visible = False
        
        def download_and_install():
            def progress_callback(percent):
                self.download_progress = percent
            
            success = self.updater.perform_update(progress_callback)
            self.is_downloading = False
            self.update_complete = True
            
            if success:
                self.user_choice = 'restart'
            else:
                self.user_choice = 'error'
        
        thread = threading.Thread(target=download_and_install, daemon=True)
        thread.start()
    
    def handle_event(self, event):
        """이벤트 처리"""
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.update_button:
                # 업데이트 시작
                self.start_update_download()
            elif event.ui_element == self.cancel_button:
                # 나중에 버튼 누르면 게임 종료
                self.user_choice = 'exit'
    
    def update(self, time_delta):
        """화면 업데이트"""
        self.manager.update(time_delta)
    
    def draw(self):
        """화면 그리기"""
        # 그라데이션 배경
        for y in range(self.screen_height):
            color_value = int(20 + (y / self.screen_height) * 30)
            pygame.draw.line(self.screen, (color_value, color_value, color_value + 10), 
                           (0, y), (self.screen_width, y))
        
        center_x = self.screen_width // 2
        center_y = self.screen_height // 2
        
        # 타이틀 박스
        title_box_rect = pygame.Rect(center_x - 250, center_y - 250, 500, 80)
        pygame.draw.rect(self.screen, (40, 40, 60), title_box_rect, border_radius=15)
        pygame.draw.rect(self.screen, (100, 150, 255), title_box_rect, 3, border_radius=15)
        
        # 타이틀 텍스트
        title_text = self.title_font.render("🔄 게임 업데이트", True, (100, 200, 255))
        title_rect = title_text.get_rect(center=(center_x, center_y - 210))
        self.screen.blit(title_text, title_rect)
        
        if self.is_checking:
            # 업데이트 확인 중 박스
            check_box_rect = pygame.Rect(center_x - 200, center_y - 50, 400, 100)
            pygame.draw.rect(self.screen, (30, 30, 50), check_box_rect, border_radius=10)
            pygame.draw.rect(self.screen, (80, 120, 200), check_box_rect, 2, border_radius=10)
            
            status_text = self.normal_font.render("서버에서 업데이트 확인 중", True, (150, 200, 255))
            status_rect = status_text.get_rect(center=(center_x, center_y - 10))
            self.screen.blit(status_text, status_rect)
            
            # 회전하는 로딩 애니메이션
            angle = (pygame.time.get_ticks() // 10) % 360
            loading_radius = 20
            for i in range(8):
                dot_angle = angle + i * 45
                dot_x = center_x + int(loading_radius * pygame.math.Vector2(1, 0).rotate(dot_angle).x)
                dot_y = center_y + 30 + int(loading_radius * pygame.math.Vector2(1, 0).rotate(dot_angle).y)
                alpha = 255 - i * 30
                pygame.draw.circle(self.screen, (alpha, alpha, 255), (dot_x, dot_y), 4)
        
        elif self.is_downloading:
            # 다운로드 박스
            download_box_rect = pygame.Rect(center_x - 250, center_y - 80, 500, 160)
            pygame.draw.rect(self.screen, (30, 30, 50), download_box_rect, border_radius=10)
            pygame.draw.rect(self.screen, (100, 200, 100), download_box_rect, 3, border_radius=10)
            
            status_text = self.normal_font.render("⬇️ 업데이트 다운로드 중...", True, (100, 255, 150))
            status_rect = status_text.get_rect(center=(center_x, center_y - 50))
            self.screen.blit(status_text, status_rect)
            
            # 진행률 바
            bar_width = 420
            bar_height = 40
            bar_x = center_x - bar_width // 2
            bar_y = center_y + 10
            
            # 배경 (그림자 효과)
            shadow_rect = pygame.Rect(bar_x + 3, bar_y + 3, bar_width, bar_height)
            pygame.draw.rect(self.screen, (10, 10, 10), shadow_rect, border_radius=8)
            
            # 배경
            pygame.draw.rect(self.screen, (40, 40, 60), 
                           (bar_x, bar_y, bar_width, bar_height), border_radius=8)
            
            # 진행률 바 (그라데이션 효과)
            if self.download_progress > 0:
                progress_width = int(bar_width * (self.download_progress / 100))
                for i in range(progress_width):
                    color_shift = int(100 + (i / progress_width) * 155)
                    pygame.draw.rect(self.screen, (50, color_shift, 50), 
                                   (bar_x + i, bar_y, 1, bar_height))
                
                # 진행률 테두리
                pygame.draw.rect(self.screen, (100, 255, 100), 
                               (bar_x, bar_y, progress_width, bar_height), 2, border_radius=8)
            
            # 테두리
            pygame.draw.rect(self.screen, (80, 120, 200), 
                           (bar_x, bar_y, bar_width, bar_height), width=2, border_radius=8)
            
            # 퍼센트 표시 (큰 폰트)
            percent_text = self.title_font.render(f"{int(self.download_progress)}%", True, (150, 255, 150))
            percent_rect = percent_text.get_rect(center=(center_x, bar_y + bar_height // 2))
            
            # 텍스트 그림자
            shadow_text = self.title_font.render(f"{int(self.download_progress)}%", True, (20, 20, 20))
            shadow_rect = shadow_text.get_rect(center=(center_x + 2, bar_y + bar_height // 2 + 2))
            self.screen.blit(shadow_text, shadow_rect)
            self.screen.blit(percent_text, percent_rect)
        
        elif self.check_complete and self.update_info:
            if self.update_info.get('error'):
                # 서버 연결 실패
                error_text = self.normal_font.render("업데이트 서버 연결 실패", True, (255, 100, 100))
                error_rect = error_text.get_rect(center=(center_x, center_y - 50))
                self.screen.blit(error_text, error_rect)
                
                info_text = self.small_font.render("오프라인 모드로 게임을 시작합니다", True, (200, 200, 200))
                info_rect = info_text.get_rect(center=(center_x, center_y))
                self.screen.blit(info_text, info_rect)
                
                # 3초 후 자동으로 게임 시작
                if not hasattr(self, 'error_start_time'):
                    self.error_start_time = pygame.time.get_ticks()
                
                elapsed = (pygame.time.get_ticks() - self.error_start_time) / 1000
                if elapsed >= 3:
                    self.user_choice = 'start'
                else:
                    countdown_text = self.small_font.render(f"{3 - int(elapsed)}초 후 게임 시작", True, (150, 150, 150))
                    countdown_rect = countdown_text.get_rect(center=(center_x, center_y + 50))
                    self.screen.blit(countdown_text, countdown_rect)
            
            elif self.update_info['update_available']:
                # 강제 업데이트 체크
                force_update = self.update_info.get('force_update', False)
                
                if force_update:
                    # 강제 업데이트 - 30초 카운트다운
                    warning_text = self.title_font.render(
                        "⚠️ 필수 업데이트 ⚠️", 
                        True, (255, 50, 50)
                    )
                    warning_rect = warning_text.get_rect(center=(center_x, center_y - 150))
                    self.screen.blit(warning_text, warning_rect)
                    
                    version_text = self.normal_font.render(
                        f"현재 버전: v{self.update_info['current_version']} → 최신 버전: v{self.update_info['latest_version']}", 
                        True, (255, 200, 200)
                    )
                    version_rect = version_text.get_rect(center=(center_x, center_y - 100))
                    self.screen.blit(version_text, version_rect)
                    
                    msg1 = self.normal_font.render(
                        "이전 버전은 더 이상 지원되지 않습니다.", 
                        True, (255, 255, 255)
                    )
                    msg1_rect = msg1.get_rect(center=(center_x, center_y - 50))
                    self.screen.blit(msg1, msg1_rect)
                    
                    msg2 = self.normal_font.render(
                        "최신 버전으로 업데이트해주세요.", 
                        True, (255, 255, 255)
                    )
                    msg2_rect = msg2.get_rect(center=(center_x, center_y - 20))
                    self.screen.blit(msg2, msg2_rect)
                    
                    # 30초 카운트다운
                    if not hasattr(self, 'force_update_start_time'):
                        self.force_update_start_time = pygame.time.get_ticks()
                    
                    elapsed = (pygame.time.get_ticks() - self.force_update_start_time) / 1000
                    remaining = max(0, 30 - int(elapsed))
                    
                    countdown_text = self.title_font.render(
                        f"{remaining}초 후 게임 종료", 
                        True, (255, 100, 100)
                    )
                    countdown_rect = countdown_text.get_rect(center=(center_x, center_y + 50))
                    self.screen.blit(countdown_text, countdown_rect)
                    
                    # 30초 경과 시 게임 종료
                    if elapsed >= 30:
                        self.user_choice = 'exit'
                    
                    # 변경 사항 표시
                    changelog_title = self.small_font.render("변경 사항:", True, (200, 200, 200))
                    changelog_title_rect = changelog_title.get_rect(center=(center_x, center_y + 100))
                    self.screen.blit(changelog_title, changelog_title_rect)
                    
                    y_offset = center_y + 130
                    for i, change in enumerate(self.update_info['changelog'][:3]):  # 최대 3개만 표시
                        change_text = self.small_font.render(f"• {change}", True, (180, 180, 180))
                        change_rect = change_text.get_rect(center=(center_x, y_offset + i * 22))
                        self.screen.blit(change_text, change_rect)
                
                else:
                    # 선택적 업데이트 (기존 로직)
                    version_text = self.normal_font.render(
                        f"새 버전 발견: v{self.update_info['latest_version']}", 
                        True, (100, 255, 100)
                    )
                    version_rect = version_text.get_rect(center=(center_x, center_y - 100))
                    self.screen.blit(version_text, version_rect)
                    
                    current_text = self.small_font.render(
                        f"현재 버전: v{self.update_info['current_version']}", 
                        True, (200, 200, 200)
                    )
                    current_rect = current_text.get_rect(center=(center_x, center_y - 60))
                    self.screen.blit(current_text, current_rect)
                    
                    # 변경 사항
                    changelog_title = self.normal_font.render("변경 사항:", True, (255, 255, 255))
                    changelog_title_rect = changelog_title.get_rect(center=(center_x, center_y - 20))
                    self.screen.blit(changelog_title, changelog_title_rect)
                    
                    y_offset = center_y + 10
                    for i, change in enumerate(self.update_info['changelog'][:5]):  # 최대 5개만 표시
                        change_text = self.small_font.render(f"• {change}", True, (200, 200, 200))
                        change_rect = change_text.get_rect(center=(center_x, y_offset + i * 25))
                        self.screen.blit(change_text, change_rect)
            
            else:
                # 업데이트 없음 - 최신 버전
                latest_text = self.normal_font.render("최신 버전입니다!", True, (100, 255, 100))
                latest_rect = latest_text.get_rect(center=(center_x, center_y - 50))
                self.screen.blit(latest_text, latest_rect)
                
                version_text = self.small_font.render(
                    f"v{self.update_info['current_version']}", 
                    True, (200, 200, 200)
                )
                version_rect = version_text.get_rect(center=(center_x, center_y))
                self.screen.blit(version_text, version_rect)
                
                # 2초 후 자동으로 게임 시작
                if not hasattr(self, 'start_time'):
                    self.start_time = pygame.time.get_ticks()
                
                elapsed = (pygame.time.get_ticks() - self.start_time) / 1000
                if elapsed >= 2:
                    self.user_choice = 'start'
                else:
                    start_text = self.small_font.render(
                        f"{2 - int(elapsed)}초 후 게임 시작...", 
                        True, (150, 150, 150)
                    )
                    start_rect = start_text.get_rect(center=(center_x, center_y + 50))
                    self.screen.blit(start_text, start_rect)
        
        elif self.update_complete:
            if self.user_choice == 'restart':
                # 업데이트 완료
                complete_text = self.normal_font.render("업데이트 완료!", True, (100, 255, 100))
                complete_rect = complete_text.get_rect(center=(center_x, center_y - 50))
                self.screen.blit(complete_text, complete_rect)
                
                restart_text = self.small_font.render("게임을 재시작합니다...", True, (200, 200, 200))
                restart_rect = restart_text.get_rect(center=(center_x, center_y))
                self.screen.blit(restart_text, restart_rect)
                
                # 3초 후 자동 종료 (exe는 이미 덮어써짐)
                if not hasattr(self, 'restart_time'):
                    self.restart_time = pygame.time.get_ticks()
                
                elapsed = (pygame.time.get_ticks() - self.restart_time) / 1000
                if elapsed >= 3:
                    # 그냥 종료 (사용자가 직접 재실행)
                    self.user_choice = 'exit'
                else:
                    countdown_text = self.small_font.render(
                        f"{3 - int(elapsed)}초 후 프로그램 종료", 
                        True, (150, 150, 150)
                    )
                    countdown_rect = countdown_text.get_rect(center=(center_x, center_y + 50))
                    self.screen.blit(countdown_text, countdown_rect)
                    
                    info_text = self.small_font.render(
                        "게임을 다시 실행해주세요", 
                        True, (200, 200, 200)
                    )
                    info_rect = info_text.get_rect(center=(center_x, center_y + 80))
                    self.screen.blit(info_text, info_rect)
            
            elif self.user_choice == 'error':
                # 업데이트 실패
                error_text = self.normal_font.render("업데이트 실패", True, (255, 100, 100))
                error_rect = error_text.get_rect(center=(center_x, center_y - 50))
                self.screen.blit(error_text, error_rect)
                
                info_text = self.small_font.render("다시 시도하거나 관리자에게 문의하세요", True, (200, 200, 200))
                info_rect = info_text.get_rect(center=(center_x, center_y))
                self.screen.blit(info_text, info_rect)
        
        # UI 매니저 그리기
        self.manager.draw_ui(self.screen)
    
    def cleanup(self):
        """정리"""
        self.update_button.kill()
        self.cancel_button.kill()
