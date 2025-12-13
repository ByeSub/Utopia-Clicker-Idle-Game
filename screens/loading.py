import pygame
import threading
import time
import sys
import os
from utils import get_resource_path

class LoadingScreen:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.progress = 0
        self.status_text = "로딩 중..."
        self.loading = True
        
        # 한글 폰트 로드
        font_path = get_resource_path('fonts/NanumGothic.ttf')
        self.korean_font_large = pygame.font.Font(font_path, 36)
        self.korean_font_medium = pygame.font.Font(font_path, 20)
        
        # 애니메이션 변수
        self.animation_frame = 0
        self.animation_speed = 5
        
    def update_progress(self, progress, status="로딩 중..."):
        """진행률 업데이트 (0~100)"""
        self.progress = min(100, max(0, progress))
        self.status_text = status
        
    def draw(self, screen):
        """로딩 화면 그리기"""
        # 배경 (어두운 그라디언트)
        screen.fill((20, 20, 30))
        
        # 그라디언트 효과
        for y in range(0, self.height, 5):
            color_value = int(20 + (y / self.height) * 30)
            pygame.draw.line(screen, (color_value, color_value, color_value + 10), 
                           (0, y), (self.width, y), 5)
        
        center_x = self.width // 2
        center_y = self.height // 2
        
        # 타이틀
        title_text = self.korean_font_large.render('허수아비 온라인', True, (255, 255, 255))
        title_rect = title_text.get_rect(center=(center_x, center_y - 100))
        
        # 타이틀 그림자
        shadow_text = self.korean_font_large.render('허수아비 온라인', True, (50, 50, 50))
        shadow_rect = shadow_text.get_rect(center=(center_x + 2, center_y - 98))
        screen.blit(shadow_text, shadow_rect)
        screen.blit(title_text, title_rect)
        
        # 진행 바 배경
        bar_width = 400
        bar_height = 30
        bar_x = center_x - bar_width // 2
        bar_y = center_y
        
        # 진행 바 그림자
        shadow_rect = pygame.Rect(bar_x + 3, bar_y + 3, bar_width, bar_height)
        pygame.draw.rect(screen, (10, 10, 15), shadow_rect, border_radius=15)
        
        # 진행 바 테두리
        border_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(screen, (100, 150, 200), border_rect, 2, border_radius=15)
        
        # 진행 바 배경
        pygame.draw.rect(screen, (40, 40, 50), border_rect, border_radius=15)
        
        # 진행 바 채우기 (그라디언트 효과)
        if self.progress > 0:
            fill_width = int((bar_width - 6) * (self.progress / 100))
            fill_rect = pygame.Rect(bar_x + 3, bar_y + 3, fill_width, bar_height - 6)
            
            # 그라디언트 진행 바
            for i in range(fill_width):
                ratio = i / max(1, fill_width)
                color_r = int(100 + ratio * 100)
                color_g = int(150 + ratio * 50)
                color_b = int(255 - ratio * 55)
                pygame.draw.line(screen, (color_r, color_g, color_b),
                               (bar_x + 3 + i, bar_y + 3),
                               (bar_x + 3 + i, bar_y + bar_height - 3))
        
        # 진행률 텍스트
        percent_text = self.korean_font_medium.render(f'{int(self.progress)}%', True, (255, 255, 255))
        percent_rect = percent_text.get_rect(center=(center_x, bar_y + bar_height // 2))
        screen.blit(percent_text, percent_rect)
        
        # 상태 텍스트
        self.animation_frame = (self.animation_frame + 1) % (self.animation_speed * 4)
        dots = '.' * (self.animation_frame // self.animation_speed)
        status_display = self.status_text + dots
        
        status_text = self.korean_font_medium.render(status_display, True, (200, 200, 200))
        status_rect = status_text.get_rect(center=(center_x, bar_y + bar_height + 40))
        screen.blit(status_text, status_rect)
        
        pygame.display.flip()
