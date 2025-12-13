"""
성향 시스템 모듈

성향 이벤트, 선택, 보상 시스템을 담당합니다.
"""
import random


class AlignmentSystem:
    """성향 관리 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
        # 성향 이벤트 데이터
        self.events = [
            {
                'id': 1,
                'title': '길 잃은 여행자',
                'description': '길을 잃은 여행자가 도움을 요청합니다.',
                'choice_a': {
                    'text': '친절하게 길을 안내해준다',
                    'alignment': 10,
                    'reward': {'gold': 5000}
                },
                'choice_b': {
                    'text': '무시하고 지나간다',
                    'alignment': -5,
                    'reward': {}
                }
            },
            {
                'id': 2,
                'title': '상인의 물건',
                'description': '상인이 물건을 떨어뜨렸습니다.',
                'choice_a': {
                    'text': '주워서 돌려준다',
                    'alignment': 15,
                    'reward': {'diamond': 10}
                },
                'choice_b': {
                    'text': '슬쩍 챙긴다',
                    'alignment': -15,
                    'reward': {'gold': 10000}
                }
            },
            {
                'id': 3,
                'title': '부상당한 허수아비',
                'description': '부상당한 특수 허수아비를 발견했습니다.',
                'choice_a': {
                    'text': '치료해준다',
                    'alignment': 20,
                    'reward': {'hp': 50}
                },
                'choice_b': {
                    'text': '마무리한다',
                    'alignment': -20,
                    'reward': {'gold': 8000}
                }
            },
            {
                'id': 4,
                'title': '굶주린 동물',
                'description': '굶주린 야생 동물이 다가옵니다.',
                'choice_a': {
                    'text': '먹이를 준다',
                    'alignment': 12,
                    'reward': {'gold': 3000}
                },
                'choice_b': {
                    'text': '쫓아낸다',
                    'alignment': -8,
                    'reward': {}
                }
            },
            {
                'id': 5,
                'title': '도둑 퇴치',
                'description': '마을에서 도둑을 잡았습니다.',
                'choice_a': {
                    'text': '관리인에게 넘긴다',
                    'alignment': 18,
                    'reward': {'diamond': 15}
                },
                'choice_b': {
                    'text': '직접 처벌한다',
                    'alignment': -12,
                    'reward': {'gold': 7000}
                }
            },
            {
                'id': 6,
                'title': '전쟁 고아',
                'description': '전쟁으로 부모를 잃은 아이를 만났습니다.',
                'choice_a': {
                    'text': '도와준다',
                    'alignment': 25,
                    'reward': {'hp': 100}
                },
                'choice_b': {
                    'text': '지나친다',
                    'alignment': 0,
                    'reward': {}
                }
            },
            {
                'id': 7,
                'title': '마법의 유물',
                'description': '금지된 마법 유물을 발견했습니다.',
                'choice_a': {
                    'text': '파괴한다',
                    'alignment': 15,
                    'reward': {'gold': 5000}
                },
                'choice_b': {
                    'text': '사용한다',
                    'alignment': -25,
                    'reward': {'diamond': 20}
                }
            },
            {
                'id': 8,
                'title': '거지의 요청',
                'description': '거지가 동냥을 요청합니다.',
                'choice_a': {
                    'text': '골드를 준다',
                    'alignment': 8,
                    'reward': {'diamond': 5}
                },
                'choice_b': {
                    'text': '거절한다',
                    'alignment': -3,
                    'reward': {}
                }
            }
        ]
    
    def trigger_alignment_event(self):
        """성향 이벤트 발생"""
        g = self.game
        
        # 랜덤 이벤트 선택
        event = random.choice(self.events)
        g.alignment_event_popup = event
        g.last_alignment_event_level = g.scarecrow_level
        
        print(f"🎭 성향 이벤트 발생: {event['title']}")
    
    def choose_alignment_option(self, choice):
        """성향 이벤트 선택 처리"""
        g = self.game
        
        if not g.alignment_event_popup:
            return
        
        event = g.alignment_event_popup
        option = event[f'choice_{choice}']
        
        # 이전 성향 저장
        previous_alignment = g.alignment
        
        # 성향 변경 (-100 ~ +100 범위 제한)
        g.alignment = max(-100, min(100, g.alignment + option['alignment']))
        
        # 보상 지급
        reward = option['reward']
        if 'gold' in reward:
            g.gold += reward['gold']
        if 'diamond' in reward:
            g.diamond += reward['diamond']
        if 'hp' in reward:
            g.player_max_hp += reward['hp']
            g.player_hp += reward['hp']
        
        # DB에 저장
        g.db.update_gold(g.user['id'], g.gold, g.diamond)
        
        # 로그 출력
        alignment_text = "선" if option['alignment'] > 0 else "악" if option['alignment'] < 0 else "중립"
        print(f"선택: {option['text']} (성향 {option['alignment']:+d} → {alignment_text})")
        print(f"현재 성향: {g.alignment}")
        
        # 이벤트 종료
        g.alignment_event_popup = None
    
    def get_alignment_text(self):
        """성향 텍스트 반환"""
        g = self.game
        
        if g.alignment > 0:
            return f'성향: 선 (+{g.alignment})'
        elif g.alignment < 0:
            return f'성향: 악 ({g.alignment})'
        else:
            return '성향: 중립 (0)'
    
    def get_alignment_color(self):
        """성향 색상 반환"""
        g = self.game
        
        if g.alignment > 50:
            return (100, 200, 255)  # 밝은 파랑 (선)
        elif g.alignment > 0:
            return (150, 220, 255)  # 연한 파랑
        elif g.alignment < -50:
            return (255, 100, 100)  # 밝은 빨강 (악)
        elif g.alignment < 0:
            return (255, 150, 150)  # 연한 빨강
        else:
            return (200, 200, 200)  # 회색 (중립)
    
    def check_event_trigger(self):
        """성향 이벤트 발생 조건 체크"""
        g = self.game
        
        # Lv 250+, 50레벨마다 5% 확률
        if (g.scarecrow_level >= 250 and 
            g.scarecrow_level % 50 == 0 and 
            g.scarecrow_level != g.last_alignment_event_level and
            random.random() < 0.05):
            self.trigger_alignment_event()
            return True
        
        return False
    
    def get_alignment_effects(self):
        """성향에 따른 효과 반환"""
        g = self.game
        
        effects = {
            'damage_bonus': 0,
            'gold_bonus': 0,
            'exp_bonus': 0
        }
        
        # 선 성향 보너스
        if g.alignment >= 80:
            effects['damage_bonus'] = 10  # 10% 데미지 증가
            effects['exp_bonus'] = 15     # 15% 경험치 증가
        elif g.alignment >= 50:
            effects['damage_bonus'] = 5
            effects['exp_bonus'] = 10
        elif g.alignment >= 20:
            effects['exp_bonus'] = 5
        
        # 악 성향 보너스
        if g.alignment <= -80:
            effects['gold_bonus'] = 20    # 20% 골드 증가
            effects['damage_bonus'] = 15  # 15% 데미지 증가
        elif g.alignment <= -50:
            effects['gold_bonus'] = 15
            effects['damage_bonus'] = 10
        elif g.alignment <= -20:
            effects['gold_bonus'] = 10
        
        return effects
