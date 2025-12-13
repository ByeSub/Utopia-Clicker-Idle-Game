# 사운드 폴더

이 폴더에 게임 효과음을 넣어주세요.

## 필요한 사운드 파일

### hit.wav (타격음)
- 허수아비를 클릭할 때 재생되는 타격음
- 형식: WAV 파일
- 권장 길이: 0.1~0.3초

## 무료 효과음 다운로드 사이트

### 1. Freesound (https://freesound.org/)
- 무료 효과음 데이터베이스
- 검색어: "hit", "punch", "sword hit", "attack"
- 라이선스: Creative Commons (크레딧 표시 필요)

### 2. Mixkit (https://mixkit.co/free-sound-effects/)
- 완전 무료 효과음
- 크레딧 표시 불필요
- 카테고리: Game, Action

### 3. Zapsplat (https://www.zapsplat.com/)
- 무료 계정 생성 필요
- 다양한 게임 효과음

### 4. OpenGameArt (https://opengameart.org/)
- 게임 전용 효과음
- 검색어: "hit sound", "attack"

## 다운로드 방법

1. 위 사이트에서 타격음 다운로드
2. 파일명을 `hit.wav`로 변경
3. 이 폴더(`sounds/`)에 복사

## 추천 효과음 종류

- **검 타격음**: 날카롭고 강한 소리
- **펀치 소리**: 둔탁한 타격음
- **나무 타격음**: 허수아비의 특성에 맞는 소리

## 볼륨 조절

게임 코드에서 기본 볼륨은 30%로 설정되어 있습니다.
`game_screen.py`에서 `self.hit_sound.set_volume(0.3)` 값을 조정할 수 있습니다.

## 파일이 없을 경우

타격음 파일이 없어도 게임은 정상적으로 실행되지만,
효과음이 재생되지 않습니다.
