"""
장비 시스템 DB 로더
랜덤 장비 생성, 세트 효과, 등급 관리를 DB 기반으로 처리
"""
import json
import random
from typing import Dict, List, Tuple, Optional, Any
from database import Database


class EquipmentDataLoader:
    """장비 관련 데이터를 DB에서 로드하고 관리하는 클래스"""
    
    def __init__(self, db: Database):
        self.db = db
        self._cache = {}
        self._load_all_data()
    
    def _load_all_data(self):
        """모든 장비 데이터 로드"""
        self._cache['rarities'] = self._load_rarities()
        self._cache['slots'] = self._load_slots()
        self._cache['affixes'] = self._load_affixes()
        self._cache['sets'] = self._load_sets()
        self._cache['set_bonuses'] = self._load_set_bonuses()
        self._cache['set_items'] = self._load_set_items()
        self._cache['stat_templates'] = self._load_stat_templates()
    
    def _load_rarities(self) -> Dict[str, Dict[str, Any]]:
        """등급 정보 로드"""
        try:
            rarities = self.db.fetch_all(
                """SELECT rarity_key, rarity_name, color_r, color_g, color_b, 
                   drop_weight, min_stat_multiplier, max_stat_multiplier 
                   FROM equipment_rarities ORDER BY display_order"""
            )
            
            result = {}
            for rarity in rarities:
                result[rarity['rarity_key']] = {
                    'name': rarity['rarity_name'],
                    'color': (rarity['color_r'], rarity['color_g'], rarity['color_b']),
                    'weight': rarity['drop_weight'],
                    'min_multiplier': float(rarity['min_stat_multiplier']),
                    'max_multiplier': float(rarity['max_stat_multiplier'])
                }
            return result
        except Exception as e:
            print(f"⚠️ 등급 데이터 로드 실패: {e}")
            return self._get_fallback_rarities()
    
    def _get_fallback_rarities(self) -> Dict[str, Dict[str, Any]]:
        """폴백 등급 데이터"""
        return {
            'common': {'name': '일반', 'color': (150, 150, 150), 'weight': 50, 'min_multiplier': 0.8, 'max_multiplier': 1.0},
            'uncommon': {'name': '고급', 'color': (100, 200, 100), 'weight': 30, 'min_multiplier': 1.0, 'max_multiplier': 1.3},
            'rare': {'name': '희귀', 'color': (100, 150, 255), 'weight': 15, 'min_multiplier': 1.3, 'max_multiplier': 1.6},
            'epic': {'name': '영웅', 'color': (200, 100, 255), 'weight': 8, 'min_multiplier': 1.6, 'max_multiplier': 2.0},
            'legendary': {'name': '전설', 'color': (255, 180, 0), 'weight': 3, 'min_multiplier': 2.0, 'max_multiplier': 2.5},
            'mythic': {'name': '신화', 'color': (255, 50, 50), 'weight': 1, 'min_multiplier': 2.5, 'max_multiplier': 3.0}
        }
    
    def _load_slots(self) -> Dict[str, Dict[str, Any]]:
        """슬롯 정보 로드"""
        try:
            slots = self.db.fetch_all(
                "SELECT slot_key, slot_name, icon_emoji FROM equipment_slots ORDER BY display_order"
            )
            
            result = {}
            for slot in slots:
                result[slot['slot_key']] = {
                    'name': slot['slot_name'],
                    'icon': slot['icon_emoji']
                }
            return result
        except Exception as e:
            print(f"⚠️ 슬롯 데이터 로드 실패: {e}")
            return {
                'weapon': {'name': '무기', 'icon': '⚔️'},
                'helmet': {'name': '투구', 'icon': '🪖'},
                'armor': {'name': '갑옷', 'icon': '🛡️'},
                'gloves': {'name': '장갑', 'icon': '🧤'},
                'boots': {'name': '신발', 'icon': '👢'}
            }
    
    def _load_affixes(self) -> Dict[str, List[Dict[str, Any]]]:
        """접두사/접미사 로드"""
        try:
            affixes = self.db.fetch_all(
                "SELECT affix_type, affix_text, rarity_key, slot_key, weight FROM equipment_name_affixes"
            )
            
            result = {'prefix': [], 'suffix': []}
            for affix in affixes:
                result[affix['affix_type']].append({
                    'text': affix['affix_text'],
                    'rarity': affix['rarity_key'],
                    'slot': affix['slot_key'],
                    'weight': affix['weight']
                })
            return result
        except Exception as e:
            print(f"⚠️ 접두사/접미사 로드 실패: {e}")
            return {'prefix': [], 'suffix': []}
    
    def _load_sets(self) -> Dict[str, Dict[str, Any]]:
        """세트 정보 로드"""
        try:
            sets = self.db.fetch_all(
                "SELECT set_key, set_name, set_description, min_rarity_key FROM equipment_sets"
            )
            
            result = {}
            for s in sets:
                result[s['set_key']] = {
                    'name': s['set_name'],
                    'description': s['set_description'],
                    'min_rarity': s['min_rarity_key']
                }
            return result
        except Exception as e:
            print(f"⚠️ 세트 데이터 로드 실패: {e}")
            return {}
    
    def _load_set_bonuses(self) -> Dict[str, List[Dict[str, Any]]]:
        """세트 효과 로드 (set_key별로 그룹화)"""
        try:
            bonuses = self.db.fetch_all(
                """SELECT set_key, pieces_required, bonus_description, stat_bonuses, special_effect 
                   FROM equipment_set_bonuses ORDER BY pieces_required"""
            )
            
            result = {}
            for bonus in bonuses:
                set_key = bonus['set_key']
                if set_key not in result:
                    result[set_key] = []
                
                stat_bonuses = {}
                if bonus['stat_bonuses']:
                    try:
                        stat_bonuses = json.loads(bonus['stat_bonuses'])
                    except:
                        pass
                
                result[set_key].append({
                    'pieces': bonus['pieces_required'],
                    'description': bonus['bonus_description'],
                    'stats': stat_bonuses,
                    'special': bonus['special_effect']
                })
            return result
        except Exception as e:
            print(f"⚠️ 세트 효과 로드 실패: {e}")
            return {}
    
    def _load_set_items(self) -> Dict[str, List[Dict[str, Any]]]:
        """세트 아이템 목록 로드"""
        try:
            items = self.db.fetch_all(
                "SELECT set_key, slot_key, item_name, base_stats FROM equipment_set_items"
            )
            
            result = {}
            for item in items:
                set_key = item['set_key']
                if set_key not in result:
                    result[set_key] = []
                
                base_stats = {}
                if item['base_stats']:
                    try:
                        base_stats = json.loads(item['base_stats'])
                    except:
                        pass
                
                result[set_key].append({
                    'slot': item['slot_key'],
                    'name': item['item_name'],
                    'stats': base_stats
                })
            return result
        except Exception as e:
            print(f"⚠️ 세트 아이템 로드 실패: {e}")
            return {}
    
    def _load_stat_templates(self) -> Dict[str, List[Dict[str, Any]]]:
        """슬롯별 스탯 템플릿 로드"""
        try:
            templates = self.db.fetch_all(
                "SELECT slot_key, stat_name, min_value, max_value, weight FROM equipment_stat_templates"
            )
            
            result = {}
            for template in templates:
                slot = template['slot_key']
                if slot not in result:
                    result[slot] = []
                
                result[slot].append({
                    'stat': template['stat_name'],
                    'min': template['min_value'],
                    'max': template['max_value'],
                    'weight': template['weight']
                })
            return result
        except Exception as e:
            print(f"⚠️ 스탯 템플릿 로드 실패: {e}")
            return {}
    
    # 접근자 메서드들
    def get_rarities(self) -> Dict[str, Dict[str, Any]]:
        """등급 정보 반환"""
        return self._cache['rarities']
    
    def get_slots(self) -> Dict[str, Dict[str, Any]]:
        """슬롯 정보 반환"""
        return self._cache['slots']
    
    def get_sets(self) -> Dict[str, Dict[str, Any]]:
        """세트 정보 반환"""
        return self._cache['sets']
    
    def get_set_bonuses(self, set_key: str) -> List[Dict[str, Any]]:
        """특정 세트의 효과 반환"""
        return self._cache['set_bonuses'].get(set_key, [])
    
    def get_set_items(self, set_key: str) -> List[Dict[str, Any]]:
        """특정 세트의 아이템 목록 반환"""
        return self._cache['set_items'].get(set_key, [])
    
    def get_all_set_bonuses(self) -> Dict[str, List[Dict[str, Any]]]:
        """모든 세트 효과 반환"""
        return self._cache['set_bonuses']
    
    def roll_rarity(self) -> str:
        """가중치 기반 랜덤 등급 선택"""
        rarities = self._cache['rarities']
        weights = [rarities[key]['weight'] for key in rarities.keys()]
        rarity_key = random.choices(list(rarities.keys()), weights=weights, k=1)[0]
        return rarity_key
    
    def generate_random_equipment_name(self, slot_key: str, rarity_key: str) -> str:
        """랜덤 장비 이름 생성"""
        affixes = self._cache['affixes']
        
        # 접두사 선택
        valid_prefixes = [
            a for a in affixes['prefix']
            if (a['rarity'] is None or a['rarity'] == rarity_key)
            and (a['slot'] is None or a['slot'] == slot_key)
        ]
        
        # 접미사 선택
        valid_suffixes = [
            a for a in affixes['suffix']
            if (a['slot'] is None or a['slot'] == slot_key)
        ]
        
        if not valid_prefixes or not valid_suffixes:
            slot_info = self._cache['slots'].get(slot_key, {'name': '장비'})
            return f"{slot_info['name']}"
        
        prefix = random.choices(
            valid_prefixes,
            weights=[a['weight'] for a in valid_prefixes],
            k=1
        )[0]['text']
        
        suffix = random.choices(
            valid_suffixes,
            weights=[a['weight'] for a in valid_suffixes],
            k=1
        )[0]['text']
        
        return f"{prefix} {suffix}"
    
    def generate_random_stats(self, slot_key: str, rarity_key: str, num_stats: int = 2) -> Dict[str, int]:
        """랜덤 스탯 생성"""
        templates = self._cache['stat_templates'].get(slot_key, [])
        if not templates:
            return {}
        
        # 가중치 기반으로 스탯 선택
        selected_stats = random.choices(
            templates,
            weights=[t['weight'] for t in templates],
            k=min(num_stats, len(templates))
        )
        
        # 등급에 따른 배율 적용
        rarity_info = self._cache['rarities'].get(rarity_key, {'min_multiplier': 1.0, 'max_multiplier': 1.0})
        multiplier = random.uniform(rarity_info['min_multiplier'], rarity_info['max_multiplier'])
        
        result = {}
        for stat_template in selected_stats:
            base_value = random.randint(stat_template['min'], stat_template['max'])
            final_value = int(base_value * multiplier)
            result[stat_template['stat']] = final_value
        
        return result
    
    def generate_random_equipment(self) -> Dict[str, Any]:
        """랜덤 장비 생성"""
        try:
            # 랜덤 슬롯 선택
            slots = self._cache['slots']
            if not slots:
                return None
            
            slot_key = random.choice(list(slots.keys()))
            slot_info = slots[slot_key]
            
            # 랜덤 등급 선택
            rarity_key = self.roll_rarity()
            rarity_info = self._cache['rarities'].get(rarity_key, {})
            
            # 장비 이름 생성
            item_name = self.generate_random_equipment_name(slot_key, rarity_key)
            
            # 스탯 생성 (등급에 따라 스탯 개수 증가)
            num_stats = rarity_info.get('max_affixes', 2)
            stats = self.generate_random_stats(slot_key, rarity_key, num_stats)
            
            # 장비 정보 구성
            equipment = {
                'slot_key': slot_key,
                'slot_name': slot_info['name'],
                'item_name': item_name,
                'rarity_name': rarity_key,
                'rarity_color': rarity_info.get('color', (150, 150, 150)),
                **stats
            }
            
            return equipment
            
        except Exception as e:
            print(f"⚠️ 랜덤 장비 생성 실패: {e}")
            return None
    
    def reload_data(self):
        """데이터 재로드"""
        self._load_all_data()
        print("✅ 장비 데이터 재로드 완료")


# 싱글톤 인스턴스
_equipment_data_instance: Optional[EquipmentDataLoader] = None


def initialize_equipment_data(db: Database) -> EquipmentDataLoader:
    """장비 데이터 로더 초기화"""
    global _equipment_data_instance
    _equipment_data_instance = EquipmentDataLoader(db)
    return _equipment_data_instance


def get_equipment_data() -> EquipmentDataLoader:
    """장비 데이터 로더 인스턴스 반환"""
    if _equipment_data_instance is None:
        raise RuntimeError("EquipmentDataLoader가 초기화되지 않았습니다.")
    return _equipment_data_instance
