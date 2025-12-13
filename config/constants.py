"""
게임 상수 정의
"""

# 화면 설정
SCREEN_WIDTH = 1600
SCREEN_HEIGHT = 1000
GAME_TITLE = "허수아비 온라인"

# FPS 설정
DEFAULT_FPS = 60
FPS_OPTIONS = [30, 60, 90, 120, 144]

# 오디오 설정
DEFAULT_BGM_VOLUME = 0.3
DEFAULT_SFX_VOLUME = 0.5
MIN_VOLUME = 0.0
MAX_VOLUME = 1.0

# 화면 밝기
DEFAULT_BRIGHTNESS = 1.0
MIN_BRIGHTNESS = 0.5
MAX_BRIGHTNESS = 1.0

# 자동 저장 간격 (초)
AUTO_SAVE_INTERVAL = 10

# 자동 사냥 설정
AUTO_HUNT_ENABLED = True  # 항상 활성화
AUTO_HUNT_SAVE_INTERVAL = 10  # 10회마다 저장

# 재생 시스템
REGENERATION_INTERVAL = 60  # 1분마다 재생

# 럭키가이 시스템
LUCKY_GUY_CHECK_INTERVAL = 10.0  # 10초마다 체크
LUCKY_GUY_MIN_DISCOUNT = 5  # 최소 할인율 5%
LUCKY_GUY_MAX_DISCOUNT = 20  # 최대 할인율 20%

# 암상인 시스템
BLACK_MERCHANT_SPAWN_CHANCE = 0.01  # 1% 출현 확률
BLACK_MERCHANT_DURATION = 60  # 60초간 활성화

# 유물 상자
ARTIFACT_BOX_BASE_PRICE = 100  # 다이아 100부터 시작

# 빌드 시스템
AVAILABLE_JOBS = {
    'talent': '재주',
    'charm': '매력',
    'wisdom': '지혜',
    'accuracy': '명중',
    'dexterity': '기교',
    'courage': '용기',      # 선택 불가
    'faith': '신앙',        # 선택 불가
    'politics': '정치',     # 선택 불가
    'shamanism': '주술',    # 선택 불가
    'miracle': '기적'       # 선택 불가
}

LOCKED_JOBS = {'courage', 'faith', 'politics', 'shamanism', 'miracle'}

# 직업 조합
JOB_COMBINATIONS = {
    ('talent', 'charm'): '마녀',
    ('charm', 'talent'): '마녀',
    ('talent', 'wisdom'): '현자',
    ('wisdom', 'talent'): '현자',
    ('talent', 'accuracy'): '궁사',
    ('accuracy', 'talent'): '궁사',
    ('talent', 'dexterity'): '암살자',
    ('dexterity', 'talent'): '암살자',
    ('charm', 'wisdom'): '마법사',
    ('wisdom', 'charm'): '마법사',
    ('charm', 'accuracy'): '사냥꾼',
    ('accuracy', 'charm'): '사냥꾼',
    ('charm', 'dexterity'): '음유시인',
    ('dexterity', 'charm'): '음유시인',
    ('wisdom', 'accuracy'): '영혼술사',
    ('accuracy', 'wisdom'): '영혼술사',
    ('wisdom', 'dexterity'): '흑마법사',
    ('dexterity', 'wisdom'): '흑마법사',
    ('accuracy', 'dexterity'): '야만전사',
    ('dexterity', 'accuracy'): '야만전사'
}

