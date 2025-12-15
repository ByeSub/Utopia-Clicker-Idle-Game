"""
캐릭터 선택 화면 모듈

로그인 후 캐릭터를 선택, 생성, 삭제하는 화면입니다.
"""

import pygame
from utils import get_resource_path


class CharacterSelectionScreen:
    """캐릭터 선택 화면"""
    
    def __init__(self, width, height, user, db):
        """
        Args:
            width: 화면 너비
            height: 화면 높이
            user: 로그인한 사용자 정보 (dict)
            db: Database 인스턴스
        """
        self.width = width
        self.height = height
        self.user = user
        self.db = db
        
        # 폰트 로드
        self.korean_font = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 24)
        self.korean_font_large = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 36)
        self.korean_font_small = pygame.font.Font(get_resource_path('fonts/NanumGothic.ttf'), 18)
        
        # 배경 이미지 로드
        try:
            bg_img = pygame.image.load(get_resource_path('images/game_background.png')).convert()
            self.background = pygame.transform.scale(bg_img, (width, height))
        except:
            self.background = None
        
        # 캐릭터 목록 로드
        self.characters = []
        self.load_characters()
        
        # UI 상태
        self.selected_slot = None  # 선택된 슬롯 (1~3)
        self.selected_character = None  # 선택된 캐릭터 정보
        self.show_delete_confirm = False  # 삭제 확인 팝업 표시 여부
        self.character_name_input = ""  # 캐릭터 이름 입력
        self.show_create_popup = False  # 캐릭터 생성 팝업 표시 여부
        self.input_active = False  # 입력창 활성화 여부
        
        # 버튼 영역
        self.character_rects = {}  # {슬롯: Rect}
        self.create_button_rect = None
        self.select_button_rect = None
        self.delete_button_rect = None
        self.logout_button_rect = None
        
    def load_characters(self):
        """데이터베이스에서 캐릭터 목록 로드"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT c.*, ps.scarecrow_level, ps.character_job
                FROM characters c
                LEFT JOIN player_stats ps ON c.id = ps.character_id
                WHERE c.user_id = %s
                ORDER BY c.character_slot
            """, (self.user['id'],))
            self.characters = cursor.fetchall()
        except Exception as e:
            print(f"캐릭터 로드 실패: {e}")
            self.characters = []
    
    def create_character(self, character_name, slot):
        """새 캐릭터 생성"""
        if not character_name or len(character_name.strip()) == 0:
            return False, "캐릭터 이름을 입력하세요"
        
        if len(character_name) > 20:
            return False, "캐릭터 이름이 너무 깁니다 (최대 20자)"
        
        # 슬롯이 이미 사용 중인지 확인
        for char in self.characters:
            if char['character_slot'] == slot:
                return False, "이미 사용 중인 슬롯입니다"
        
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            
            # 캐릭터 생성
            cursor.execute("""
                INSERT INTO characters (user_id, character_name, character_slot)
                VALUES (%s, %s, %s)
            """, (self.user['id'], character_name.strip(), slot))
            
            character_id = cursor.lastrowid
            
            # 기본 player_stats 생성
            cursor.execute("""
                INSERT INTO player_stats (
                    user_id, character_id, gold, diamond, player_hp, player_max_hp,
                    player_mp, player_max_mp, player_attack, character_job,
                    scarecrow_level, scarecrow_hp, scarecrow_max_hp
                ) VALUES (%s, %s, 0, 0, 100, 100, 50, 50, 1, '초보자', 1, 10, 10)
            """, (self.user['id'], character_id))
            
            self.db.connection.commit()
            
            # 캐릭터 목록 새로고침
            self.load_characters()
            
            return True, "캐릭터가 생성되었습니다"
            
        except Exception as e:
            self.db.connection.rollback()
            print(f"캐릭터 생성 실패: {e}")
            return False, f"캐릭터 생성 실패: {e}"
    
    def delete_character(self, character_id):
        """캐릭터 삭제"""
        try:
            cursor = self.db.connection.cursor()
            
            # 캐릭터 삭제 (CASCADE로 player_stats도 자동 삭제)
            cursor.execute("DELETE FROM characters WHERE id = %s AND user_id = %s", 
                          (character_id, self.user['id']))
            
            self.db.connection.commit()
            
            # 캐릭터 목록 새로고침
            self.load_characters()
            
            return True, "캐릭터가 삭제되었습니다"
            
        except Exception as e:
            self.db.connection.rollback()
            print(f"캐릭터 삭제 실패: {e}")
            return False, f"캐릭터 삭제 실패: {e}"
    
    def handle_event(self, event):
        """이벤트 처리"""
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = event.pos
            
            # 삭제 확인 팝업 처리
            if self.show_delete_confirm:
                # 확인 버튼
                confirm_rect = pygame.Rect(self.width // 2 - 120, self.height // 2 + 40, 100, 40)
                if confirm_rect.collidepoint(mouse_pos):
                    if self.selected_character:
                        success, msg = self.delete_character(self.selected_character['id'])
                        self.show_delete_confirm = False
                        self.selected_character = None
                        self.selected_slot = None
                    return
                
                # 취소 버튼
                cancel_rect = pygame.Rect(self.width // 2 + 20, self.height // 2 + 40, 100, 40)
                if cancel_rect.collidepoint(mouse_pos):
                    self.show_delete_confirm = False
                    return
                
                return
            
            # 캐릭터 생성 팝업 처리
            if self.show_create_popup:
                # 입력창 클릭
                input_rect = pygame.Rect(self.width // 2 - 150, self.height // 2 - 20, 300, 40)
                if input_rect.collidepoint(mouse_pos):
                    self.input_active = True
                    return
                else:
                    self.input_active = False
                
                # 생성 버튼
                create_rect = pygame.Rect(self.width // 2 - 120, self.height // 2 + 40, 100, 40)
                if create_rect.collidepoint(mouse_pos) and self.selected_slot:
                    success, msg = self.create_character(self.character_name_input, self.selected_slot)
                    if success:
                        self.show_create_popup = False
                        self.character_name_input = ""
                        self.input_active = False
                    return
                
                # 취소 버튼
                cancel_rect = pygame.Rect(self.width // 2 + 20, self.height // 2 + 40, 100, 40)
                if cancel_rect.collidepoint(mouse_pos):
                    self.show_create_popup = False
                    self.character_name_input = ""
                    self.input_active = False
                    return
                
                return
            
            # 캐릭터 슬롯 클릭
            for slot, rect in self.character_rects.items():
                if rect.collidepoint(mouse_pos):
                    self.selected_slot = slot
                    # 해당 슬롯에 캐릭터가 있는지 확인
                    self.selected_character = None
                    for char in self.characters:
                        if char['character_slot'] == slot:
                            self.selected_character = char
                            break
                    return
            
            # 생성 버튼 클릭
            if self.create_button_rect and self.create_button_rect.collidepoint(mouse_pos):
                if self.selected_slot and len(self.characters) < 3:
                    # 선택된 슬롯에 캐릭터가 없으면 생성 팝업 표시
                    has_character = False
                    for char in self.characters:
                        if char['character_slot'] == self.selected_slot:
                            has_character = True
                            break
                    
                    if not has_character:
                        self.show_create_popup = True
                        self.character_name_input = ""
                        self.input_active = True
                return
            
            # 선택 버튼 클릭
            if self.select_button_rect and self.select_button_rect.collidepoint(mouse_pos):
                if self.selected_character:
                    return 'select'
                return
            
            # 삭제 버튼 클릭
            if self.delete_button_rect and self.delete_button_rect.collidepoint(mouse_pos):
                if self.selected_character:
                    self.show_delete_confirm = True
                return
            
            # 로그아웃 버튼 클릭
            if self.logout_button_rect and self.logout_button_rect.collidepoint(mouse_pos):
                return 'logout'
        
        elif event.type == pygame.KEYDOWN:
            if self.show_create_popup and self.input_active:
                if event.key == pygame.K_BACKSPACE:
                    self.character_name_input = self.character_name_input[:-1]
                elif event.key == pygame.K_RETURN:
                    if self.selected_slot:
                        success, msg = self.create_character(self.character_name_input, self.selected_slot)
                        if success:
                            self.show_create_popup = False
                            self.character_name_input = ""
                            self.input_active = False
                elif event.key == pygame.K_ESCAPE:
                    self.show_create_popup = False
                    self.character_name_input = ""
                    self.input_active = False
        
        elif event.type == pygame.TEXTINPUT:
            # 한글 및 영문 입력 (pygame.TEXTINPUT 이벤트 사용)
            if self.show_create_popup and self.input_active:
                if len(self.character_name_input) < 20:
                    self.character_name_input += event.text
        
        return None
    
    def update(self, time_delta):
        """업데이트"""
        pass
    
    def draw_gradient_rect(self, surface, rect, color_top, color_bottom, border_radius=0):
        """그라디언트 사각형 그리기"""
        for y in range(rect.height):
            progress = y / rect.height
            r = int(color_top[0] * (1 - progress) + color_bottom[0] * progress)
            g = int(color_top[1] * (1 - progress) + color_bottom[1] * progress)
            b = int(color_top[2] * (1 - progress) + color_bottom[2] * progress)
            color = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
            pygame.draw.line(surface, color, (rect.x, rect.y + y), (rect.x + rect.width, rect.y + y))
        
        if border_radius > 0:
            pygame.draw.rect(surface, color_bottom, rect, 2, border_radius=border_radius)
    
    def draw(self, screen):
        """화면 그리기"""
        # 배경
        if self.background:
            screen.blit(self.background, (0, 0))
        else:
            screen.fill((30, 35, 45))
        
        # 제목
        title_text = self.korean_font_large.render('캐릭터 선택', True, (255, 255, 255))
        title_rect = title_text.get_rect(center=(self.width // 2, 80))
        screen.blit(title_text, title_rect)
        
        # 캐릭터 슬롯 그리기 (3개)
        slot_width = 300
        slot_height = 400
        slot_spacing = 50
        start_x = (self.width - (slot_width * 3 + slot_spacing * 2)) // 2
        start_y = 180
        
        self.character_rects = {}
        
        for slot in range(1, 4):
            x = start_x + (slot - 1) * (slot_width + slot_spacing)
            y = start_y
            
            rect = pygame.Rect(x, y, slot_width, slot_height)
            self.character_rects[slot] = rect
            
            # 선택된 슬롯 표시
            if self.selected_slot == slot:
                border_color = (100, 180, 255)
                border_width = 4
            else:
                border_color = (80, 90, 110)
                border_width = 2
            
            # 슬롯 배경
            self.draw_gradient_rect(screen, rect, (45, 55, 70), (35, 45, 60), border_radius=10)
            pygame.draw.rect(screen, border_color, rect, border_width, border_radius=10)
            
            # 슬롯 번호
            slot_text = self.korean_font.render(f'슬롯 {slot}', True, (200, 210, 220))
            slot_text_rect = slot_text.get_rect(center=(x + slot_width // 2, y + 30))
            screen.blit(slot_text, slot_text_rect)
            
            # 캐릭터 정보 표시
            character = None
            for char in self.characters:
                if char['character_slot'] == slot:
                    character = char
                    break
            
            if character:
                # 캐릭터 이름
                name_text = self.korean_font.render(character['character_name'], True, (255, 255, 255))
                name_rect = name_text.get_rect(center=(x + slot_width // 2, y + 80))
                screen.blit(name_text, name_rect)
                
                # 레벨
                level_text = self.korean_font_small.render(f"Lv. {character.get('scarecrow_level', 1)}", True, (180, 220, 255))
                level_rect = level_text.get_rect(center=(x + slot_width // 2, y + 120))
                screen.blit(level_text, level_rect)
                
                # 직업
                job_text = self.korean_font_small.render(character.get('character_job', '초보자'), True, (200, 200, 200))
                job_rect = job_text.get_rect(center=(x + slot_width // 2, y + 150))
                screen.blit(job_text, job_rect)
                
                # 마지막 플레이 시간
                last_played = character.get('last_played', '알 수 없음')
                if last_played != '알 수 없음':
                    last_played_str = str(last_played).split('.')[0]  # 마이크로초 제거
                    time_text = self.korean_font_small.render(f"최근: {last_played_str}", True, (150, 150, 150))
                    time_rect = time_text.get_rect(center=(x + slot_width // 2, y + slot_height - 30))
                    screen.blit(time_text, time_rect)
            else:
                # 빈 슬롯
                empty_text = self.korean_font.render('빈 슬롯', True, (120, 120, 120))
                empty_rect = empty_text.get_rect(center=(x + slot_width // 2, y + slot_height // 2))
                screen.blit(empty_text, empty_rect)
        
        # 버튼 그리기
        button_y = start_y + slot_height + 60
        button_width = 150
        button_height = 50
        button_spacing = 30
        
        # 생성 버튼
        create_x = self.width // 2 - button_width * 2 - button_spacing * 1.5
        self.create_button_rect = pygame.Rect(create_x, button_y, button_width, button_height)
        
        can_create = self.selected_slot and len(self.characters) < 3
        has_character_in_slot = False
        if self.selected_slot:
            for char in self.characters:
                if char['character_slot'] == self.selected_slot:
                    has_character_in_slot = True
                    break
        
        if can_create and not has_character_in_slot:
            create_color = (50, 150, 50)
        else:
            create_color = (60, 60, 60)
        
        self.draw_gradient_rect(screen, self.create_button_rect, create_color, 
                               (create_color[0] - 20, create_color[1] - 20, create_color[2] - 20), border_radius=8)
        pygame.draw.rect(screen, (100, 100, 100), self.create_button_rect, 2, border_radius=8)
        
        create_text = self.korean_font.render('생성', True, (255, 255, 255))
        create_text_rect = create_text.get_rect(center=self.create_button_rect.center)
        screen.blit(create_text, create_text_rect)
        
        # 선택 버튼
        select_x = self.width // 2 - button_width // 2
        self.select_button_rect = pygame.Rect(select_x, button_y, button_width, button_height)
        
        if self.selected_character:
            select_color = (50, 100, 200)
        else:
            select_color = (60, 60, 60)
        
        self.draw_gradient_rect(screen, self.select_button_rect, select_color,
                               (select_color[0] - 20, select_color[1] - 20, select_color[2] - 20), border_radius=8)
        pygame.draw.rect(screen, (100, 100, 100), self.select_button_rect, 2, border_radius=8)
        
        select_text = self.korean_font.render('선택', True, (255, 255, 255))
        select_text_rect = select_text.get_rect(center=self.select_button_rect.center)
        screen.blit(select_text, select_text_rect)
        
        # 삭제 버튼
        delete_x = self.width // 2 + button_width // 2 + button_spacing
        self.delete_button_rect = pygame.Rect(delete_x, button_y, button_width, button_height)
        
        if self.selected_character:
            delete_color = (200, 50, 50)
        else:
            delete_color = (60, 60, 60)
        
        self.draw_gradient_rect(screen, self.delete_button_rect, delete_color,
                               (delete_color[0] - 20, delete_color[1] - 20, delete_color[2] - 20), border_radius=8)
        pygame.draw.rect(screen, (100, 100, 100), self.delete_button_rect, 2, border_radius=8)
        
        delete_text = self.korean_font.render('삭제', True, (255, 255, 255))
        delete_text_rect = delete_text.get_rect(center=self.delete_button_rect.center)
        screen.blit(delete_text, delete_text_rect)
        
        # 로그아웃 버튼
        logout_x = self.width // 2 + button_width * 1.5 + button_spacing * 1.5
        self.logout_button_rect = pygame.Rect(logout_x, button_y, button_width, button_height)
        
        logout_color = (100, 100, 100)
        self.draw_gradient_rect(screen, self.logout_button_rect, logout_color,
                               (logout_color[0] - 20, logout_color[1] - 20, logout_color[2] - 20), border_radius=8)
        pygame.draw.rect(screen, (150, 150, 150), self.logout_button_rect, 2, border_radius=8)
        
        logout_text = self.korean_font.render('로그아웃', True, (255, 255, 255))
        logout_text_rect = logout_text.get_rect(center=self.logout_button_rect.center)
        screen.blit(logout_text, logout_text_rect)
        
        # 삭제 확인 팝업
        if self.show_delete_confirm:
            self.draw_delete_confirm(screen)
        
        # 캐릭터 생성 팝업
        if self.show_create_popup:
            self.draw_create_popup(screen)
    
    def draw_delete_confirm(self, screen):
        """삭제 확인 팝업 그리기"""
        # 오버레이
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(200)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        
        # 팝업 박스
        popup_width = 400
        popup_height = 200
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        self.draw_gradient_rect(screen, popup_rect, (50, 60, 75), (40, 50, 65), border_radius=10)
        pygame.draw.rect(screen, (150, 150, 200), popup_rect, 3, border_radius=10)
        
        # 경고 메시지
        warning_text = self.korean_font.render('캐릭터를 삭제하시겠습니까?', True, (255, 200, 200))
        warning_rect = warning_text.get_rect(center=(self.width // 2, popup_y + 60))
        screen.blit(warning_text, warning_rect)
        
        sub_text = self.korean_font_small.render('모든 데이터가 영구적으로 삭제됩니다!', True, (255, 150, 150))
        sub_rect = sub_text.get_rect(center=(self.width // 2, popup_y + 95))
        screen.blit(sub_text, sub_rect)
        
        # 확인 버튼
        confirm_rect = pygame.Rect(self.width // 2 - 120, popup_y + 130, 100, 40)
        self.draw_gradient_rect(screen, confirm_rect, (200, 50, 50), (180, 30, 30), border_radius=5)
        pygame.draw.rect(screen, (255, 100, 100), confirm_rect, 2, border_radius=5)
        
        confirm_text = self.korean_font.render('확인', True, (255, 255, 255))
        confirm_text_rect = confirm_text.get_rect(center=confirm_rect.center)
        screen.blit(confirm_text, confirm_text_rect)
        
        # 취소 버튼
        cancel_rect = pygame.Rect(self.width // 2 + 20, popup_y + 130, 100, 40)
        self.draw_gradient_rect(screen, cancel_rect, (80, 80, 80), (60, 60, 60), border_radius=5)
        pygame.draw.rect(screen, (150, 150, 150), cancel_rect, 2, border_radius=5)
        
        cancel_text = self.korean_font.render('취소', True, (255, 255, 255))
        cancel_text_rect = cancel_text.get_rect(center=cancel_rect.center)
        screen.blit(cancel_text, cancel_text_rect)
    
    def draw_create_popup(self, screen):
        """캐릭터 생성 팝업 그리기"""
        # 오버레이
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(200)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        
        # 팝업 박스
        popup_width = 400
        popup_height = 200
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        self.draw_gradient_rect(screen, popup_rect, (50, 60, 75), (40, 50, 65), border_radius=10)
        pygame.draw.rect(screen, (150, 200, 255), popup_rect, 3, border_radius=10)
        
        # 제목
        title_text = self.korean_font.render('캐릭터 이름 입력', True, (200, 220, 255))
        title_rect = title_text.get_rect(center=(self.width // 2, popup_y + 40))
        screen.blit(title_text, title_rect)
        
        # 입력창
        input_rect = pygame.Rect(self.width // 2 - 150, popup_y + 80, 300, 40)
        input_color = (100, 110, 130) if self.input_active else (70, 80, 100)
        pygame.draw.rect(screen, input_color, input_rect, border_radius=5)
        pygame.draw.rect(screen, (150, 180, 220), input_rect, 2, border_radius=5)
        
        # 입력된 텍스트
        if self.character_name_input:
            input_text = self.korean_font.render(self.character_name_input, True, (255, 255, 255))
        else:
            input_text = self.korean_font_small.render('캐릭터 이름 (최대 20자)', True, (150, 150, 150))
        
        input_text_rect = input_text.get_rect(center=input_rect.center)
        screen.blit(input_text, input_text_rect)
        
        # 커서 (입력 중일 때)
        if self.input_active and len(self.character_name_input) < 20:
            cursor_x = input_text_rect.right + 5
            cursor_y1 = input_rect.centery - 12
            cursor_y2 = input_rect.centery + 12
            pygame.draw.line(screen, (255, 255, 255), (cursor_x, cursor_y1), (cursor_x, cursor_y2), 2)
        
        # 생성 버튼
        create_rect = pygame.Rect(self.width // 2 - 120, popup_y + 140, 100, 40)
        create_color = (50, 150, 50) if self.character_name_input.strip() else (60, 60, 60)
        self.draw_gradient_rect(screen, create_rect, create_color, 
                               (create_color[0] - 20, create_color[1] - 20, create_color[2] - 20), border_radius=5)
        pygame.draw.rect(screen, (100, 200, 100), create_rect, 2, border_radius=5)
        
        create_text = self.korean_font.render('생성', True, (255, 255, 255))
        create_text_rect = create_text.get_rect(center=create_rect.center)
        screen.blit(create_text, create_text_rect)
        
        # 취소 버튼
        cancel_rect = pygame.Rect(self.width // 2 + 20, popup_y + 140, 100, 40)
        self.draw_gradient_rect(screen, cancel_rect, (80, 80, 80), (60, 60, 60), border_radius=5)
        pygame.draw.rect(screen, (150, 150, 150), cancel_rect, 2, border_radius=5)
        
        cancel_text = self.korean_font.render('취소', True, (255, 255, 255))
        cancel_text_rect = cancel_text.get_rect(center=cancel_rect.center)
        screen.blit(cancel_text, cancel_text_rect)
    
    def get_selected_character(self):
        """선택된 캐릭터 정보 반환"""
        return self.selected_character
