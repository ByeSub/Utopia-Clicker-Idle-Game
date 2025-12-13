"""
칭호 시스템 모듈

칭호 관리, 효과, 표시를 담당합니다.
"""


class TitleSystem:
    """칭호 관리 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
        # 기본 칭호 데이터 (DB 로드 실패 시 사용)
        self.default_titles = {
            'title_veteran': {
                'name': '베테랑',
                'description': '100마리의 허수아비를 처치한 증표',
                'effect': '경험 능력치 +50',
                'stats': {'experience': 50}
            },
            'title_master': {
                'name': '마스터',
                'description': '1000마리의 허수아비를 처치한 증표',
                'effect': '공격력 +15, 체력 +50',
                'stats': {'attack': 15, 'hp': 50}
            },
            'title_legend': {
                'name': '전설',
                'description': '10000마리의 허수아비를 처치한 전설',
                'effect': '공격력 +50, 체력 +200',
                'stats': {'attack': 50, 'hp': 200}
            },
            'title_conqueror': {
                'name': '정복자',
                'description': '레벨 100을 돌파한 정복자',
                'effect': '근력 능력치 +50',
                'stats': {'strength': 50}
            },
            'title_expert': {
                'name': '고수',
                'description': '레벨 500을 돌파한 고수',
                'effect': '공격력 +30, 체력 +150',
                'stats': {'attack': 30, 'hp': 150}
            },
            'title_millionaire': {
                'name': '백만장자',
                'description': '100만 골드를 보유한 부자',
                'effect': '골드 획득 +5%',
                'stats': {'gold_bonus': 5}
            },
            'title_legendary': {
                'name': '전설의 수집가',
                'description': '전설 장비를 소유한 자',
                'effect': '행운 +5%',
                'stats': {'luck': 5}
            },
            'title_first_blood': {
                'name': '퍼스트 블러드',
                'description': '첫 특수 허수아비를 처치한 자',
                'effect': '치명타 +3%',
                'stats': {'critical': 3}
            },
            'title_speedster': {
                'name': '스피드스터',
                'description': '10초 내에 허수아비를 처치한 자',
                'effect': '공격 속도 +10%',
                'stats': {'attack_speed': 10}
            },
            'title_tank': {
                'name': '탱커',
                'description': '체력 1000 이상을 보유한 자',
                'effect': '체력 +300',
                'stats': {'hp': 300}
            }
        }
    
    def get_titles_list(self):
        """칭호 리스트 반환 (DB 우선, 실패 시 기본값)"""
        g = self.game
        
        # DB에서 칭호 데이터 로드
        titles_data = g.db.get_all_titles()
        
        # 기존 형식으로 변환
        titles = {}
        for title in titles_data:
            titles[title['id']] = {
                'name': title['name'],
                'description': title['description'],
                'effect': title['effect']
            }
        
        # DB에서 로드된 데이터 반환
        if titles:
            return titles
        
        # DB에 데이터가 없으면 기본 데이터 반환
        return self.default_titles
    
    def load_titles_data(self):
        """칭호 데이터 로드"""
        g = self.game
        
        try:
            # DB에서 보유 칭호 로드
            owned_titles = g.db.get_owned_titles(g.user['id'])
            g.owned_titles = [title['title_id'] for title in owned_titles]
            
            # 활성 칭호 로드
            active_title = g.db.get_active_title(g.user['id'])
            g.active_title = active_title['title_id'] if active_title else None
            
            print(f"✅ 칭호 데이터 로드 완료: 보유 {len(g.owned_titles)}개, 활성 {g.active_title}")
        except Exception as e:
            print(f"⚠️ 칭호 데이터 로드 실패: {e}")
            g.owned_titles = []
            g.active_title = None
    
    def open_title_popup(self):
        """칭호 팝업 열기"""
        self.game.active_popup = 'title'
    
    def unlock_title(self, title_id):
        """칭호 해금"""
        g = self.game
        
        if title_id not in g.owned_titles:
            g.owned_titles.append(title_id)
            
            # DB에 저장
            try:
                g.db.unlock_title(g.user['id'], title_id)
                print(f"✅ 칭호 해금: {title_id}")
                return True
            except Exception as e:
                print(f"⚠️ 칭호 해금 실패: {e}")
                return False
        
        return False
    
    def set_active_title(self, title_id):
        """활성 칭호 설정"""
        g = self.game
        
        if title_id in g.owned_titles or title_id is None:
            g.active_title = title_id
            
            # DB에 저장
            try:
                g.db.set_active_title(g.user['id'], title_id)
                print(f"✅ 활성 칭호 설정: {title_id}")
                
                # 능력치 재계산
                g.calculate_total_stats()
                return True
            except Exception as e:
                print(f"⚠️ 활성 칭호 설정 실패: {e}")
                return False
        
        return False
    
    def get_title_stats(self, title_id):
        """칭호 능력치 반환"""
        titles = self.get_titles_list()
        
        if title_id in titles:
            return titles[title_id].get('stats', {})
        
        return {}
    
    def check_title_unlock_conditions(self):
        """칭호 해금 조건 체크"""
        g = self.game
        
        # 베테랑: 허수아비 100마리 처치
        if g.scarecrows_defeated >= 100 and 'title_veteran' not in g.owned_titles:
            if self.unlock_title('title_veteran'):
                g.add_notification("칭호 해금: 베테랑", 3.0, (255, 215, 0))
        
        # 마스터: 허수아비 1000마리 처치
        if g.scarecrows_defeated >= 1000 and 'title_master' not in g.owned_titles:
            if self.unlock_title('title_master'):
                g.add_notification("칭호 해금: 마스터", 3.0, (255, 215, 0))
        
        # 전설: 허수아비 10000마리 처치
        if g.scarecrows_defeated >= 10000 and 'title_legend' not in g.owned_titles:
            if self.unlock_title('title_legend'):
                g.add_notification("칭호 해금: 전설", 3.0, (255, 215, 0))
        
        # 정복자: 레벨 100 달성
        if g.scarecrow_level >= 100 and 'title_conqueror' not in g.owned_titles:
            if self.unlock_title('title_conqueror'):
                g.add_notification("칭호 해금: 정복자", 3.0, (255, 215, 0))
        
        # 고수: 레벨 500 달성
        if g.scarecrow_level >= 500 and 'title_expert' not in g.owned_titles:
            if self.unlock_title('title_expert'):
                g.add_notification("칭호 해금: 고수", 3.0, (255, 215, 0))
        
        # 백만장자: 골드 100만 보유
        if g.gold >= 1000000 and 'title_millionaire' not in g.owned_titles:
            if self.unlock_title('title_millionaire'):
                g.add_notification("칭호 해금: 백만장자", 3.0, (255, 215, 0))
