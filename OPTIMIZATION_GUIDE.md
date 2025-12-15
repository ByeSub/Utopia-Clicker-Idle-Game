# 게임 성능 최적화 가이드

## 발견된 성능 문제

### 1. **심각: 폰트 매 프레임 재생성** ⚠️⚠️⚠️
**위치:** game_screen.py - draw 메서드 및 모든 draw_* 메서드들
**문제:** 50개 이상의 `pygame.font.Font()` 호출이 매 프레임(60FPS)마다 실행
**영향:** 엄청난 CPU 사용량, 프레임 드롭 40 FPS 이하

**해결 방법:**
- ✅ `__init__`에서 이미 생성된 폰트 사용:
  - `self.korean_font_tiny` (12px)
  - `self.korean_font_small` (14px)
  - `self.korean_font` (16px)
  - `self.korean_font_medium` (16px)
  - `self.korean_font_large` (24px)

**수정 필요한 메서드들:**
1. `draw_skill_buff_panel` - ✅ 수정 완료
2. `draw` 메인 메서드 (6403, 6409, 6422줄)
3. `draw_first_pack_confirm` (6729, 6735, 6747줄)
4. `draw_logout_confirm` (6793, 6799줄)
5. `draw_artifact_popup` (7195-7197줄)
6. `draw_equipment_popup` (7275-7277줄)
7. `draw_skill_equip_popup` (7444-7446줄)
8. `draw_quest_popup_enhanced` (7792-7794줄)
9. `draw_popup` (8580-8582줄, 9257, 9582-9584, 9836, 9857-9858, 10038줄)
10. 그 외 다수...

### 2. 추가 최적화 포인트

#### 2.1 이미지 로딩 최적화
- ✅ 이미 캐싱되어 있음 (`load_skill_icon`, `icon_cache`)
- 확인 필요: 던전 몬스터 이미지, 특수 허수아비 이미지

#### 2.2 반복 연산 최적화
- 매 프레임 `get_resource_path()` 호출 최소화
- 조건문 중첩 최적화

#### 2.3 렌더링 최적화
- 화면 밖 객체 렌더링 스킵
- 변경되지 않은 UI 요소 캐싱

## 최적화 우선순위

### 🔴 긴급 (프레임 드롭 주범)
1. **폰트 재생성 제거** - 예상 성능 향상: 300-500%

### 🟡 중요
2. 불필요한 draw 호출 최소화
3. 복잡한 연산을 update로 이동

### 🟢 개선
4. 메모리 사용량 최적화
5. 이미지 압축

## 수정 전략

### 단계 1: 폰트 캐싱 (긴급)
모든 `pygame.font.Font(get_resource_path(...), size)` 호출을 캐시된 폰트로 교체

**매핑:**
- 12px → `self.korean_font_tiny`
- 14px → `self.korean_font_small`
- 16px → `self.korean_font`
- 18-20px → `self.korean_font_medium` 또는 새로 추가
- 22-24px → `self.korean_font_large`
- 28px+ → 새로운 폰트 추가 필요

### 단계 2: 초기화에 추가 폰트 생성
```python
# __init__에 추가
self.korean_font_xl = pygame.font.Font(font_path, 28)
self.korean_font_xxl = pygame.font.Font(font_path, 48)
```

### 단계 3: 일괄 교체
정규식 검색 후 일괄 교체

## 테스트 방법

### 성능 측정
```python
import cProfile
cProfile.run('game.run()', 'profile_stats')

import pstats
p = pstats.Stats('profile_stats')
p.sort_stats('cumulative').print_stats(20)
```

### FPS 모니터링
- 현재: 40 FPS 이하로 떨어짐
- 목표: 안정적 60 FPS 유지

## 예상 결과

폰트 재생성 제거만으로도:
- **CPU 사용량: 70% → 20%**
- **FPS: 40 → 60 (안정)**
- **메모리: 약간 감소**

## 다음 단계

1. ✅ draw_skill_buff_panel 수정 완료
2. 나머지 50개 메서드 일괄 수정
3. 추가 최적화 폰트 생성
4. 테스트 및 벤치마크
