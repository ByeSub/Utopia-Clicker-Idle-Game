"""
장비 마법부여 시스템
"""
import pygame
import random


class EnchantmentSystem:
    """마법부여 시스템"""
    
    # 마법부여 가능한 속성 목록
    ENCHANT_STATS = {
        'strength': {'name': '근력', 'color': (255, 100, 100)},
        'critical': {'name': '치명타', 'color': (255, 215, 0)},
        'penetration': {'name': '불굴', 'color': (150, 255, 150)},
        'attack_speed': {'name': '공격속도', 'color': (100, 200, 255)},
        'damage': {'name': '데미지', 'color': (255, 150, 100)},
    }
    
    def __init__(self, game):
        self.game = game
        self.enchant_target = None  # 마법부여 대상 장비
        self.selected_stat = None  # 선택된 속성
        self.enchant_in_progress = False
        self.enchant_result = None
    
    def can_enchant(self, equipment_slot):
        """마법부여 가능 여부 확인"""
        if equipment_slot not in self.game.equipped_items:
            return False, "장비가 장착되어 있지 않습니다."
        
        # 마법석 보유 여부 확인
        if not self.has_magic_stone():
            return False, "마법석이 부족합니다."
        
        return True, "마법부여 가능"
    
    def has_magic_stone(self):
        """마법석 보유 여부"""
        # 인벤토리에서 magic_01 아이템 확인
        inventory = self.game.db.get_inventory(self.game.user['id'])
        for item in inventory:
            if item['item_id'] == 'magic_01' and item['quantity'] > 0:
                return True
        return False
    
    def get_magic_stone_count(self):
        """마법석 개수 조회"""
        inventory = self.game.db.get_inventory(self.game.user['id'])
        for item in inventory:
            if item['item_id'] == 'magic_01':
                return item['quantity']
        return 0
    
    def attempt_enchant(self):
        """마법부여 시도"""
        if not self.enchant_target or not self.selected_stat:
            return False, "속성을 선택해주세요."
        
        # 마법석 소모
        if not self.consume_magic_stone():
            return False, "마법석이 부족합니다."
        
        # 랜덤 수치 결정 (0.1% ~ 5.0%)
        enchant_value = round(random.uniform(0.1, 5.0), 1)
        
        # 장비에 마법부여 적용
        item = self.game.equipped_items[self.enchant_target]
        
        # enchantments 필드가 없으면 생성
        if 'enchantments' not in item:
            item['enchantments'] = {}
        
        # 기존 마법부여 값에 추가 (누적)
        if self.selected_stat in item['enchantments']:
            item['enchantments'][self.selected_stat] += enchant_value
        else:
            item['enchantments'][self.selected_stat] = enchant_value
        
        # DB에 저장
        self.save_enchantment(item)
        
        self.enchant_result = {
            'stat': self.selected_stat,
            'value': enchant_value,
            'total': item['enchantments'][self.selected_stat]
        }
        
        return True, f"{self.ENCHANT_STATS[self.selected_stat]['name']} +{enchant_value}% 부여 성공!"
    
    def consume_magic_stone(self):
        """마법석 소모"""
        try:
            # 인벤토리에서 마법석 1개 소모
            inventory = self.game.db.get_inventory(self.game.user['id'])
            for item in inventory:
                if item['item_id'] == 'magic_01' and item['quantity'] > 0:
                    new_quantity = item['quantity'] - 1
                    if new_quantity == 0:
                        # 수량이 0이면 삭제
                        self.game.db.remove_inventory_item(self.game.user['id'], item['id'])
                    else:
                        # 수량 감소
                        self.game.db.update_inventory_quantity(self.game.user['id'], item['id'], new_quantity)
                    return True
            return False
        except Exception as e:
            print(f"마법석 소모 오류: {e}")
            return False
    
    def save_enchantment(self, item):
        """마법부여 정보 DB 저장"""
        try:
            # equipped_items 테이블 업데이트
            import json
            enchantments_json = json.dumps(item['enchantments'])
            
            cursor = self.game.db.connection.cursor()
            cursor.execute("""
                UPDATE equipped_items 
                SET enchantments = %s 
                WHERE user_id = %s AND slot = %s
            """, (enchantments_json, self.game.user['id'], self.enchant_target))
            self.game.db.connection.commit()
            cursor.close()
            
            # 장비 능력치 재계산
            self.game.update_equipment_stats()
            
            print(f"마법부여 저장 완료: {self.enchant_target}, {enchantments_json}")
        except Exception as e:
            print(f"마법부여 저장 오류: {e}")
    
    def get_enchantment_info(self, item):
        """장비의 마법부여 정보 조회"""
        if 'enchantments' not in item or not item['enchantments']:
            return []
        
        enchant_list = []
        for stat, value in item['enchantments'].items():
            if stat in self.ENCHANT_STATS:
                stat_info = self.ENCHANT_STATS[stat]
                enchant_list.append({
                    'stat': stat,
                    'name': stat_info['name'],
                    'value': value,
                    'color': stat_info['color']
                })
        return enchant_list
    
    def draw_enchantment_popup(self, screen):
        """마법부여 팝업 그리기"""
        if not self.enchant_target or self.enchant_target not in self.game.equipped_items:
            self.game.active_popup = None
            return
        
        item = self.game.equipped_items[self.enchant_target]
        
        # 팝업 크기 및 위치
        popup_width = 650
        popup_height = 700
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        
        # 오버레이
        overlay = pygame.Surface((self.game.width, self.game.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        # 팝업 배경
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        self.game.popup_rect = popup_rect
        self.game.draw_gradient_rect(screen, popup_rect, (40, 45, 60), (30, 35, 50), border_radius=15)
        pygame.draw.rect(screen, (100, 150, 200), popup_rect, 3, border_radius=15)
        
        # 폰트
        font_title = self.game.korean_font_xl  # 28px
        font_medium = self.game.korean_font_medium_20  # 20px
        font_small = self.game.korean_font  # 16px
        
        # 제목
        title_text = font_title.render('⚡ 마법부여', True, (255, 215, 100))
        screen.blit(title_text, (popup_x + 30, popup_y + 20))
        
        # 닫기 버튼
        close_button = pygame.Rect(popup_x + popup_width - 50, popup_y + 20, 30, 30)
        self.game.enchantment_close_button_rect = close_button
        pygame.draw.rect(screen, (200, 100, 100), close_button, border_radius=5)
        close_text = font_medium.render('X', True, (255, 255, 255))
        close_text_rect = close_text.get_rect(center=close_button.center)
        screen.blit(close_text, close_text_rect)
        
        y_offset = popup_y + 70
        
        # 장비 정보
        item_name = item.get('name', '알 수 없는 장비')
        item_text = font_medium.render(f"대상 장비: {item_name}", True, (200, 200, 200))
        screen.blit(item_text, (popup_x + 30, y_offset))
        y_offset += 40
        
        # 현재 마법부여 정보
        enchant_info = self.get_enchantment_info(item)
        if enchant_info:
            enchant_title = font_small.render('현재 마법부여:', True, (150, 150, 150))
            screen.blit(enchant_title, (popup_x + 30, y_offset))
            y_offset += 25
            
            for info in enchant_info:
                enchant_text = font_small.render(
                    f"  • {info['name']}: +{info['value']:.1f}%",
                    True, info['color']
                )
                screen.blit(enchant_text, (popup_x + 50, y_offset))
                y_offset += 25
        y_offset += 20
        
        # 마법석 보유량
        stone_count = self.get_magic_stone_count()
        stone_text = font_small.render(f"보유 마법석: {stone_count}개", True, (150, 200, 255))
        screen.blit(stone_text, (popup_x + 30, y_offset))
        y_offset += 40
        
        # 속성 선택
        select_text = font_medium.render('부여할 속성 선택:', True, (200, 200, 200))
        screen.blit(select_text, (popup_x + 30, y_offset))
        y_offset += 35
        
        # 속성 버튼들
        if not hasattr(self.game, 'enchant_stat_rects'):
            self.game.enchant_stat_rects = {}
        self.game.enchant_stat_rects.clear()
        
        button_width = 280
        button_height = 50
        for stat, stat_info in self.ENCHANT_STATS.items():
            stat_rect = pygame.Rect(popup_x + 30, y_offset, button_width, button_height)
            self.game.enchant_stat_rects[stat] = stat_rect
            
            # 선택된 속성 하이라이트
            if stat == self.selected_stat:
                self.game.draw_gradient_rect(screen, stat_rect, (80, 120, 80), (60, 100, 60), border_radius=8)
                pygame.draw.rect(screen, (100, 255, 100), stat_rect, 3, border_radius=8)
            else:
                self.game.draw_gradient_rect(screen, stat_rect, (60, 70, 85), (50, 60, 75), border_radius=8)
                pygame.draw.rect(screen, stat_info['color'], stat_rect, 2, border_radius=8)
            
            stat_text = font_small.render(stat_info['name'], True, (255, 255, 255))
            stat_text_rect = stat_text.get_rect(center=stat_rect.center)
            screen.blit(stat_text, stat_text_rect)
            
            y_offset += 60
        
        y_offset += 20
        
        # 안내 문구
        guide_text = font_small.render('※ 마법부여는 0.1% ~ 5.0% 랜덤 부여됩니다', True, (150, 150, 150))
        screen.blit(guide_text, (popup_x + 30, y_offset))
        y_offset += 25
        
        guide_text2 = font_small.render('※ 마법부여는 누적되어 적용됩니다', True, (150, 150, 150))
        screen.blit(guide_text2, (popup_x + 30, y_offset))
        y_offset += 40
        
        # 마법부여 버튼
        enchant_button = pygame.Rect(popup_x + 30, y_offset, popup_width - 60, 50)
        self.game.enchantment_button_rect = enchant_button
        
        if stone_count > 0 and self.selected_stat:
            self.game.draw_gradient_rect(screen, enchant_button, (100, 80, 150), (80, 60, 130), border_radius=8)
            pygame.draw.rect(screen, (150, 120, 200), enchant_button, 3, border_radius=8)
            button_text = font_medium.render('마법부여 (마법석 1개)', True, (255, 255, 255))
        else:
            self.game.draw_gradient_rect(screen, enchant_button, (60, 60, 60), (50, 50, 50), border_radius=8)
            pygame.draw.rect(screen, (100, 100, 100), enchant_button, 2, border_radius=8)
            if stone_count == 0:
                button_text = font_medium.render('마법석 부족', True, (150, 150, 150))
            else:
                button_text = font_medium.render('속성을 선택하세요', True, (150, 150, 150))
        
        button_text_rect = button_text.get_rect(center=enchant_button.center)
        screen.blit(button_text, button_text_rect)
