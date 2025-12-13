"""
설정 시스템 모듈

게임 설정 UI 및 기능을 담당합니다:
- 프레임 조절 (60~240 FPS)
- 이펙트 품질 (끄기, 하, 중, 상, 최상)
- 배경음악/효과음 볼륨
- 화면 밝기
- 알림 및 데미지 표시
"""

import pygame
from utils import get_resource_path


class SettingsManager:
    """설정 시스템을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
        # 설정 카테고리
        self.categories = [
            {'id': 'performance', 'name': '성능', 'icon': '⚡'},
            {'id': 'graphics', 'name': '그래픽', 'icon': '🎨'},
            {'id': 'audio', 'name': '오디오', 'icon': '🔊'},
            {'id': 'display', 'name': '화면', 'icon': '💡'},
            {'id': 'ui', 'name': 'UI', 'icon': '📋'}
        ]
        
        self.active_category = 'performance'
        
        # 이펙트 품질 레벨
        self.effect_levels = {
            0: {'name': '끄기', 'particles': 0},
            1: {'name': '하', 'particles': 10},
            2: {'name': '중', 'particles': 30},
            3: {'name': '상', 'particles': 50},
            4: {'name': '최상', 'particles': 100}
        }
    
    def draw_settings_popup(self, screen):
        """설정 팝업 그리기"""
        # 팝업 크기 및 위치
        popup_width = 700
        popup_height = 500
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        
        # 배경 어둡게
        overlay = pygame.Surface((self.game.width, self.game.height))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        
        # 팝업 배경
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, (30, 35, 50), popup_rect, border_radius=12)
        pygame.draw.rect(screen, (100, 150, 200), popup_rect, 3, border_radius=12)
        
        # 폰트
        font_title = self.game.korean_font_large
        font_medium = self.game.korean_font_medium
        font_small = self.game.korean_font_small
        
        # 제목
        title_text = font_title.render('⚙️ 설정', True, (255, 255, 255))
        screen.blit(title_text, (popup_x + 20, popup_y + 15))
        
        # 닫기 버튼
        close_size = 30
        close_x = popup_x + popup_width - close_size - 10
        close_y = popup_y + 10
        close_rect = pygame.Rect(close_x, close_y, close_size, close_size)
        pygame.draw.rect(screen, (200, 50, 50), close_rect, border_radius=5)
        close_text = font_medium.render('✕', True, (255, 255, 255))
        close_text_rect = close_text.get_rect(center=close_rect.center)
        screen.blit(close_text, close_text_rect)
        self.game.settings_close_button_rect = close_rect
        
        # 카테고리 탭
        tab_y = popup_y + 60
        tab_width = 120
        tab_height = 40
        tab_x = popup_x + 20
        
        for category in self.categories:
            tab_rect = pygame.Rect(tab_x, tab_y, tab_width, tab_height)
            
            # 활성 탭 강조
            is_active = category['id'] == self.active_category
            bg_color = (60, 80, 120) if is_active else (45, 50, 65)
            border_color = (100, 150, 200) if is_active else (70, 75, 90)
            
            pygame.draw.rect(screen, bg_color, tab_rect, border_radius=5)
            pygame.draw.rect(screen, border_color, tab_rect, 2, border_radius=5)
            
            tab_text = font_small.render(f"{category['icon']} {category['name']}", True, (255, 255, 255))
            tab_text_rect = tab_text.get_rect(center=tab_rect.center)
            screen.blit(tab_text, tab_text_rect)
            
            # 클릭 영역 저장
            if not hasattr(self.game, 'settings_category_rects'):
                self.game.settings_category_rects = {}
            self.game.settings_category_rects[category['id']] = tab_rect
            
            tab_x += tab_width + 10
        
        # 구분선
        line_y = tab_y + tab_height + 15
        pygame.draw.line(screen, (70, 75, 90), 
                        (popup_x + 20, line_y), 
                        (popup_x + popup_width - 20, line_y), 2)
        
        # 카테고리별 설정 표시
        content_y = line_y + 20
        if self.active_category == 'performance':
            self.draw_performance_settings(screen, popup_x, content_y, popup_width, font_medium, font_small)
        elif self.active_category == 'graphics':
            self.draw_graphics_settings(screen, popup_x, content_y, popup_width, font_medium, font_small)
        elif self.active_category == 'audio':
            self.draw_audio_settings(screen, popup_x, content_y, popup_width, font_medium, font_small)
        elif self.active_category == 'display':
            self.draw_display_settings(screen, popup_x, content_y, popup_width, font_medium, font_small)
        elif self.active_category == 'ui':
            self.draw_ui_settings(screen, popup_x, content_y, popup_width, font_medium, font_small)
    
    def draw_performance_settings(self, screen, x, y, width, font_medium, font_small):
        """성능 설정"""
        # FPS 제한
        label = font_medium.render('프레임 제한 (FPS)', True, (220, 220, 220))
        screen.blit(label, (x + 30, y))
        
        fps_values = [60, 120, 144, 240]
        button_y = y + 30
        button_width = 60
        button_height = 35
        button_x = x + 30
        
        if not hasattr(self.game, 'settings_fps_buttons'):
            self.game.settings_fps_buttons = {}
        
        for fps in fps_values:
            button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
            is_active = self.game.fps_limit == fps
            
            bg_color = (80, 120, 180) if is_active else (50, 55, 70)
            border_color = (120, 160, 220) if is_active else (80, 85, 100)
            
            pygame.draw.rect(screen, bg_color, button_rect, border_radius=5)
            pygame.draw.rect(screen, border_color, button_rect, 2, border_radius=5)
            
            fps_text = font_small.render(str(fps), True, (255, 255, 255))
            fps_text_rect = fps_text.get_rect(center=button_rect.center)
            screen.blit(fps_text, fps_text_rect)
            
            self.game.settings_fps_buttons[fps] = button_rect
            button_x += button_width + 10
        
        # 현재 FPS 표시
        current_fps_text = font_small.render(f'현재: {self.game.fps_limit} FPS', True, (150, 200, 255))
        screen.blit(current_fps_text, (x + 400, y + 38))
    
    def draw_graphics_settings(self, screen, x, y, width, font_medium, font_small):
        """그래픽 설정"""
        # 이펙트 품질
        label = font_medium.render('이펙트 품질', True, (220, 220, 220))
        screen.blit(label, (x + 30, y))
        
        button_y = y + 30
        button_width = 70
        button_height = 35
        button_x = x + 30
        
        if not hasattr(self.game, 'settings_effect_buttons'):
            self.game.settings_effect_buttons = {}
        
        for level, info in self.effect_levels.items():
            button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
            is_active = self.game.effect_quality == level
            
            bg_color = (80, 120, 180) if is_active else (50, 55, 70)
            border_color = (120, 160, 220) if is_active else (80, 85, 100)
            
            pygame.draw.rect(screen, bg_color, button_rect, border_radius=5)
            pygame.draw.rect(screen, border_color, button_rect, 2, border_radius=5)
            
            effect_text = font_small.render(info['name'], True, (255, 255, 255))
            effect_text_rect = effect_text.get_rect(center=button_rect.center)
            screen.blit(effect_text, effect_text_rect)
            
            self.game.settings_effect_buttons[level] = button_rect
            button_x += button_width + 10
        
        # 현재 품질 표시
        current_text = font_small.render(
            f"현재: {self.effect_levels[self.game.effect_quality]['name']}", 
            True, (150, 200, 255)
        )
        screen.blit(current_text, (x + 450, y + 38))
    
    def draw_audio_settings(self, screen, x, y, width, font_medium, font_small):
        """오디오 설정"""
        # 배경음악
        label1 = font_medium.render('배경음악', True, (220, 220, 220))
        screen.blit(label1, (x + 30, y))
        
        # 배경음악 활성화 체크박스
        checkbox_size = 20
        checkbox_x = x + 140
        checkbox_rect = pygame.Rect(checkbox_x, y, checkbox_size, checkbox_size)
        
        bg_color = (80, 120, 180) if self.game.bgm_enabled else (50, 55, 70)
        pygame.draw.rect(screen, bg_color, checkbox_rect, border_radius=3)
        pygame.draw.rect(screen, (120, 160, 220), checkbox_rect, 2, border_radius=3)
        
        if self.game.bgm_enabled:
            check_text = font_small.render('✓', True, (255, 255, 255))
            check_rect = check_text.get_rect(center=checkbox_rect.center)
            screen.blit(check_text, check_rect)
        
        status_text = font_small.render('ON' if self.game.bgm_enabled else 'OFF', True, (100, 255, 100) if self.game.bgm_enabled else (150, 150, 150))
        screen.blit(status_text, (checkbox_x + checkbox_size + 10, y + 2))
        
        self.game.settings_bgm_enabled_checkbox = checkbox_rect
        
        # 음소거 버튼 (스피커 아이콘)
        mute_btn_x = checkbox_x + checkbox_size + 100
        mute_btn_y = y - 2
        mute_btn_width = 80
        mute_btn_height = 24
        mute_btn_rect = pygame.Rect(mute_btn_x, mute_btn_y, mute_btn_width, mute_btn_height)
        
        mute_color = (180, 60, 60) if not self.game.bgm_enabled else (60, 150, 60)
        pygame.draw.rect(screen, mute_color, mute_btn_rect, border_radius=5)
        pygame.draw.rect(screen, (120, 120, 120), mute_btn_rect, 2, border_radius=5)
        
        mute_text = font_small.render('🔇 음소거' if not self.game.bgm_enabled else '🔊 켜기', True, (255, 255, 255))
        mute_text_rect = mute_text.get_rect(center=mute_btn_rect.center)
        screen.blit(mute_text, mute_text_rect)
        
        self.game.settings_bgm_mute_button = mute_btn_rect
        
        # 볼륨 바
        bar_y = y + 35
        bar_width = 300
        bar_height = 10
        bar_x = x + 30
        bar_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        
        # 배경
        pygame.draw.rect(screen, (50, 55, 70), bar_rect, border_radius=5)
        
        # 현재 볼륨 표시
        filled_width = int(bar_width * self.game.bgm_volume)
        filled_rect = pygame.Rect(bar_x, bar_y, filled_width, bar_height)
        pygame.draw.rect(screen, (100, 180, 255), filled_rect, border_radius=5)
        
        # 볼륨 값
        volume_text = font_small.render(f'{int(self.game.bgm_volume * 100)}%', True, (200, 200, 200))
        screen.blit(volume_text, (bar_x + bar_width + 15, y + 30))
        
        self.game.settings_bgm_slider_rect = bar_rect
        
        # 효과음
        y += 95
        label2 = font_medium.render('효과음', True, (220, 220, 220))
        screen.blit(label2, (x + 30, y))
        
        # 효과음 활성화 체크박스
        checkbox_size = 20
        checkbox_x = x + 100
        checkbox_rect = pygame.Rect(checkbox_x, y, checkbox_size, checkbox_size)
        
        bg_color = (80, 120, 180) if self.game.sfx_enabled else (50, 55, 70)
        pygame.draw.rect(screen, bg_color, checkbox_rect, border_radius=3)
        pygame.draw.rect(screen, (120, 160, 220), checkbox_rect, 2, border_radius=3)
        
        if self.game.sfx_enabled:
            check_text = font_small.render('✓', True, (255, 255, 255))
            check_rect = check_text.get_rect(center=checkbox_rect.center)
            screen.blit(check_text, check_rect)
        
        status_text = font_small.render('ON' if self.game.sfx_enabled else 'OFF', True, (100, 255, 100) if self.game.sfx_enabled else (150, 150, 150))
        screen.blit(status_text, (checkbox_x + checkbox_size + 10, y + 2))
        
        self.game.settings_sfx_enabled_checkbox = checkbox_rect
        
        # 음소거 버튼 (스피커 아이콘)
        mute_btn_x = checkbox_x + checkbox_size + 100
        mute_btn_y = y - 2
        mute_btn_width = 80
        mute_btn_height = 24
        mute_btn_rect = pygame.Rect(mute_btn_x, mute_btn_y, mute_btn_width, mute_btn_height)
        
        mute_color = (180, 60, 60) if not self.game.sfx_enabled else (60, 150, 60)
        pygame.draw.rect(screen, mute_color, mute_btn_rect, border_radius=5)
        pygame.draw.rect(screen, (120, 120, 120), mute_btn_rect, 2, border_radius=5)
        
        mute_text = font_small.render('🔇 음소거' if not self.game.sfx_enabled else '🔊 켜기', True, (255, 255, 255))
        mute_text_rect = mute_text.get_rect(center=mute_btn_rect.center)
        screen.blit(mute_text, mute_text_rect)
        
        self.game.settings_sfx_mute_button = mute_btn_rect
        
        # 볼륨 바
        bar_y = y + 35
        bar_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        
        pygame.draw.rect(screen, (50, 55, 70), bar_rect, border_radius=5)
        
        filled_width = int(bar_width * self.game.sfx_volume)
        filled_rect = pygame.Rect(bar_x, bar_y, filled_width, bar_height)
        pygame.draw.rect(screen, (100, 255, 180), filled_rect, border_radius=5)
        
        volume_text = font_small.render(f'{int(self.game.sfx_volume * 100)}%', True, (200, 200, 200))
        screen.blit(volume_text, (bar_x + bar_width + 15, y + 30))
        
        self.game.settings_sfx_slider_rect = bar_rect
    
    def draw_display_settings(self, screen, x, y, width, font_medium, font_small):
        """화면 설정"""
        # 화면 밝기 (0.5~1.5 범위)
        label = font_medium.render('화면 밝기', True, (220, 220, 220))
        screen.blit(label, (x + 30, y))
        
        bar_y = y + 35
        bar_width = 300
        bar_height = 10
        bar_x = x + 30
        bar_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        
        pygame.draw.rect(screen, (50, 55, 70), bar_rect, border_radius=5)
        
        brightness = getattr(self.game, 'screen_brightness', 1.0)
        # 0.5~1.5 범위를 0~1로 정규화
        normalized = (brightness - 0.5) / 1.0
        filled_width = int(bar_width * normalized)
        filled_rect = pygame.Rect(bar_x, bar_y, filled_width, bar_height)
        pygame.draw.rect(screen, (255, 200, 100), filled_rect, border_radius=5)
        
        brightness_text = font_small.render(f'{int(brightness * 100)}%', True, (200, 200, 200))
        screen.blit(brightness_text, (bar_x + bar_width + 15, y + 30))
        
        self.game.settings_brightness_slider_rect = bar_rect
    
    def draw_ui_settings(self, screen, x, y, width, font_medium, font_small):
        """UI 설정"""
        checkbox_size = 20
        checkbox_x = x + 30
        y_offset = y
        
        # 알림 표시
        checkbox_rect1 = pygame.Rect(checkbox_x, y_offset, checkbox_size, checkbox_size)
        
        show_notifications = getattr(self.game, 'show_notifications', True)
        bg_color = (80, 120, 180) if show_notifications else (50, 55, 70)
        pygame.draw.rect(screen, bg_color, checkbox_rect1, border_radius=3)
        pygame.draw.rect(screen, (120, 160, 220), checkbox_rect1, 2, border_radius=3)
        
        if show_notifications:
            check_text = font_small.render('✓', True, (255, 255, 255))
            check_rect = check_text.get_rect(center=checkbox_rect1.center)
            screen.blit(check_text, check_rect)
        
        label1 = font_medium.render('알림 표시', True, (200, 200, 200))
        screen.blit(label1, (checkbox_x + checkbox_size + 10, y_offset))
        
        self.game.settings_notifications_checkbox = checkbox_rect1
        
        # 데미지 표시
        y_offset += 50
        checkbox_rect2 = pygame.Rect(checkbox_x, y_offset, checkbox_size, checkbox_size)
        
        show_damage = getattr(self.game, 'show_damage_numbers', True)
        bg_color = (80, 120, 180) if show_damage else (50, 55, 70)
        pygame.draw.rect(screen, bg_color, checkbox_rect2, border_radius=3)
        pygame.draw.rect(screen, (120, 160, 220), checkbox_rect2, 2, border_radius=3)
        
        if show_damage:
            check_text = font_small.render('✓', True, (255, 255, 255))
            check_rect = check_text.get_rect(center=checkbox_rect2.center)
            screen.blit(check_text, check_rect)
        
        label2 = font_medium.render('데미지 표시', True, (200, 200, 200))
        screen.blit(label2, (checkbox_x + checkbox_size + 10, y_offset))
        
        self.game.settings_damage_checkbox = checkbox_rect2
        
        # 자동 사용 임계값
        y_offset += 60
        label3 = font_medium.render('포션 자동 사용 임계값', True, (220, 220, 220))
        screen.blit(label3, (x + 30, y_offset))
        
        # 임계값 슬라이더 (10%~90% 범위)
        bar_y = y_offset + 35
        bar_width = 300
        bar_height = 10
        bar_x = x + 30
        bar_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        
        pygame.draw.rect(screen, (50, 55, 70), bar_rect, border_radius=5)
        
        threshold = getattr(self.game, 'potion_auto_use_threshold', 0.3)
        # 0.1~0.9 범위를 0~1로 정규화
        normalized = (threshold - 0.1) / 0.8
        filled_width = int(bar_width * normalized)
        filled_rect = pygame.Rect(bar_x, bar_y, filled_width, bar_height)
        pygame.draw.rect(screen, (100, 255, 150), filled_rect, border_radius=5)
        
        threshold_text = font_small.render(f'{int(threshold * 100)}%', True, (200, 200, 200))
        screen.blit(threshold_text, (bar_x + bar_width + 15, y_offset + 30))
        
        help_text = font_small.render('체력/마력이 이 수치 이하일 때 자동 사용', True, (150, 155, 170))
        screen.blit(help_text, (x + 30, bar_y + 20))
        
        self.game.settings_potion_threshold_slider_rect = bar_rect
        
        # 폰트 크기
        y_offset += 100
        label4 = font_medium.render('폰트 크기', True, (220, 220, 220))
        screen.blit(label4, (x + 30, y_offset))
        
        button_y = y_offset + 30
        button_width = 60
        button_height = 35
        button_x = x + 30
        
        if not hasattr(self.game, 'settings_font_buttons'):
            self.game.settings_font_buttons = {}
        
        font_sizes = ['작게', '보통', '크게']
        font_scale_values = [0.85, 1.0, 1.15]
        current_scale = getattr(self.game, 'font_scale', 1.0)
        
        for i, size_name in enumerate(font_sizes):
            button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
            is_active = abs(current_scale - font_scale_values[i]) < 0.01
            
            bg_color = (80, 120, 180) if is_active else (50, 55, 70)
            border_color = (120, 160, 220) if is_active else (80, 85, 100)
            
            pygame.draw.rect(screen, bg_color, button_rect, border_radius=5)
            pygame.draw.rect(screen, border_color, button_rect, 2, border_radius=5)
            
            size_text = font_small.render(size_name, True, (255, 255, 255))
            size_text_rect = size_text.get_rect(center=button_rect.center)
            screen.blit(size_text, size_text_rect)
            
            self.game.settings_font_buttons[font_scale_values[i]] = button_rect
            button_x += button_width + 10
    
    def draw_gradient_rect(self, screen, rect, color1, color2, border_radius=0):
        """그라디언트 배경 그리기"""
        for i in range(rect.height):
            ratio = i / rect.height
            r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
            g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
            b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
            pygame.draw.line(screen, (r, g, b), 
                           (rect.x, rect.y + i), 
                           (rect.x + rect.width, rect.y + i))
        
        if border_radius > 0:
            pygame.draw.rect(screen, color1, rect, border_radius=border_radius)
    
    def handle_settings_click(self, mouse_pos):
        """설정 팝업 클릭 처리"""
        # 닫기 버튼
        if hasattr(self.game, 'settings_close_button_rect'):
            if self.game.settings_close_button_rect.collidepoint(mouse_pos):
                self.game.active_popup = None
                self.save_settings()
                return True
        
        # 카테고리 탭
        if hasattr(self.game, 'settings_category_rects'):
            for category_id, rect in self.game.settings_category_rects.items():
                if rect.collidepoint(mouse_pos):
                    self.active_category = category_id
                    return True
        
        # FPS 버튼
        if hasattr(self.game, 'settings_fps_buttons'):
            for fps, rect in self.game.settings_fps_buttons.items():
                if rect.collidepoint(mouse_pos):
                    self.game.fps_limit = fps
                    return True
        
        # 이펙트 품질 버튼
        if hasattr(self.game, 'settings_effect_buttons'):
            for level, rect in self.game.settings_effect_buttons.items():
                if rect.collidepoint(mouse_pos):
                    self.game.effect_quality = level
                    # 이펙트 설정 즉시 반영
                    effect_info = self.effect_levels.get(level, {'particles': 30})
                    self.game.enable_particles = (level > 0)
                    self.game.enable_screen_shake = (level >= 2)
                    self.game.enable_impact_waves = (level >= 3)
                    return True
        
        # 배경음악 활성화 체크박스
        if hasattr(self.game, 'settings_bgm_enabled_checkbox'):
            if self.game.settings_bgm_enabled_checkbox.collidepoint(mouse_pos):
                self.game.bgm_enabled = not self.game.bgm_enabled
                # 배경음악 볼륨 즉시 업데이트
                if self.game.bgm_enabled:
                    pygame.mixer.music.set_volume(self.game.bgm_volume)
                    if not pygame.mixer.music.get_busy():
                        self.game.play_next_music()
                else:
                    pygame.mixer.music.set_volume(0)
                return True
        
        # 배경음악 음소거 버튼
        if hasattr(self.game, 'settings_bgm_mute_button'):
            if self.game.settings_bgm_mute_button.collidepoint(mouse_pos):
                self.game.bgm_enabled = not self.game.bgm_enabled
                # 배경음악 볼륨 즉시 업데이트
                if self.game.bgm_enabled:
                    pygame.mixer.music.set_volume(self.game.bgm_volume)
                    if not pygame.mixer.music.get_busy():
                        self.game.play_next_music()
                else:
                    pygame.mixer.music.set_volume(0)
                return True
        
        # 효과음 활성화 체크박스
        if hasattr(self.game, 'settings_sfx_enabled_checkbox'):
            if self.game.settings_sfx_enabled_checkbox.collidepoint(mouse_pos):
                self.game.sfx_enabled = not self.game.sfx_enabled
                # 사운드 볼륨 업데이트
                if hasattr(self.game, 'hit_sound') and self.game.hit_sound:
                    self.game.hit_sound.set_volume(self.game.sfx_volume if self.game.sfx_enabled else 0)
                if hasattr(self.game, 'mercenary_hit_sound') and self.game.mercenary_hit_sound:
                    self.game.mercenary_hit_sound.set_volume((self.game.sfx_volume * 0.5) if self.game.sfx_enabled else 0)
                return True
        
        # 효과음 음소거 버튼
        if hasattr(self.game, 'settings_sfx_mute_button'):
            if self.game.settings_sfx_mute_button.collidepoint(mouse_pos):
                self.game.sfx_enabled = not self.game.sfx_enabled
                # 사운드 볼륨 업데이트
                if hasattr(self.game, 'hit_sound') and self.game.hit_sound:
                    self.game.hit_sound.set_volume(self.game.sfx_volume if self.game.sfx_enabled else 0)
                if hasattr(self.game, 'mercenary_hit_sound') and self.game.mercenary_hit_sound:
                    self.game.mercenary_hit_sound.set_volume((self.game.sfx_volume * 0.5) if self.game.sfx_enabled else 0)
                return True
        
        # 알림 표시 체크박스
        if hasattr(self.game, 'settings_notifications_checkbox'):
            if self.game.settings_notifications_checkbox.collidepoint(mouse_pos):
                self.game.show_notifications = not getattr(self.game, 'show_notifications', True)
                return True
        
        # 데미지 표시 체크박스
        if hasattr(self.game, 'settings_damage_checkbox'):
            if self.game.settings_damage_checkbox.collidepoint(mouse_pos):
                self.game.show_damage_numbers = not getattr(self.game, 'show_damage_numbers', True)
                return True
        
        # 폰트 크기 버튼
        if hasattr(self.game, 'settings_font_buttons'):
            for scale, rect in self.game.settings_font_buttons.items():
                if rect.collidepoint(mouse_pos):
                    self.game.font_scale = scale
                    # 폰트 재로드
                    self.reload_fonts()
                    return True
        
        # 슬라이더 클릭 시 즉시 조절 (드래그가 아닌 클릭도 처리)
        # BGM 슬라이더 클릭
        if hasattr(self.game, 'settings_bgm_slider_rect'):
            rect = self.game.settings_bgm_slider_rect
            if rect.collidepoint(mouse_pos):
                relative_x = mouse_pos[0] - rect.x
                self.game.bgm_volume = max(0.0, min(1.0, relative_x / rect.width))
                if self.game.bgm_enabled:
                    pygame.mixer.music.set_volume(self.game.bgm_volume)
                return True
        
        # SFX 슬라이더 클릭
        if hasattr(self.game, 'settings_sfx_slider_rect'):
            rect = self.game.settings_sfx_slider_rect
            if rect.collidepoint(mouse_pos):
                relative_x = mouse_pos[0] - rect.x
                self.game.sfx_volume = max(0.0, min(1.0, relative_x / rect.width))
                if hasattr(self.game, 'hit_sound') and self.game.hit_sound:
                    self.game.hit_sound.set_volume(self.game.sfx_volume if self.game.sfx_enabled else 0)
                if hasattr(self.game, 'mercenary_hit_sound') and self.game.mercenary_hit_sound:
                    self.game.mercenary_hit_sound.set_volume((self.game.sfx_volume * 0.5) if self.game.sfx_enabled else 0)
                return True
        
        # 밝기 슬라이더 클릭
        if hasattr(self.game, 'settings_brightness_slider_rect'):
            rect = self.game.settings_brightness_slider_rect
            if rect.collidepoint(mouse_pos):
                relative_x = mouse_pos[0] - rect.x
                normalized = max(0.0, min(1.0, relative_x / rect.width))
                self.game.screen_brightness = 0.5 + (normalized * 1.0)
                return True
        
        # 포션 자동 사용 임계값 슬라이더 클릭
        if hasattr(self.game, 'settings_potion_threshold_slider_rect'):
            rect = self.game.settings_potion_threshold_slider_rect
            if rect.collidepoint(mouse_pos):
                relative_x = mouse_pos[0] - rect.x
                normalized = max(0.0, min(1.0, relative_x / rect.width))
                self.game.potion_auto_use_threshold = 0.1 + (normalized * 0.8)  # 10%~90%
                # 인벤토리의 모든 포션 임계값 업데이트
                for item_id, item_data in self.game.inventory.items():
                    if item_data.get('auto_use', False):
                        item_data['threshold'] = self.game.potion_auto_use_threshold
                return True
        
        return False
    
    def reload_fonts(self):
        """폰트 크기 재조정"""
        import pygame
        from utils import get_resource_path
        
        scale = getattr(self.game, 'font_scale', 1.0)
        font_path = get_resource_path('fonts/NanumGothic.ttf')
        
        try:
            self.game.korean_font_small = pygame.font.Font(font_path, int(14 * scale))
            self.game.korean_font = pygame.font.Font(font_path, int(16 * scale))
            self.game.korean_font_medium = pygame.font.Font(font_path, int(20 * scale))
            self.game.korean_font_large = pygame.font.Font(font_path, int(24 * scale))
            self.game.korean_font_title = pygame.font.Font(font_path, int(32 * scale))
            
            # 이모지 폰트도 조정
            emoji_font_path = get_resource_path('fonts/NotoColorEmoji.ttf')
            self.game.emoji_font_small = pygame.font.Font(emoji_font_path, int(14 * scale))
            self.game.emoji_font = pygame.font.Font(emoji_font_path, int(16 * scale))
            self.game.emoji_font_medium = pygame.font.Font(emoji_font_path, int(20 * scale))
            self.game.emoji_font_large = pygame.font.Font(emoji_font_path, int(24 * scale))
            
            self.game.add_system_log(f"폰트 크기 변경: {int(scale * 100)}%")
        except:
            pass
    
    def handle_settings_drag(self, mouse_pos):
        """설정 슬라이더 드래그 처리"""
        # BGM 슬라이더
        if hasattr(self.game, 'settings_bgm_slider_rect'):
            rect = self.game.settings_bgm_slider_rect
            if rect.collidepoint(mouse_pos):
                relative_x = mouse_pos[0] - rect.x
                self.game.bgm_volume = max(0.0, min(1.0, relative_x / rect.width))
                # 배경음악이 켜져있으면 볼륨 즉시 반영
                if self.game.bgm_enabled:
                    pygame.mixer.music.set_volume(self.game.bgm_volume)
                return True
        
        # SFX 슬라이더
        if hasattr(self.game, 'settings_sfx_slider_rect'):
            rect = self.game.settings_sfx_slider_rect
            if rect.collidepoint(mouse_pos):
                relative_x = mouse_pos[0] - rect.x
                self.game.sfx_volume = max(0.0, min(1.0, relative_x / rect.width))
                if hasattr(self.game, 'hit_sound') and self.game.hit_sound:
                    self.game.hit_sound.set_volume(self.game.sfx_volume if self.game.sfx_enabled else 0)
                if hasattr(self.game, 'mercenary_hit_sound') and self.game.mercenary_hit_sound:
                    self.game.mercenary_hit_sound.set_volume((self.game.sfx_volume * 0.5) if self.game.sfx_enabled else 0)
                return True
        
        # 밝기 슬라이더 (0.5~1.5 범위)
        if hasattr(self.game, 'settings_brightness_slider_rect'):
            rect = self.game.settings_brightness_slider_rect
            if rect.collidepoint(mouse_pos):
                relative_x = mouse_pos[0] - rect.x
                normalized = max(0.0, min(1.0, relative_x / rect.width))
                self.game.screen_brightness = 0.5 + (normalized * 1.0)  # 0.5~1.5
                return True
        
        # 포션 자동 사용 임계값 슬라이더 (10%~90% 범위)
        if hasattr(self.game, 'settings_potion_threshold_slider_rect'):
            rect = self.game.settings_potion_threshold_slider_rect
            if rect.collidepoint(mouse_pos):
                relative_x = mouse_pos[0] - rect.x
                normalized = max(0.0, min(1.0, relative_x / rect.width))
                self.game.potion_auto_use_threshold = 0.1 + (normalized * 0.8)  # 10%~90%
                # 인벤토리의 모든 포션 임계값 업데이트
                for item_id, item_data in self.game.inventory.items():
                    if item_data.get('auto_use', False):
                        item_data['threshold'] = self.game.potion_auto_use_threshold
                return True
        
        return False
    
    def save_settings(self):
        """설정 저장"""
        try:
            cursor = self.game.db.connection.cursor()
            cursor.execute("""
                UPDATE player_stats 
                SET fps_limit = %s, bgm_enabled = %s, bgm_volume = %s, sfx_volume = %s, sfx_enabled = %s,
                    effect_quality = %s, screen_brightness = %s,
                    show_notifications = %s, show_damage_numbers = %s, font_scale = %s,
                    potion_auto_use_threshold = %s
                WHERE user_id = %s
            """, (
                self.game.fps_limit,
                self.game.bgm_enabled,
                self.game.bgm_volume,
                self.game.sfx_volume,
                self.game.sfx_enabled,
                getattr(self.game, 'effect_quality', 2),
                getattr(self.game, 'screen_brightness', 1.0),
                getattr(self.game, 'show_notifications', True),
                getattr(self.game, 'show_damage_numbers', True),
                getattr(self.game, 'font_scale', 1.0),
                getattr(self.game, 'potion_auto_use_threshold', 0.3),
                self.game.user['id']
            ))
            self.game.db.connection.commit()
            cursor.close()
            self.game.add_system_log("설정이 저장되었습니다.")
        except Exception as e:
            self.game.add_system_log(f"설정 저장 실패: {e}")
