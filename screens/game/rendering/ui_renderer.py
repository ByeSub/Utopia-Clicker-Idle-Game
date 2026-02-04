# -*- coding: utf-8 -*-
"""
UI 컴포넌트 렌더러
게임 UI의 작은 컴포넌트들을 렌더링
"""
import pygame


class UIComponentRenderer:
    """UI 컴포넌트 렌더링을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스에 대한 참조
        """
        self.game = game_screen
    
    def draw_gradient_rect(self, surface, rect, color_top, color_bottom, border_radius=0):
        """그라데이션 사각형 그리기"""
        if rect.height == 0:
            return
        
        for i in range(rect.height):
            ratio = i / rect.height
            r = int(color_top[0] + (color_bottom[0] - color_top[0]) * ratio)
            g = int(color_top[1] + (color_bottom[1] - color_top[1]) * ratio)
            b = int(color_top[2] + (color_bottom[2] - color_top[2]) * ratio)
            
            pygame.draw.line(surface, (r, g, b), 
                           (rect.x, rect.y + i), 
                           (rect.x + rect.width, rect.y + i))
        
        if border_radius > 0:
            # 모서리 처리 (간단한 구현)
            pygame.draw.rect(surface, color_top, rect, border_radius=border_radius, width=0)
    
    def draw_progress_bar(self, screen, x, y, width, height, current, maximum, 
                         bg_color=(50, 50, 50), fg_color=(100, 200, 100), 
                         border_color=(200, 200, 200), show_text=True):
        """진행 바 그리기"""
        # 배경
        bg_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(screen, bg_color, bg_rect, border_radius=5)
        
        # 진행 바
        if maximum > 0:
            progress = min(1.0, current / maximum)
            fg_width = int(width * progress)
            if fg_width > 0:
                fg_rect = pygame.Rect(x, y, fg_width, height)
                pygame.draw.rect(screen, fg_color, fg_rect, border_radius=5)
        
        # 테두리
        pygame.draw.rect(screen, border_color, bg_rect, 2, border_radius=5)
        
        # 텍스트
        if show_text:
            text = self.game.korean_font_small.render(f'{int(current)}/{int(maximum)}', True, (255, 255, 255))
            text_rect = text.get_rect(center=(x + width//2, y + height//2))
            screen.blit(text, text_rect)
    
    def draw_button(self, screen, rect, text, is_hovered=False, is_disabled=False,
                   bg_color=(60, 60, 80), hover_color=(80, 80, 100), 
                   disabled_color=(40, 40, 40), text_color=(255, 255, 255)):
        """버튼 그리기"""
        if is_disabled:
            color = disabled_color
            text_col = (100, 100, 100)
        elif is_hovered:
            color = hover_color
            text_col = text_color
        else:
            color = bg_color
            text_col = text_color
        
        pygame.draw.rect(screen, color, rect, border_radius=8)
        pygame.draw.rect(screen, (100, 100, 120), rect, 2, border_radius=8)
        
        button_text = self.game.korean_font.render(text, True, text_col)
        text_rect = button_text.get_rect(center=rect.center)
        screen.blit(button_text, text_rect)
    
    def draw_icon_button(self, screen, rect, icon_surface, is_hovered=False):
        """아이콘 버튼 그리기"""
        color = (80, 80, 100) if is_hovered else (60, 60, 80)
        
        pygame.draw.rect(screen, color, rect, border_radius=8)
        pygame.draw.rect(screen, (100, 100, 120), rect, 2, border_radius=8)
        
        if icon_surface:
            icon_rect = icon_surface.get_rect(center=rect.center)
            screen.blit(icon_surface, icon_rect)
    
    def draw_notification(self, screen, text, x, y, color=(255, 255, 100)):
        """알림 텍스트 그리기"""
        # 반투명 배경
        text_surface = self.game.korean_font.render(text, True, color)
        text_rect = text_surface.get_rect(center=(x, y))
        
        bg_rect = text_rect.inflate(20, 10)
        bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
        bg_surface.fill((0, 0, 0, 150))
        
        screen.blit(bg_surface, bg_rect)
        screen.blit(text_surface, text_rect)
    
    def draw_floating_text(self, screen, text, x, y, color=(255, 255, 255), 
                          font_size='medium', alpha=255):
        """떠다니는 텍스트 그리기 (데미지, 골드 등)"""
        if font_size == 'small':
            font = self.game.korean_font_small
        elif font_size == 'large':
            font = self.game.korean_font_large
        elif font_size == 'xl':
            font = self.game.korean_font_xl
        else:
            font = self.game.korean_font_medium
        
        text_surface = font.render(text, True, color)
        
        if alpha < 255:
            text_surface.set_alpha(alpha)
        
        text_rect = text_surface.get_rect(center=(x, y))
        screen.blit(text_surface, text_rect)
    
    def draw_tooltip_box(self, screen, rect, title, content_lines, 
                        title_color=(255, 215, 0), text_color=(220, 220, 220)):
        """툴팁 박스 그리기"""
        # 배경
        pygame.draw.rect(screen, (40, 40, 60), rect, border_radius=8)
        pygame.draw.rect(screen, (100, 200, 255), rect, 2, border_radius=8)
        
        y_offset = rect.y + 10
        
        # 제목
        if title:
            title_text = self.game.korean_font_medium.render(title, True, title_color)
            screen.blit(title_text, (rect.x + 10, y_offset))
            y_offset += 35
            
            # 구분선
            pygame.draw.line(screen, (100, 100, 100), 
                           (rect.x + 10, y_offset - 5), 
                           (rect.x + rect.width - 10, y_offset - 5), 1)
        
        # 내용
        for line in content_lines:
            if isinstance(line, str):
                text = self.game.korean_font_small.render(line, True, text_color)
                screen.blit(text, (rect.x + 10, y_offset))
                y_offset += 25
            elif isinstance(line, tuple):  # (text, color)
                text, color = line
                text_surface = self.game.korean_font_small.render(text, True, color)
                screen.blit(text_surface, (rect.x + 10, y_offset))
                y_offset += 25
    
    def draw_stat_line(self, screen, x, y, stat_name, stat_value, 
                      name_color=(200, 200, 200), value_color=(100, 255, 100)):
        """스탯 라인 그리기"""
        name_text = self.game.korean_font.render(f'{stat_name}:', True, name_color)
        value_text = self.game.korean_font.render(str(stat_value), True, value_color)
        
        screen.blit(name_text, (x, y))
        screen.blit(value_text, (x + 150, y))
    
    def draw_cooldown_overlay(self, screen, rect, cooldown_remaining, cooldown_total):
        """쿨다운 오버레이 그리기 (스킬 등)"""
        if cooldown_remaining <= 0:
            return
        
        # 반투명 검은색 오버레이
        progress = cooldown_remaining / cooldown_total
        overlay_height = int(rect.height * progress)
        
        overlay_rect = pygame.Rect(rect.x, rect.y, rect.width, overlay_height)
        overlay_surface = pygame.Surface((overlay_rect.width, overlay_rect.height), pygame.SRCALPHA)
        overlay_surface.fill((0, 0, 0, 150))
        screen.blit(overlay_surface, overlay_rect)
        
        # 쿨다운 시간 표시
        cooldown_text = self.game.korean_font_small.render(f'{cooldown_remaining:.1f}s', True, (255, 255, 255))
        cooldown_rect = cooldown_text.get_rect(center=rect.center)
        screen.blit(cooldown_text, cooldown_rect)
    
    def draw_equipment_slot(self, screen, rect, item=None, is_hovered=False, slot_name=''):
        """장비 슬롯 그리기"""
        # 슬롯 배경
        bg_color = (70, 70, 90) if is_hovered else (50, 50, 70)
        pygame.draw.rect(screen, bg_color, rect, border_radius=8)
        pygame.draw.rect(screen, (100, 100, 120), rect, 2, border_radius=8)
        
        if item:
            # 아이템 아이콘 또는 이름
            item_name = item.get('item_name', '아이템')
            rarity_color = item.get('rarity_color', (255, 255, 255))
            
            # 간단한 텍스트 표시
            name_text = self.game.korean_font_tiny.render(item_name[:6], True, rarity_color)
            name_rect = name_text.get_rect(center=rect.center)
            screen.blit(name_text, name_rect)
            
            # 강화 레벨 표시
            if item.get('enhancement', 0) > 0:
                enh_text = self.game.korean_font_tiny.render(f"+{item['enhancement']}", True, (100, 200, 255))
                enh_rect = enh_text.get_rect(bottomright=(rect.right - 5, rect.bottom - 5))
                screen.blit(enh_text, enh_rect)
        else:
            # 빈 슬롯 표시
            slot_text = self.game.korean_font_tiny.render(slot_name, True, (100, 100, 100))
            slot_rect = slot_text.get_rect(center=rect.center)
            screen.blit(slot_text, slot_rect)
    
    def draw_inventory_slot(self, screen, rect, item=None, is_hovered=False):
        """인벤토리 슬롯 그리기"""
        # 슬롯 배경
        bg_color = (70, 70, 90) if is_hovered else (50, 50, 70)
        pygame.draw.rect(screen, bg_color, rect, border_radius=8)
        pygame.draw.rect(screen, (100, 100, 120), rect, 2, border_radius=8)
        
        if item:
            # 아이템 이름
            item_name = item.get('name', '아이템')
            name_text = self.game.korean_font_tiny.render(item_name[:8], True, (255, 255, 100))
            name_rect = name_text.get_rect(centerx=rect.centerx, y=rect.y + 10)
            screen.blit(name_text, name_rect)
            
            # 수량 표시
            count = item.get('count', 0)
            count_text = self.game.korean_font_tiny.render(f'x{count}', True, (200, 200, 200))
            count_rect = count_text.get_rect(centerx=rect.centerx, y=rect.y + rect.height - 20)
            screen.blit(count_text, count_rect)
    
    def draw_skill_slot(self, screen, rect, skill=None, is_hovered=False, 
                       cooldown_remaining=0, cooldown_total=0):
        """스킬 슬롯 그리기"""
        # 슬롯 배경
        bg_color = (70, 70, 90) if is_hovered else (50, 50, 70)
        pygame.draw.rect(screen, bg_color, rect, border_radius=8)
        pygame.draw.rect(screen, (150, 100, 255), rect, 2, border_radius=8)
        
        if skill:
            # 스킬 이름
            skill_name = skill.get('name', '스킬')
            name_text = self.game.korean_font_tiny.render(skill_name[:6], True, (255, 255, 100))
            name_rect = name_text.get_rect(center=rect.center)
            screen.blit(name_text, name_rect)
            
            # 쿨다운 오버레이
            if cooldown_remaining > 0:
                self.draw_cooldown_overlay(screen, rect, cooldown_remaining, cooldown_total)
    
    def draw_buff_icon(self, screen, rect, buff, is_hovered=False):
        """버프 아이콘 그리기"""
        # 배경
        bg_color = (80, 120, 80) if is_hovered else (60, 100, 60)
        pygame.draw.rect(screen, bg_color, rect, border_radius=8)
        pygame.draw.rect(screen, (100, 200, 100), rect, 2, border_radius=8)
        
        # 버프 이름 (짧게)
        buff_name = buff.get('name', '버프')
        name_text = self.game.korean_font_tiny.render(buff_name[:4], True, (255, 255, 255))
        name_rect = name_text.get_rect(center=rect.center)
        screen.blit(name_text, name_rect)
        
        # 남은 시간 표시
        if 'end_time' in buff:
            import pygame
            remaining = buff['end_time'] - pygame.time.get_ticks() / 1000
            if remaining > 0:
                time_text = self.game.korean_font_tiny.render(f'{int(remaining)}s', True, (255, 255, 100))
                time_rect = time_text.get_rect(centerx=rect.centerx, bottom=rect.bottom - 2)
                screen.blit(time_text, time_rect)
    
    def draw_panel(self, screen, rect, title='', bg_color=(30, 30, 45), 
                  border_color=(100, 120, 180)):
        """패널 (창) 그리기"""
        # 배경
        pygame.draw.rect(screen, bg_color, rect, border_radius=10)
        pygame.draw.rect(screen, border_color, rect, 3, border_radius=10)
        
        # 제목
        if title:
            title_text = self.game.korean_font_large.render(title, True, (255, 215, 0))
            title_rect = title_text.get_rect(centerx=rect.centerx, y=rect.y + 15)
            screen.blit(title_text, title_rect)
