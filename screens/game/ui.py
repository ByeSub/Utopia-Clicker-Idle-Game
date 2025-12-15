"""
UI 렌더링 모듈

게임 화면의 모든 UI 요소를 그리는 기능을 담당합니다:
- 배경 및 그라디언트
- 상단 정보바 (골드, 다이아, HP/MP 게이지)
- 메뉴바
- 툴팁
- 팝업창
- 파티클 효과
"""

import pygame
import random
from utils import get_resource_path


class UIRenderer:
    """UI 렌더링을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        self.width = game_screen.width
        self.height = game_screen.height
        
        # 폰트는 game_screen에서 이미 로드됨
        self.korean_font_small = game_screen.korean_font_small
        self.korean_font = game_screen.korean_font
        self.korean_font_tiny = game_screen.korean_font_tiny
        
    def draw_gradient_rect(self, surface, rect, color_top, color_bottom, border_radius=0):
        """그라디언트 사각형 그리기"""
        def clamp_color(c):
            return max(0, min(255, c))
        
        for y in range(rect.height):
            progress = y / rect.height
            r = int(color_top[0] * (1 - progress) + color_bottom[0] * progress)
            g = int(color_top[1] * (1 - progress) + color_bottom[1] * progress)
            b = int(color_top[2] * (1 - progress) + color_bottom[2] * progress)
            color = (clamp_color(r), clamp_color(g), clamp_color(b))
            pygame.draw.line(surface, color, (rect.x, rect.y + y), (rect.x + rect.width, rect.y + y))
        
        if border_radius > 0:
            pygame.draw.rect(surface, color_bottom, rect, 2, border_radius=border_radius)
    
    def draw_background(self, screen):
        """배경 그리기"""
        if self.game.background_image:
            screen.blit(self.game.background_image, (0, 0))
        else:
            # 그라디언트 배경 (폴백)
            for y in range(self.height):
                color_value = int(40 + (y / self.height) * 20)
                pygame.draw.line(screen, (color_value - 10, color_value - 5, color_value + 20), 
                                 (0, y), (self.width, y))
    
    def draw_menu_bar(self, screen):
        """상단 메뉴바 그리기"""
        g = self.game
        menu_bar_height = 30
        menu_bar_rect = pygame.Rect(0, 0, self.width, menu_bar_height)
        
        # 메뉴바 배경 (어두운 그라디언트)
        self.draw_gradient_rect(screen, menu_bar_rect, (25, 30, 40), (20, 25, 35))
        pygame.draw.line(screen, (60, 70, 90), (0, menu_bar_height - 1), (self.width, menu_bar_height - 1), 1)
        
        # 폰트
        menu_font = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 14)
        
        # 메뉴 항목 정의 (구현된 기능만)
        menus = [
            ('mercenary', '용병(C)'),
            ('inventory', '인벤토리(I)'),
            ('quest', '퀘스트(Q)'),
            ('skills', '스킬(K)'),
            ('build', '빌드(B)'),
            ('lore', '사전(L)'),
            ('dungeon', '던전(D)'),
            ('conqueror', '정복자(M)'),
            ('achievement', '업적(U)'),
            ('title', '칭호(T)'),
            ('shop', '상점(S)'),
            ('market', '우편함(O)'),
            ('settings', '설정')
        ]
        
        # 메뉴 버튼 그리기
        x_offset = 10
        mouse_pos = pygame.mouse.get_pos()
        g.menu_bar_rects = {}
        
        for menu_id, menu_text in menus:
            text_surface = menu_font.render(menu_text, True, (200, 210, 220))
            text_width = text_surface.get_width()
            button_width = text_width + 20
            button_rect = pygame.Rect(x_offset, 3, button_width, menu_bar_height - 6)
            
            # 마우스 오버 효과
            if button_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (40, 50, 70), button_rect, border_radius=3)
            
            # 열린 메뉴 강조
            if g.menu_bar_open == menu_id:
                pygame.draw.rect(screen, (50, 70, 100), button_rect, border_radius=3)
            
            # 텍스트 그리기
            text_rect = text_surface.get_rect(center=button_rect.center)
            screen.blit(text_surface, text_rect)
            
            # 버튼 영역 저장
            g.menu_bar_rects[menu_id] = button_rect
            x_offset += button_width + 5
    
    def draw_top_info_bar(self, screen):
        """상단 정보바 그리기 (골드, 다이아, HP/MP 게이지)"""
        g = self.game
        info_text = g.get_top_info_text()
        
        # 배경 패널 (그라디언트 효과)
        info_rect = pygame.Rect(10, 40, self.width - 20, 35)
        self.draw_gradient_rect(screen, info_rect, (45, 45, 70), (35, 35, 55))
        pygame.draw.rect(screen, (80, 120, 180), info_rect, 2, border_radius=5)
        
        # 그림자 효과
        shadow_surface = self.korean_font_small.render(info_text, True, (0, 0, 0))
        screen.blit(shadow_surface, (16, 49))
        
        # 텍스트
        top_info_surface = self.korean_font_small.render(info_text, True, (220, 240, 255))
        screen.blit(top_info_surface, (15, 48))
        
        # 상자 레벨 텍스트 위치 계산 및 툴팁 표시
        box_level_text = f"상자레벨: Lv.{g.box_level}"
        box_level_start_idx = info_text.rfind(box_level_text)
        
        if box_level_start_idx != -1:
            # 상자 레벨 텍스트 앞부분까지의 너비 계산
            text_before_box_level = info_text[:box_level_start_idx]
            text_before_width = self.korean_font_small.size(text_before_box_level)[0]
            box_level_width = self.korean_font_small.size(box_level_text)[0]
            
            # 상자 레벨 텍스트 영역
            box_level_rect = pygame.Rect(15 + text_before_width, 48, box_level_width, 20)
            
            # 마우스 위치 확인
            mouse_pos = pygame.mouse.get_pos()
            if box_level_rect.collidepoint(mouse_pos):
                # 툴팁 표시
                tooltip_lines = [
                    f"현재 클릭횟수: {g.box_open_count}",
                    "",
                    "Lv1: 0~99 클릭 - 언커먼 포함",
                    "Lv2: 100~399 클릭 - 언커먼 제외",
                    "Lv3: 400~699 클릭 - 커먼 제외",
                    "Lv4: 700~999 클릭 - 레어 제외",
                    "Lv5: 1000+ 클릭 - 에픽 제외"
                ]
                
                # 툴팁 크기 계산
                tooltip_font = self.korean_font_small
                line_height = 22
                tooltip_padding = 10
                max_line_width = max(tooltip_font.size(line)[0] for line in tooltip_lines)
                tooltip_width = max_line_width + tooltip_padding * 2
                tooltip_height = len(tooltip_lines) * line_height + tooltip_padding * 2
                
                # 툴팁 위치 (마우스 아래)
                tooltip_x = mouse_pos[0] + 10
                tooltip_y = mouse_pos[1] + 10
                
                # 화면 밖으로 나가지 않도록 조정
                if tooltip_x + tooltip_width > self.width:
                    tooltip_x = mouse_pos[0] - tooltip_width - 10
                if tooltip_y + tooltip_height > self.height:
                    tooltip_y = mouse_pos[1] - tooltip_height - 10
                
                # 툴팁 배경
                tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
                pygame.draw.rect(screen, (30, 30, 40, 240), tooltip_rect, border_radius=5)
                pygame.draw.rect(screen, (100, 150, 200), tooltip_rect, 2, border_radius=5)
                
                # 툴팁 텍스트
                for i, line in enumerate(tooltip_lines):
                    text_surface = tooltip_font.render(line, True, (220, 240, 255))
                    screen.blit(text_surface, (tooltip_x + tooltip_padding, tooltip_y + tooltip_padding + i * line_height))
        
    
    def draw_hp_mp_gauges(self, screen):
        """HP/MP 게이지 그리기"""
        g = self.game
        info_text = g.get_top_info_text()
        top_info_surface = self.korean_font_small.render(info_text, True, (220, 240, 255))
        
        gauge_y = 47
        gauge_height = 18
        gauge_spacing = 8
        text_width = top_info_surface.get_width()
        
        # HP 게이지
        hp_gauge_x = 15 + text_width + 20
        hp_gauge_width = 180
        hp_percent = g.player_hp / g.player_max_hp if g.player_max_hp > 0 else 0
        
        pygame.draw.rect(screen, (40, 40, 40), (hp_gauge_x, gauge_y, hp_gauge_width, gauge_height), border_radius=3)
        
        if hp_percent > 0:
            hp_fill_width = int(hp_gauge_width * hp_percent)
            if hp_percent > 0.6:
                hp_color = (50, 200, 50)
            elif hp_percent > 0.3:
                hp_color = (220, 200, 50)
            else:
                hp_color = (220, 50, 50)
            pygame.draw.rect(screen, hp_color, (hp_gauge_x, gauge_y, hp_fill_width, gauge_height), border_radius=3)
        
        pygame.draw.rect(screen, (100, 100, 100), (hp_gauge_x, gauge_y, hp_gauge_width, gauge_height), 2, border_radius=3)
        
        hp_font = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 12)
        hp_text = hp_font.render(f"HP: {g.player_hp}/{g.player_max_hp}", True, (255, 255, 255))
        hp_text_rect = hp_text.get_rect(center=(hp_gauge_x + hp_gauge_width // 2, gauge_y + gauge_height // 2))
        screen.blit(hp_text, hp_text_rect)
        
        # MP 게이지
        mp_gauge_x = hp_gauge_x + hp_gauge_width + gauge_spacing
        mp_gauge_width = 180
        mp_percent = g.player_mp / g.player_max_mp if g.player_max_mp > 0 else 0
        
        pygame.draw.rect(screen, (40, 40, 40), (mp_gauge_x, gauge_y, mp_gauge_width, gauge_height), border_radius=3)
        
        if mp_percent > 0:
            mp_fill_width = int(mp_gauge_width * mp_percent)
            mp_color = (50, 100, 220)
            pygame.draw.rect(screen, mp_color, (mp_gauge_x, gauge_y, mp_fill_width, gauge_height), border_radius=3)
        
        pygame.draw.rect(screen, (100, 100, 100), (mp_gauge_x, gauge_y, mp_gauge_width, gauge_height), 2, border_radius=3)
        
        mp_text = hp_font.render(f"MP: {g.player_mp}/{g.player_max_mp}", True, (255, 255, 255))
        mp_text_rect = mp_text.get_rect(center=(mp_gauge_x + mp_gauge_width // 2, gauge_y + gauge_height // 2))
        screen.blit(mp_text, mp_text_rect)
        
        # 세트 보너스 정보 표시 (MP 게이지 오른쪽)
        if hasattr(g, 'set_bonuses') and g.set_bonuses:
            set_info_x = mp_gauge_x + mp_gauge_width + 20
            set_info_y = gauge_y
            
            set_font = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 11)
            for set_name, set_data in g.set_bonuses.items():
                pieces = set_data['pieces']
                set_text = set_font.render(f"[{set_name}×{pieces}]", True, (180, 230, 255))
                screen.blit(set_text, (set_info_x, set_info_y))
                set_info_x += set_text.get_width() + 8
    
    def draw_floating_messages(self, screen):
        """플로팅 메시지 그리기 (자동저장, 획득 등)"""
        g = self.game
        font_message = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 20)
        for text, x, y, timer, color in g.floating_messages:
            alpha = min(255, int(255 * (timer / 3.0)))
            message_surface = font_message.render(text, True, color)
            message_surface.set_alpha(alpha)
            screen.blit(message_surface, (x, y))
    
    def draw_notifications(self, screen, notifications):
        """
        알림 그리기 (화면 상단 중앙)
        
        Args:
            screen: Pygame 화면 객체
            notifications: 알림 리스트 [(text, timer, color), ...]
        """
        y_offset = 90
        for text, timer, color in notifications:
            alpha = min(255, int(255 * (timer / 3.0)))
            
            # 배경 박스
            notification_font = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 24)
            text_surface = notification_font.render(text, True, color)
            text_width = text_surface.get_width()
            text_height = text_surface.get_height()
            
            box_width = text_width + 40
            box_height = text_height + 20
            box_x = (self.width - box_width) // 2
            box_y = y_offset
            
            # 배경 박스 (반투명)
            box_surface = pygame.Surface((box_width, box_height), pygame.SRCALPHA)
            box_surface.set_alpha(int(alpha * 0.9))
            pygame.draw.rect(box_surface, (40, 40, 60), (0, 0, box_width, box_height), border_radius=10)
            pygame.draw.rect(box_surface, color, (0, 0, box_width, box_height), 3, border_radius=10)
            screen.blit(box_surface, (box_x, box_y))
            
            # 텍스트
            text_surface.set_alpha(alpha)
            screen.blit(text_surface, (box_x + 20, box_y + 10))
            
            y_offset += box_height + 10
    
    def draw_particles(self, screen, particles):
        """
        파티클 효과 그리기
        
        Args:
            screen: Pygame 화면 객체
            particles: 파티클 리스트 [(x, y, vx, vy, life, color), ...]
        """
        for particle in particles:
            x, y, vx, vy, life, color = particle
            particle_alpha = int(255 * (life / 0.6))
            particle_size = max(2, int(6 * (life / 0.6)))
            particle_surface = pygame.Surface((particle_size * 2, particle_size * 2), pygame.SRCALPHA)
            particle_surface.set_alpha(particle_alpha)
            pygame.draw.circle(particle_surface, color, (particle_size, particle_size), particle_size)
            screen.blit(particle_surface, (int(x - particle_size), int(y - particle_size)))
    
    def draw_impact_waves(self, screen, waves):
        """
        충격파 효과 그리기
        
        Args:
            screen: Pygame 화면 객체
            waves: 충격파 리스트 [(x, y, radius, alpha), ...]
        """
        for wave in waves:
            x, y, radius, alpha = wave
            wave_surface = pygame.Surface((int(radius * 2), int(radius * 2)), pygame.SRCALPHA)
            wave_alpha = max(0, int(alpha))
            pygame.draw.circle(wave_surface, (255, 200, 100, wave_alpha), 
                             (int(radius), int(radius)), int(radius), 3)
            screen.blit(wave_surface, (int(x - radius), int(y - radius)))
    
    def draw_screen_shake(self, intensity):
        """
        화면 흔들림 효과 계산
        
        Args:
            intensity: 흔들림 강도
            
        Returns:
            (offset_x, offset_y): 흔들림 오프셋
        """
        if intensity > 0:
            offset_x = random.randint(-int(intensity), int(intensity))
            offset_y = random.randint(-int(intensity), int(intensity))
            return offset_x, offset_y
        return 0, 0
    
    def draw_dungeon_ui(self, screen, monster_name, monster_level, monster_hp, monster_max_hp):
        """
        던전 UI 그리기 (몬스터 정보 + 퇴장 버튼)
        
        Args:
            screen: Pygame 화면 객체
            monster_name: 몬스터 이름
            monster_level: 몬스터 레벨
            monster_hp: 몬스터 현재 HP
            monster_max_hp: 몬스터 최대 HP
            
        Returns:
            exit_button_rect: 퇴장 버튼 영역
        """
        # 퇴장 버튼
        exit_button = pygame.Rect(self.width - 150, 10, 130, 40)
        pygame.draw.rect(screen, (180, 50, 50), exit_button, border_radius=8)
        pygame.draw.rect(screen, (255, 100, 100), exit_button, 2, border_radius=8)
        exit_text = self.korean_font_small.render('🚪 던전 퇴장', True, (255, 255, 255))
        exit_text_rect = exit_text.get_rect(center=exit_button.center)
        screen.blit(exit_text, exit_text_rect)
        
        # 몬스터 정보
        if monster_name:
            monster_info_rect = pygame.Rect(10, 10, 400, 50)
            pygame.draw.rect(screen, (40, 40, 60, 200), monster_info_rect, border_radius=8)
            pygame.draw.rect(screen, (100, 150, 200), monster_info_rect, 2, border_radius=8)
            
            monster_name_text = self.korean_font.render(f'{monster_name} Lv.{monster_level}', True, (255, 200, 50))
            screen.blit(monster_name_text, (20, 15))
            
            # HP 바
            hp_bar_width = 350
            hp_bar_height = 15
            hp_bar_x = 20
            hp_bar_y = 40
            hp_bar_bg = pygame.Rect(hp_bar_x, hp_bar_y, hp_bar_width, hp_bar_height)
            pygame.draw.rect(screen, (60, 20, 20), hp_bar_bg, border_radius=5)
            
            hp_pct = monster_hp / monster_max_hp if monster_max_hp > 0 else 0
            hp_bar_fill = pygame.Rect(hp_bar_x, hp_bar_y, int(hp_bar_width * hp_pct), hp_bar_height)
            pygame.draw.rect(screen, (200, 50, 50), hp_bar_fill, border_radius=5)
            pygame.draw.rect(screen, (150, 150, 150), hp_bar_bg, 2, border_radius=5)
            
            hp_text = self.korean_font_tiny.render(f'{monster_hp:,} / {monster_max_hp:,}', True, (255, 255, 255))
            screen.blit(hp_text, (hp_bar_x + hp_bar_width // 2 - hp_text.get_width() // 2, hp_bar_y + 1))
        
        return exit_button
    
    def draw_tooltip(self, screen, text_lines, mouse_pos, colors=None):
        """
        범용 툴팁 그리기
        
        Args:
            screen: Pygame 화면 객체
            text_lines: 텍스트 라인 리스트
            mouse_pos: 마우스 위치 (x, y)
            colors: 색상 리스트 (None이면 기본 흰색)
        """
        if not text_lines:
            return
        
        tooltip_font = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 14)
        
        # 툴팁 크기 계산
        max_width = 0
        line_height = 18
        for line in text_lines:
            text_surface = tooltip_font.render(line, True, (255, 255, 255))
            max_width = max(max_width, text_surface.get_width())
        
        tooltip_width = max_width + 20
        tooltip_height = len(text_lines) * line_height + 10
        
        # 툴팁 위치 (마우스 오른쪽 아래, 화면 밖으로 나가지 않도록)
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        if tooltip_x + tooltip_width > self.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        # 툴팁 배경
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        tooltip_surface = pygame.Surface((tooltip_width, tooltip_height), pygame.SRCALPHA)
        pygame.draw.rect(tooltip_surface, (30, 30, 40, 240), (0, 0, tooltip_width, tooltip_height), border_radius=5)
        pygame.draw.rect(tooltip_surface, (100, 150, 200), (0, 0, tooltip_width, tooltip_height), 2, border_radius=5)
        screen.blit(tooltip_surface, (tooltip_x, tooltip_y))
        
        # 텍스트 그리기
        y_offset = 5
        for i, line in enumerate(text_lines):
            color = colors[i] if colors and i < len(colors) else (255, 255, 255)
            text_surface = tooltip_font.render(line, True, color)
            screen.blit(text_surface, (tooltip_x + 10, tooltip_y + y_offset))
            y_offset += line_height
