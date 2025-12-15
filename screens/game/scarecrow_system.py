"""
허수아비 시스템 모듈

특수 허수아비 생성, 디버프 관리, 속성 시스템을 담당합니다.
"""
import random


class ScarecrowSystem:
    """허수아비 생성 및 디버프 관리 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
        # 특수 허수아비 정의
        self.special_types = [
            # 기존 특수 허수아비
            {
                'prefix': '황금',
                'ability': 'evasion',
                'value': lambda: random.randint(5, 15),
                'description': '회피: 데미지 감소',
                'debuff': None
            },
            {
                'prefix': '도망치는',
                'ability': 'escape',
                'value': lambda: random.randint(20, 40),
                'description': '도망: HP 50% 이하 시 확률적으로 도망',
                'debuff': None
            },
            {
                'prefix': '반사의',
                'ability': 'reflect',
                'value': lambda: random.randint(1, 5),
                'description': '반사: 데미지 반사',
                'debuff': None
            },
            # 디버프 허수아비
            {
                'prefix': '전율의',
                'ability': 'fear',
                'value': 30,
                'description': '공포: 공격력 30% 감소',
                'debuff': ('attack_reduction', 30, 10)
            },
            {
                'prefix': '빛의',
                'ability': 'blind',
                'value': 50,
                'description': '실명: 골드 획득 50% 감소',
                'debuff': ('gold_reduction', 50, 15)
            },
            {
                'prefix': '저주의',
                'ability': 'curse',
                'value': 5,
                'description': '저주: 처치 시 최대 체력의 5% 데미지',
                'debuff': ('curse_damage', 5, 0)
            },
            {
                'prefix': '얼음의',
                'ability': 'freeze',
                'value': 100,
                'description': '빙결: 자동사냥 속도 100% 감소',
                'debuff': ('freeze', 100, 12)
            },
            {
                'prefix': '독의',
                'ability': 'poison',
                'value': 10,
                'description': '중독: 처치 시 최대 마나의 10% 감소',
                'debuff': ('poison_damage', 10, 0)
            },
            {
                'prefix': '어둠의',
                'ability': 'darkness',
                'value': 20,
                'description': '암흑: 공격력 20% 감소',
                'debuff': ('attack_reduction', 20, 15)
            },
            {
                'prefix': '혼돈의',
                'ability': 'chaos',
                'value': 0,
                'description': '혼란: 치명타 불가',
                'debuff': ('chaos_random_damage', 0, 0)
            },
            {
                'prefix': '암전의',
                'ability': 'blackout',
                'value': 100,
                'description': '암전: 허수아비 체력바 숨김',
                'debuff': ('blackout', 100, 15)
            },
            {
                'prefix': '조롱의',
                'ability': 'taunt',
                'value': 3,
                'description': '조롱: ㅋㅋ 처치한거 같냐?',
                'debuff': ('taunt', 3, 20)
            },
            {
                'prefix': '도둑',
                'ability': 'thief',
                'value': 50,
                'description': '도둑: 니 골드는 내꺼야!',
                'debuff': ('thief', 50, 20)
            }
        ]
        
        # 속성 관계 정의
        self.element_relations = {
            'fire': {'weak': 'ice', 'strong': 'nature'},
            'ice': {'weak': 'fire', 'strong': 'lightning'},
            'nature': {'weak': 'fire', 'strong': 'dark'},
            'lightning': {'weak': 'nature', 'strong': 'holy'},
            'dark': {'weak': 'holy', 'strong': 'ice'},
            'holy': {'weak': 'dark', 'strong': 'fire'}
        }
        
        # 디버프 매핑 테이블
        self.debuff_mapping = {
            'fear': ('attack_reduction', 30, 10),
            'blind': ('gold_reduction', 50, 15),
            'curse': ('curse_damage', 5, 0),
            'freeze': ('slow', 100, 12),
            'poison': ('poison_damage', 10, 0),
            'darkness': ('attack_reduction', 20, 15),
            'chaos': ('chaos_random_damage', 0, 0),
            'blackout': ('blackout', 100, 15),
            'taunt': ('taunt', 3, 20),
            'thief': ('thief', 50, 20)
        }
    
    def create_special_scarecrow(self):
        """특수 허수아비 생성"""
        g = self.game
        g.is_special_scarecrow = True
        
        # 랜덤으로 특수 허수아비 선택
        chosen = random.choice(self.special_types)
        
        g.scarecrow_prefix = chosen['prefix']
        g.special_ability = chosen['ability']
        
        # value가 함수면 호출, 아니면 그대로 사용
        if callable(chosen['value']):
            g.special_value = chosen['value']()
        else:
            g.special_value = chosen['value']
        
        # 이미지 설정
        if g.special_ability in g.special_scarecrow_images:
            g.current_special_image = g.special_scarecrow_images[g.special_ability]
            if g.current_special_image is None:
                g.current_special_image = g.scarecrow_special_image
                print(f"⚠️ {g.special_ability} 이미지가 None - 기본 이미지 사용")
            else:
                print(f"✅ {g.special_ability} 허수아비 이미지 적용")
        else:
            g.current_special_image = g.scarecrow_special_image
            print(f"⚠️ {g.special_ability} 키가 딕셔너리에 없음 - 기본 이미지 사용")
        
        # 이미지 캐시 초기화 (새 이미지 적용)
        g.scarecrow_scaled_cache = None
        
        # 디버프 설정
        if chosen['debuff']:
            debuff_type, debuff_value, duration = chosen['debuff']
            g.pending_debuff = {
                'type': debuff_type,
                'value': debuff_value,
                'duration': duration,
                'description': chosen['description']
            }
            
            # 혼돈의 허수아비는 생성 즉시 디버프 적용
            if debuff_type == 'chaos_random_damage':
                g.player_debuffs[debuff_type] = debuff_value
                g.permanent_debuffs[debuff_type] = {'value': debuff_value, 'timer': -1}
                g.add_notification("혼란 상태! 크리티컬 불가", 4.0, (200, 100, 255))
                print("⚠️ 혼돈의 허수아비 출현! 크리티컬 공격이 불가능합니다!")
        else:
            g.pending_debuff = None
        
        # escape 능력일 경우 임계값 설정
        if g.special_ability == 'escape':
            g.escape_threshold = g.scarecrow_max_hp // 2
    
    def evolve_to_special_scarecrow(self):
        """현재 허수아비를 특수 허수아비로 진화"""
        self.create_special_scarecrow()
        print(f"⚠️ 특수 허수아비 진화! [{self.game.scarecrow_prefix}] (능력: {self.game.special_ability})")
    
    def restore_special_scarecrow_debuff(self):
        """저장된 특수 허수아비 정보에서 디버프 재설정"""
        g = self.game
        
        if g.special_ability in self.debuff_mapping:
            debuff_type, debuff_value, duration = self.debuff_mapping[g.special_ability]
            g.pending_debuff = {
                'type': debuff_type,
                'value': debuff_value,
                'duration': duration,
                'description': f'{g.scarecrow_prefix} 허수아비 디버프'
            }
        else:
            g.pending_debuff = None
        
        # escape 능력일 경우 임계값 설정
        if g.special_ability == 'escape':
            g.escape_threshold = g.scarecrow_max_hp // 2
    
    def assign_scarecrow_element(self):
        """허수아비 속성 부여 (200레벨 이후)"""
        g = self.game
        elements = ['fire', 'ice', 'nature', 'lightning', 'dark', 'holy']
        g.scarecrow_element = random.choice(elements)
        
        # 저항력 초기화
        g.scarecrow_resistances = {key: 0 for key in g.scarecrow_resistances}
        
        # 자신의 속성에 대해 레벨당 1~50% 랜덤 저항
        # 레벨 200부터 시작하므로 (레벨 - 199)를 사용
        level_bonus = g.scarecrow_level - 199
        # 1~50% 사이의 랜덤 값
        resistance_value = random.randint(1, min(50, level_bonus))
        g.scarecrow_resistances[g.scarecrow_element] = resistance_value
        
        # 약점과 강점 설정 (기존 시스템 유지)
        relations = self.element_relations[g.scarecrow_element]
        g.scarecrow_resistances[relations['weak']] = -50   # 약점
        g.scarecrow_resistances[relations['strong']] = 50  # 강점
    
    def get_player_weapon_element(self):
        """플레이어 무기 속성 확인"""
        main_weapon = self.game.equipped_items.get('main_weapon')
        if main_weapon and 'element' in main_weapon:
            return main_weapon['element']
        return None
    
    def calculate_element_damage_multiplier(self):
        """속성 데미지 배율 계산"""
        g = self.game
        
        if g.scarecrow_level < 200 or not g.scarecrow_element:
            return 1.0
        
        player_element = self.get_player_weapon_element()
        if not player_element:
            return 1.0
        
        resistance = g.scarecrow_resistances.get(player_element, 0)
        # 플레이어의 저항 능력치로 허수아비의 저항력 감소
        effective_resistance = resistance * (1 - g.total_resistance / 100)
        multiplier = 1.0 - (effective_resistance / 100.0)
        
        return max(0.5, min(1.5, multiplier))
    
    def clear_debuffs(self):
        """모든 디버프 해제"""
        g = self.game
        
        g.player_debuffs = {
            'attack_reduction': 0,
            'gold_reduction': 0,
            'damage_over_time': 0,
            'slow': 0,
            'blackout': 0,
            'taunt': 0,
            'thief': 0,
            'freeze': 0,
            'chaos_random_damage': 0
        }
        g.permanent_debuffs.clear()
        g.debuff_timer = 0
        g.taunt_flicker_timer = 0
        g.thief_steal_timer = 0
        g.current_taunt = ""
        print("✅ 모든 디버프가 해제되었습니다!")
