"""
게임 설정 클래스
"""
from .constants import *


class GameSettings:
    """게임 설정을 관리하는 클래스"""
    
    def __init__(self):
        # 오디오 설정
        self.bgm_enabled = True
        self.sfx_enabled = True
        self.bgm_volume = DEFAULT_BGM_VOLUME
        self.sfx_volume = DEFAULT_SFX_VOLUME
        
        # 화면 설정
        self.screen_brightness = DEFAULT_BRIGHTNESS
        self.target_fps = DEFAULT_FPS
        
        # UI 설정
        self.show_notifications = True
        self.show_damage_numbers = True
        
        # 게임플레이 설정
        self.auto_save_interval = AUTO_SAVE_INTERVAL
        self.auto_hunt_enabled = AUTO_HUNT_ENABLED
    
    def set_bgm_volume(self, volume):
        """배경음악 볼륨 설정"""
        self.bgm_volume = max(MIN_VOLUME, min(MAX_VOLUME, volume))
    
    def set_sfx_volume(self, volume):
        """효과음 볼륨 설정"""
        self.sfx_volume = max(MIN_VOLUME, min(MAX_VOLUME, volume))
    
    def set_brightness(self, brightness):
        """화면 밝기 설정"""
        self.screen_brightness = max(MIN_BRIGHTNESS, min(MAX_BRIGHTNESS, brightness))
    
    def set_fps(self, fps):
        """FPS 설정"""
        if fps in FPS_OPTIONS:
            self.target_fps = fps
    
    def toggle_bgm(self):
        """배경음악 켜기/끄기"""
        self.bgm_enabled = not self.bgm_enabled
        return self.bgm_enabled
    
    def toggle_sfx(self):
        """효과음 켜기/끄기"""
        self.sfx_enabled = not self.sfx_enabled
        return self.sfx_enabled
    
    def toggle_notifications(self):
        """알림 표시 켜기/끄기"""
        self.show_notifications = not self.show_notifications
        return self.show_notifications
    
    def toggle_damage_numbers(self):
        """데미지 숫자 표시 켜기/끄기"""
        self.show_damage_numbers = not self.show_damage_numbers
        return self.show_damage_numbers
