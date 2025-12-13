"""
사전(도감) 시스템 모듈

게임 내 정보를 기록하고 조회합니다:
- 몬스터 정보
- NPC 정보
- 세계관 정보
- 세트 정보
- 장비 정보
"""


class LoreSystem:
    """사전(도감) 시스템을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        self.current_category = 'monsters'  # 기본 카테고리
        self.lore_data = {}
    
    def load_lore_data(self):
        """사전 데이터 로드 (몬스터, NPC, 세계관, 세트, 장비)"""
        # TODO: DB에서 로드하도록 개선
        self.lore_data = {
            'monsters': [
                {'name': '썩은쥐', 'level': 1, 'description': '하수구에 서식하는 오염된 쥐. 약하지만 빠르다.'},
                {'name': '머미', 'level': 5, 'description': '고대 무덤에서 깨어난 언데드. 느리지만 강하다.'},
                {'name': '해골', 'level': 10, 'description': '저주받은 전사의 유골. 검술에 능하다.'},
            ],
            'npcs': [
                {'name': '대장간 주인', 'location': '마을', 'description': '장비를 강화해주는 숙련된 대장장이.'},
                {'name': '상인 길드', 'location': '시장', 'description': '희귀한 아이템을 거래하는 상인 조합.'},
            ],
            'world': [
                {'title': '유토피아의 역사', 'description': '오래전 번영했던 왕국이 악의 세력에 의해 몰락했다...'},
                {'title': '허수아비의 저주', 'description': '마을을 지키던 허수아비가 저주를 받아 괴물이 되었다.'},
            ],
            'sets': [
                {'name': '초보자 세트', 'pieces': 6, 'description': '초보 모험가를 위한 기본 장비 세트. 2세트: 공격력+5, 4세트: 방어력+15, 6세트: 체력+50, 마력+25'},
                {'name': '전사 세트', 'pieces': 9, 'description': '강인한 전사를 위한 장비 세트. 높은 체력과 방어력을 제공한다.'},
                {'name': '마법사 세트', 'pieces': 9, 'description': '마력을 증폭시키는 장비 세트. 마력과 마법 공격력이 크게 상승한다.'},
            ],
            'equipment': [
                {'name': '철검', 'slot': '무기', 'rarity': '일반', 'description': '평범한 철로 만든 검. 기본적인 공격력을 제공한다.'},
                {'name': '가죽 갑옷', 'slot': '방어구', 'rarity': '일반', 'description': '가죽으로 만든 가벼운 갑옷. 기동성이 좋다.'},
                {'name': '마법 지팡이', 'slot': '무기', 'rarity': '희귀', 'description': '마력을 증폭시키는 신비한 지팡이.'},
            ]
        }
    
    def switch_category(self, category):
        """사전 카테고리 전환"""
        self.current_category = category
    
    def get_current_data(self):
        """현재 카테고리의 데이터 반환"""
        return self.lore_data.get(self.current_category, [])
