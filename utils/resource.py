"""
리소스 로더 유틸리티
"""
import os
import sys
import pygame


def get_resource_path(relative_path):
    """
    PyInstaller 실행 파일에서도 리소스 경로를 올바르게 반환
    
    Args:
        relative_path (str): 상대 경로
    
    Returns:
        str: 절대 경로
    """
    try:
        # PyInstaller가 생성한 임시 폴더
        base_path = sys._MEIPASS
    except Exception:
        # 일반 Python 실행
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


class ResourceLoader:
    """리소스 로딩 및 캐싱을 관리하는 클래스"""
    
    def __init__(self):
        self.images = {}
        self.sounds = {}
        self.music = {}
        self.fonts = {}
    
    def load_image(self, path, size=None, convert_alpha=True):
        """
        이미지 로드 및 캐싱
        
        Args:
            path (str): 이미지 경로
            size (tuple): 이미지 크기 (width, height)
            convert_alpha (bool): 알파 채널 변환 여부
        
        Returns:
            pygame.Surface or None: 로드된 이미지
        """
        cache_key = f"{path}_{size}_{convert_alpha}"
        
        if cache_key in self.images:
            return self.images[cache_key]
        
        try:
            full_path = get_resource_path(path)
            if convert_alpha:
                image = pygame.image.load(full_path).convert_alpha()
            else:
                image = pygame.image.load(full_path).convert()
            
            if size:
                image = pygame.transform.scale(image, size)
            
            self.images[cache_key] = image
            print(f"✅ 이미지 로드 성공: {path}")
            return image
        
        except Exception as e:
            print(f"⚠️ 이미지 로드 실패: {path} - {e}")
            return None
    
    def load_sound(self, path, volume=1.0):
        """
        사운드 로드 및 캐싱
        
        Args:
            path (str): 사운드 파일 경로
            volume (float): 볼륨 (0.0 ~ 1.0)
        
        Returns:
            pygame.mixer.Sound or None: 로드된 사운드
        """
        if path in self.sounds:
            return self.sounds[path]
        
        try:
            full_path = get_resource_path(path)
            sound = pygame.mixer.Sound(full_path)
            sound.set_volume(volume)
            self.sounds[path] = sound
            print(f"✅ 사운드 로드 성공: {path}")
            return sound
        
        except Exception as e:
            print(f"⚠️ 사운드 로드 실패: {path} - {e}")
            return None
    
    def load_font(self, path, size):
        """
        폰트 로드 및 캐싱
        
        Args:
            path (str): 폰트 파일 경로
            size (int): 폰트 크기
        
        Returns:
            pygame.font.Font: 로드된 폰트
        """
        cache_key = f"{path}_{size}"
        
        if cache_key in self.fonts:
            return self.fonts[cache_key]
        
        try:
            full_path = get_resource_path(path)
            font = pygame.font.Font(full_path, size)
            self.fonts[cache_key] = font
            return font
        
        except Exception as e:
            print(f"⚠️ 폰트 로드 실패: {path} - {e}, 시스템 폰트 사용")
            font = pygame.font.SysFont('malgungothic', size)
            self.fonts[cache_key] = font
            return font
    
    def clear_cache(self):
        """캐시 초기화"""
        self.images.clear()
        self.sounds.clear()
        self.music.clear()
        self.fonts.clear()
        print("리소스 캐시 초기화 완료")
