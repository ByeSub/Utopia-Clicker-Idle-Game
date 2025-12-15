import pygame
import sys
from utils import get_resource_path

class SettingsScreen:
    def __init__(self, screen, database, user_id, character_id):
        self.screen = screen
        self.database = database
        self.user_id = user_id
        self.character_id = character_id
        self.width, self.height = screen.get_size()
        
        # 폰트
        self.title_font = pygame.font.Font(get_resource_path("fonts/NanumGothic.ttf"), 48)
        self.label_font = pygame.font.Font(get_resource_path("fonts/NanumGothic.ttf"), 28)
        self.button_font = pygame.font.Font(get_resource_path("fonts/NanumGothic.ttf"), 24)
        
        # 색상
        self.bg_color = (20, 20, 30)
        self.panel_color = (40, 40, 55)
        self.button_color = (60, 130, 180)
        self.button_hover_color = (80, 150, 200)
        self.slider_bg_color = (60, 60, 75)
        self.slider_fill_color = (100, 200, 100)
        self.text_color = (255, 255, 255)
        self.value_color = (150, 220, 255)
        
        # 현재 설정 로드
        self.load_settings()
        
        # 슬라이더 상태
        self.dragging_slider = None
        
        # UI 요소들
        self.setup_ui_elements()
        
    def load_settings(self):
        """데이터베이스에서 설정 로드"""
        stats = self.database.get_player_stats_by_character(self.character_id)
        if stats:
            # 오디오 설정
            self.bgm_enabled = stats.get('bgm_enabled', True)
            self.sfx_enabled = stats.get('sfx_enabled', True)
            self.bgm_volume = float(stats.get('bgm_volume', 0.3))
            self.sfx_volume = float(stats.get('sfx_volume', 0.5))
            
            # 그래픽 설정
            self.graphics_quality = stats.get('graphics_quality', 2)
            self.frame_rate = stats.get('frame_rate', 60)
            self.enable_particles = stats.get('enable_particles', True)
            self.enable_screen_shake = stats.get('enable_screen_shake', True)
            self.show_damage_text = stats.get('show_damage_text', True)
            self.show_floating_messages = stats.get('show_floating_messages', True)
            self.enable_impact_waves = stats.get('enable_impact_waves', True)
            
            # 기타 설정
            self.notifications_enabled = stats.get('notifications_enabled', True)
            self.ui_update_interval = stats.get('ui_update_interval', 2)
        else:
            # 기본값
            self.bgm_enabled = True
            self.sfx_enabled = True
            self.bgm_volume = 0.3
            self.sfx_volume = 0.5
            self.graphics_quality = 2
            self.frame_rate = 60
            self.enable_particles = True
            self.enable_screen_shake = True
            self.show_damage_text = True
            self.show_floating_messages = True
            self.enable_impact_waves = True
            self.notifications_enabled = True
            self.ui_update_interval = 2
    
    def setup_ui_elements(self):
        """UI 요소 위치 설정"""
        panel_width = 700
        panel_height = 750
        panel_x = (self.width - panel_width) // 2
        panel_y = 80
        
        self.panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        
        # 섹션별 시작 Y 좌표
        y_offset = panel_y + 60
        section_spacing = 25
        item_spacing = 50
        
        # === 오디오 섹션 ===
        self.audio_y = y_offset
        y_offset += 40
        
        # BGM 슬라이더
        self.bgm_slider_rect = pygame.Rect(panel_x + 250, y_offset, 300, 10)
        self.bgm_handle_rect = pygame.Rect(
            panel_x + 250 + int(self.bgm_volume * 300) - 8, 
            y_offset - 8, 16, 26
        )
        self.bgm_toggle_rect = pygame.Rect(panel_x + 570, y_offset - 10, 80, 30)
        y_offset += item_spacing
        
        # SFX 슬라이더
        self.sfx_slider_rect = pygame.Rect(panel_x + 250, y_offset, 300, 10)
        self.sfx_handle_rect = pygame.Rect(
            panel_x + 250 + int(self.sfx_volume * 300) - 8, 
            y_offset - 8, 16, 26
        )
        self.sfx_toggle_rect = pygame.Rect(panel_x + 570, y_offset - 10, 80, 30)
        y_offset += item_spacing + section_spacing
        
        # === 그래픽 섹션 ===
        self.graphics_y = y_offset
        y_offset += 40
        
        # 그래픽 품질 버튼들
        quality_names = ['낮음', '중간', '높음', '최고']
        self.quality_buttons = []
        button_width = 80
        button_start_x = panel_x + 250
        for i, name in enumerate(quality_names):
            rect = pygame.Rect(button_start_x + i * (button_width + 10), y_offset - 10, button_width, 35)
            self.quality_buttons.append((rect, i, name))
        y_offset += item_spacing
        
        # 프레임 레이트 버튼들
        frame_rates = [30, 60, 120, 144]
        self.frame_buttons = []
        for i, rate in enumerate(frame_rates):
            rect = pygame.Rect(button_start_x + i * (button_width + 10), y_offset - 10, button_width, 35)
            self.frame_buttons.append((rect, rate, f'{rate}'))
        y_offset += item_spacing
        
        # 효과 토글 버튼들
        self.particles_toggle_rect = pygame.Rect(panel_x + 570, y_offset - 10, 80, 30)
        y_offset += item_spacing
        
        self.shake_toggle_rect = pygame.Rect(panel_x + 570, y_offset - 10, 80, 30)
        y_offset += item_spacing
        
        self.damage_text_toggle_rect = pygame.Rect(panel_x + 570, y_offset - 10, 80, 30)
        y_offset += item_spacing
        
        self.floating_msg_toggle_rect = pygame.Rect(panel_x + 570, y_offset - 10, 80, 30)
        y_offset += item_spacing
        
        self.impact_waves_toggle_rect = pygame.Rect(panel_x + 570, y_offset - 10, 80, 30)
        y_offset += item_spacing + section_spacing
        
        # === 기타 섹션 ===
        self.misc_y = y_offset
        y_offset += 40
        
        self.notifications_toggle_rect = pygame.Rect(panel_x + 570, y_offset - 10, 80, 30)
        y_offset += item_spacing
        
        # 하단 버튼들
        button_y = panel_y + panel_height - 60
        self.save_button_rect = pygame.Rect(panel_x + 150, button_y, 150, 45)
        self.cancel_button_rect = pygame.Rect(panel_x + 400, button_y, 150, 45)
    
    def draw(self):
        """설정 화면 그리기"""
        self.screen.fill(self.bg_color)
        
        # 제목
        title_text = self.title_font.render("설정", True, self.text_color)
        title_rect = title_text.get_rect(center=(self.width // 2, 40))
        self.screen.blit(title_text, title_rect)
        
        # 패널 배경
        pygame.draw.rect(self.screen, self.panel_color, self.panel_rect, border_radius=10)
        
        # === 오디오 섹션 ===
        self.draw_section_title("오디오", self.audio_y)
        
        # BGM 볼륨
        self.draw_label(f"배경음악 볼륨: {int(self.bgm_volume * 100)}%", self.audio_y + 40)
        self.draw_slider(self.bgm_slider_rect, self.bgm_handle_rect, self.bgm_volume)
        self.draw_toggle_button(self.bgm_toggle_rect, self.bgm_enabled)
        
        # SFX 볼륨
        self.draw_label(f"효과음 볼륨: {int(self.sfx_volume * 100)}%", self.audio_y + 90)
        self.draw_slider(self.sfx_slider_rect, self.sfx_handle_rect, self.sfx_volume)
        self.draw_toggle_button(self.sfx_toggle_rect, self.sfx_enabled)
        
        # === 그래픽 섹션 ===
        self.draw_section_title("그래픽", self.graphics_y)
        
        # 그래픽 품질
        self.draw_label("그래픽 품질:", self.graphics_y + 40)
        for rect, value, name in self.quality_buttons:
            self.draw_option_button(rect, name, self.graphics_quality == value)
        
        # 프레임 레이트
        self.draw_label("프레임 레이트:", self.graphics_y + 90)
        for rect, value, name in self.frame_buttons:
            self.draw_option_button(rect, name, self.frame_rate == value)
        
        # 효과 토글들
        self.draw_label("파티클 효과:", self.graphics_y + 140)
        self.draw_toggle_button(self.particles_toggle_rect, self.enable_particles)
        
        self.draw_label("화면 흔들림:", self.graphics_y + 190)
        self.draw_toggle_button(self.shake_toggle_rect, self.enable_screen_shake)
        
        self.draw_label("데미지 텍스트:", self.graphics_y + 240)
        self.draw_toggle_button(self.damage_text_toggle_rect, self.show_damage_text)
        
        self.draw_label("플로팅 메시지:", self.graphics_y + 290)
        self.draw_toggle_button(self.floating_msg_toggle_rect, self.show_floating_messages)
        
        self.draw_label("충격파 효과:", self.graphics_y + 340)
        self.draw_toggle_button(self.impact_waves_toggle_rect, self.enable_impact_waves)
        
        # === 기타 섹션 ===
        self.draw_section_title("기타", self.misc_y)
        
        self.draw_label("알림:", self.misc_y + 40)
        self.draw_toggle_button(self.notifications_toggle_rect, self.notifications_enabled)
        
        # 하단 버튼들
        mouse_pos = pygame.mouse.get_pos()
        
        # 저장 버튼
        save_color = self.button_hover_color if self.save_button_rect.collidepoint(mouse_pos) else self.button_color
        pygame.draw.rect(self.screen, save_color, self.save_button_rect, border_radius=5)
        save_text = self.button_font.render("저장", True, self.text_color)
        save_text_rect = save_text.get_rect(center=self.save_button_rect.center)
        self.screen.blit(save_text, save_text_rect)
        
        # 취소 버튼
        cancel_color = self.button_hover_color if self.cancel_button_rect.collidepoint(mouse_pos) else self.button_color
        pygame.draw.rect(self.screen, cancel_color, self.cancel_button_rect, border_radius=5)
        cancel_text = self.button_font.render("취소", True, self.text_color)
        cancel_text_rect = cancel_text.get_rect(center=self.cancel_button_rect.center)
        self.screen.blit(cancel_text, cancel_text_rect)
    
    def draw_section_title(self, title, y):
        """섹션 제목 그리기"""
        section_text = self.label_font.render(title, True, self.value_color)
        self.screen.blit(section_text, (self.panel_rect.left + 30, y))
        
        # 밑줄
        line_y = y + 35
        pygame.draw.line(self.screen, self.value_color, 
                        (self.panel_rect.left + 30, line_y), 
                        (self.panel_rect.right - 30, line_y), 2)
    
    def draw_label(self, text, y):
        """라벨 그리기"""
        label_text = self.button_font.render(text, True, self.text_color)
        self.screen.blit(label_text, (self.panel_rect.left + 50, y))
    
    def draw_slider(self, slider_rect, handle_rect, value):
        """슬라이더 그리기"""
        # 배경
        pygame.draw.rect(self.screen, self.slider_bg_color, slider_rect, border_radius=5)
        
        # 채워진 부분
        filled_rect = pygame.Rect(slider_rect.x, slider_rect.y, 
                                  int(slider_rect.width * value), slider_rect.height)
        pygame.draw.rect(self.screen, self.slider_fill_color, filled_rect, border_radius=5)
        
        # 핸들
        pygame.draw.rect(self.screen, self.text_color, handle_rect, border_radius=3)
    
    def draw_toggle_button(self, rect, enabled):
        """토글 버튼 그리기"""
        color = (100, 200, 100) if enabled else (200, 100, 100)
        pygame.draw.rect(self.screen, color, rect, border_radius=5)
        
        text = "ON" if enabled else "OFF"
        toggle_text = self.button_font.render(text, True, self.text_color)
        toggle_text_rect = toggle_text.get_rect(center=rect.center)
        self.screen.blit(toggle_text, toggle_text_rect)
    
    def draw_option_button(self, rect, text, selected):
        """옵션 버튼 그리기 (선택/미선택)"""
        mouse_pos = pygame.mouse.get_pos()
        
        if selected:
            color = (100, 200, 100)
        elif rect.collidepoint(mouse_pos):
            color = self.button_hover_color
        else:
            color = self.button_color
        
        pygame.draw.rect(self.screen, color, rect, border_radius=5)
        
        button_text = self.button_font.render(text, True, self.text_color)
        button_text_rect = button_text.get_rect(center=rect.center)
        self.screen.blit(button_text, button_text_rect)
    
    def handle_event(self, event):
        """이벤트 처리"""
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = event.pos
            
            # 슬라이더 드래그 시작
            if self.bgm_handle_rect.collidepoint(mouse_pos):
                self.dragging_slider = 'bgm'
            elif self.sfx_handle_rect.collidepoint(mouse_pos):
                self.dragging_slider = 'sfx'
            
            # 슬라이더 클릭 (바로 이동)
            elif self.bgm_slider_rect.collidepoint(mouse_pos):
                self.update_slider('bgm', mouse_pos[0])
            elif self.sfx_slider_rect.collidepoint(mouse_pos):
                self.update_slider('sfx', mouse_pos[0])
            
            # 토글 버튼들
            elif self.bgm_toggle_rect.collidepoint(mouse_pos):
                self.bgm_enabled = not self.bgm_enabled
            elif self.sfx_toggle_rect.collidepoint(mouse_pos):
                self.sfx_enabled = not self.sfx_enabled
            elif self.particles_toggle_rect.collidepoint(mouse_pos):
                self.enable_particles = not self.enable_particles
            elif self.shake_toggle_rect.collidepoint(mouse_pos):
                self.enable_screen_shake = not self.enable_screen_shake
            elif self.damage_text_toggle_rect.collidepoint(mouse_pos):
                self.show_damage_text = not self.show_damage_text
            elif self.floating_msg_toggle_rect.collidepoint(mouse_pos):
                self.show_floating_messages = not self.show_floating_messages
            elif self.impact_waves_toggle_rect.collidepoint(mouse_pos):
                self.enable_impact_waves = not self.enable_impact_waves
            elif self.notifications_toggle_rect.collidepoint(mouse_pos):
                self.notifications_enabled = not self.notifications_enabled
            
            # 그래픽 품질 버튼들
            for rect, value, _ in self.quality_buttons:
                if rect.collidepoint(mouse_pos):
                    self.graphics_quality = value
                    self.apply_graphics_quality()
            
            # 프레임 레이트 버튼들
            for rect, value, _ in self.frame_buttons:
                if rect.collidepoint(mouse_pos):
                    self.frame_rate = value
            
            # 저장/취소 버튼
            if self.save_button_rect.collidepoint(mouse_pos):
                return self.save_settings()
            elif self.cancel_button_rect.collidepoint(mouse_pos):
                return 'cancel'
        
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging_slider = None
        
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging_slider:
                self.update_slider(self.dragging_slider, event.pos[0])
        
        return None
    
    def update_slider(self, slider_name, mouse_x):
        """슬라이더 값 업데이트"""
        if slider_name == 'bgm':
            slider_rect = self.bgm_slider_rect
            # 슬라이더 범위 내로 제한
            relative_x = max(0, min(mouse_x - slider_rect.x, slider_rect.width))
            self.bgm_volume = relative_x / slider_rect.width
            # 핸들 위치 업데이트
            self.bgm_handle_rect.x = slider_rect.x + int(self.bgm_volume * slider_rect.width) - 8
        
        elif slider_name == 'sfx':
            slider_rect = self.sfx_slider_rect
            relative_x = max(0, min(mouse_x - slider_rect.x, slider_rect.width))
            self.sfx_volume = relative_x / slider_rect.width
            self.sfx_handle_rect.x = slider_rect.x + int(self.sfx_volume * slider_rect.width) - 8
    
    def apply_graphics_quality(self):
        """그래픽 품질에 따라 세부 설정 자동 조정"""
        if self.graphics_quality == 0:  # 낮음
            self.enable_particles = False
            self.enable_screen_shake = False
            self.show_damage_text = True
            self.show_floating_messages = False
            self.enable_impact_waves = False
            self.ui_update_interval = 4
        elif self.graphics_quality == 1:  # 중간
            self.enable_particles = True
            self.enable_screen_shake = False
            self.show_damage_text = True
            self.show_floating_messages = True
            self.enable_impact_waves = True
            self.ui_update_interval = 3
        elif self.graphics_quality == 2:  # 높음
            self.enable_particles = True
            self.enable_screen_shake = True
            self.show_damage_text = True
            self.show_floating_messages = True
            self.enable_impact_waves = True
            self.ui_update_interval = 2
        elif self.graphics_quality == 3:  # 최고
            self.enable_particles = True
            self.enable_screen_shake = True
            self.show_damage_text = True
            self.show_floating_messages = True
            self.enable_impact_waves = True
            self.ui_update_interval = 1
    
    def save_settings(self):
        """설정 저장"""
        try:
            cursor = self.database.connection.cursor()
            
            sql = """
                UPDATE player_stats SET 
                    bgm_enabled = %s, sfx_enabled = %s, 
                    bgm_volume = %s, sfx_volume = %s,
                    graphics_quality = %s, frame_rate = %s,
                    enable_particles = %s, enable_screen_shake = %s,
                    show_damage_text = %s, show_floating_messages = %s,
                    enable_impact_waves = %s,
                    notifications_enabled = %s, ui_update_interval = %s
                WHERE character_id = %s
            """
            
            cursor.execute(sql, (
                self.bgm_enabled, self.sfx_enabled,
                self.bgm_volume, self.sfx_volume,
                self.graphics_quality, self.frame_rate,
                self.enable_particles, self.enable_screen_shake,
                self.show_damage_text, self.show_floating_messages,
                self.enable_impact_waves,
                self.notifications_enabled, self.ui_update_interval,
                self.character_id
            ))
            
            self.database.connection.commit()
            cursor.close()
            
            return 'saved'
        except Exception as e:
            print(f"설정 저장 오류: {e}")
            return None
