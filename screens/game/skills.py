"""
스킬 시스템 모듈
- 패시브 스킬: 자동 적용 (장착 불필요)
- 액티브 스킬: 슬롯에 장착하여 사용
- DB의 skills 테이블 연동
- images/icon/ 폴더의 아이콘 사용
"""
import pygame
import os
from utils import get_resource_path

class SkillSystem:
    def __init__(self, game_screen):
        self.game = game_screen
        self.skills_cache = {}  # 스킬 데이터 캐시
        self.icon_cache = {}    # 아이콘 이미지 캐시
    
    def load_skill_data(self, skill_id):
        """
        DB에서 스킬 데이터 로드
        캐시가 있으면 캐시 반환
        
        Returns:
            dict: {id, name, description, price, skill_type, icon, display_order}
        """
        if skill_id in self.skills_cache:
            return self.skills_cache[skill_id]
        
        # DB에서 스킬 조회
        skill_data = self.game.db.get_skill_by_id(skill_id)
        if skill_data:
            self.skills_cache[skill_id] = skill_data
            return skill_data
        
        return None
    
    def validate_skill_id(self, skill_id):
        """스킬 ID가 skills 테이블에 존재하는지 검증"""
        skill_data = self.load_skill_data(skill_id)
        return skill_data is not None
    
    def get_skill_icon_path(self, skill_id):
        """
        스킬 아이콘 경로 반환
        1. DB에서 스킬의 icon 필드 조회
        2. icon 필드가 있으면 images/icon/{icon} 경로 반환
        3. 없으면 None 반환
        """
        skill_data = self.load_skill_data(skill_id)
        if not skill_data:
            return None
        
        icon_filename = skill_data.get('icon')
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
    
    def load_skill_icon(self, skill_id, size=(60, 60)):
        """
        스킬 아이콘 이미지 로드 (캐시 사용)
        
        Args:
            skill_id: 스킬 ID
            size: 이미지 크기 (기본 60x60)
            
        Returns:
            pygame.Surface 또는 None
        """
        cache_key = f"{skill_id}_{size[0]}x{size[1]}"
        
        # 캐시 확인
        if cache_key in self.icon_cache:
            return self.icon_cache[cache_key]
        
        # 아이콘 경로 가져오기
        icon_path = self.get_skill_icon_path(skill_id)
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
            print(f"스킬 아이콘 로드 실패 ({skill_id}): {e}")
            return None
    
    def render_skill_icon(self, screen, skill_id, x, y, size=(60, 60), fallback_text='⚡'):
        """
        화면에 스킬 아이콘 렌더링
        
        Args:
            screen: pygame surface
            skill_id: 스킬 ID
            x, y: 렌더링 위치
            size: 아이콘 크기
            fallback_text: 아이콘 없을 때 표시할 텍스트
        """
        icon = self.load_skill_icon(skill_id, size)
        
        if icon:
            screen.blit(icon, (x, y))
        else:
            # 이미지 없으면 텍스트로 표시
            font = self.game.emoji_font if hasattr(self.game, 'emoji_font') else self.game.korean_font
            text = font.render(fallback_text, True, (255, 255, 255))
            text_rect = text.get_rect(center=(x + size[0]//2, y + size[1]//2))
            screen.blit(text, text_rect)
    
    def get_skill_type(self, skill_id):
        """
        스킬 타입 반환 (passive/active)
        
        Returns:
            str: 'passive' 또는 'active'
        """
        skill_data = self.load_skill_data(skill_id)
        if skill_data:
            return skill_data.get('skill_type', 'passive')
        return 'passive'
    
    def clear_cache(self):
        """캐시 초기화"""
        self.skills_cache.clear()
        self.icon_cache.clear()
        
    def get_passive_skills(self):
        """보유한 패시브 스킬 목록 반환 (자동 적용됨)"""
        return [skill for skill in self.game.owned_skills if skill.get('type') == 'passive']
    
    def get_active_skills(self):
        """보유한 액티브 스킬 목록 반환 (장착 가능)"""
        return [skill for skill in self.game.owned_skills if skill.get('type') == 'active']
    
    def get_equipped_active_skills(self):
        """장착된 액티브 스킬 목록 반환"""
        return [skill for skill in self.game.equipped_skills if skill and skill.get('type') == 'active']
    
    def can_equip_skill(self, skill):
        """스킬 장착 가능 여부 확인"""
        # 패시브 스킬은 장착 불필요
        if skill.get('type') == 'passive':
            return False
        # 액티브 스킬만 장착 가능
        return skill.get('type') == 'active'
    
    def equip_skill(self, skill, slot_idx):
        """액티브 스킬을 슬롯에 장착"""
        if not self.can_equip_skill(skill):
            return False
        
        if 0 <= slot_idx < len(self.game.equipped_skills):
            self.game.equipped_skills[slot_idx] = skill
            self.save_equipped_skills()
            return True
        return False
    
    def unequip_skill(self, slot_idx):
        """슬롯의 스킬 장착 해제"""
        if 0 <= slot_idx < len(self.game.equipped_skills):
            self.game.equipped_skills[slot_idx] = None
            self.save_equipped_skills()
            return True
        return False
    
    def save_equipped_skills(self):
        """장착된 스킬을 DB에 저장"""
        equipped_data = []
        for idx, skill in enumerate(self.game.equipped_skills):
            if skill:
                equipped_data.append({
                    'skill_id': skill['id'],
                    'slot_index': idx
                })
        
        self.game.db.save_player_skills(self.game.user['id'], equipped_data)
    
    def get_all_skill_effects(self):
        """
        모든 스킬 효과 반환
        - 패시브: 자동 적용
        - 액티브: 장착된 것만 적용
        """
        effects = []
        
        # 패시브 스킬 효과 (자동 적용)
        for skill in self.get_passive_skills():
            effects.append({
                'skill_id': skill['id'],
                'skill_name': skill['name'],
                'type': 'passive',
                'effect': skill.get('effect', skill['id'])  # effect 키가 없으면 id 사용
            })
        
        # 장착된 액티브 스킬 효과
        for skill in self.get_equipped_active_skills():
            effects.append({
                'skill_id': skill['id'],
                'skill_name': skill['name'],
                'type': 'active',
                'effect': skill.get('effect', skill['id'])
            })
        
        return effects
    
    def apply_skill_effects(self, stats):
        """
        스킬 효과를 스탯에 적용
        stats: 딕셔너리 형태의 스탯 (attack, defense, hp 등)
        """
        effects = self.get_all_skill_effects()
        
        for effect_data in effects:
            effect = effect_data['effect']
            
            # 각 스킬 효과 적용 (effect ID 기반)
            if effect == 'critical_boost':
                # 치명타 확률 +10%, 치명타 데미지 3배
                stats['critical_chance'] = stats.get('critical_chance', 0) + 10
                stats['critical_damage'] = stats.get('critical_damage', 2.0) + 1.0
            
            elif effect == 'life_drain':
                # 생명 흡수 5%
                stats['life_steal'] = stats.get('life_steal', 0) + 5
            
            elif effect == 'gold_rush':
                # 골드 획득량 증가 (전투 중 확률 체크)
                stats['gold_bonus_chance'] = stats.get('gold_bonus_chance', 0) + 5
            
            # TODO: 다른 스킬 효과 추가
        
        return stats
