"""
캐릭터 능력치 시스템 모듈

캐릭터의 총 능력치 계산을 담당합니다:
- 장비 스탯 합산
- 정복자 포인트 적용
- 칭호 효과 적용
- 세트 보너스 적용
- 버프 효과 적용
"""


class StatsCalculator:
    """캐릭터 능력치 계산을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
    
    def calculate_total_stats(self):
        """장비 장착 시 총 스탯 계산 (정복자 포인트, 칭호, 버프 효과 포함)"""
        g = self.game
        
        # 세트 보너스 먼저 계산
        self.calculate_set_bonuses()
        
        base_attack = 1
        total_strength = sum(float(item.get('strength', 0)) for item in g.equipped_items.values())
        total_thievery = sum(float(item.get('thievery', 0)) for item in g.equipped_items.values())
        total_experience = sum(float(item.get('experience', 0)) for item in g.equipped_items.values())
        total_regeneration = sum(float(item.get('regeneration', 0)) for item in g.equipped_items.values())
        total_luck = sum(float(item.get('luck', 0)) for item in g.equipped_items.values())
        total_credit = sum(float(item.get('credit', 0)) for item in g.equipped_items.values())
        total_critical = sum(float(item.get('critical', 0)) for item in g.equipped_items.values())
        total_greed = sum(float(item.get('greed', 0)) for item in g.equipped_items.values())
        total_penetration = sum(float(item.get('penetration', 0)) for item in g.equipped_items.values())
        
        # 정복자 포인트 추가
        # 근력/도벽/경험: 1포인트당 10씩
        total_strength += g.conqueror_strength * 10
        total_thievery += g.conqueror_thievery * 10
        total_experience += g.conqueror_experience * 10
        # 재생: 1포인트당 66.1씩
        total_regeneration += g.conqueror_regeneration * 66.1
        # 행운/신용/치명/인색/불굴/저항: 1포인트당 1%씩 증가
        total_luck += g.conqueror_luck
        total_credit += g.conqueror_credit
        total_critical += g.conqueror_critical
        total_greed += g.conqueror_greed
        total_penetration += g.conqueror_penetration
        # 저항은 0.5%씩 증가
        total_resistance = g.conqueror_resistance * 0.5
        
        # 칭호 효과 추가
        if g.active_title:
            titles_list = g.get_titles_list()
            if g.active_title in titles_list:
                title_stats = titles_list[g.active_title].get('stats', {})
                total_strength += float(title_stats.get('strength', 0))
                total_thievery += float(title_stats.get('thievery', 0))
                total_experience += float(title_stats.get('experience', 0))
                total_regeneration += float(title_stats.get('regeneration', 0))
                total_luck += float(title_stats.get('luck', 0))
                total_credit += float(title_stats.get('credit', 0))
                total_critical += float(title_stats.get('critical', 0))
                total_greed += float(title_stats.get('greed', 0))
                total_penetration += float(title_stats.get('penetration', 0))
        
        # 세트 보너스 추가
        for set_name, set_data in g.set_bonuses.items():
            for bonus in set_data['bonuses']:
                total_strength += float(bonus.get('strength', 0))
                total_thievery += float(bonus.get('thievery', 0))
                total_experience += float(bonus.get('experience', 0))
                total_regeneration += float(bonus.get('regeneration', 0))
                total_luck += float(bonus.get('luck', 0))
                total_credit += float(bonus.get('credit', 0))
                total_critical += float(bonus.get('critical', 0))
                total_greed += float(bonus.get('greed', 0))
                total_penetration += float(bonus.get('penetration', 0))
        
        # 버프 효과 추가
        active_buffs = [b for b in g.player_buffs if b['duration'] > 0]
        for buff in active_buffs:
            total_strength += buff.get('strength', 0)
            total_thievery += buff.get('thievery', 0)
            total_experience += buff.get('experience', 0)
            total_regeneration += buff.get('regeneration', 0)
            total_luck += buff.get('luck', 0)
            total_credit += buff.get('credit', 0)
            total_critical += buff.get('critical', 0)
            total_greed += buff.get('greed', 0)
        
        # 스킬 효과 적용 (패시브 자동 적용 + 장착된 액티브)
        skill_stats = {
            'strength': total_strength,
            'thievery': total_thievery,
            'experience': total_experience,
            'regeneration': total_regeneration,
            'luck': total_luck,
            'credit': total_credit,
            'critical': total_critical,
            'greed': total_greed,
            'penetration': total_penetration,
            'critical_chance': 0,
            'critical_damage': 2.0,
            'life_steal': 0,
            'gold_bonus_chance': 0
        }
        skill_stats = g.skill_system.apply_skill_effects(skill_stats)
        
        # 최종 능력치 계산
        g.strength = skill_stats['strength']
        g.thievery = skill_stats['thievery']
        g.experience = skill_stats['experience']
        g.regeneration = skill_stats['regeneration']
        g.luck = skill_stats['luck']
        g.credit = skill_stats['credit']
        g.critical = skill_stats['critical']
        g.greed = skill_stats['greed']
        g.penetration = skill_stats['penetration']
        g.resistance = total_resistance  # 저항 능력치
        
        # 공격력 계산
        g.player_attack = int(base_attack + g.strength)
    
    def calculate_set_bonuses(self):
        """세트 보너스 계산"""
        g = self.game
        g.set_bonuses = {}
        
        # 장착한 장비의 세트 카운트
        set_counts = {}
        for slot_key, item in g.equipped_items.items():
            if 'set' in item and item['set']:
                set_name = item['set']
                set_counts[set_name] = set_counts.get(set_name, 0) + 1
        
        # 각 세트별 보너스 계산
        for set_name, count in set_counts.items():
            if count >= 2:  # 최소 2개 이상 장착
                g.set_bonuses[set_name] = {
                    'count': count,
                    'bonuses': []
                }
                
                # 2세트 효과
                bonus_2 = g.get_set_bonus_stats(set_name, 2)
                bonus_2['tier'] = 2
                g.set_bonuses[set_name]['bonuses'].append(bonus_2)
                
                # 4세트 효과
                if count >= 4:
                    bonus_4 = g.get_set_bonus_stats(set_name, 4)
                    bonus_4['tier'] = 4
                    g.set_bonuses[set_name]['bonuses'].append(bonus_4)
                
                # 6세트 효과
                if count >= 6:
                    bonus_6 = g.get_set_bonus_stats(set_name, 6)
                    bonus_6['tier'] = 6
                    g.set_bonuses[set_name]['bonuses'].append(bonus_6)
                
                # 9세트 효과
                if count >= 9:
                    bonus_9 = g.get_set_bonus_stats(set_name, 9)
                    bonus_9['tier'] = 9
                    g.set_bonuses[set_name]['bonuses'].append(bonus_9)