# 직업별 패시브 스킬
JOB_PASSIVE_SKILLS = {
    '마녀': {
        'name': '마력 증폭',
        'description': '치명타 발동 시 다음 공격의 데미지가 20% 증가',
        'effect': 'witch_amplify'
    },
    '현자': {
        'name': '지혜의 축복',
        'description': '경험 100, 도벽 100 증가',
        'effect': 'sage_blessing'
    },
    '궁사': {
        'name': '정밀 사격',
        'description': '치명타 확률이 5% 증가하고 치명타 배율 2배',
        'effect': 'archer_precision'
    },
    '암살자': {
        'name': '암습',
        'description': '5% 확률로 즉사 공격 (허수아비 최대 체력의 10% 데미지)',
        'effect': 'assassin_ambush'
    },
    '마법사': {
        'name': '마나 흡수',
        'description': '공격 시 데미지의 2%만큼 마나 회복',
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
    '영혼술사': {
        'name': '영혼 수확',
        'description': '허수아비 격파 시 최대 체력과 마나 +1 추가',
        'effect': 'necromancer_harvest'
    },
    '흑마법사': {
        'name': '어둠의 힘',
        'description': '재생 +100, 행운 +5%',
        'effect': 'warlock_dark_power'
    },
    '야만전사': {
        'name': '광전사의 분노',
        'description': '불굴 +5%, 근력 +100',
        'effect': 'berserker_rage'
    }
}

# 장비 슬롯
EQUIPMENT_SLOTS = {
    'helmet': '투구',
    'shoulder': '어깨갑옷',
    'chest': '갑옷',
    'belt': '허리갑옷',
    'pants': '바지갑옷',
    'gloves': '팔갑옷',
    'boots': '장화',
    'ring1': '반지1',
    'ring2': '반지2',
    'accessory1': '장신구1',
    'accessory2': '장신구2',
    'main_weapon': '주무기',
    'sub_weapon': '보조무기'
}

# 스킬 슬롯 수
MAX_SKILL_SLOTS = 8

# 버프 슬롯 수
MAX_BUFF_SLOTS = 4

# 용병 시스템
MAX_MERCENARIES = 3  # 최대 고용 가능 용병 수
MERCENARY_ATTACK_INTERVAL = 5.0  # 용병 공격 간격 (초)

# 채팅 시스템
MAX_CHAT_MESSAGES = 100  # 최대 채팅 메시지 수
CHAT_INTERVAL = 5.0  # 랜덤 채팅 생성 간격 (초)

# 사망 시스템
FREE_REVIVE_TIME = 60  # 무료 부활 대기 시간 (초)
INITIAL_REVIVE_COST = 1000  # 초기 회복 비용 (골드)

# 정복자 시스템
CONQUEROR_LEVEL_INTERVAL = 10  # 정복자 포인트 획득 레벨 간격
CONQUEROR_START_LEVEL = 100  # 정복자 시스템 시작 레벨

# 성향 시스템
ALIGNMENT_MIN = -100  # 악
ALIGNMENT_NEUTRAL = 0  # 중립
ALIGNMENT_MAX = 100  # 선
ALIGNMENT_EVENT_MIN_LEVEL = 250  # 최소 레벨

# 자동 클릭 방지
AUTO_CLICK_DETECTION_INTERVAL = 1.0  # 감지 간격 (초)
AUTO_CLICK_THRESHOLD = 20  # 초당 클릭 횟수 임계값
AUTO_CLICK_BLOCK_DURATION = 60  # 차단 지속 시간 (초)

# 업데이트 확인
UPDATE_CHECK_INTERVAL = 300.0  # 5분마다 업데이트 확인
UPDATE_COUNTDOWN_TIME = 30.0  # 업데이트 카운트다운 (초)

# 색상 정의
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_RED = (255, 50, 50)
COLOR_GREEN = (50, 255, 50)
COLOR_BLUE = (50, 50, 255)

# 희귀도 색상 (언커먼 → 커먼 → 레어 → 에픽 → 레전드 → 아티팩트 → 미스틱)
RARITY_COLORS = {
    'uncommon': (200, 200, 200),    # 언커먼 (회색)
    'common': (100, 200, 100),      # 커먼 (초록)
    'rare': (100, 150, 255),        # 레어 (파랑)
    'epic': (200, 100, 255),        # 에픽 (보라)
    'legendary': (255, 200, 50),    # 레전드 (금색)
    'artifact': (255, 150, 100),    # 아티팩트 (주황)
    'mystic': (255, 100, 255)       # 미스틱 (핑크)
}

# 희귀도 한글 표시
RARITY_NAMES = {
    'uncommon': '언커먼',
    'common': '커먼',
    'rare': '레어',
    'epic': '에픽',
    'legendary': '레전드',
    'artifact': '아티팩트',
    'mystic': '미스틱'
}

# 능력치 목록 (원본 게임)
STAT_NAMES = {
    'strength': '근력',          # 기본 공격력
    'thievery': '도벽',          # 클릭당 골드 획득
    'experience': '경험',        # 경험치 획득량
    'regeneration': '재생',      # HP 재생
    'luck': '행운',              # 아이템 등급 확률
    'credit': '신용',            # 상점 할인
    'critical': '치명',          # 치명타 확률
    'greed': '인색',             # 골드 획득 보너스
    'penetration': '불굴',       # 방어력 무시
    'resistance': '저항'         # 속성/반사 데미지 감소
}
COLOR_YELLOW = (255, 255, 0)
COLOR_ORANGE = (255, 165, 0)
COLOR_PURPLE = (150, 50, 255)
COLOR_GOLD = (255, 215, 0)
COLOR_SILVER = (192, 192, 192)
COLOR_GRAY = (128, 128, 128)
COLOR_DARK_GRAY = (64, 64, 64)
COLOR_LIGHT_GRAY = (192, 192, 192)

# 등급 색상
RARITY_COLORS = {
    'uncommon': (150, 150, 150),  # 회색 (언커먼)
    'common': (255, 255, 255),    # 흰색 (커먼)
    'rare': (100, 150, 255),      # 파란색 (레어)
    'epic': (200, 100, 255),      # 보라색 (에픽)
    'legendary': (255, 150, 50),  # 주황색 (레전드)
    'artifact': (255, 215, 0),    # 금색 (아티팩트)
    'mystic': (0, 255, 255)       # 청록색 (미스틱)
}

# 속성 타입
ELEMENT_TYPES = ['fire', 'ice', 'nature', 'lightning', 'dark', 'holy']

# 디버프 종류
DEBUFF_TYPES = {
    'attack_reduction': '공격력 감소',
    'gold_reduction': '골드 획득 감소',
    'damage_over_time': '지속 데미지',
    'slow': '공격 속도 감소',
    'blackout': '암전',
    'taunt': '조롱',
    'thief': '도둑'
}

# 조롱 메시지
TAUNT_MESSAGES = [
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
