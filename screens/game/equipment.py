"""
장비 시스템 모듈

장비 관련 기능을 담당합니다:
- 장비 장착/해제
- 세트 효과 계산
- 장비 강화
- 속성 계산
- 장비 비교
"""

from config.constants import EQUIPMENT_SLOTS


class EquipmentManager:
    """장비 시스템을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
    def equip_item(self, item, slot=None):
        """
        아이템 장착
        
        Args:
            item: 아이템 dict
            slot: 장착 슬롯 (None이면 자동 판단)
            
        Returns:
            dict: 이전에 장착된 아이템 또는 None
        """
        if slot is None:
            slot = item.get('slot', '무기')
        
        if slot not in EQUIPMENT_SLOTS:
            return None
        
        previous_item = self.equipped_items.get(slot)
        self.equipped_items[slot] = item
        
        return previous_item
    
    def unequip_item(self, slot):
        """
        아이템 해제
        
        Args:
            slot: 장착 슬롯
            
        Returns:
            dict: 해제된 아이템 또는 None
        """
        if slot not in EQUIPMENT_SLOTS:
            return None
        
        item = self.equipped_items.get(slot)
        self.equipped_items[slot] = None
        
        return item
    
    def get_equipped_item(self, slot):
        """
        장착된 아이템 조회
        
        Args:
            slot: 장착 슬롯
            
        Returns:
            dict: 아이템 정보 또는 None
        """
        return self.equipped_items.get(slot)
    
    def get_total_stats(self):
        """
        전체 장비 스탯 계산
        
        Returns:
            dict: 총합 스탯
        """
        total_stats = {}
        
        for slot, item in self.equipped_items.items():
            if item:
                # 기본 스탯
                for stat, value in item.items():
                    if stat not in ['id', 'name', 'rarity', 'slot', 'type', 'set_name', 'element']:
                        if isinstance(value, (int, float)):
                            total_stats[stat] = total_stats.get(stat, 0) + value
                
                # 강화 보너스
                enhancement = self.enhancement_levels.get(slot, 0)
                if enhancement > 0:
                    for stat in ['공격력', '방어력', '체력', '마력']:
                        if stat in item:
                            bonus = int(item[stat] * enhancement * 0.1)
                            total_stats[stat] = total_stats.get(stat, 0) + bonus
        
        return total_stats
    
    def calculate_set_bonuses(self):
        """
        세트 효과 계산
        
        Returns:
            dict: 세트별 장착 개수와 효과
        """
        set_counts = {}
        
        # 세트별 장착 개수 집계
        for item in self.equipped_items.values():
            if item and 'set_name' in item:
                set_name = item['set_name']
                set_counts[set_name] = set_counts.get(set_name, 0) + 1
        
        # 세트 효과 계산
        set_bonuses = {}
        
        for set_name, count in set_counts.items():
            if count >= 2:  # 2세트 효과
                set_bonuses[f"{set_name}_2"] = {
                    '공격력': 10,
                    '방어력': 5
                }
            
            if count >= 4:  # 4세트 효과
                set_bonuses[f"{set_name}_4"] = {
                    '공격력': 25,
                    '방어력': 15,
                    '치명타': 5
                }
            
            if count >= 6:  # 6세트 효과
                set_bonuses[f"{set_name}_6"] = {
                    '공격력': 50,
                    '방어력': 30,
                    '치명타': 10,
                    '체력': 100
                }
        
        return set_bonuses
    
    def get_set_bonus_stats(self):
        """
        세트 효과 스탯 총합
        
        Returns:
            dict: 세트 효과 스탯
        """
        set_bonuses = self.calculate_set_bonuses()
        total_bonus = {}
        
        for bonus in set_bonuses.values():
            for stat, value in bonus.items():
                total_bonus[stat] = total_bonus.get(stat, 0) + value
        
        return total_bonus
    
    def enhance_equipment(self, slot, success_rate=0.7):
        """
        장비 강화
        
        Args:
            slot: 강화할 슬롯
            success_rate: 성공 확률
            
        Returns:
            tuple: (성공 여부, 새로운 강화 수치)
        """
        import random
        
        if slot not in self.equipped_items or self.equipped_items[slot] is None:
            return False, 0
        
        current_level = self.enhancement_levels.get(slot, 0)
        
        # 강화 시도
        if random.random() < success_rate:
            self.enhancement_levels[slot] = current_level + 1
            return True, self.enhancement_levels[slot]
        else:
            # 실패 시 강화 수치 유지 (파괴 안 됨)
            return False, current_level
    
    def get_enhancement_level(self, slot):
        """
        강화 수치 조회
        
        Args:
            slot: 장착 슬롯
            
        Returns:
            int: 강화 수치
        """
        return self.enhancement_levels.get(slot, 0)
    
    def compare_items(self, item1, item2):
        """
        아이템 비교
        
        Args:
            item1: 첫 번째 아이템
            item2: 두 번째 아이템
            
        Returns:
            dict: 스탯별 차이
        """
        comparison = {}
        
        all_stats = set()
        if item1:
            all_stats.update(k for k in item1.keys() if isinstance(item1[k], (int, float)))
        if item2:
            all_stats.update(k for k in item2.keys() if isinstance(item2[k], (int, float)))
        
        for stat in all_stats:
            val1 = item1.get(stat, 0) if item1 else 0
            val2 = item2.get(stat, 0) if item2 else 0
            if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                comparison[stat] = val2 - val1
        
        return comparison
    
    def get_element_distribution(self):
        """
        장비 속성 분포
        
        Returns:
            dict: 속성별 개수
        """
        elements = {}
        
        for item in self.equipped_items.values():
            if item and 'element' in item:
                element = item['element']
                elements[element] = elements.get(element, 0) + 1
        
        return elements
    
    def get_equipment_value(self):
        """
        전체 장비 가치 계산
        
        Returns:
            int: 총 가치 (골드)
        """
        total_value = 0
        
        rarity_multipliers = {
            'uncommon': 100,
            'common': 500,
            'rare': 2000,
            'epic': 10000,
            'legendary': 50000,
            'artifact': 250000,
            'mystic': 1000000
        }
        
        for slot, item in self.equipped_items.items():
            if item:
                rarity = item.get('rarity', 'uncommon')
                base_value = rarity_multipliers.get(rarity, 100)
                
                # 강화 보너스
                enhancement = self.enhancement_levels.get(slot, 0)
                value = base_value * (1 + enhancement * 0.2)
                
                total_value += int(value)
        
        return total_value
    
    def get_equipment_summary(self):
        """
        장비 요약 정보
        
        Returns:
            dict: 장착 현황 및 총 스탯
        """
        equipped_count = sum(1 for item in self.equipped_items.values() if item)
        total_stats = self.get_total_stats()
        set_bonuses = self.get_set_bonus_stats()
        
        # 최종 스탯 (세트 효과 포함)
        final_stats = total_stats.copy()
        for stat, value in set_bonuses.items():
            final_stats[stat] = final_stats.get(stat, 0) + value
        
        return {
            'equipped_count': equipped_count,
            'total_slots': len(EQUIPMENT_SLOTS),
            'total_stats': total_stats,
            'set_bonuses': set_bonuses,
            'final_stats': final_stats,
            'total_value': self.get_equipment_value()
        }
