"""
게임 데이터 로더 모듈
DB에서 게임 상수 및 설정값을 로드하고 캐싱합니다.
"""
import json
from typing import Dict, List, Any, Optional
from database import Database


class GameDataLoader:
    """게임 상수 및 설정 데이터를 DB에서 로드하는 클래스"""
    
    def __init__(self, db: Database):
        self.db = db
        self._cache = {}
        self._load_all_data()
    
    def _load_all_data(self):
        """모든 게임 데이터를 한 번에 로드하여 캐싱"""
        self._cache['builds'] = self._load_builds()
        self._cache['build_combinations'] = self._load_build_combinations()
        self._cache['job_passive_skills'] = self._load_job_passive_skills()
        self._cache['taunt_messages'] = self._load_taunt_messages()
        self._cache['game_settings'] = self._load_game_settings()
    
    def _load_builds(self) -> Dict[str, Dict[str, Any]]:
        """빌드 타입 데이터 로드"""
        try:
            builds = self.db.fetch_all(
                "SELECT build_key, build_name, is_locked, description, stat_bonuses FROM build_types"
            )
            
            result = {}
            locked_builds = set()
            descriptions = {}
            stat_bonuses = {}
            
            for build in builds:
                build_key = build['build_key']
                result[build_key] = build['build_name']
                descriptions[build_key] = build.get('description', '')
                
                # JSON 파싱 (stat_bonuses)
                bonus_data = build.get('stat_bonuses', '{}')
                if isinstance(bonus_data, str):
                    import json
                    try:
                        stat_bonuses[build_key] = json.loads(bonus_data)
                    except:
                        stat_bonuses[build_key] = {}
                else:
                    stat_bonuses[build_key] = bonus_data if bonus_data else {}
                
                if build['is_locked']:
                    locked_builds.add(build_key)
            
            return {
                'available_jobs': result,
                'locked_jobs': locked_builds,
                'descriptions': descriptions,
                'stat_bonuses': stat_bonuses
            }
        except Exception as e:
            print(f"⚠️ 빌드 타입 데이터 로드 실패: {e}")
            # 폴백: 기본값 반환
            return {
                'available_jobs': {
                    'talent': '재주',
                    'charm': '매력',
                    'wisdom': '지혜',
                    'accuracy': '명중',
                    'dexterity': '기교',
                    'courage': '용기',
                    'faith': '신앙',
                    'politics': '정치',
                    'shamanism': '주술',
                    'miracle': '기적'
                },
                'locked_jobs': {'courage', 'faith', 'politics', 'shamanism', 'miracle'},
                'descriptions': {
                    'talent': '다양한 분야에 능숙하며 창의적인 해결책 제시',
                    'charm': '사람들을 매혹시키고 설득하는 능력',
                    'wisdom': '깊은 지식과 통찰력으로 문제 해결',
                    'accuracy': '정확한 타격으로 적을 무력화',
                    'dexterity': '빠르고 민첩한 움직임의 달인'
                },
                'stat_bonuses': {
                    'talent': {'strength': 10, 'thievery': 10, 'experience': 10},
                    'charm': {'credit': 10, 'luck': 5},
                    'wisdom': {'experience': 15, 'regeneration': 5},
                    'accuracy': {'critical': 10, 'penetration': 5},
                    'dexterity': {'strength': 5, 'critical': 5, 'thievery': 10}
                }
            }
    
    def _load_build_combinations(self) -> Dict[tuple, str]:
        """빌드 조합 데이터 로드"""
        try:
            combinations = self.db.fetch_all(
                "SELECT build1_key, build2_key, result_job_name FROM build_combinations"
            )
            
            result = {}
            for combo in combinations:
                key = (combo['build1_key'], combo['build2_key'])
                result[key] = combo['result_job_name']
            
            return result
        except Exception as e:
            print(f"⚠️ 빌드 조합 데이터 로드 실패: {e}")
            # 폴백: 기본값 반환
            return {
                ('talent', 'charm'): '마녀',
                ('charm', 'talent'): '마녀',
                ('talent', 'wisdom'): '현자',
                ('wisdom', 'talent'): '현자',
                ('talent', 'accuracy'): '궁사',
                ('accuracy', 'talent'): '궁사',
                ('talent', 'dexterity'): '암살자',
                ('dexterity', 'talent'): '암살자',
                ('talent', 'politics'): '권력가',
                ('politics', 'talent'): '권력가',
                ('charm', 'wisdom'): '마법사',
                ('wisdom', 'charm'): '마법사',
                ('charm', 'accuracy'): '사냥꾼',
                ('accuracy', 'charm'): '사냥꾼',
                ('charm', 'dexterity'): '음유시인',
                ('dexterity', 'charm'): '음유시인',
                ('charm', 'politics'): '흑막',
                ('politics', 'charm'): '흑막',
                ('wisdom', 'accuracy'): '영혼술사',
                ('accuracy', 'wisdom'): '영혼술사',
                ('wisdom', 'dexterity'): '흑마법사',
                ('dexterity', 'wisdom'): '흑마법사',
                ('wisdom', 'politics'): '선동가',
                ('politics', 'wisdom'): '선동가',
                ('accuracy', 'dexterity'): '야만전사',
                ('dexterity', 'accuracy'): '야만전사',
                ('accuracy', 'politics'): '부패자',
                ('politics', 'accuracy'): '부패자',
                ('dexterity', 'politics'): '독재자',
                ('politics', 'dexterity'): '독재자'
            }
    
    def _load_job_passive_skills(self) -> Dict[str, Dict[str, Any]]:
        """직업 패시브 스킬 데이터 로드"""
        try:
            skills = self.db.fetch_all(
                """SELECT job_name, skill_name, description, effect_key, effect_value 
                   FROM job_passive_skills"""
            )
            
            result = {}
            for skill in skills:
                effect_value = None
                if skill['effect_value']:
                    try:
                        effect_value = json.loads(skill['effect_value'])
                    except:
                        pass
                
                result[skill['job_name']] = {
                    'name': skill['skill_name'],
                    'description': skill['description'],
                    'effect': skill['effect_key'],
                    'effect_value': effect_value
                }
            
            return result
        except Exception as e:
            print(f"⚠️ 패시브 스킬 데이터 로드 실패: {e}")
            # 폴백: 기본값 반환
            return {
                '마녀': {
                    'name': '마력 증폭',
                    'description': '치명타 발동시 다음 공격의 데미지가 20% 증가',
                    'effect': 'witch_amplify'
                },
                '현자': {
                    'name': '지혜의 축복',
                    'description': '경험 100, 도벽 100 증가',
                    'effect': 'sage_blessing'
                },
                '궁사': {
                    'name': '정밀 사격',
                    'description': '치명타 확률이 5% 증가하고 치명타 배율이 2배 증가',
                    'effect': 'archer_precision'
                },
                '암살자': {
                    'name': '암습',
                    'description': '3% 확률로 즉사 공격 (허수아비 최대 체력의 5% 데미지)',
                    'effect': 'assassin_ambush'
                },
                '권력가': {
                    'name': '권력의 맛',
                    'description': '상점 10% 할인, 폐기 골드 10% 추가, 골드 획득 20% 증가',
                    'effect': 'power_broker'
                },
                '마법사': {
                    'name': '마나 흡수',
                    'description': '공격시 데미지의 2% 만큼 마나 회복',
                    'effect': 'mage_mana_drain'
                },
                '사냥꾼': {
                    'name': '야생의 본능',
                    'description': '매 10타마다 다음 공격 2배 데미지',
                    'effect': 'hunter_instinct'
                },
                '음유시인': {
                    'name': '고무적인 멜로디',
                    'description': '재생 100, 인색 100 증가',
                    'effect': 'bard_melody'
                },
                '흑막': {
                    'name': '배후 조종',
                    'description': '골드 획득 15% 증가 + 모든 능력치 5% 증가',
                    'effect': 'mastermind'
                },
                '영혼술사': {
                    'name': '영혼 수확',
                    'description': '허수아비 격파시 최대 체력과 마나 +1 추가',
                    'effect': 'necromancer_harvest'
                },
                '흑마법사': {
                    'name': '어둠의 힘',
                    'description': '재생 100, 행운 5% 증가',
                    'effect': 'warlock_dark_power'
                },
                '선동가': {
                    'name': '대중 선동',
                    'description': '공격시 5% 확률로 데미지 1.5배, 경험치 15% 증가',
                    'effect': 'demagogue'
                },
                '야만전사': {
                    'name': '광전사의 분노',
                    'description': '불굴 5%, 근력 100 증가',
                    'effect': 'berserker_rage'
                },
                '부패자': {
                    'name': '부패한 힘',
                    'description': '골드 획득 15% 증가, 치명타 5% 증가',
                    'effect': 'corrupt_power'
                },
                '독재자': {
                    'name': '철권 통치',
                    'description': '공격시 5% 확률로 데미지 1.5배, 공격력 10% 증가',
                    'effect': 'dictator_rule'
                }
            }
    
    def _load_taunt_messages(self) -> List[str]:
        """조롱 메시지 로드"""
        try:
            messages = self.db.fetch_all(
                """SELECT message FROM taunt_messages 
                   WHERE is_active = TRUE 
                   ORDER BY weight DESC, RAND()"""
            )
            return [msg['message'] for msg in messages]
        except Exception as e:
            print(f"⚠️ 조롱 메시지 로드 실패: {e}")
            # 폴백: 기본값 반환
            return [
                "할만한 수준이네요 ㅎㅎ",
                "이 정도밖에 안돼요?",
                "더 세게 클릭하세요!",
                "저를 잡을 수 있을까요?",
                "너무 약하신데요?",
                "허수아비한테 지시겠어요?",
                "그게 전부예요? ㅋㅋ",
                "손가락 운동이세요?",
                "마우스가 고장났나봐요~",
                "좀 더 열심히 해보세요",
                "이 정도론 안되는데요?",
                "아직 멀었어요 ㅎㅎ",
                "재미없는데요? 더 세게!",
                "졸린데 언제 끝나요?",
                "이게 최선인가요? ㅋ",
                "장비를 바꿔보세요~",
                "포기하시는 건 어때요?",
                "오늘은 제가 이긴 것 같네요",
                "다음에 다시 도전해보세요",
                "허수아비도 지루해요..."
            ]
    
    def _load_game_settings(self) -> Dict[str, Any]:
        """게임 설정값 로드"""
        try:
            settings = self.db.fetch_all(
                "SELECT setting_key, setting_value, value_type FROM game_settings"
            )
            
            result = {}
            for setting in settings:
                key = setting['setting_key']
                value = setting['setting_value']
                value_type = setting['value_type']
                
                # 타입 변환
                if value_type == 'int':
                    result[key] = int(value)
                elif value_type == 'float':
                    result[key] = float(value)
                elif value_type == 'bool':
                    result[key] = value.lower() in ('true', '1', 'yes')
                elif value_type == 'json':
                    try:
                        result[key] = json.loads(value)
                    except:
                        result[key] = value
                else:  # string
                    result[key] = value
            
            return result
        except Exception as e:
            print(f"⚠️ 게임 설정 로드 실패: {e}")
            # 폴백: 기본값 반환
            return self._get_default_settings()
    
    def _get_default_settings(self) -> Dict[str, Any]:
        """기본 게임 설정값"""
        return {
            # 오디오
            'bgm_enabled': True,
            'sfx_enabled': True,
            'bgm_volume': 0.3,
            'sfx_volume': 0.5,
            # 화면
            'screen_brightness': 1.0,
            'target_fps': 120,
            'fps_options': [30, 60, 90, 120, 144],
            # 게임플레이
            'show_notifications': True,
            'show_damage_numbers': True,
            'auto_save_interval': 10,
            'auto_hunt_enabled': True,
            # 이펙트
            'enable_particles': False,
            'enable_screen_shake': False,
            'enable_impact_waves': False,
            'max_floating_messages': 10,
            # 시스템
            'update_check_interval': 600,
            'free_revive_time': 60,
            'text_cache_max_size': 200,
            'ui_update_interval': 2,
            # 상자
            'initial_box_price': 1,
            'initial_artifact_box_price': 100,
            # 럭키가이
            'lucky_guy_check_interval': 10.0,
            'lucky_guy_min_discount': 5,
            'lucky_guy_max_discount': 20,
            # 보안
            'auto_click_block_duration': 60
        }
    
    # 접근자 메서드들
    def get_available_jobs(self) -> Dict[str, str]:
        """선택 가능한 빌드 타입 목록 반환"""
        return self._cache['builds']['available_jobs']
    
    def get_locked_jobs(self) -> set:
        """잠긴 빌드 타입 목록 반환"""
        return self._cache['builds']['locked_jobs']
    
    def get_build_descriptions(self) -> Dict[str, str]:
        """빌드 설명 딕셔너리 반환"""
        return self._cache['builds'].get('descriptions', {})
    
    def get_build_stat_bonuses(self) -> Dict[str, Dict[str, int]]:
        """빌드 스탯 보너스 딕셔너리 반환"""
        return self._cache['builds'].get('stat_bonuses', {})
    
    def get_job_combinations(self) -> Dict[tuple, str]:
        """빌드 조합 딕셔너리 반환 (결과는 character_job)"""
        return self._cache['build_combinations']
    
    def get_job_passive_skills(self) -> Dict[str, Dict[str, Any]]:
        """직업 패시브 스킬 딕셔너리 반환"""
        return self._cache['job_passive_skills']
    
    def get_taunt_messages(self) -> List[str]:
        """조롱 메시지 리스트 반환"""
        return self._cache['taunt_messages']
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """특정 설정값 반환"""
        return self._cache['game_settings'].get(key, default)
    
    def get_all_settings(self) -> Dict[str, Any]:
        """모든 설정값 반환"""
        return self._cache['game_settings']
    
    def reload_data(self):
        """데이터 재로드 (DB 변경 시)"""
        self._load_all_data()
        print("✅ 게임 데이터 재로드 완료")


# 싱글톤 인스턴스 (지연 초기화)
_game_data_instance: Optional[GameDataLoader] = None


def initialize_game_data(db: Database) -> GameDataLoader:
    """게임 데이터 로더 초기화"""
    global _game_data_instance
    _game_data_instance = GameDataLoader(db)
    return _game_data_instance


def get_game_data() -> GameDataLoader:
    """게임 데이터 로더 인스턴스 반환"""
    if _game_data_instance is None:
        raise RuntimeError("GameDataLoader가 초기화되지 않았습니다. initialize_game_data()를 먼저 호출하세요.")
    return _game_data_instance
