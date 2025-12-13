"""
상점 시스템 모듈

상점 및 거래 기능을 담당합니다:
- 일반 상점
- 암시장
- 럭키가이 (할인)
- 가격 계산
"""

import random


class ShopManager:
    """상점 시스템을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        self.shop_items = []
        self.black_market_items = []
        
    def generate_shop_items(self, player_level, count=10):
        """
        상점 아이템 생성
        
        Args:
            player_level: 플레이어 레벨
            count: 아이템 개수
            
        Returns:
            list: 상점 아이템 리스트
        """
        items = []
        
        for i in range(count):
            item = {
                'id': f'shop_{i}',
                'name': f'상점 아이템 {i+1}',
                'price': random.randint(100, 1000) * player_level,
                'type': random.choice(['무기', '방어구', '장신구', '소모품']),
                'stats': {}
            }
            items.append(item)
        
        self.shop_items = items
        return items
    
    def generate_black_market_items(self, player_level, count=5):
        """
        암시장 아이템 생성 (고급 아이템)
        
        Args:
            player_level: 플레이어 레벨
            count: 아이템 개수
            
        Returns:
            list: 암시장 아이템 리스트
        """
        items = []
        
        rarities = ['희귀', '영웅', '전설', '신화']
        
        for i in range(count):
            rarity = random.choice(rarities)
            price_multiplier = {
                '희귀': 10,
                '영웅': 50,
                '전설': 250,
                '신화': 1000
            }[rarity]
            
            item = {
                'id': f'black_market_{i}',
                'name': f'암시장 {rarity} 아이템 {i+1}',
                'price': random.randint(500, 5000) * player_level * price_multiplier,
                'rarity': rarity,
                'type': random.choice(['무기', '방어구', '장신구']),
                'stats': {}
            }
            items.append(item)
        
        self.black_market_items = items
        return items
    
    def calculate_price(self, base_price, discount=0, tax=0):
        """
        가격 계산 (할인, 세금 적용)
        
        Args:
            base_price: 기본 가격
            discount: 할인율 (%)
            tax: 세금 (%)
            
        Returns:
            int: 최종 가격
        """
        price = base_price
        
        # 할인 적용
        if discount > 0:
            price = int(price * (1 - discount / 100))
        
        # 세금 적용
        if tax > 0:
            price = int(price * (1 + tax / 100))
        
        return max(1, price)
    
    def calculate_sell_price(self, item_value, sell_rate=0.5):
        """
        판매 가격 계산
        
        Args:
            item_value: 아이템 가치
            sell_rate: 판매 비율 (기본 50%)
            
        Returns:
            int: 판매 가격
        """
        return int(item_value * sell_rate)
    
    def get_lucky_guy_discount(self):
        """
        럭키가이 할인율 계산
        
        Returns:
            int: 할인율 (5~20%)
        """
        return random.randint(5, 20)
    
    def refresh_shop(self, player_level):
        """
        상점 새로고침
        
        Args:
            player_level: 플레이어 레벨
            
        Returns:
            list: 새로운 상점 아이템
        """
        return self.generate_shop_items(player_level)
    
    def refresh_black_market(self, player_level):
        """
        암시장 새로고침
        
        Args:
            player_level: 플레이어 레벨
            
        Returns:
            list: 새로운 암시장 아이템
        """
        return self.generate_black_market_items(player_level)
    
    def get_item_by_id(self, item_id, market='shop'):
        """
        ID로 아이템 찾기
        
        Args:
            item_id: 아이템 ID
            market: 'shop' 또는 'black_market'
            
        Returns:
            dict: 아이템 정보 또는 None
        """
        items = self.shop_items if market == 'shop' else self.black_market_items
        
        for item in items:
            if item.get('id') == item_id:
                return item
        
        return None
    
    def buy_item(self, item_id, player_gold, market='shop', discount=0):
        """
        아이템 구매
        
        Args:
            item_id: 아이템 ID
            player_gold: 플레이어 골드
            market: 'shop' 또는 'black_market'
            discount: 할인율 (%)
            
        Returns:
            tuple: (성공 여부, 아이템, 최종 가격)
        """
        item = self.get_item_by_id(item_id, market)
        
        if not item:
            return False, None, 0
        
        final_price = self.calculate_price(item['price'], discount)
        
        if player_gold >= final_price:
            # 구매 성공
            items = self.shop_items if market == 'shop' else self.black_market_items
            items.remove(item)
            return True, item, final_price
        else:
            # 골드 부족
            return False, None, final_price
    
    def sell_item(self, item_value):
        """
        아이템 판매
        
        Args:
            item_value: 아이템 가치
            
        Returns:
            int: 판매 금액
        """
        return self.calculate_sell_price(item_value)


class EventManager:
    """특수 이벤트를 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
    def activate_lucky_guy(self, duration=60):
        """
        럭키가이 활성화
        
        Args:
            duration: 지속 시간 (초)
            
        Returns:
            int: 할인율
        """
        self.lucky_guy_active = True
        self.lucky_guy_timer = duration
        self.lucky_guy_discount = random.randint(5, 20)
        return self.lucky_guy_discount
    
    def deactivate_lucky_guy(self):
        """럭키가이 비활성화"""
        self.lucky_guy_active = False
        self.lucky_guy_timer = 0
        self.lucky_guy_discount = 0
    
    def activate_black_merchant(self, duration=120):
        """
        암상인 활성화
        
        Args:
            duration: 지속 시간 (초)
        """
        self.black_merchant_active = True
        self.black_merchant_timer = duration
    
    def deactivate_black_merchant(self):
        """암상인 비활성화"""
        self.black_merchant_active = False
        self.black_merchant_timer = 0
    
    def trigger_alignment_event(self):
        """
        정렬 이벤트 발동
        
        Returns:
            list: 선택지 리스트
        """
        events = [
            {
                'title': '갈림길의 선택',
                'description': '한 마을에 도착했습니다. 당신은 어떻게 하시겠습니까?',
                'options': [
                    {'text': '마을 사람들을 돕는다 (+선)', 'alignment': 10, 'reward': 'gold', 'value': 1000},
                    {'text': '마을을 약탈한다 (-선)', 'alignment': -10, 'reward': 'gold', 'value': 5000},
                    {'text': '그냥 지나간다 (중립)', 'alignment': 0, 'reward': 'exp', 'value': 100}
                ]
            },
            {
                'title': '거지의 부탁',
                'description': '거지가 도움을 청합니다.',
                'options': [
                    {'text': '골드를 준다 (+선)', 'alignment': 5, 'reward': 'karma', 'value': 10},
                    {'text': '무시한다 (-선)', 'alignment': -5, 'reward': None, 'value': 0},
                    {'text': '일자리를 소개한다 (중립)', 'alignment': 3, 'reward': 'exp', 'value': 50}
                ]
            },
            {
                'title': '몬스터의 습격',
                'description': '마을이 몬스터의 습격을 받고 있습니다!',
                'options': [
                    {'text': '마을을 지킨다 (+선)', 'alignment': 15, 'reward': 'item', 'value': 'rare'},
                    {'text': '혼란을 틈타 약탈한다 (-선)', 'alignment': -15, 'reward': 'gold', 'value': 10000},
                    {'text': '도망간다 (중립)', 'alignment': -5, 'reward': None, 'value': 0}
                ]
            }
        ]
        
        event = random.choice(events)
        self.alignment_event_active = True
        self.alignment_options = event['options']
        
        return event
    
    def choose_alignment_option(self, choice_index):
        """
        정렬 선택지 선택
        
        Args:
            choice_index: 선택 인덱스
            
        Returns:
            dict: 선택 결과
        """
        if not self.alignment_event_active or choice_index >= len(self.alignment_options):
            return None
        
        result = self.alignment_options[choice_index]
        self.alignment_event_active = False
        self.alignment_options = []
        
        return result
    
    def update_events(self, time_delta):
        """
        이벤트 타이머 업데이트
        
        Args:
            time_delta: 프레임 간격 (초)
        """
        if self.lucky_guy_active:
            self.lucky_guy_timer -= time_delta
            if self.lucky_guy_timer <= 0:
                self.deactivate_lucky_guy()
        
        if self.black_merchant_active:
            self.black_merchant_timer -= time_delta
            if self.black_merchant_timer <= 0:
                self.deactivate_black_merchant()
    
    def check_random_events(self):
        """
        랜덤 이벤트 발생 체크
        
        Returns:
            str: 발생한 이벤트 종류 또는 None
        """
        # 럭키가이 (5% 확률)
        if not self.lucky_guy_active and random.random() < 0.05:
            self.activate_lucky_guy()
            return 'lucky_guy'
        
        # 암상인 (3% 확률)
        if not self.black_merchant_active and random.random() < 0.03:
            self.activate_black_merchant()
            return 'black_merchant'
        
        # 정렬 이벤트 (2% 확률)
        if not self.alignment_event_active and random.random() < 0.02:
            self.trigger_alignment_event()
            return 'alignment'
        
        return None
