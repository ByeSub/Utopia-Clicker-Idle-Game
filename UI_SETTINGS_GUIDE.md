# UI 설정 시스템 구현 완료

## 구현된 기능

### 1. 오디오 설정
- **배경음악 (BGM)**
  - 볼륨 조절 슬라이더 (0~100%)
  - ON/OFF 토글 버튼
  - 실시간 적용

- **효과음 (SFX)**
  - 볼륨 조절 슬라이더 (0~100%)
  - ON/OFF 토글 버튼
  - 모든 효과음에 적용 (공격, 용병, 강화 등)

### 2. 그래픽 설정
- **그래픽 품질** (4단계)
  - 낮음: 파티클 OFF, 화면 흔들림 OFF, 플로팅 메시지 OFF
  - 중간: 파티클 ON, 화면 흔들림 OFF
  - 높음: 모든 효과 ON
  - 최고: 모든 효과 ON + UI 업데이트 간격 최소화

- **프레임 레이트**
  - 30 FPS, 60 FPS, 120 FPS, 144 FPS 선택 가능
  - 게임 루프에 즉시 적용

- **개별 효과 ON/OFF**
  - 파티클 효과
  - 화면 흔들림
  - 데미지 텍스트
  - 플로팅 메시지
  - 충격파 효과

### 3. 기타 설정
- **알림**
  - 게임 내 알림 활성화/비활성화

### 4. 데이터베이스 스키마
새로 추가된 컬럼 (player_stats 테이블):
```sql
- graphics_quality TINYINT(1) DEFAULT 2
- frame_rate INT DEFAULT 60
- notifications_enabled TINYINT(1) DEFAULT 1
- enable_particles TINYINT(1) DEFAULT 1
- enable_screen_shake TINYINT(1) DEFAULT 1
- show_damage_text TINYINT(1) DEFAULT 1
- show_floating_messages TINYINT(1) DEFAULT 1
- enable_impact_waves TINYINT(1) DEFAULT 1
- ui_update_interval INT DEFAULT 2
```

## 사용 방법

### 설정 화면 열기
게임 중 `ESC` 키를 누르면 설정 화면이 열립니다.

### 설정 저장
1. 원하는 설정 변경
2. 하단의 "저장" 버튼 클릭
3. 자동으로 데이터베이스에 저장되고 게임에 즉시 적용

### 설정 취소
"취소" 버튼을 클릭하면 변경사항을 저장하지 않고 게임으로 복귀합니다.

## 파일 구조

### 새로 생성된 파일
- `screens/settings_screen.py`: 설정 UI 화면
- `db/add_ui_settings.sql`: 데이터베이스 마이그레이션 파일

### 수정된 파일
- `main.py`: 설정 화면 통합, ESC 키 이벤트 처리
- `game_screen.py`: 
  - `reload_settings()`: 설정 다시 로드
  - `add_floating_message()`: 플로팅 메시지 표시 제어
  - 초기화 시 DB에서 설정 로드
  - 효과음 재생 시 설정 확인

## 설정 적용 위치

### 오디오
- `pygame.mixer.music.set_volume()`: 배경음 볼륨
- `self.hit_sound.set_volume()`: 공격 효과음
- `self.mercenary_hit_sound.set_volume()`: 용병 효과음
- `self.enhancement_sound.set_volume()`: 강화 효과음

### 그래픽
- `self.enable_particles`: 파티클 효과 (히트, 크리티컬 등)
- `self.enable_screen_shake`: 화면 흔들림
- `self.show_damage_numbers`: 데미지 텍스트
- `self.show_floating_messages`: 플로팅 메시지 (골드, 알림 등)
- `self.enable_impact_waves`: 충격파 애니메이션
- `self.fps_limit`: 프레임 제한 (main.py에서 사용)

### 기타
- `self.show_notifications`: 알림 표시
- `self.ui_update_interval`: UI 업데이트 간격 (프레임)

## 성능 영향

### 낮은 사양 권장 설정
- 그래픽 품질: 낮음
- 프레임 레이트: 30 FPS
- 모든 효과: OFF

### 중간 사양 권장 설정
- 그래픽 품질: 중간
- 프레임 레이트: 60 FPS
- 일부 효과: ON

### 고사양 권장 설정
- 그래픽 품질: 최고
- 프레임 레이트: 120 FPS 이상
- 모든 효과: ON

## 데이터베이스 마이그레이션

### 적용 방법
```sql
-- MySQL 클라이언트에서 실행
source db/add_ui_settings.sql;

-- 또는 명령줄에서
mysql -u root -p clicker_game < db/add_ui_settings.sql
```

### 멱등성 보장
모든 컬럼 추가는 `INFORMATION_SCHEMA`로 존재 여부를 확인한 후 실행되므로, 여러 번 실행해도 안전합니다.

## UI 디자인

### 색상 테마
- 배경: (20, 20, 30) - 다크 블루
- 패널: (40, 40, 55) - 미드 블루
- 버튼: (60, 130, 180) - 라이트 블루
- 버튼 호버: (80, 150, 200)
- 활성화: (100, 200, 100) - 그린
- 비활성화: (200, 100, 100) - 레드

### 레이아웃
```
+----------------------------------+
|           설정 제목              |
+----------------------------------+
|  [오디오 섹션]                   |
|  배경음악: [슬라이더] [ON/OFF]   |
|  효과음:   [슬라이더] [ON/OFF]   |
+----------------------------------+
|  [그래픽 섹션]                   |
|  품질: [낮음][중간][높음][최고]  |
|  FPS:  [30][60][120][144]        |
|  파티클:      [ON/OFF]           |
|  화면흔들림:  [ON/OFF]           |
|  데미지텍스트:[ON/OFF]           |
|  플로팅메시지:[ON/OFF]           |
|  충격파:      [ON/OFF]           |
+----------------------------------+
|  [기타 섹션]                     |
|  알림: [ON/OFF]                  |
+----------------------------------+
|     [저장]      [취소]           |
+----------------------------------+
```

## 향후 개선사항
1. 키 바인딩 설정
2. 언어 설정 (다국어 지원)
3. 화면 해상도 설정
4. 창 모드/전체화면 전환
5. 마우스 감도 설정
6. 채팅 설정 (필터, 폰트 크기 등)
