"""
효과 애니메이션 관리자

DB 기반으로 효과 애니메이션을 로드하고 관리합니다.
"""
import pygame
import os
from utils import get_resource_path


class EffectManager:
    """효과 애니메이션 관리 클래스"""
    
    def __init__(self, db):
        """
        Args:
            db: Database 인스턴스
        """
        self.db = db
        self.loaded_effects = {}
        
    def load_effect(self, effect_name):
        """
        DB에서 효과 설정을 읽어 로드
        
        Args:
            effect_name: 효과 이름 ('hit', 'critical' 등)
            
        Returns:
            dict: {
                'frames': [pygame.Surface, ...],
                'speed': float,
                'config': dict
            } 또는 None (실패 시)
        """
        # 이미 로드된 경우 캐시 반환
        if effect_name in self.loaded_effects:
            return self.loaded_effects[effect_name]
        
        # DB에서 효과 설정 가져오기
        effect_config = self.db.get_effect_config(effect_name)
        if not effect_config:
            print(f"⚠️ 효과 '{effect_name}' 설정을 찾을 수 없습니다.")
            return None
        
        # 비활성화된 효과는 로드하지 않음
        if not effect_config.get('is_active', True):
            print(f"⚠️ 효과 '{effect_name}'은 비활성화되어 있습니다.")
            return None
        
        try:
            # 스프라이트 시트 로드
            sprite_path = get_resource_path(effect_config['file_path'])
            sprite_sheet = pygame.image.load(sprite_path).convert_alpha()
            
            # 프레임 분할
            frames = self._split_frames(
                sprite_sheet,
                effect_config['grid_cols'],
                effect_config['grid_rows'],
                effect_config['scale_width'],
                effect_config['scale_height']
            )
            
            # 캐시 저장
            effect_data = {
                'frames': frames,
                'speed': effect_config['frame_speed'],
                'config': effect_config
            }
            self.loaded_effects[effect_name] = effect_data
            
            print(f"✅ 효과 '{effect_name}' 로드 성공 ({len(frames)}프레임, {effect_config['scale_width']}x{effect_config['scale_height']})")
            return effect_data
            
        except Exception as e:
            print(f"⚠️ 효과 '{effect_name}' 로드 실패: {e}")
            return None
    
    def _split_frames(self, sprite_sheet, cols, rows, scale_width, scale_height):
        """
        스프라이트 시트를 개별 프레임으로 분할
        
        Args:
            sprite_sheet: pygame.Surface (스프라이트 시트)
            cols: 가로 프레임 수
            rows: 세로 프레임 수
            scale_width: 출력 너비
            scale_height: 출력 높이
            
        Returns:
            list: [pygame.Surface, ...]
        """
        frames = []
        sheet_width = sprite_sheet.get_width()
        sheet_height = sprite_sheet.get_height()
        frame_width = sheet_width // cols
        frame_height = sheet_height // rows
        
        for row in range(rows):
            for col in range(cols):
                x = col * frame_width
                y = row * frame_height
                
                # 프레임 추출
                frame = sprite_sheet.subsurface((x, y, frame_width, frame_height))
                
                # 크기 조정
                scaled_frame = pygame.transform.scale(frame, (scale_width, scale_height))
                frames.append(scaled_frame)
        
        return frames
    
    def get_frames(self, effect_name):
        """
        효과의 프레임 리스트 가져오기
        
        Args:
            effect_name: 효과 이름
            
        Returns:
            list: [pygame.Surface, ...] 또는 빈 리스트
        """
        effect_data = self.load_effect(effect_name)
        return effect_data['frames'] if effect_data else []
    
    def get_frame_speed(self, effect_name):
        """
        효과의 프레임 속도 가져오기
        
        Args:
            effect_name: 효과 이름
            
        Returns:
            float: 프레임 속도 (초) 또는 0.05 (기본값)
        """
        effect_data = self.load_effect(effect_name)
        return effect_data['speed'] if effect_data else 0.05
    
    def reload_effect(self, effect_name):
        """
        효과를 다시 로드 (DB 설정 변경 후 사용)
        
        Args:
            effect_name: 효과 이름
            
        Returns:
            bool: 성공 여부
        """
        # 캐시 제거
        if effect_name in self.loaded_effects:
            del self.loaded_effects[effect_name]
        
        # 다시 로드
        return self.load_effect(effect_name) is not None
    
    def reload_all(self):
        """모든 효과를 다시 로드"""
        effect_names = list(self.loaded_effects.keys())
        self.loaded_effects.clear()
        
        for effect_name in effect_names:
            self.load_effect(effect_name)
        
        print(f"✅ {len(effect_names)}개 효과 재로드 완료")
    
    def clear_cache(self):
        """캐시 초기화"""
        self.loaded_effects.clear()
        print("✅ 효과 캐시 초기화 완료")
