# -*- coding: utf-8 -*-
"""
퀘스트 렌더러
퀘스트 창 및 퀘스트 UI 렌더링
"""
import pygame


class QuestRenderer:
    """퀘스트 렌더링을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스에 대한 참조
        """
        self.game = game_screen
    
    def draw_quest_window(self, screen):
        """퀘스트 창 그리기"""
        # 오버레이
        overlay = pygame.Surface((self.game.width, self.game.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))
        
        # 창 영역
        window_width = 800
        window_height = 600
        window_x = (self.game.width - window_width) // 2
        window_y = (self.game.height - window_height) // 2
        window_rect = pygame.Rect(window_x, window_y, window_width, window_height)
        
        self.game.popup_rect = window_rect
        
        # 배경
        pygame.draw.rect(screen, (30, 30, 45), window_rect, border_radius=10)
        pygame.draw.rect(screen, (100, 120, 180), window_rect, 3, border_radius=10)
        
        # 제목
        title_text = self.game.korean_font_xl.render('퀘스트', True, (255, 215, 0))
        title_rect = title_text.get_rect(centerx=window_rect.centerx, y=window_y + 20)
        screen.blit(title_text, title_rect)
        
        # 퀘스트 목록 영역
        list_y = window_y + 80
        list_height = window_height - 100
        
        # 퀘스트 데이터 가져오기
        quests = getattr(self.game, 'quests', [])
        
        if not quests:
            no_quest_text = self.game.korean_font.render('진행 중인 퀘스트가 없습니다.', True, (150, 150, 150))
            no_quest_rect = no_quest_text.get_rect(center=window_rect.center)
            screen.blit(no_quest_text, no_quest_rect)
            return
        
        # 퀘스트 카드 그리기
        card_height = 120
        card_margin = 15
        y_offset = list_y
        
        for quest in quests[:4]:  # 최대 4개 표시
            self._draw_quest_card(screen, window_x + 20, y_offset, 
                                window_width - 40, card_height, quest)
            y_offset += card_height + card_margin
    
    def _draw_quest_card(self, screen, x, y, width, height, quest):
        """퀘스트 카드 그리기"""
        card_rect = pygame.Rect(x, y, width, height)
        
        # 완료 여부에 따라 배경색 변경
        is_completed = quest.get('current', 0) >= quest.get('target', 1)
        
        if is_completed:
            bg_color = (60, 80, 60)
            border_color = (100, 200, 100)
        else:
            bg_color = (50, 50, 70)
            border_color = (100, 120, 150)
        
        pygame.draw.rect(screen, bg_color, card_rect, border_radius=8)
        pygame.draw.rect(screen, border_color, card_rect, 2, border_radius=8)
        
        # 퀘스트 제목
        title = quest.get('title', '알 수 없는 퀘스트')
        title_text = self.game.korean_font_medium.render(title, True, (255, 255, 100))
        screen.blit(title_text, (x + 15, y + 10))
        
        # 퀘스트 설명
        desc = quest.get('description', '')
        desc_text = self.game.korean_font_small.render(desc, True, (200, 200, 200))
        screen.blit(desc_text, (x + 15, y + 40))
        
        # 진행도
        current = quest.get('current', 0)
        target = quest.get('target', 1)
        progress_text = self.game.korean_font.render(f'진행도: {current}/{target}', True, (150, 200, 255))
        screen.blit(progress_text, (x + 15, y + 65))
        
        # 진행 바
        bar_x = x + 15
        bar_y = y + 90
        bar_width = width - 30
        bar_height = 15
        
        self._draw_progress_bar(screen, bar_x, bar_y, bar_width, bar_height, 
                              current, target)
        
        # 보상 표시
        reward_text = f'보상: {quest.get("reward_gold", 0):,} 골드'
        if quest.get('reward_exp', 0) > 0:
            reward_text += f', {quest.get("reward_exp", 0):,} 경험치'
        
        reward_surface = self.game.korean_font_tiny.render(reward_text, True, (255, 215, 0))
        screen.blit(reward_surface, (x + width - 15 - reward_surface.get_width(), y + 10))
    
    def _draw_progress_bar(self, screen, x, y, width, height, current, maximum):
        """진행 바 그리기 (내부 메서드)"""
        # 배경
        bg_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(screen, (30, 30, 30), bg_rect, border_radius=3)
        
        # 진행 바
        if maximum > 0:
            progress = min(1.0, current / maximum)
            fg_width = int(width * progress)
            if fg_width > 0:
                fg_rect = pygame.Rect(x, y, fg_width, height)
                pygame.draw.rect(screen, (100, 200, 100), fg_rect, border_radius=3)
        
        # 테두리
        pygame.draw.rect(screen, (100, 100, 100), bg_rect, 1, border_radius=3)
    
    def draw_quest_popup_enhanced(self, screen):
        """강화된 퀘스트 팝업 (완료/보상 수령)"""
        if not hasattr(self.game, 'quest_popup_data'):
            return
        
        quest = self.game.quest_popup_data
        
        # 오버레이
        overlay = pygame.Surface((self.game.width, self.game.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        
        # 팝업 영역
        popup_width = 500
        popup_height = 350
        popup_x = (self.game.width - popup_width) // 2
        popup_y = (self.game.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        # 배경 (골드 테두리)
        pygame.draw.rect(screen, (40, 40, 60), popup_rect, border_radius=15)
        pygame.draw.rect(screen, (255, 215, 0), popup_rect, 3, border_radius=15)
        
        # 제목
        title_text = self.game.korean_font_xl.render('퀘스트 완료!', True, (255, 215, 0))
        title_rect = title_text.get_rect(centerx=popup_rect.centerx, y=popup_y + 30)
        screen.blit(title_text, title_rect)
        
        # 퀘스트 이름
        quest_name = quest.get('title', '알 수 없는 퀘스트')
        name_text = self.game.korean_font_large.render(quest_name, True, (255, 255, 255))
        name_rect = name_text.get_rect(centerx=popup_rect.centerx, y=popup_y + 80)
        screen.blit(name_text, name_rect)
        
        # 보상 표시
        reward_y = popup_y + 130
        
        reward_title = self.game.korean_font_medium.render('보상:', True, (200, 200, 200))
        screen.blit(reward_title, (popup_x + 50, reward_y))
        reward_y += 40
        
        # 골드 보상
        if quest.get('reward_gold', 0) > 0:
            gold_text = self.game.korean_font.render(f'골드: {quest["reward_gold"]:,}', True, (255, 215, 0))
            screen.blit(gold_text, (popup_x + 70, reward_y))
            reward_y += 35
        
        # 경험치 보상
        if quest.get('reward_exp', 0) > 0:
            exp_text = self.game.korean_font.render(f'경험치: {quest["reward_exp"]:,}', True, (100, 200, 255))
            screen.blit(exp_text, (popup_x + 70, reward_y))
            reward_y += 35
        
        # 아이템 보상
        if quest.get('reward_items'):
            for item in quest['reward_items']:
                item_text = self.game.korean_font.render(f'아이템: {item["name"]}', True, (255, 100, 255))
                screen.blit(item_text, (popup_x + 70, reward_y))
                reward_y += 35
        
        # 수령 버튼
        button_width = 200
        button_height = 50
        button_x = (self.game.width - button_width) // 2
        button_y = popup_y + popup_height - 80
        button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
        
        mouse_pos = pygame.mouse.get_pos()
        button_color = (80, 180, 80) if button_rect.collidepoint(mouse_pos) else (50, 150, 50)
        
        pygame.draw.rect(screen, button_color, button_rect, border_radius=10)
        pygame.draw.rect(screen, (100, 255, 100), button_rect, 2, border_radius=10)
        
        button_text = self.game.korean_font_large.render('보상 수령', True, (255, 255, 255))
        button_text_rect = button_text.get_rect(center=button_rect.center)
        screen.blit(button_text, button_text_rect)
        
        # 버튼 rect 저장
        self.game.quest_claim_button = button_rect
    
    def draw_quest_notification(self, screen, quest):
        """퀘스트 알림 (화면 상단)"""
        notif_width = 400
        notif_height = 80
        notif_x = (self.game.width - notif_width) // 2
        notif_y = 100
        notif_rect = pygame.Rect(notif_x, notif_y, notif_width, notif_height)
        
        # 반투명 배경
        bg_surface = pygame.Surface((notif_width, notif_height), pygame.SRCALPHA)
        bg_surface.fill((40, 40, 60, 220))
        screen.blit(bg_surface, notif_rect)
        
        pygame.draw.rect(screen, (255, 215, 0), notif_rect, 2, border_radius=8)
        
        # 퀘스트 제목
        title = quest.get('title', '새 퀘스트')
        title_text = self.game.korean_font_medium.render(title, True, (255, 215, 0))
        title_rect = title_text.get_rect(centerx=notif_rect.centerx, y=notif_y + 15)
        screen.blit(title_text, title_rect)
        
        # 진행도
        current = quest.get('current', 0)
        target = quest.get('target', 1)
        progress_text = self.game.korean_font_small.render(f'{current}/{target}', True, (200, 200, 200))
        progress_rect = progress_text.get_rect(centerx=notif_rect.centerx, y=notif_y + 45)
        screen.blit(progress_text, progress_rect)
