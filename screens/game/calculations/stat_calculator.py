# -*- coding: utf-8 -*-
"""
스탯 계산기
플레이어의 모든 스탯 계산을 담당
"""


class StatCalculator:
    """스탯 계산을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스에 대한 참조
        """
        self.game = game_screen
    
    def calculate_total_stats(self):
        """총 스탯 계산"""
        # 기본 스탯 초기화
        self.game.strength = self.game.conqueror_strength
        self.game.thievery = self.game.conqueror_thievery
        self.game.experience = self.game.conqueror_experience
        self.game.regeneration = self.game.conqueror_regeneration
        self.game.luck = self.game.conqueror_luck
        self.game.credit = self.game.conqueror_credit
        self.game.critical = self.game.conqueror_critical
        self.game.greed = self.game.conqueror_greed
        self.game.penetration = self.game.conqueror_penetration
        self.game.resistance = getattr(self.game, 'conqueror_resistance', 0)
        
        # 장비 스탯 추가
        self._add_equipment_stats()
        
        # 세트 보너스 추가
        self._add_set_bonuses()
        
        # 용병 스탯 추가
        self._add_mercenary_stats()
        
        # 아티팩트 스탯 추가
        self._add_artifact_stats()
        
        # 공격력 계산
        self._calculate_attack_power()
    
    def _add_equipment_stats(self):
        """장비 스탯 추가"""
        for slot, item in self.game.equipped_items.items():
            if not item:
                continue
            
            # 강화 배율 (강화 레벨당 +5%)
            enhancement = item.get('enhancement', 0)
            enhancement_multiplier = 1 + (enhancement * 0.05)
            
            # 각 스탯 추가
            stats_to_add = [
                'strength', 'thievery', 'experience', 'regeneration',
                'luck', 'credit', 'critical', 'greed', 'penetration'
            ]
            
            for stat in stats_to_add:
                if stat in item and item[stat] > 0:
                    value = int(item[stat] * enhancement_multiplier)
                    current_value = getattr(self.game, stat, 0)
                    setattr(self.game, stat, current_value + value)
    
    def _add_set_bonuses(self):
        """세트 보너스 스탯 추가"""
        if not hasattr(self.game, 'set_bonuses'):
            return
        
        for set_name, set_data in self.game.set_bonuses.items():
            for bonus in set_data['bonuses']:
                if bonus.get('strength'):
                    self.game.strength += bonus['strength']
                if bonus.get('thievery'):
                    self.game.thievery += bonus['thievery']
                if bonus.get('experience'):
                    self.game.experience += bonus['experience']
                if bonus.get('critical'):
                    self.game.critical += bonus['critical']
                if bonus.get('regeneration'):
                    self.game.regeneration += bonus['regeneration']
    
    def _add_mercenary_stats(self):
        """용병 스탯 추가"""
        if not hasattr(self.game, 'mercenaries'):
            return
        
        for mercenary in self.game.mercenaries:
            if not mercenary.get('is_active', False):
                continue
            
            grade = mercenary.get('grade', 'F')
            # 등급별 스탯 보너스
            grade_bonuses = {
                'F': {'strength': 10},
                'D': {'strength': 30, 'regeneration': 10},
                'C': {'strength': 70, 'regeneration': 30, 'critical': 1},
                'B': {'strength': 150, 'regeneration': 70, 'critical': 2, 'thievery': 50},
                'A': {'strength': 300, 'regeneration': 150, 'critical': 3, 'thievery': 100, 'experience': 50},
                'S': {'strength': 600, 'regeneration': 300, 'critical': 5, 'thievery': 200, 'experience': 100, 'luck': 2}
            }
            
            bonuses = grade_bonuses.get(grade, {})
            for stat, value in bonuses.items():
                current_value = getattr(self.game, stat, 0)
                setattr(self.game, stat, current_value + value)
    
    def _add_artifact_stats(self):
        """아티팩트 스탯 추가"""
        if not hasattr(self.game, 'artifact_slots'):
            return
        
        for artifact in self.game.artifact_slots:
            if not artifact:
                continue
            
            # 아티팩트 효과 적용
            artifact_type = artifact.get('type', '')
            if artifact_type == 'strength':
                self.game.strength += artifact.get('value', 0)
            elif artifact_type == 'critical':
                self.game.critical += artifact.get('value', 0)
            elif artifact_type == 'regeneration':
                self.game.regeneration += artifact.get('value', 0)
            elif artifact_type == 'thievery':
                self.game.thievery += artifact.get('value', 0)
            elif artifact_type == 'experience':
                self.game.experience += artifact.get('value', 0)
    
    def _calculate_attack_power(self):
        """공격력 계산"""
        base_attack = 10
        strength_multiplier = 1.5
        
        # 기본 공격력 = 기본값 + (근력 * 배율)
        self.game.player_attack = int(base_attack + (self.game.strength * strength_multiplier))
        
        # 직업별 공격력 보너스
        if hasattr(self.game, 'character_job'):
            job_attack_bonuses = {
                '야만전사': 1.15,  # 15% 추가 공격력
                '사냥꾼': 1.10,    # 10% 추가 공격력
                '영혼술사': 1.12,  # 12% 추가 공격력
                '독재자': 1.10     # 10% 추가 공격력 (별도 적용됨)
            }
            
            bonus = job_attack_bonuses.get(self.game.character_job, 1.0)
            if self.game.character_job != '독재자':  # 독재자는 나중에 별도 적용
                self.game.player_attack = int(self.game.player_attack * bonus)
        
        # 레벨 보너스
        if hasattr(self.game, 'scarecrow_level'):
            level_bonus = 1 + (self.game.scarecrow_level * 0.01)
            self.game.player_attack = int(self.game.player_attack * level_bonus)
    
    def calculate_scarecrow_stats(self):
        """허수아비 스탯 계산"""
        level = getattr(self.game, 'scarecrow_level', 1)
        
        # 기본 체력 계산
        base_hp = 100
        hp_multiplier = 1.5
        self.game.scarecrow_max_hp = int(base_hp * (level ** hp_multiplier))
        
        # 기본 공격력 계산
        base_attack = 5
        attack_multiplier = 1.3
        self.game.scarecrow_attack = int(base_attack * (level ** attack_multiplier))
        
        # 특수 허수아비 보너스
        if hasattr(self.game, 'is_special_scarecrow') and self.game.is_special_scarecrow:
            self.game.scarecrow_max_hp = int(self.game.scarecrow_max_hp * 1.5)
            self.game.scarecrow_attack = int(self.game.scarecrow_attack * 1.3)
        
        return {
            'max_hp': self.game.scarecrow_max_hp,
            'attack': self.game.scarecrow_attack
        }
    
    def calculate_element_damage_multiplier(self):
        """원소 데미지 배율 계산"""
        # 기본 배율 1.0
        multiplier = 1.0
        
        # 치명타 발동 시
        if hasattr(self.game, 'is_critical_hit') and self.game.is_critical_hit:
            # 기본 치명타 배율 2.0
            base_crit_multiplier = 2.0
            
            # 궁사 직업: 치명타 배율 2배 증가
            if hasattr(self.game, 'character_job') and self.game.character_job == '궁사':
                base_crit_multiplier = 4.0
            
            multiplier *= base_crit_multiplier
        
        # 원소 속성에 따른 추가 배율
        if hasattr(self.game, 'equipped_element'):
            element_bonuses = {
                'fire': 1.2,    # 화염 20% 추가
                'ice': 1.15,    # 빙결 15% 추가
                'lightning': 1.25,  # 번개 25% 추가
                'dark': 1.18,   # 암흑 18% 추가
                'holy': 1.22    # 신성 22% 추가
            }
            
            element = self.game.equipped_element
            if element in element_bonuses:
                multiplier *= element_bonuses[element]
        
        return multiplier
    
    def calculate_defense_reduction(self):
        """방어력 감소 계산 (불굴 스탯 기반)"""
        if not hasattr(self.game, 'penetration'):
            return 0
        
        # 불굴 스탯의 %만큼 적 방어력 무시
        penetration_percent = min(self.game.penetration, 50)  # 최대 50%
        
        return penetration_percent / 100
    
    def calculate_damage_reduction(self):
        """피해 감소 계산 (저항 스탯 기반)"""
        if not hasattr(self.game, 'resistance'):
            return 0
        
        # 저항 스탯의 %만큼 받는 피해 감소
        resistance_percent = min(self.game.resistance, 75)  # 최대 75%
        
        return resistance_percent / 100
    
    def calculate_gold_multiplier(self):
        """골드 획득 배율 계산"""
        base_multiplier = 1.0
        
        # 도벽 스탯 적용
        if hasattr(self.game, 'thievery'):
            base_multiplier += (self.game.thievery / 1000)
        
        # 직업 보너스
        if hasattr(self.game, 'character_job'):
            job_bonuses = {
                '권력가': 1.20,   # 20% 추가
                '흑막': 1.15,     # 15% 추가
                '부패자': 1.15    # 15% 추가
            }
            bonus = job_bonuses.get(self.game.character_job, 1.0)
            base_multiplier *= bonus
        
        # 황금 허수아비 보너스
        if hasattr(self.game, 'is_special_scarecrow') and self.game.is_special_scarecrow:
            if hasattr(self.game, 'special_ability') and self.game.special_ability == 'evasion':
                base_multiplier *= 2.0
        
        return base_multiplier
    
    def calculate_exp_multiplier(self):
        """경험치 획득 배율 계산"""
        base_multiplier = 1.0
        
        # 경험 스탯 적용
        if hasattr(self.game, 'experience'):
            base_multiplier += (self.game.experience / 1000)
        
        # 직업 보너스
        if hasattr(self.game, 'character_job'):
            job_bonuses = {
                '현자': 1.15,     # 15% 추가
                '선동가': 1.15    # 15% 추가
            }
            bonus = job_bonuses.get(self.game.character_job, 1.0)
            base_multiplier *= bonus
        
        return base_multiplier
