"""
아이템 시스템 모듈
- 아이템 데이터 로드 및 관리
- 아이템 아이콘 로드
- 아이템 ID 검증
"""
import pygame
import os
from utils import get_resource_path


class ItemSystem:
    def __init__(self, game_screen):
        self.game = game_screen
        self.items_cache = {}  # 아이템 데이터 캐시
        self.icon_cache = {}   # 아이콘 이미지 캐시
        
    def load_item_data(self, item_id):
        """
        DB에서 아이템 데이터 로드
        캐시가 있으면 캐시 반환
        """
        if item_id in self.items_cache:
            return self.items_cache[item_id]
        
        # DB에서 아이템 조회
        item_data = self.game.db.get_item_by_id(item_id)
        if item_data:
            self.items_cache[item_id] = item_data
            return item_data
        
        return None
    
    def validate_item_id(self, item_id):
        """아이템 ID가 items 테이블에 존재하는지 검증"""
        item_data = self.load_item_data(item_id)
        return item_data is not None
    
    def get_item_icon_path(self, item_id):
        """
        아이템 아이콘 경로 반환
        1. DB에서 아이템의 icon 필드 조회
        2. icon 필드가 있으면 images/icon/{icon} 경로 반환
        3. 없으면 None 반환
        """
        item_data = self.load_item_data(item_id)
        if not item_data:
            return None
        
        icon_filename = item_data.get('icon')
        if not icon_filename:
            return None
        
        # images/icon/ 경로에서 아이콘 찾기
        icon_path = get_resource_path(f'images/icon/{icon_filename}')
        if os.path.exists(icon_path):
            return icon_path
        
        # .png 확장자가 없으면 추가해서 시도
        if not icon_filename.endswith('.png'):
            icon_path_png = get_resource_path(f'images/icon/{icon_filename}.png')
            if os.path.exists(icon_path_png):
                return icon_path_png
        
        return None
    
    def load_item_icon(self, item_id, size=(60, 60)):
        """
        아이템 아이콘 이미지 로드 (캐시 사용)
        
        Args:
            item_id: 아이템 ID
            size: 이미지 크기 (기본 60x60)
            
        Returns:
            pygame.Surface 또는 None
        """
        cache_key = f"{item_id}_{size[0]}x{size[1]}"
        
        # 캐시 확인
        if cache_key in self.icon_cache:
            return self.icon_cache[cache_key]
        
        # 아이콘 경로 가져오기
        icon_path = self.get_item_icon_path(item_id)
        if not icon_path:
            return None
        
        try:
            # 이미지 로드 및 크기 조정
            icon = pygame.image.load(icon_path)
            icon = pygame.transform.scale(icon, size)
            
            # 캐시에 저장
            self.icon_cache[cache_key] = icon
            return icon
        except Exception as e:
            print(f"아이템 아이콘 로드 실패 ({item_id}): {e}")
            return None
    
    def add_item_to_inventory(self, item_id, count=1):
        """
        인벤토리에 아이템 추가 (ID 검증 포함)
        
        Args:
            item_id: 아이템 ID
            count: 수량
            
        Returns:
            (success: bool, message: str)
        """
        # 아이템 ID 검증
        if not self.validate_item_id(item_id):
            return False, f"존재하지 않는 아이템 ID: {item_id}"
        
        # 아이템 데이터 로드
        item_data = self.load_item_data(item_id)
        
        # 인벤토리에 추가
        if item_id not in self.game.inventory:
            self.game.inventory[item_id] = {
                'name': item_data['name'],
                'count': count,
                'auto_use': False,
                'threshold': 0,
                'heal_hp': item_data.get('heal_hp', 0),
                'heal_mp': item_data.get('heal_mp', 0)
            }
        else:
            self.game.inventory[item_id]['count'] += count
        
        # DB 저장
        self.game.db.save_inventory_item(
            self.game.user['id'],
            item_id,
            self.game.inventory[item_id]['count'],
            self.game.inventory[item_id]['auto_use'],
            self.game.inventory[item_id]['threshold']
        )
        
        return True, f"{item_data['name']} {count}개 획득"
    
    def render_item_icon(self, screen, item_id, x, y, size=(60, 60), fallback_text='📦'):
        """
        화면에 아이템 아이콘 렌더링
        
        Args:
            screen: pygame surface
            item_id: 아이템 ID
            x, y: 렌더링 위치
            size: 아이콘 크기
            fallback_text: 아이콘 없을 때 표시할 텍스트
        """
        icon = self.load_item_icon(item_id, size)
        
        if icon:
            screen.blit(icon, (x, y))
        else:
            # 이미지 없으면 텍스트로 표시
            font = self.game.emoji_font if hasattr(self.game, 'emoji_font') else self.game.korean_font
            text = font.render(fallback_text, True, (255, 255, 255))
            text_rect = text.get_rect(center=(x + size[0]//2, y + size[1]//2))
            screen.blit(text, text_rect)
    
    def clear_cache(self):
        """캐시 초기화"""
        self.items_cache.clear()
        self.icon_cache.clear()
