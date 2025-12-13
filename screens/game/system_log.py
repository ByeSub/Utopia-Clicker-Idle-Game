"""
시스템 로그 모듈

실시간 시스템 로그를 관리하고 표시합니다.
- 위로 사라지는 애니메이션
- 최대 4줄 표시
- 박스 없이 텍스트만 표시
"""

import pygame
import time


class SystemLog:
    """시스템 로그 아이템"""
    
    def __init__(self, message, timestamp):
        self.message = message
        self.timestamp = timestamp
        self.alpha = 255  # 투명도
        self.y_offset = 0  # Y축 오프셋 (애니메이션용)
        self.fade_start = timestamp + 3.0  # 3초 후부터 페이드아웃


class SystemLogManager:
    """시스템 로그 관리 클래스"""
    
    def __init__(self, game_screen):
        self.game = game_screen
        self.logs = []  # SystemLog 객체 리스트
        self.max_logs = 4  # 최대 표시 로그 수
        self.log_lifetime = 5.0  # 로그 수명 (초)
        self.fade_duration = 1.0  # 페이드아웃 시간 (초)
        self.line_height = 22  # 줄 간격
    
    def add_log(self, message):
        """로그 추가"""
        current_time = time.time()
        
        # 새 로그 추가
        new_log = SystemLog(message, current_time)
        self.logs.append(new_log)
        
        # 오래된 로그 제거 (최대 개수 초과 시)
        if len(self.logs) > self.max_logs:
            self.logs.pop(0)
        
        # 터미널에도 출력
        print(message)
    
    def update(self, dt):
        """로그 업데이트 (애니메이션)"""
        current_time = time.time()
        logs_to_remove = []
        
        for log in self.logs:
            # 수명이 다한 로그 제거
            if current_time - log.timestamp > self.log_lifetime:
                logs_to_remove.append(log)
                continue
            
            # 페이드아웃 시작 후 투명도 감소
            if current_time >= log.fade_start:
                fade_progress = (current_time - log.fade_start) / self.fade_duration
                log.alpha = max(0, 255 - int(255 * fade_progress))
                
                # 위로 이동하는 애니메이션
                log.y_offset = -int(fade_progress * 30)  # 30픽셀 위로 이동
        
        # 제거할 로그 삭제
        for log in logs_to_remove:
            self.logs.remove(log)
    
    def draw(self, screen):
        """로그 렌더링 (채팅창 위에 표시)"""
        if not self.logs:
            return
        
        # 채팅창 위치 계산 (game_screen의 채팅창 위치 참조)
        equipment_width = 280
        equipment_x = self.game.width - equipment_width - 20
        stats_box_y = self.game.height - 520
        
        # 로그 시작 위치 (채팅창 위쪽)
        base_x = equipment_x - equipment_width - 20
        base_y = stats_box_y - 20  # 채팅창 바로 위
        
        # 아래에서 위로 렌더링 (최신 로그가 아래)
        for i, log in enumerate(reversed(self.logs)):
            y_pos = base_y - (i * self.line_height) + log.y_offset
            
            # 화면 밖으로 나가면 렌더링 안 함
            if y_pos < 0 or y_pos > self.game.height:
                continue
            
            # 텍스트 렌더링
            text_surface = self.game.korean_font_small.render(log.message, True, (220, 220, 180))
            
            # 투명도 적용
            if log.alpha < 255:
                text_surface.set_alpha(log.alpha)
            
            # 텍스트 그림자 (약간의 깊이감)
            shadow_surface = self.game.korean_font_small.render(log.message, True, (30, 30, 30))
            shadow_surface.set_alpha(log.alpha // 2)
            screen.blit(shadow_surface, (base_x + 2, y_pos + 2))
            
            # 실제 텍스트
            screen.blit(text_surface, (base_x, y_pos))
