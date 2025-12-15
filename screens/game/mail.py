"""
우편 시스템 모듈
- 플레이어 간 아이템/골드 송수신
- 시스템 보상 우편
- 우편함 관리
"""
import pygame
from datetime import datetime
from utils import get_resource_path

class MailSystem:
    def __init__(self, game_screen):
        self.game = game_screen
        self.selected_mail = None
        self.mail_list = []
        
    def load_mails(self):
        """DB에서 우편 목록 로드"""
        user_id = self.game.user['id']
        self.mail_list = self.game.db.get_player_mails(user_id)
        return self.mail_list
    
    def send_mail(self, recipient_name, subject, content, gold=0, diamonds=0, items=None):
        """
        우편 보내기
        recipient_name: 받는 사람 캐릭터명
        subject: 제목
        content: 내용
        gold: 첨부 골드
        diamonds: 첨부 다이아
        items: 첨부 아이템 리스트 [{'item_id': 1, 'quantity': 1}, ...]
        """
        sender_id = self.game.user['id']
        
        # 받는 사람 ID 조회
        recipient_id = self.game.db.get_user_id_by_username(recipient_name)
        if not recipient_id:
            return False, "존재하지 않는 사용자입니다"
        
        if recipient_id == sender_id:
            return False, "자신에게는 우편을 보낼 수 없습니다"
        
        # 골드/다이아/아이템 차감
        if gold > 0:
            if self.game.gold < gold:
                return False, "골드가 부족합니다"
            self.game.gold -= gold
            self.game.db.update_player_gold(sender_id, self.game.gold)
        
        if diamonds > 0:
            if self.game.diamond < diamonds:
                return False, "다이아가 부족합니다"
            self.game.diamond -= diamonds
            self.game.db.update_player_diamond(sender_id, self.game.diamond)
        
        if items:
            for item_data in items:
                # 인벤토리에서 아이템 제거
                # TODO: 인벤토리 시스템과 연동
                pass
        
        # 우편 발송
        mail_id = self.game.db.create_mail(
            sender_id=sender_id,
            recipient_id=recipient_id,
            subject=subject,
            content=content,
            gold=gold,
            diamonds=diamonds,
            items=items
        )
        
        if mail_id:
            return True, "우편이 발송되었습니다"
        else:
            return False, "우편 발송에 실패했습니다"
    
    def read_mail(self, mail_id):
        """우편 읽기 (읽음 처리)"""
        self.game.db.mark_mail_as_read(mail_id)
        self.selected_mail = next((m for m in self.mail_list if m['id'] == mail_id), None)
        return self.selected_mail
    
    def receive_attachments(self, mail_id):
        """우편 첨부물 수령 (골드/다이아/아이템)"""
        user_id = self.game.user['id']
        success, msg = self.game.db.receive_mail_rewards(mail_id, user_id)
        
        if success:
            # 플레이어 데이터 갱신 (player_stats 테이블에서 골드/다이아 로드)
            cursor = self.game.db.connection.cursor(dictionary=True)
            cursor.execute("SELECT gold, diamond FROM player_stats WHERE user_id = %s", (user_id,))
            stats_result = cursor.fetchone()
            cursor.close()
            
            if stats_result:
                self.game.gold = stats_result['gold']
                self.game.diamond = stats_result['diamond']
            
            # 우편 목록 갱신
            self.load_mails()
            
            # 선택된 우편 정보 갱신
            if self.selected_mail:
                self.selected_mail = next((m for m in self.mail_list if m['id'] == self.selected_mail['id']), None)
        
        return success, msg
    
    def delete_mail(self, mail_id):
        """우편 삭제"""
        result = self.game.db.delete_mail(mail_id, self.game.user['id'])
        if result:
            self.mail_list = [m for m in self.mail_list if m['id'] != mail_id]
            if self.selected_mail and self.selected_mail['id'] == mail_id:
                self.selected_mail = None
            return True
        return False
    
    def send_system_mail(self, recipient_id, subject, content, gold=0, items=None):
        """
        시스템 우편 발송 (관리자/이벤트 보상 등)
        sender_id=0으로 설정하여 시스템 메일 표시
        """
        mail_id = self.game.db.create_mail(
            sender_id=0,  # 시스템
            recipient_id=recipient_id,
            subject=subject,
            content=content,
            gold=gold,
            items=items
        )
        return mail_id is not None
