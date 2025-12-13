"""
헬퍼 함수 모음
"""
import hashlib
import random
from datetime import datetime, date


def hash_password(password):
    """
    비밀번호 해싱
    
    Args:
        password (str): 원본 비밀번호
    
    Returns:
        str: 해싱된 비밀번호
    """
    return hashlib.sha256(password.encode()).hexdigest()


def format_number(num):
    """
    숫자를 천 단위로 구분하여 포맷팅
    
    Args:
        num (int): 포맷팅할 숫자
    
    Returns:
        str: 포맷팅된 문자열
    """
    return f"{num:,}"


def calculate_stat_total(stats_dict):
    """
    능력치 딕셔너리의 합계 계산
    
    Args:
        stats_dict (dict): 능력치 딕셔너리
    
    Returns:
        dict: 능력치 합계
    """
    total = {}
    for stat_name in stats_dict.keys():
        total[stat_name] = sum(item.get(stat_name, 0) for item in stats_dict.values() if isinstance(item, dict))
    return total


def get_rarity_color(rarity_name):
    """
    등급에 따른 색상 반환
    
    Args:
        rarity_name (str): 등급 이름
    
    Returns:
        tuple: RGB 색상
    """
    from config.constants import RARITY_COLORS
    return RARITY_COLORS.get(rarity_name, (255, 255, 255))


def random_range(min_val, max_val):
    """
    범위 내에서 랜덤 값 생성
    
    Args:
        min_val (int/float): 최소값
        max_val (int/float): 최대값
    
    Returns:
        int/float: 랜덤 값
    """
    if isinstance(min_val, int) and isinstance(max_val, int):
        return random.randint(min_val, max_val)
    else:
        return random.uniform(min_val, max_val)


def clamp(value, min_val, max_val):
    """
    값을 범위 내로 제한
    
    Args:
        value: 제한할 값
        min_val: 최소값
        max_val: 최대값
    
    Returns:
        제한된 값
    """
    return max(min_val, min(max_val, value))


def is_today(date_str):
    """
    주어진 날짜가 오늘인지 확인
    
    Args:
        date_str (str): 날짜 문자열 (YYYY-MM-DD)
    
    Returns:
        bool: 오늘 여부
    """
    if not date_str:
        return False
    
    try:
        check_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        return check_date == date.today()
    except:
        return False


def get_today_string():
    """
    오늘 날짜 문자열 반환
    
    Returns:
        str: 날짜 문자열 (YYYY-MM-DD)
    """
    return date.today().strftime('%Y-%m-%d')


def lerp(start, end, t):
    """
    선형 보간
    
    Args:
        start: 시작값
        end: 끝값
        t: 보간 계수 (0.0 ~ 1.0)
    
    Returns:
        보간된 값
    """
    return start + (end - start) * t


def distance(x1, y1, x2, y2):
    """
    두 점 사이의 거리 계산
    
    Args:
        x1, y1: 첫 번째 점
        x2, y2: 두 번째 점
    
    Returns:
        float: 거리
    """
    return ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5


def percentage_chance(percentage):
    """
    확률에 따른 성공/실패 판정
    
    Args:
        percentage (float): 확률 (0.0 ~ 100.0)
    
    Returns:
        bool: 성공 여부
    """
    return random.random() * 100 < percentage


def generate_unique_id():
    """
    유니크 ID 생성
    
    Returns:
        str: 유니크 ID
    """
    import uuid
    return str(uuid.uuid4())
