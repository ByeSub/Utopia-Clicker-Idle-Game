"""
오디오 관리 유틸리티
"""
import pygame
import os
from .resource import get_resource_path


class AudioManager:
    """오디오 재생을 관리하는 클래스"""
    
    def __init__(self):
        self.music_playlist = []
        self.current_music_index = 0
        self.bgm_volume = 0.3
        self.sfx_volume = 0.5
        self.bgm_enabled = True
        self.sfx_enabled = True
    
    def load_music_playlist(self, music_folder='music'):
        """
        음악 플레이리스트 로드
        
        Args:
            music_folder (str): 음악 폴더 경로
        """
        try:
            music_path = get_resource_path(music_folder)
            if os.path.exists(music_path):
                self.music_playlist = [
                    os.path.join(music_path, f) 
                    for f in os.listdir(music_path) 
                    if f.endswith(('.mp3', '.ogg', '.wav'))
                ]
                
                if self.music_playlist:
                    print(f"✅ {len(self.music_playlist)}개의 음악 파일 로드 완료")
                else:
                    print("⚠️ 음악 파일이 없습니다.")
            else:
                print(f"⚠️ 음악 폴더를 찾을 수 없습니다: {music_path}")
        
        except Exception as e:
            print(f"⚠️ 음악 플레이리스트 로드 실패: {e}")
    
    def play_music(self, music_file=None, loops=-1):
        """
        배경음악 재생
        
        Args:
            music_file (str): 음악 파일 경로 (None이면 플레이리스트 첫 곡)
            loops (int): 반복 횟수 (-1은 무한 반복)
        """
        if not self.bgm_enabled:
            return
        
        try:
            if music_file:
                pygame.mixer.music.load(music_file)
            elif self.music_playlist:
                pygame.mixer.music.load(self.music_playlist[self.current_music_index])
            else:
                return
            
            pygame.mixer.music.set_volume(self.bgm_volume)
            pygame.mixer.music.play(loops)
            
            # 음악 종료 이벤트 설정
            if loops != -1:
                pygame.mixer.music.set_endevent(pygame.USEREVENT + 10)
        
        except Exception as e:
            print(f"⚠️ 음악 재생 실패: {e}")
    
    def play_next_music(self):
        """다음 곡 재생"""
        if not self.music_playlist:
            return
        
        self.current_music_index = (self.current_music_index + 1) % len(self.music_playlist)
        self.play_music(loops=0)  # 한 번만 재생 (끝나면 다음 곡)
    
    def stop_music(self):
        """배경음악 중지"""
        pygame.mixer.music.stop()
    
    def set_bgm_volume(self, volume):
        """
        배경음악 볼륨 설정
        
        Args:
            volume (float): 볼륨 (0.0 ~ 1.0)
        """
        self.bgm_volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.bgm_volume)
    
    def set_sfx_volume(self, volume):
        """
        효과음 볼륨 설정
        
        Args:
            volume (float): 볼륨 (0.0 ~ 1.0)
        """
        self.sfx_volume = max(0.0, min(1.0, volume))
    
    def toggle_bgm(self):
        """배경음악 켜기/끄기"""
        self.bgm_enabled = not self.bgm_enabled
        
        if self.bgm_enabled:
            if not pygame.mixer.music.get_busy():
                self.play_music()
        else:
            self.stop_music()
        
        return self.bgm_enabled
    
    def toggle_sfx(self):
        """효과음 켜기/끄기"""
        self.sfx_enabled = not self.sfx_enabled
        return self.sfx_enabled
    
    def play_sound(self, sound):
        """
        효과음 재생
        
        Args:
            sound (pygame.mixer.Sound): 재생할 사운드
        """
        if self.sfx_enabled and sound:
            sound.set_volume(self.sfx_volume)
            sound.play()
