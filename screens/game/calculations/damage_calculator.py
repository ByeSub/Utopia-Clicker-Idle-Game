# -*- coding: utf-8 -*-
"""
데미지 계산기
전투 데미지 계산 로직
"""
import random


class DamageCalculator:
    """데미지 계산을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스에 대한 참조
        """
        self.game = game_screen
    
    def calculate_player_damage(self, is_skill=False, skill_multiplier=1.0):
        """플레이어의 데미지 계산"""
        base_damage = self.game.player_attack
        
        # 스킬 배율 적용
        if is_skill:
            base_damage = int(base_damage * skill_multiplier)
        
        # 치명타 판정
        is_critical = self._check_critical_hit()
        
        if is_critical:
            # 기본 치명타 배율 2.0
            crit_multiplier = 2.0
            
            # 궁사 직업: 치명타 배율 2배
            if hasattr(self.game, 'character_job') and self.game.character_job == '궁사':
                crit_multiplier = 4.0
            
            base_damage = int(base_damage * crit_multiplier)
        
        # 직업별 특수 효과
        base_damage = self._apply_job_effects(base_damage, is_critical)
        
        # 랜덤 편차 ±10%
        damage_variance = random.uniform(0.9, 1.1)
        final_damage = int(base_damage * damage_variance)
        
        # 방어력 무시 적용
        if hasattr(self.game, 'penetration') and self.game.penetration > 0:
            penetration_bonus = 1 + (self.game.penetration / 200)  # 불굴 스탯의 50%를 추가 데미지로
            final_damage = int(final_damage * penetration_bonus)
        
        return max(1, final_damage), is_critical
    
    def calculate_scarecrow_damage(self):
        """허수아비의 플레이어 공격 데미지 계산"""
        if not hasattr(self.game, 'scarecrow_attack'):
            return 0
        
        base_damage = self.game.scarecrow_attack
        
        # 저항 스탯 적용 (피해 감소)
        if hasattr(self.game, 'resistance') and self.game.resistance > 0:
            resistance_reduction = min(self.game.resistance, 75) / 100  # 최대 75%
            base_damage = int(base_damage * (1 - resistance_reduction))
        
        # 방어력 적용 (TODO: 방어력 시스템 추가 시 활성화)
        # if hasattr(self.game, 'player_defense'):
        #     damage_reduction = self.game.player_defense / (self.game.player_defense + 100)
        #     base_damage = int(base_damage * (1 - damage_reduction))
        
        # 랜덤 편차 ±15%
        damage_variance = random.uniform(0.85, 1.15)
        final_damage = int(base_damage * damage_variance)
        
        return max(0, final_damage)
    
    def calculate_skill_damage(self, skill):
        """스킬 데미지 계산"""
        if not skill:
            return 0, False
        
        skill_multiplier = skill.get('damage_multiplier', 1.0)
        damage, is_critical = self.calculate_player_damage(is_skill=True, skill_multiplier=skill_multiplier)
        
        # 스킬별 추가 효과
        if skill.get('type') == '액티브':
            # 액티브 스킬 보너스 20%
            damage = int(damage * 1.2)
        
        return damage, is_critical
    
    def calculate_reflected_damage(self, incoming_damage):
        """반사 데미지 계산 (특수 허수아비 '반사' 능력)"""
        if not hasattr(self.game, 'is_special_scarecrow') or not self.game.is_special_scarecrow:
            return 0
        
        if not hasattr(self.game, 'special_ability') or self.game.special_ability != 'reflect':
            return 0
        
        # 특수 능력치 % 만큼 반사
        reflect_percent = getattr(self.game, 'special_value', 0) / 100
        reflected = int(incoming_damage * reflect_percent)
        
        return reflected
    
    def calculate_instant_kill_damage(self):
        """즉사 공격 데미지 계산 (암살자 직업)"""
        if not hasattr(self.game, 'character_job') or self.game.character_job != '암살자':
            return 0
        
        # 3% 확률로 즉사 공격
        if random.random() < 0.03:
            # 허수아비 최대 체력의 5%
            if hasattr(self.game, 'scarecrow_max_hp'):
                return int(self.game.scarecrow_max_hp * 0.05)
        
        return 0
    
    def _check_critical_hit(self):
        """치명타 발동 여부 판정"""
        if not hasattr(self.game, 'critical'):
            return False
        
        crit_chance = min(self.game.critical, 50) / 100  # 최대 50%
        
        # 마녀 직업: 치명타 확률 +3%
        if hasattr(self.game, 'character_job') and self.game.character_job == '마녀':
            crit_chance += 0.03
        
        # 궁사 직업: 치명타 확률 +5%
        if hasattr(self.game, 'character_job') and self.game.character_job == '궁사':
            crit_chance += 0.05
        
        return random.random() < crit_chance
    
    def _apply_job_effects(self, base_damage, is_critical):
        """직업별 특수 효과 적용"""
        if not hasattr(self.game, 'character_job'):
            return base_damage
        
        job = self.game.character_job
        
        # 마녀: 치명타 발동 시 다음 공격 20% 증가
        if job == '마녀' and is_critical:
            if not hasattr(self.game, 'witch_next_damage_bonus'):
                self.game.witch_next_damage_bonus = False
            
            if self.game.witch_next_damage_bonus:
                base_damage = int(base_damage * 1.2)
                self.game.witch_next_damage_bonus = False
            else:
                self.game.witch_next_damage_bonus = True
        
        # 사냥꾼: 매 10타마다 다음 공격 2배
        if job == '사냥꾼':
            if not hasattr(self.game, 'hunter_hit_count'):
                self.game.hunter_hit_count = 0
            
            self.game.hunter_hit_count += 1
            
            if self.game.hunter_hit_count >= 10:
                base_damage = int(base_damage * 2)
                self.game.hunter_hit_count = 0
        
        # 선동가: 5% 확률로 데미지 1.5배
        if job == '선동가':
            if random.random() < 0.05:
                base_damage = int(base_damage * 1.5)
        
        # 독재자: 5% 확률로 데미지 1.5배 (이미 공격력 10% 증가는 적용됨)
        if job == '독재자':
            if random.random() < 0.05:
                base_damage = int(base_damage * 1.5)
        
        return base_damage
    
    def calculate_healing(self, heal_type='potion', heal_value=0):
        """회복량 계산"""
        if heal_type == 'potion':
            # 포션 회복량 (고정값)
            return heal_value
        
        elif heal_type == 'regeneration':
            # 재생 스탯 기반 회복 (분당)
            if hasattr(self.game, 'regeneration'):
                return self.game.regeneration
            return 0
        
        elif heal_type == 'skill':
            # 스킬 회복량 계산 (마법사 등)
            base_heal = heal_value
            
            # 재생 스탯 보너스 적용
            if hasattr(self.game, 'regeneration'):
                regen_bonus = 1 + (self.game.regeneration / 1000)
                base_heal = int(base_heal * regen_bonus)
            
            return base_heal
        
        return 0
    
    def calculate_mana_cost(self, skill):
        """스킬 마나 소모량 계산"""
        if not skill or skill.get('type') != '액티브':
            return 0
        
        base_cost = skill.get('mana_cost', 0)
        
        # 마법사 직업: 마나 소모 10% 감소
        if hasattr(self.game, 'character_job') and self.game.character_job == '마법사':
            base_cost = int(base_cost * 0.9)
        
        return max(0, base_cost)
    
    def calculate_mana_recovery_from_damage(self, damage_dealt):
        """데미지로부터 마나 회복 계산 (마법사 직업)"""
        if not hasattr(self.game, 'character_job') or self.game.character_job != '마법사':
            return 0
        
        # 데미지의 2% 만큼 마나 회복
        mana_recovered = int(damage_dealt * 0.02)
        
        return mana_recovered
    
    def calculate_life_steal(self, damage_dealt):
        """흡혈 계산 (특정 장비/스킬 효과)"""
        # 기본 흡혈 효과 없음
        life_steal_percent = 0
        
        # 장비나 스킬에서 흡혈 효과 있는지 확인
        if hasattr(self.game, 'equipped_items'):
            for slot, item in self.game.equipped_items.items():
                if item and item.get('life_steal', 0) > 0:
                    life_steal_percent += item['life_steal']
        
        if life_steal_percent > 0:
            healed = int(damage_dealt * (life_steal_percent / 100))
            return healed
        
        return 0
