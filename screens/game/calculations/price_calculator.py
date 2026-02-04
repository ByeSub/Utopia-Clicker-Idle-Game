# -*- coding: utf-8 -*-
"""
가격 계산기
상자, 아이템, 포션 등의 가격 계산 로직
"""


class PriceCalculator:
    """가격 계산을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스에 대한 참조
        """
        self.game = game_screen
    
    def calculate_box_price(self, box_count):
        """상자 가격 계산 (구매 횟수에 따라 증가)"""
        base_price = 100
        
        # 레벨 10부터 가격 상승
        level_multiplier = 1.0
        if self.game.scarecrow_level >= 10:
            level_multiplier = 1 + (self.game.scarecrow_level - 10) * 0.1
        
        # 구매 횟수에 따른 가격 증가
        count_multiplier = 1 + (box_count * 0.05)
        
        final_price = int(base_price * level_multiplier * count_multiplier)
        
        # 럭키 가이 할인 적용
        if hasattr(self.game, 'lucky_guy_active') and self.game.lucky_guy_active:
            discount = self.game.lucky_guy_discount / 100
            final_price = int(final_price * (1 - discount))
        
        # 신용 능력치 할인 적용
        if hasattr(self.game, 'credit') and self.game.credit > 0:
            credit_discount = self.game.credit / 100
            final_price = int(final_price * (1 - credit_discount))
        
        return max(1, final_price)
    
    def calculate_artifact_box_price(self, box_count):
        """아티팩트 상자 가격 계산"""
        base_price = 1000
        
        # 레벨에 따른 가격 증가
        level_multiplier = 1.0
        if self.game.scarecrow_level >= 50:
            level_multiplier = 1 + (self.game.scarecrow_level - 50) * 0.2
        
        # 구매 횟수에 따른 가격 증가
        count_multiplier = 1 + (box_count * 0.1)
        
        final_price = int(base_price * level_multiplier * count_multiplier)
        
        # 신용 능력치 할인 적용
        if hasattr(self.game, 'credit') and self.game.credit > 0:
            credit_discount = self.game.credit / 100
            final_price = int(final_price * (1 - credit_discount))
        
        return max(100, final_price)
    
    def calculate_potion_price(self, potion_id, base_price):
        """포션 가격 계산 (신용 할인 적용)"""
        price = base_price
        
        # 신용 능력치 할인 적용
        if hasattr(self.game, 'credit') and self.game.credit > 0:
            credit_discount = self.game.credit / 100
            price = int(price * (1 - credit_discount))
        
        # 권력가 직업 추가 할인 10%
        if hasattr(self.game, 'character_job') and self.game.character_job == '권력가':
            price = int(price * 0.9)
        
        return max(1, price)
    
    def calculate_enhancement_cost(self, enhancement_level):
        """강화 비용 계산"""
        base_cost = 1000
        cost = base_cost * (enhancement_level + 1) ** 2
        
        # 신용 할인 적용
        if hasattr(self.game, 'credit') and self.game.credit > 0:
            credit_discount = self.game.credit / 100
            cost = int(cost * (1 - credit_discount))
        
        return max(100, cost)
    
    def calculate_enhancement_success_rate(self, enhancement_level):
        """강화 성공률 계산"""
        base_rate = 100
        
        # 강화 레벨에 따라 성공률 감소
        if enhancement_level < 5:
            return base_rate
        elif enhancement_level < 10:
            return base_rate - (enhancement_level - 4) * 10
        elif enhancement_level < 15:
            return max(10, base_rate - 50 - (enhancement_level - 9) * 5)
        else:
            return max(5, base_rate - 75 - (enhancement_level - 14) * 2)
    
    def calculate_discard_refund(self, item):
        """아이템 폐기 시 환불 골드 계산"""
        # 기본 환불 금액 (희귀도에 따라)
        rarity_refunds = {
            'common': 10,
            'uncommon': 50,
            'rare': 200,
            'epic': 1000,
            'legendary': 5000,
            'artifact': 20000,
            'mythic': 100000,
            'mystic': 500000
        }
        
        rarity = item.get('rarity_name', 'common')
        base_refund = rarity_refunds.get(rarity, 10)
        
        # 강화 레벨에 따른 추가 환불
        enhancement = item.get('enhancement', 0)
        enhancement_bonus = enhancement * base_refund * 0.5
        
        total_refund = int(base_refund + enhancement_bonus)
        
        # 인색 능력치 추가 환불 비율 적용
        if hasattr(self.game, 'greed') and self.game.greed > 0:
            greed_bonus = total_refund * (self.game.greed / 100)
            total_refund = int(total_refund + greed_bonus)
        
        # 권력가 직업 추가 환불 10%
        if hasattr(self.game, 'character_job') and self.game.character_job == '권력가':
            total_refund = int(total_refund * 1.1)
        
        return max(1, total_refund)
    
    def calculate_mercenary_cost(self, grade):
        """용병 뽑기 비용 계산"""
        costs = {
            'F': 100,
            'D': 500,
            'C': 2000,
            'B': 10000,
            'A': 50000,
            'S': 200000
        }
        
        cost = costs.get(grade, 100)
        
        # 신용 할인 적용
        if hasattr(self.game, 'credit') and self.game.credit > 0:
            credit_discount = self.game.credit / 100
            cost = int(cost * (1 - credit_discount))
        
        return max(10, cost)
    
    def calculate_skill_upgrade_cost(self, current_level):
        """스킬 업그레이드 비용 계산"""
        base_cost = 1000
        cost = base_cost * (current_level + 1) * 10
        
        # 신용 할인 적용
        if hasattr(self.game, 'credit') and self.game.credit > 0:
            credit_discount = self.game.credit / 100
            cost = int(cost * (1 - credit_discount))
        
        return max(100, cost)
    
    def calculate_box_level(self):
        """상자 레벨 계산 (허수아비 레벨 기반)"""
        scarecrow_level = getattr(self.game, 'scarecrow_level', 1)
        
        if scarecrow_level < 10:
            return 1
        elif scarecrow_level < 30:
            return 2
        elif scarecrow_level < 50:
            return 3
        elif scarecrow_level < 100:
            return 4
        elif scarecrow_level < 200:
            return 5
        elif scarecrow_level < 400:
            return 6
        elif scarecrow_level < 700:
            return 7
        elif scarecrow_level < 1000:
            return 8
        elif scarecrow_level < 1500:
            return 9
        else:
            return 10
    
    def calculate_proficiency_exp_required(self, level):
        """직업 숙련도 경험치 요구량 계산"""
        base_exp = 100
        return int(base_exp * (level ** 1.5))
