"""
인벤토리 관리 모듈

아이템 및 인벤토리 관련 기능을 담당합니다:
- 인벤토리 관리
- 아이템 생성 및 등급 결정
- 상자 열기
- 유물 시스템
- 포션 사용
"""

import random
from config.constants import RARITY_COLORS


class InventoryManager:
    """인벤토리 관리를 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
    def add_item(self, item):
        """
        아이템을 인벤토리에 추가
        
        Args:
            item: 아이템 dict
            
        Returns:
            bool: 성공 여부
        """
        self.inventory.append(item)
        return True
    
    def remove_item(self, item_id):
        """
        아이템 제거
        
        Args:
            item_id: 아이템 ID
            
        Returns:
            bool: 성공 여부
        """
        self.inventory = [item for item in self.inventory if item.get('id') != item_id]
        return True
    
    def get_item_by_id(self, item_id):
        """
        ID로 아이템 찾기
        
        Args:
            item_id: 아이템 ID
            
        Returns:
            dict: 아이템 정보 또는 None
        """
        for item in self.inventory:
            if item.get('id') == item_id:
                return item
        return None
    
    def add_artifact(self, artifact):
        """
        유물 추가
        
        Args:
            artifact: 유물 dict
            
        Returns:
            bool: 성공 여부
        """
        self.artifact_inventory.append(artifact)
        return True
    
    def remove_artifact(self, artifact_id):
        """
        유물 제거
        
        Args:
            artifact_id: 유물 ID
            
        Returns:
            bool: 성공 여부
        """
        self.artifact_inventory = [a for a in self.artifact_inventory if a.get('id') != artifact_id]
        return True
    
    def generate_item_rarity(self, luck_bonus=0):
        """
        아이템 등급 결정 (원본 시스템)
        
        Args:
            luck_bonus: 행운 보너스 (%)
            
        Returns:
            tuple: (등급 ID, 배율)
        """
        # 기본 확률 (언커먼 → 미스틱)
        rarities = [
            ('uncommon', 35.0, 1.0),      # 언커먼
            ('common', 30.0, 1.3),        # 커먼
            ('rare', 20.0, 1.6),          # 레어
            ('epic', 10.0, 2.0),          # 에픽
            ('legendary', 4.0, 2.5),      # 레전드
            ('artifact', 0.8, 3.0),       # 아티팩트
            ('mystic', 0.2, 4.0)          # 미스틱
        ]
        
        # 행운 보너스 적용 (상위 등급 확률 증가)
        if luck_bonus > 0:
            for i in range(len(rarities)):
                if i >= 4:  # 레전드 이상
                    rarities[i] = (rarities[i][0], rarities[i][1] * (1 + luck_bonus / 100), rarities[i][2])
        
        # 확률 정규화
        total_chance = sum(r[1] for r in rarities)
        normalized_rarities = [(r[0], r[1] / total_chance * 100, r[2]) for r in rarities]
        
        # 등급 결정
        roll = random.uniform(0, 100)
        cumulative = 0
        
        for rarity, chance, multiplier in normalized_rarities:
            cumulative += chance
            if roll <= cumulative:
                return rarity, multiplier
        
        return 'uncommon', 1.0
    
    def generate_random_stats(self, multiplier):
        """
        랜덤 스탯 생성 (원본 시스템)
        
        Args:
            multiplier: 등급 배율
            
        Returns:
            dict: 스탯 dict
        """
        stats = {}
        
        # 등급별 기본 능력치 범위
        if multiplier >= 4.0:  # 미스틱
            strength_range = (30, 50)
            thievery_range = (10, 15)
            experience_range = (20, 30)
            additional_count = 5
        elif multiplier >= 3.0:  # 아티팩트
            strength_range = (25, 40)
            thievery_range = (8, 12)
            experience_range = (15, 25)
            additional_count = 4
        elif multiplier >= 2.5:  # 레전드
            strength_range = (20, 35)
            thievery_range = (6, 10)
            experience_range = (12, 20)
            additional_count = 3
        elif multiplier >= 2.0:  # 에픽
            strength_range = (15, 28)
            thievery_range = (5, 8)
            experience_range = (10, 16)
            additional_count = 2
        elif multiplier >= 1.6:  # 레어
            strength_range = (10, 22)
            thievery_range = (3, 6)
            experience_range = (6, 12)
            additional_count = 1
        elif multiplier >= 1.3:  # 커먼
            strength_range = (5, 15)
            thievery_range = (2, 4)
            experience_range = (3, 8)
            additional_count = random.randint(0, 1)
        else:  # 언커먼
            strength_range = (1, 10)
            thievery_range = (1, 3)
            experience_range = (1, 5)
            additional_count = 0
        
        # 기본 능력치 (항상 생성)
        stats['strength'] = random.randint(*strength_range)
        stats['thievery'] = random.randint(*thievery_range)
        stats['experience'] = random.randint(*experience_range)
        
        # 추가 능력치 풀
        additional_stats = [
            ('regeneration', lambda: random.randint(1, int(5 * multiplier))),
            ('luck', lambda: round(random.uniform(0.05 * multiplier, 1.0 * multiplier), 2)),
            ('credit', lambda: random.randint(1, int(10 * multiplier))),
            ('critical', lambda: random.randint(1, int(7.5 * multiplier))),
            ('greed', lambda: random.randint(1, int(10 * multiplier))),
            ('penetration', lambda: round(random.uniform(0.1 * multiplier, 1.5 * multiplier), 2)),
            ('resistance', lambda: round(random.uniform(0.1 * multiplier, 1.0 * multiplier), 2))
        ]
        
        # 등급에 따라 추가 능력치 부여
        random.shuffle(additional_stats)
        for i in range(min(additional_count, len(additional_stats))):
            stat_name, stat_generator = additional_stats[i]
            stats[stat_name] = stat_generator()
        
        return stats
    
    def generate_fantasy_name(self):
        """
        판타지 아이템 이름 생성
        
        Returns:
            str: 아이템 이름
        """
        prefixes = [
            '용의', '악마의', '천사의', '고대의', '잊혀진', '전설의',
            '파괴의', '수호의', '영광의', '어둠의', '빛의', '영원의',
            '지옥의', '천국의', '폭풍의', '화염의', '냉기의', '번개의',
            '신성한', '저주받은', '축복받은', '마법의', '신비로운', '숨겨진'
        ]
        
        suffixes = [
            '검', '도끼', '창', '활', '지팡이', '방패', '갑옷', '투구',
            '장갑', '신발', '망토', '반지', '목걸이', '부적', '보석',
            '룬', '서판', '두루마리', '왕관', '벨트'
        ]
        
        return f"{random.choice(prefixes)} {random.choice(suffixes)}"
    
    def generate_set_name(self):
        """
        세트 아이템 이름 생성
        
        Returns:
            str: 세트 이름
        """
        set_names = [
            '용의 분노', '악마의 속삭임', '천사의 날개', '불사조의 재',
            '혼돈의 소용돌이', '질서의 심판', '파괴의 균열', '창조의 섬광',
            '폭풍의 눈', '영원한 밤', '찬란한 새벽', '잊혀진 왕국',
            '고대의 유산', '신들의 전쟁', '영웅의 전설', '어둠의 군주',
            '빛의 수호자', '시간의 지배자', '공간의 여행자', '운명의 인도자'
        ]
        return random.choice(set_names)
    
    def generate_artifact(self):
        """
        유물 생성
        
        Returns:
            dict: 유물 정보
        """
        import uuid
        
        artifacts = [
            {
                'name': '시간 정지의 시계',
                'duration': 30,
                'effect': {'type': 'time_stop', 'value': 30},
                'description': '30초간 시간을 정지시켜 허수아비가 반격하지 못합니다.'
            },
            {
                'name': '무한의 주머니',
                'duration': 60,
                'effect': {'type': 'gold_multiplier', 'value': 2.0},
                'description': '60초간 획득 골드가 2배로 증가합니다.'
            },
            {
                'name': '행운의 토끼발',
                'duration': 45,
                'effect': {'type': 'luck_boost', 'value': 20},
                'description': '45초간 행운이 20 증가합니다.'
            },
            {
                'name': '광전사의 투구',
                'duration': 30,
                'effect': {'type': 'attack_boost', 'value': 50},
                'description': '30초간 공격력이 50% 증가합니다.'
            },
            {
                'name': '생명의 성배',
                'duration': 20,
                'effect': {'type': 'instant_heal', 'value': 100},
                'description': '즉시 체력을 완전히 회복합니다.'
            },
            {
                'name': '무적의 방패',
                'duration': 15,
                'effect': {'type': 'invincible', 'value': 15},
                'description': '15초간 무적 상태가 됩니다.'
            }
        ]
        
        artifact_template = random.choice(artifacts)
        artifact = artifact_template.copy()
        artifact['id'] = str(uuid.uuid4())
        
        return artifact
    
    def sort_inventory(self, sort_by='rarity'):
        """
        인벤토리 정렬
        
        Args:
            sort_by: 정렬 기준 ('rarity', 'name', 'type')
        """
        rarity_order = {
            'uncommon': 0, 'common': 1, 'rare': 2, 'epic': 3,
            'legendary': 4, 'artifact': 5, 'mystic': 6
        }
        
        if sort_by == 'rarity':
            self.inventory.sort(key=lambda x: rarity_order.get(x.get('rarity', 'uncommon'), 0), reverse=True)
        elif sort_by == 'name':
            self.inventory.sort(key=lambda x: x.get('name', ''))
        elif sort_by == 'type':
            self.inventory.sort(key=lambda x: x.get('type', ''))
    
    def get_inventory_stats(self):
        """
        인벤토리 통계 계산
        
        Returns:
            dict: 통계 정보
        """
        stats = {
            'total_items': len(self.inventory),
            'by_rarity': {},
            'by_type': {},
            'total_value': 0
        }
        
        for item in self.inventory:
            # 등급별 집계
            rarity = item.get('rarity', '일반')
            stats['by_rarity'][rarity] = stats['by_rarity'].get(rarity, 0) + 1
            
            # 타입별 집계
            item_type = item.get('type', '기타')
            stats['by_type'][item_type] = stats['by_type'].get(item_type, 0) + 1
            
            # 총 가치
            stats['total_value'] += item.get('value', 0)
        
        return stats
    
    def get_rarity_color(self, rarity):
        """
        등급별 색상 반환
        
        Args:
            rarity: 등급 ID (예: 'uncommon', 'rare', 'legendary')
            
        Returns:
            tuple: RGB 색상
        """
        return RARITY_COLORS.get(rarity, RARITY_COLORS['uncommon'])
