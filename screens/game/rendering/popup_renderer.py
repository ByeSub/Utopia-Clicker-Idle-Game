# -*- coding: utf-8 -*-
"""
팝업 렌더러
게임의 모든 팝업 창 렌더링을 담당
"""
import pygame


class PopupRenderer:
    """팝업 렌더링을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스에 대한 참조
        """
        self.game = game_screen
    
    def draw_background_overlay(self, screen):
        """팝업 배경 오버레이 (화면 어둡게)"""
        overlay = pygame.Surface((self.game.width, self.game.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
    
    def draw_popup_base(self, screen, popup_rect, title, border_color=(100, 200, 255)):
        """기본 팝업 배경과 제목"""
        pygame.draw.rect(screen, (30, 30, 45), popup_rect, border_radius=10)
        pygame.draw.rect(screen, border_color, popup_rect, 3, border_radius=10)
        
        title_text = self.game.korean_font_xl.render(title, True, (255, 215, 0))
        title_x = popup_rect.x + popup_rect.width//2 - title_text.get_width()//2
        screen.blit(title_text, (title_x, popup_rect.y + 15))
    
    def draw_artifact_popup(self, screen):
        """아티팩트 선택 팝업"""
        self.draw_background_overlay(screen)
        
        popup_width = 400
        popup_height = 500
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        self.game.popup_rect = popup_rect
        self.draw_popup_base(screen, popup_rect, '아티팩트 선택')
        
        # 아티팩트 목록 표시 (예제)
        y_offset = popup_y + 70
        for i in range(3):
            artifact_name = f"아티팩트 {i+1}"
            text = self.game.korean_font_medium.render(artifact_name, True, (200, 200, 200))
            screen.blit(text, (popup_x + 20, y_offset))
            y_offset += 40
    
    def draw_inventory_item_popup(self, screen):
        """인벤토리 아이템 상세 팝업"""
        if not hasattr(self.game, 'popup_item') or not self.game.popup_item:
            return
        
        self.draw_background_overlay(screen)
        
        item = self.game.popup_item
        popup_width = 450
        popup_height = 550
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        self.game.popup_rect = popup_rect
        pygame.draw.rect(screen, (40, 40, 60), popup_rect, border_radius=10)
        pygame.draw.rect(screen, (200, 200, 200), popup_rect, 3, border_radius=10)
        
        # 아이템 정보 표시
        y_offset = popup_y + 20
        
        # 아이템 이름
        name_text = self.game.korean_font_large.render(item.get('item_name', '알 수 없는 아이템'), 
                                                       True, item.get('rarity_color', (255, 255, 255)))
        screen.blit(name_text, (popup_x + 20, y_offset))
        y_offset += 50
        
        # 스탯 표시
        stats_info = [
            ('strength', '근력'), ('thievery', '도벽'), ('experience', '경험'),
            ('regeneration', '재생'), ('luck', '행운'), ('credit', '신용'),
            ('critical', '치명'), ('greed', '인색'), ('penetration', '불굴')
        ]
        
        for stat_key, stat_name in stats_info:
            if stat_key in item and item[stat_key] > 0:
                stat_text = self.game.korean_font_medium.render(
                    f"{stat_name}: +{item[stat_key]}", 
                    True, (200, 200, 200))
                screen.blit(stat_text, (popup_x + 20, y_offset))
                y_offset += 30
        
        # 버튼 영역
        button_y = popup_y + popup_height - 70
        equip_button = pygame.Rect(popup_x + 50, button_y, 150, 45)
        discard_button = pygame.Rect(popup_x + popup_width - 200, button_y, 150, 45)
        
        # 장착 버튼
        pygame.draw.rect(screen, (50, 150, 50), equip_button, border_radius=8)
        equip_text = self.game.korean_font.render('장착', True, (255, 255, 255))
        equip_text_rect = equip_text.get_rect(center=equip_button.center)
        screen.blit(equip_text, equip_text_rect)
        
        # 폐기 버튼
        pygame.draw.rect(screen, (150, 50, 50), discard_button, border_radius=8)
        discard_text = self.game.korean_font.render('폐기', True, (255, 255, 255))
        discard_text_rect = discard_text.get_rect(center=discard_button.center)
        screen.blit(discard_text, discard_text_rect)
    
    def draw_equipment_popup(self, screen):
        """장착된 장비 상세 팝업"""
        if not hasattr(self.game, 'popup_equipment') or not self.game.popup_equipment:
            return
        
        self.draw_background_overlay(screen)
        
        item = self.game.popup_equipment
        popup_width = 450
        popup_height = 550
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        self.game.popup_rect = popup_rect
        pygame.draw.rect(screen, (40, 40, 60), popup_rect, border_radius=10)
        pygame.draw.rect(screen, (200, 200, 200), popup_rect, 3, border_radius=10)
        
        # 장비 정보 표시
        y_offset = popup_y + 20
        name_text = self.game.korean_font_large.render(item.get('item_name', '알 수 없는 장비'), 
                                                       True, item.get('rarity_color', (255, 255, 255)))
        screen.blit(name_text, (popup_x + 20, y_offset))
        y_offset += 50
        
        # 강화 레벨 표시
        if item.get('enhancement', 0) > 0:
            enh_text = self.game.korean_font_medium.render(f"+{item['enhancement']}", True, (100, 200, 255))
            screen.blit(enh_text, (popup_x + 20, y_offset))
            y_offset += 35
        
        # 스탯 표시
        stats_info = [
            ('strength', '근력'), ('thievery', '도벽'), ('experience', '경험'),
            ('regeneration', '재생'), ('luck', '행운'), ('credit', '신용'),
            ('critical', '치명'), ('greed', '인색'), ('penetration', '불굴')
        ]
        
        for stat_key, stat_name in stats_info:
            if stat_key in item and item[stat_key] > 0:
                stat_text = self.game.korean_font_medium.render(
                    f"{stat_name}: +{item[stat_key]}", 
                    True, (200, 200, 200))
                screen.blit(stat_text, (popup_x + 20, y_offset))
                y_offset += 30
        
        # 버튼 영역
        button_y = popup_y + popup_height - 70
        unequip_button = pygame.Rect(popup_x + 50, button_y, 150, 45)
        enhance_button = pygame.Rect(popup_x + popup_width - 200, button_y, 150, 45)
        
        # 장착 해제 버튼
        pygame.draw.rect(screen, (150, 50, 50), unequip_button, border_radius=8)
        unequip_text = self.game.korean_font.render('장착 해제', True, (255, 255, 255))
        unequip_text_rect = unequip_text.get_rect(center=unequip_button.center)
        screen.blit(unequip_text, unequip_text_rect)
        
        # 강화 버튼
        pygame.draw.rect(screen, (50, 150, 50), enhance_button, border_radius=8)
        enhance_text = self.game.korean_font.render('강화', True, (255, 255, 255))
        enhance_text_rect = enhance_text.get_rect(center=enhance_button.center)
        screen.blit(enhance_text, enhance_text_rect)
    
    def draw_skill_equip_popup(self, screen):
        """스킬 장착 팝업"""
        if not hasattr(self.game, 'popup_skill') or not self.game.popup_skill:
            return
        
        self.draw_background_overlay(screen)
        
        skill = self.game.popup_skill
        popup_width = 500
        popup_height = 400
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        self.game.popup_rect = popup_rect
        self.draw_popup_base(screen, popup_rect, '스킬 정보', (150, 100, 255))
        
        # 스킬 정보
        y_offset = popup_y + 70
        
        name_text = self.game.korean_font_large.render(skill.get('name', '알 수 없는 스킬'), True, (255, 255, 100))
        screen.blit(name_text, (popup_x + 20, y_offset))
        y_offset += 45
        
        # 스킬 타입
        type_text = self.game.korean_font.render(f"타입: {skill.get('type', '알 수 없음')}", True, (200, 200, 200))
        screen.blit(type_text, (popup_x + 20, y_offset))
        y_offset += 35
        
        # 스킬 설명
        desc_text = self.game.korean_font.render(skill.get('description', ''), True, (180, 180, 180))
        screen.blit(desc_text, (popup_x + 20, y_offset))
        y_offset += 40
        
        # 쿨타임
        cooldown_text = self.game.korean_font.render(f"쿨타임: {skill.get('cooldown', 0)}초", True, (150, 150, 255))
        screen.blit(cooldown_text, (popup_x + 20, y_offset))
        y_offset += 35
        
        # 마나 소모
        if skill.get('type') == '액티브':
            mana_text = self.game.korean_font.render(f"소모 마나: {skill.get('mana_cost', 0)}", True, (100, 200, 255))
            screen.blit(mana_text, (popup_x + 20, y_offset))
        
        # 장착 버튼
        button_y = popup_y + popup_height - 70
        equip_button = pygame.Rect(popup_x + popup_width//2 - 75, button_y, 150, 45)
        pygame.draw.rect(screen, (50, 150, 50), equip_button, border_radius=8)
        equip_text = self.game.korean_font.render('장착', True, (255, 255, 255))
        equip_text_rect = equip_text.get_rect(center=equip_button.center)
        screen.blit(equip_text, equip_text_rect)
    
    def draw_enhancement_popup(self, screen):
        """강화 팝업"""
        if not hasattr(self.game, 'enhancement_target') or not self.game.enhancement_target:
            return
        
        self.draw_background_overlay(screen)
        
        item = self.game.enhancement_target
        popup_width = 500
        popup_height = 450
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        self.game.popup_rect = popup_rect
        self.draw_popup_base(screen, popup_rect, '장비 강화', (255, 215, 0))
        
        # 아이템 정보
        y_offset = popup_y + 70
        
        name_text = self.game.korean_font_large.render(
            f"{item.get('item_name', '알 수 없는 아이템')} +{item.get('enhancement', 0)}", 
            True, item.get('rarity_color', (255, 255, 255)))
        screen.blit(name_text, (popup_x + 20, y_offset))
        y_offset += 50
        
        # 강화 비용
        current_enh = item.get('enhancement', 0)
        cost = (current_enh + 1) * 1000  # 예시 비용
        cost_text = self.game.korean_font.render(f"강화 비용: {cost:,} 골드", True, (255, 215, 0))
        screen.blit(cost_text, (popup_x + 20, y_offset))
        y_offset += 40
        
        # 성공률
        success_rate = max(10, 100 - current_enh * 5)
        success_text = self.game.korean_font.render(f"성공률: {success_rate}%", True, (100, 255, 100))
        screen.blit(success_text, (popup_x + 20, y_offset))
        y_offset += 50
        
        # 강화 버튼
        button_y = popup_y + popup_height - 80
        enhance_button = pygame.Rect(popup_x + popup_width//2 - 100, button_y, 200, 50)
        
        pygame.draw.rect(screen, (50, 100, 200), enhance_button, border_radius=10)
        enhance_text = self.game.korean_font_large.render('강화하기', True, (255, 255, 255))
        enhance_text_rect = enhance_text.get_rect(center=enhance_button.center)
        screen.blit(enhance_text, enhance_text_rect)
    
    def draw_logout_confirm(self, screen):
        """로그아웃 확인 팝업"""
        self.draw_background_overlay(screen)
        
        popup_width = 400
        popup_height = 200
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        self.game.popup_rect = popup_rect
        pygame.draw.rect(screen, (40, 40, 60), popup_rect, border_radius=15)
        pygame.draw.rect(screen, (255, 100, 100), popup_rect, 3, border_radius=15)
        
        # 확인 메시지
        title_text = self.game.korean_font_large.render('로그아웃', True, (255, 100, 100))
        title_rect = title_text.get_rect(centerx=popup_rect.centerx, y=popup_y + 30)
        screen.blit(title_text, title_rect)
        
        msg_text = self.game.korean_font.render('정말 로그아웃 하시겠습니까?', True, (220, 220, 220))
        msg_rect = msg_text.get_rect(centerx=popup_rect.centerx, y=popup_y + 80)
        screen.blit(msg_text, msg_rect)
        
        # 버튼
        yes_button = pygame.Rect(popup_x + 50, popup_y + popup_height - 60, 130, 40)
        no_button = pygame.Rect(popup_x + popup_width - 180, popup_y + popup_height - 60, 130, 40)
        
        mouse_pos = pygame.mouse.get_pos()
        
        # 예 버튼
        yes_color = (200, 50, 50) if yes_button.collidepoint(mouse_pos) else (150, 50, 50)
        pygame.draw.rect(screen, yes_color, yes_button, border_radius=8)
        yes_text = self.game.korean_font.render('예', True, (255, 255, 255))
        yes_text_rect = yes_text.get_rect(center=yes_button.center)
        screen.blit(yes_text, yes_text_rect)
        
        # 아니오 버튼
        no_color = (80, 80, 100) if no_button.collidepoint(mouse_pos) else (60, 60, 80)
        pygame.draw.rect(screen, no_color, no_button, border_radius=8)
        no_text = self.game.korean_font.render('아니오', True, (255, 255, 255))
        no_text_rect = no_text.get_rect(center=no_button.center)
        screen.blit(no_text, no_text_rect)
        
        # 버튼 rect 저장
        self.game.logout_yes_button = yes_button
        self.game.logout_no_button = no_button
    
    def draw_update_alert(self, screen):
        """업데이트 알림 팝업"""
        self.draw_background_overlay(screen)
        
        popup_width = 500
        popup_height = 300
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        pygame.draw.rect(screen, (40, 40, 60), popup_rect, border_radius=15)
        pygame.draw.rect(screen, (100, 150, 255), popup_rect, 3, border_radius=15)
        
        # 제목
        title_text = self.game.korean_font_large.render('새로운 업데이트', True, (255, 200, 50))
        title_rect = title_text.get_rect(centerx=popup_rect.centerx, y=popup_y + 30)
        screen.blit(title_text, title_rect)
        
        # 내용
        lines = [
            f'새로운 업데이트가 있습니다!',
            '',
            f'현재 버전: {getattr(self.game, "current_version", "알 수 없음")}',
            f'새 버전: {getattr(self.game, "new_version_available", "알 수 없음")}',
            '',
            '업데이트를 원하시면 버튼을 클릭하세요.'
        ]
        
        y_offset = popup_y + 80
        for line in lines:
            if line:
                text = self.game.korean_font_small.render(line, True, (220, 220, 220))
                text_rect = text.get_rect(centerx=popup_rect.centerx, y=y_offset)
                screen.blit(text, text_rect)
            y_offset += 28
        
        # 업데이트 버튼
        button_width = 200
        button_height = 45
        button_x = (self.game.width - button_width) // 2
        button_y = popup_y + popup_height - 70
        button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
        
        mouse_pos = pygame.mouse.get_pos()
        if button_rect.collidepoint(mouse_pos):
            pygame.draw.rect(screen, (80, 180, 255), button_rect, border_radius=10)
        else:
            pygame.draw.rect(screen, (60, 140, 220), button_rect, border_radius=10)
        
        pygame.draw.rect(screen, (100, 200, 255), button_rect, 2, border_radius=10)
        
        button_text = self.game.korean_font.render('업데이트', True, (255, 255, 255))
        button_text_rect = button_text.get_rect(center=button_rect.center)
        screen.blit(button_text, button_text_rect)
