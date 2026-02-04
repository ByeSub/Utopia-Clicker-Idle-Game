# -*- coding: utf-8 -*-
"""
툴팁 렌더러
모든 툴팁 표시 로직을 담당
"""
import pygame


class TooltipRenderer:
    """툴팁 렌더링을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스에 대한 참조
        """
        self.game = game_screen
    
    def draw_set_bonus_tooltip(self, screen, mouse_pos, set_name):
        """세트 보너스 툴팁 표시"""
        if set_name not in self.game.set_bonuses:
            return
        
        set_data = self.game.set_bonuses[set_name]
        pieces = set_data['pieces']
        bonuses = set_data['bonuses']
        
        # 툴팁 높이 계산
        base_height = 70
        for bonus in bonuses:
            base_height += 20
            bonus_count = sum([1 for k in ['strength', 'thievery', 'experience', 'critical', 'regeneration'] if bonus.get(k)])
            base_height += bonus_count * 18
            base_height += 5
        
        tooltip_width = 300
        tooltip_height = base_height
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        if tooltip_x + tooltip_width > self.game.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.game.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (100, 200, 255), tooltip_rect, 2)
        
        title_text = self.game.korean_font_medium.render(f'세트 {set_name} 보너스', True, (100, 200, 255))
        screen.blit(title_text, (tooltip_x + 10, tooltip_y + 10))
        
        pieces_text = self.game.korean_font_small.render(f'조각: {pieces}개', True, (200, 200, 200))
        screen.blit(pieces_text, (tooltip_x + 10, tooltip_y + 35))
        
        pygame.draw.line(screen, (100, 100, 100), 
                        (tooltip_x + 10, tooltip_y + 60), 
                        (tooltip_x + tooltip_width - 10, tooltip_y + 60), 1)
        
        y_offset = tooltip_y + 70
        for bonus in bonuses:
            tier = bonus['tier']
            tier_text = self.game.korean_font_small.render(f'{tier}단계 보너스:', True, (150, 255, 150))
            screen.blit(tier_text, (tooltip_x + 10, y_offset))
            y_offset += 20
            
            bonus_parts = []
            if bonus.get('strength'): bonus_parts.append(f"근력 +{bonus['strength']}")
            if bonus.get('thievery'): bonus_parts.append(f"도벽 +{bonus['thievery']}")
            if bonus.get('experience'): bonus_parts.append(f"경험 +{bonus['experience']}")
            if bonus.get('critical'): bonus_parts.append(f"치명 +{bonus['critical']}%")
            if bonus.get('regeneration'): bonus_parts.append(f"재생 +{bonus['regeneration']}")
            
            for part in bonus_parts:
                part_text = self.game.korean_font_small.render(f"{part}", True, (200, 200, 200))
                screen.blit(part_text, (tooltip_x + 10, y_offset))
                y_offset += 18
            
            y_offset += 5
    
    def draw_scarecrow_tooltip(self, screen, mouse_pos):
        """특수 허수아비 툴팁"""
        if not self.game.is_special_scarecrow:
            return
        
        debuff_info = {
            'fear': ('공포의 벽', f'공격력 {self.game.special_value}% 감소', '공포에 빠져 플레이어의 공격력이 감소합니다.'),
            'blind': ('빛의 분노', f'명중률 {self.game.special_value}% 감소', '빛에 빠져 플레이어의 명중률이 50% 감소합니다.'),
            'curse': ('저주 인형', f'저주에 의한 피해 {self.game.special_value}% 증가', '저주에 빠져 플레이어의 체력이 5% 감소합니다.'),
            'freeze': ('빙결', f'자동 사냥 쿨타임 {self.game.special_value}% 증가', '빙결에 걸리면 움직임이 100% 멈춥니다. (2초 지속)'),
            'poison': ('중독', f'독에 의한 피해 {self.game.special_value}% 증가', '독에 걸리면 체력이 10% 감소합니다.'),
            'darkness': ('암흑의 힘', f'암흑 {self.game.special_value}% 증가', '암흑에 걸리면 명중률이 20% 감소합니다.'),
            'chaos': ('혼돈', '운이 좋지 않음', '운이 좋지 않아 예측할 수 없습니다.'),
            'blackout': ('암전', '암전', '암전에 걸리면 시야가 완전히 가려집니다.'),
            'evasion': ('황금', f'공격시 골드 획득량 2배', '공격시 도벽 능력치의 2배만큼 골드를 획득합니다.'),
            'escape': ('도망', f'{self.game.special_value}% 확률 도망', '도망칠 확률이 증가합니다.'),
            'reflect': ('반사', f'{self.game.special_value}% 피해 반사', '받는 피해를 일정 비율 반사합니다.')
        }
        
        if self.game.special_ability not in debuff_info:
            return
        
        title, effect, description = debuff_info[self.game.special_ability]
        
        tooltip_width = 320
        tooltip_height = 110
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        if tooltip_x + tooltip_width > self.game.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.game.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (50, 30, 30), tooltip_rect)
        pygame.draw.rect(screen, (255, 100, 100), tooltip_rect, 2)
        
        title_text = self.game.korean_font_medium.render(f'{title} (특수)', True, (255, 100, 100))
        screen.blit(title_text, (tooltip_x + 10, tooltip_y + 10))
        
        effect_text = self.game.korean_font_small.render(f'효과: {effect}', True, (255, 200, 100))
        screen.blit(effect_text, (tooltip_x + 10, tooltip_y + 40))
        
        pygame.draw.line(screen, (100, 100, 100), 
                        (tooltip_x + 10, tooltip_y + 65), 
                        (tooltip_x + tooltip_width - 10, tooltip_y + 65), 1)
        
        desc_text = self.game.korean_font_small.render(description, True, (200, 200, 200))
        screen.blit(desc_text, (tooltip_x + 10, tooltip_y + 75))
    
    def draw_equipment_tooltip(self, screen, mouse_pos):
        """장비 툴팁 표시"""
        if not self.game.hovered_equipment_slot:
            return
        
        item = self.game.equipped_items.get(self.game.hovered_equipment_slot)
        if not item:
            return
        
        stat_count = sum(1 for key in ['strength', 'thievery', 'experience', 'regeneration', 'luck', 'credit', 'critical', 'greed'] 
                        if key in item and item[key] > 0)
        
        tooltip_width = 250
        tooltip_height = 90 + (stat_count * 22)
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        if tooltip_x + tooltip_width > self.game.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.game.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (200, 200, 200), tooltip_rect, 2)
        
        rarity_color = item.get('rarity_color', (255, 215, 0))
        name_text = self.game.korean_font_medium.render(item['item_name'], True, rarity_color)
        screen.blit(name_text, (tooltip_x + 10, tooltip_y + 10))
        
        rarity_name = item.get('rarity_name', 'uncommon')
        rarity_text_map = {
            'uncommon': '언커먼',
            'common': '커먼',
            'rare': '레어',
            'epic': '에픽',
            'legendary': '레전드',
            'artifact': '아티펙트',
            'mythic': '미스틱',
            'mystic': '이터널'
        }
        rarity_display = rarity_text_map.get(rarity_name, '알 수 없음')
        rarity_text = self.game.korean_font_small.render(f'희귀도: {rarity_display}', True, rarity_color)
        screen.blit(rarity_text, (tooltip_x + 10, tooltip_y + 35))
        
        pygame.draw.line(screen, (100, 100, 100), 
                        (tooltip_x + 10, tooltip_y + 60), 
                        (tooltip_x + tooltip_width - 10, tooltip_y + 60), 1)
        
        y_offset = tooltip_y + 70
        
        stats_info = [
            ('strength', '근력', '공격력', '+', ''),
            ('thievery', '도벽', '공격시 골드량 증가', '+', ''),
            ('experience', '경험', '처치시 골드량 증가', '+', ''),
            ('regeneration', '재생', '분당 체력회복', '+', ''),
            ('luck', '행운', '상자 확률', '+', '%'),
            ('credit', '신용', '상점 할인', '+', '%'),
            ('critical', '치명', '치명타 및 극대화', '+', '%'),
            ('greed', '인색', '폐기시 골드 환불', '+', '%'),
            ('penetration', '불굴', '방어력 무시', '+', '%')
        ]
        
        for stat_key, stat_name, stat_desc, prefix, suffix in stats_info:
            if stat_key not in item:
                continue
            
            value = item[stat_key]
            
            if value <= 0:
                continue
            
            if suffix == '%':
                stat_text = self.game.korean_font_small.render(
                    f"{stat_name}: {prefix}{value}{suffix} ({stat_desc})", 
                    True, (200, 200, 200))
            else:
                stat_text = self.game.korean_font_small.render(
                    f"{stat_name}: {prefix}{value} ({stat_desc})", 
                    True, (200, 200, 200))
            screen.blit(stat_text, (tooltip_x + 10, y_offset))
            y_offset += 22
    
    def draw_inventory_tooltip(self, screen, mouse_pos):
        """포션 툴팁 화면에 표시"""
        if not self.game.hovered_inventory_slot or self.game.hovered_inventory_slot not in self.game.inventory:
            return
        
        potion = self.game.inventory[self.game.hovered_inventory_slot]
        
        tooltip_width = 280
        tooltip_height = 120
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        if tooltip_x + tooltip_width > self.game.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.game.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (200, 200, 200), tooltip_rect, 2)
        
        name_text = self.game.korean_font_medium.render(potion['name'], True, (255, 255, 100))
        screen.blit(name_text, (tooltip_x + 10, tooltip_y + 10))
        
        count_text = self.game.korean_font_small.render(f'갯수: {potion["count"]}개', True, (200, 200, 200))
        screen.blit(count_text, (tooltip_x + 10, tooltip_y + 35))
        
        effect_y = tooltip_y + 55
        if potion.get('heal_hp', 0) > 0:
            effect_text = self.game.korean_font_small.render(f'체력: 회복 +{potion["heal_hp"]}', True, (100, 255, 100))
            screen.blit(effect_text, (tooltip_x + 10, effect_y))
        elif potion.get('heal_mp', 0) > 0:
            effect_text = self.game.korean_font_small.render(f'마나: 회복 +{potion["heal_mp"]}', True, (100, 200, 255))
            screen.blit(effect_text, (tooltip_x + 10, effect_y))
        
        auto_status = "활성화" if potion['auto_use'] else "비활성화"
        auto_color = (100, 255, 100) if potion['auto_use'] else (150, 150, 150)
        auto_text = self.game.korean_font_small.render(f'자동 사용: {auto_status} (HP/MP {int(potion["threshold"]*100)}% 이하)', True, auto_color)
        screen.blit(auto_text, (tooltip_x + 10, tooltip_y + 75))
        
        usage_text = self.game.korean_font_small.render('왼쪽 클릭: 사용 | 오른쪽 클릭: 자동 사용 설정 | 설정에서 자동 회복량 설정', True, (180, 180, 180))
        screen.blit(usage_text, (tooltip_x + 10, tooltip_y + 95))
    
    def draw_stat_summary_tooltip(self, screen, mouse_pos):
        """특성 툴팁 화면에 표시"""
        if not hasattr(self.game, 'stat_summary_rects'):
            return
        
        hovered_stat = None
        for stat_key, (rect, description) in self.game.stat_summary_rects.items():
            if rect.collidepoint(mouse_pos):
                hovered_stat = (stat_key, description)
                break
        
        if not hovered_stat:
            return
        
        stat_key, description = hovered_stat
        
        stat_names = {
            'strength': '근력',
            'thievery': '도벽',
            'experience': '경험',
            'regeneration': '재생',
            'luck': '행운',
            'credit': '신용',
            'critical': '치명',
            'greed': '인색',
            'penetration': '불굴',
            'resistance': '저항'
        }
        
        stat_name = stat_names.get(stat_key, stat_key)
        
        tooltip_width = 300
        tooltip_height = 80
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        if tooltip_x + tooltip_width > self.game.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.game.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (100, 200, 255), tooltip_rect, 2)
        
        title_text = self.game.korean_font_medium.render(stat_name, True, (100, 200, 255))
        screen.blit(title_text, (tooltip_x + 10, tooltip_y + 10))
        
        pygame.draw.line(screen, (100, 100, 100), 
                        (tooltip_x + 10, tooltip_y + 40), 
                        (tooltip_x + tooltip_width - 10, tooltip_y + 40), 1)
        
        desc_text = self.game.korean_font_small.render(description, True, (200, 200, 200))
        screen.blit(desc_text, (tooltip_x + 10, tooltip_y + 50))
    
    def draw_skill_tooltip(self, screen, skill, mouse_pos):
        """스킬 툴팁 표시"""
        tooltip_width = 320
        tooltip_height = 150
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        if tooltip_x + tooltip_width > self.game.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.game.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (100, 200, 255), tooltip_rect, 2)
        
        name_text = self.game.korean_font_medium.render(skill['name'], True, (255, 255, 100))
        screen.blit(name_text, (tooltip_x + 10, tooltip_y + 10))
        
        type_text = self.game.korean_font_small.render(f"타입: {skill['type']}", True, (200, 200, 200))
        screen.blit(type_text, (tooltip_x + 10, tooltip_y + 35))
        
        desc_text = self.game.korean_font_small.render(skill['description'], True, (200, 200, 200))
        screen.blit(desc_text, (tooltip_x + 10, tooltip_y + 60))
        
        cooldown_text = self.game.korean_font_small.render(f"쿨타임: {skill['cooldown']}초", True, (150, 150, 255))
        screen.blit(cooldown_text, (tooltip_x + 10, tooltip_y + 85))
        
        if skill['type'] == '액티브':
            mana_text = self.game.korean_font_small.render(f"소모 마나: {skill.get('mana_cost', 0)}", True, (100, 200, 255))
            screen.blit(mana_text, (tooltip_x + 10, tooltip_y + 110))
    
    def draw_buff_tooltip(self, screen, buff, mouse_pos):
        """버프 툴팁 표시"""
        tooltip_width = 280
        tooltip_height = 120
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        if tooltip_x + tooltip_width > self.game.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.game.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (100, 255, 100), tooltip_rect, 2)
        
        name_text = self.game.korean_font_medium.render(buff['name'], True, (100, 255, 100))
        screen.blit(name_text, (tooltip_x + 10, tooltip_y + 10))
        
        desc_text = self.game.korean_font_small.render(buff.get('description', ''), True, (200, 200, 200))
        screen.blit(desc_text, (tooltip_x + 10, tooltip_y + 35))
        
        remaining = buff['end_time'] - pygame.time.get_ticks() / 1000
        time_text = self.game.korean_font_small.render(f"남은 시간: {int(remaining)}초", True, (255, 255, 100))
        screen.blit(time_text, (tooltip_x + 10, tooltip_y + 60))
    
    def draw_stat_tooltip(self, screen, stat_key, mouse_pos):
        """스탯 툴팁 표시"""
        stat_descriptions = {
            'attack': '공격력: 적에게 주는 기본 피해량',
            'defense': '방어력: 받는 피해 감소',
            'hp': '체력: 현재/최대 체력',
            'mp': '마나: 현재/최대 마나',
            'critical_chance': '치명타율: 치명타 발생 확률',
            'critical_damage': '치명타 피해: 치명타 발생 시 추가 피해량',
            'dodge': '회피율: 공격 회피 확률',
            'hit_rate': '명중률: 공격이 명중할 확률'
        }
        
        description = stat_descriptions.get(stat_key, '알 수 없는 스탯')
        
        tooltip_width = 300
        tooltip_height = 80
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        if tooltip_x + tooltip_width > self.game.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.game.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (100, 200, 255), tooltip_rect, 2)
        
        desc_text = self.game.korean_font_small.render(description, True, (200, 200, 200))
        screen.blit(desc_text, (tooltip_x + 10, tooltip_y + 30))
