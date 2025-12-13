"""
용병 시스템 모듈

용병 뽑기, 관리, 전투 시스템을 담당합니다.
"""
import random


class MercenarySystem:
    """용병 관리 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
        # 용병 등급 데이터
        self.grades_data = {
            'F': {
                'name': 'F급',
                'color': (150, 150, 150),
                'probability': 40.0,  # 40%
                'attack_speed': 10.0,  # 공격 쿨타임 (초)
                'stats': {
                    'strength': (10, 30),
                    'thievery': (5, 15),
                    'experience': (5, 15),
                    'critical': (1, 3),
                    'penetration': (0, 2)
                }
            },
            'D': {
                'name': 'D급',
                'color': (100, 200, 100),
                'probability': 30.0,  # 30%
                'attack_speed': 9.0,
                'stats': {
                    'strength': (30, 60),
                    'thievery': (15, 30),
                    'experience': (15, 30),
                    'critical': (3, 6),
                    'penetration': (2, 4)
                }
            },
            'C': {
                'name': 'C급',
                'color': (100, 150, 255),
                'probability': 15.0,  # 15%
                'attack_speed': 8.0,
                'stats': {
                    'strength': (60, 100),
                    'thievery': (30, 50),
                    'experience': (30, 50),
                    'critical': (6, 10),
                    'penetration': (4, 7)
                }
            },
            'B': {
                'name': 'B급',
                'color': (200, 100, 255),
                'probability': 8.0,  # 8%
                'attack_speed': 7.0,
                'stats': {
                    'strength': (100, 150),
                    'thievery': (50, 80),
                    'experience': (50, 80),
                    'critical': (10, 15),
                    'penetration': (7, 12)
                }
            },
            'A': {
                'name': 'A급',
                'color': (255, 150, 100),
                'probability': 5.0,  # 5%
                'attack_speed': 6.5,
                'stats': {
                    'strength': (150, 220),
                    'thievery': (80, 120),
                    'experience': (80, 120),
                    'critical': (15, 22),
                    'penetration': (12, 18)
                }
            },
            'S': {
                'name': 'S급',
                'color': (255, 215, 0),
                'probability': 1.5,  # 1.5%
                'attack_speed': 5.0,
                'stats': {
                    'strength': (220, 300),
                    'thievery': (120, 170),
                    'experience': (120, 170),
                    'critical': (22, 30),
                    'penetration': (18, 25)
                }
            },
            'SS': {
                'name': 'SS급',
                'color': (255, 100, 255),
                'probability': 0.4,  # 0.4%
                'attack_speed': 4.0,
                'stats': {
                    'strength': (300, 400),
                    'thievery': (170, 230),
                    'experience': (170, 230),
                    'critical': (30, 40),
                    'penetration': (25, 35)
                }
            },
            'SSS': {
                'name': 'SSS급',
                'color': (255, 50, 50),
                'probability': 0.1,  # 0.1%
                'attack_speed': 3.0,
                'stats': {
                    'strength': (400, 600),
                    'thievery': (230, 350),
                    'experience': (230, 350),
                    'critical': (40, 60),
                    'penetration': (35, 50)
                }
            }
        }
        
        # 용병 이름 풀
        self.wow_names = [
            '스랄', '바리안', '제이나', '아서스', '일리단', '티란데', '말퓨리온', '실바나스',
            '볼진', '안두인', '갤리윈드', '겐', '우서', '켈투자드', '굴단', '메디브',
            '알렉스트라자', '노즈도르무', '말리고스', '이세라', '데스윙', '레이나',
            '카드가', '앨러리아', '투랄리온', '말가니스', '아키몬드', '킬제덴',
            '바엘', '렉사르', '조', '그롬마쉬', '듀로탄', '오그림', '가로쉬',
            '다자', '라스타칸', '탈란지', '로칸', '볼진', '예키크', '제라드',
            '마라드', '쿠르드란', '모이라', '케른', '베인', '호디르', '토림'
        ]
        
        self.job_titles = [
            '전사', '성기사', '사냥꾼', '도적', '사제', '주술사', '마법사', '흑마법사',
            '수도사', '드루이드', '악마사냥꾼', '죽음의 기사', '전쟁광', '정찰병', '암살자',
            '대장장이', '비술사', '정령술사', '암흑사제', '징벌기사', '야수사냥꾼', '잠행자'
        ]
    
    def get_mercenary_grades(self):
        """용병 등급별 정보 반환"""
        return self.grades_data
    
    def draw_mercenary_card(self, grade):
        """용병 카드 뽑기"""
        grade_info = self.grades_data[grade]
        
        # 랜덤 스탯 생성
        stats = {}
        for stat_name, (min_val, max_val) in grade_info['stats'].items():
            stats[stat_name] = random.randint(min_val, max_val)
        
        # 용병 이름 생성
        mercenary_name = random.choice(self.wow_names) + ' ' + random.choice(self.job_titles)
        
        return {
            'name': mercenary_name,
            'grade': grade,
            'stats': stats,
            'attack_timer': 0.0
        }
    
    def draw_random_mercenary(self):
        """확률에 따라 랜덤 용병 뽑기"""
        grades = list(self.grades_data.keys())
        probabilities = [self.grades_data[g]['probability'] for g in grades]
        
        selected_grade = random.choices(grades, weights=probabilities, k=1)[0]
        
        return self.draw_mercenary_card(selected_grade)
    
    def get_mercenary_draw_cost(self):
        """용병 뽑기 비용 계산"""
        count = self.game.mercenary_draw_count
        if count < 5:
            return 0
        else:
            return 10000 * (count - 4)
    
    def add_mercenary(self, mercenary):
        """용병 추가 (최대 3명)"""
        g = self.game
        if len(g.mercenaries) < 3:
            g.mercenaries.append(mercenary)
        else:
            g.pending_mercenary = mercenary
            g.active_popup = 'mercenary_replace'
    
    def replace_mercenary(self, index):
        """용병 교체"""
        g = self.game
        if 0 <= index < len(g.mercenaries):
            g.mercenaries[index] = g.pending_mercenary
            g.pending_mercenary = None
            g.active_popup = None
    
    def get_fastest_mercenary_cooldown(self):
        """용병 중 가장 빠른 공격속도 반환"""
        g = self.game
        if not g.mercenaries:
            return 10.0
        
        fastest = min(
            self.grades_data[merc['grade']]['attack_speed']
            for merc in g.mercenaries
        )
        return fastest
    
    def get_mercenary_total_stats(self):
        """용병들의 총 능력치 계산"""
        g = self.game
        total_stats = {
            'strength': 0,
            'thievery': 0,
            'experience': 0,
            'critical': 0,
            'penetration': 0
        }
        
        for merc in g.mercenaries:
            for stat, value in merc['stats'].items():
                if stat in total_stats:
                    total_stats[stat] += value
        
        return total_stats
