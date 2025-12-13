# 배경음악 폴더

이 폴더에 게임 배경음악 파일을 넣어주세요.

## 지원 형식
- MP3 (.mp3)
- OGG (.ogg)
- WAV (.wav)

## 무료 음악 다운로드 사이트

### 1. Incompetech (Kevin MacLeod)
- 웹사이트: https://incompetech.com/music/royalty-free/music.html
- 라이선스: Creative Commons (크레딧 표시 필요)
- 추천 트랙:
  - "Wallpaper" (경쾌한 게임음악)
  - "Pixelland" (8비트 스타일)
  - "Cipher" (중립적 배경음)

### 2. FreePD (Public Domain Music)
- 웹사이트: https://freepd.com/
- 라이선스: Public Domain (완전 무료, 크레딧 불필요)
- 카테고리: Video Games, Upbeat, Electronic

### 3. YouTube Audio Library
- 웹사이트: https://studio.youtube.com/channel/UC.../music (YouTube 계정 필요)
- 라이선스: 대부분 크레딧 불필요
- 필터: "게임", "8비트", "전자음악"

### 4. OpenGameArt
- 웹사이트: https://opengameart.org/art-search-advanced?keys=&field_art_type_tid%5B%5D=12
- 라이선스: 다양 (각 파일별 확인)
- 게임 전용 음악 모음

## 다운로드 방법

### Incompetech 예시:
1. https://incompetech.com/music/royalty-free/music.html 접속
2. "Video Game Music" 카테고리 선택
3. 원하는 곡의 "Download MP3" 클릭
4. 다운로드한 파일을 이 폴더(music/)에 복사

### FreePD 예시:
1. https://freepd.com/ 접속
2. "Video Games" 또는 "Upbeat" 카테고리 선택
3. 곡 재생 후 마음에 들면 "Download" 클릭
4. 다운로드한 파일을 이 폴더(music/)에 복사

## 사용 방법
1. 위 사이트에서 음악 파일을 다운로드
2. 파일을 이 폴더(`music/`)에 복사
3. 게임을 실행하면 자동으로 음악이 재생됩니다

## 볼륨 조절
- 기본 볼륨: 30%
- 코드에서 변경: `game_screen.py`의 `pygame.mixer.music.set_volume(0.3)` 값 조정 (0.0~1.0)

## 크레딧 표시
Incompetech 음악을 사용하는 경우, 게임 크레딧에 다음과 같이 표시해주세요:
```
Music by Kevin MacLeod (incompetech.com)
Licensed under Creative Commons: By Attribution 4.0 License
http://creativecommons.org/licenses/by/4.0/
```

FreePD 음악은 Public Domain이므로 크레딧 표시가 필요하지 않습니다.
