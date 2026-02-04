# Game Screen 분할 작업 (웹 게임 이전 준비)

## 개요
13,000줄에 달하는 거대한 `game_screen.py` 파일을 논리적인 모듈로 분할하여 웹 게임 이전을 준비합니다.

## 분할 구조

### 1. 렌더링 모듈 (`screens/game/rendering/`)
화면 그리기와 관련된 모든 로직을 분리했습니다.

#### `tooltip_renderer.py`
- 모든 툴팁 표시 로직 담당
- 포함 기능:
  - `draw_set_bonus_tooltip()` - 세트 보너스 툴팁
  - `draw_scarecrow_tooltip()` - 특수 허수아비 툴팁
  - `draw_equipment_tooltip()` - 장비 툴팁
  - `draw_inventory_tooltip()` - 인벤토리/포션 툴팁
  - `draw_stat_summary_tooltip()` - 스탯 요약 툴팁
  - `draw_skill_tooltip()` - 스킬 툴팁
  - `draw_buff_tooltip()` - 버프 툴팁
  - `draw_stat_tooltip()` - 스탯 툴팁

#### `popup_renderer.py`
- 모든 팝업 창 렌더링 담당
- 포함 기능:
  - `draw_artifact_popup()` - 아티팩트 선택 팝업
  - `draw_inventory_item_popup()` - 인벤토리 아이템 상세 팝업
  - `draw_equipment_popup()` - 장착 장비 상세 팝업
  - `draw_skill_equip_popup()` - 스킬 장착 팝업
  - `draw_enhancement_popup()` - 강화 팝업
  - `draw_logout_confirm()` - 로그아웃 확인 팝업
  - `draw_update_alert()` - 업데이트 알림 팝업

#### `quest_renderer.py`
- 퀘스트 관련 UI 렌더링
- 포함 기능:
  - `draw_quest_window()` - 퀘스트 창
  - `draw_quest_popup_enhanced()` - 퀘스트 완료 팝업
  - `draw_quest_notification()` - 퀘스트 알림

#### `ui_renderer.py`
- 재사용 가능한 UI 컴포넌트 렌더링
- 포함 기능:
  - `draw_gradient_rect()` - 그라데이션 사각형
  - `draw_progress_bar()` - 진행 바
  - `draw_button()` - 버튼
  - `draw_icon_button()` - 아이콘 버튼
  - `draw_notification()` - 알림 텍스트
  - `draw_floating_text()` - 떠다니는 텍스트
  - `draw_tooltip_box()` - 툴팁 박스
  - `draw_stat_line()` - 스탯 라인
  - `draw_cooldown_overlay()` - 쿨다운 오버레이
  - `draw_equipment_slot()` - 장비 슬롯
  - `draw_inventory_slot()` - 인벤토리 슬롯
  - `draw_skill_slot()` - 스킬 슬롯
  - `draw_buff_icon()` - 버프 아이콘
  - `draw_panel()` - 패널

### 2. 계산 로직 모듈 (`screens/game/calculations/`)
게임의 모든 계산 로직을 분리했습니다.

#### `price_calculator.py`
- 가격 및 비용 계산 로직
- 포함 기능:
  - `calculate_box_price()` - 상자 가격 계산
  - `calculate_artifact_box_price()` - 아티팩트 상자 가격
  - `calculate_potion_price()` - 포션 가격
  - `calculate_enhancement_cost()` - 강화 비용
  - `calculate_enhancement_success_rate()` - 강화 성공률
  - `calculate_discard_refund()` - 폐기 환불 금액
  - `calculate_mercenary_cost()` - 용병 뽑기 비용
  - `calculate_skill_upgrade_cost()` - 스킬 업그레이드 비용
  - `calculate_box_level()` - 상자 레벨
  - `calculate_proficiency_exp_required()` - 숙련도 경험치 요구량

#### `stat_calculator.py`
- 플레이어 스탯 계산 로직
- 포함 기능:
  - `calculate_total_stats()` - 총 스탯 계산
  - `calculate_scarecrow_stats()` - 허수아비 스탯 계산
  - `calculate_element_damage_multiplier()` - 원소 데미지 배율
  - `calculate_defense_reduction()` - 방어력 감소
  - `calculate_damage_reduction()` - 피해 감소
  - `calculate_gold_multiplier()` - 골드 획득 배율
  - `calculate_exp_multiplier()` - 경험치 획득 배율

#### `damage_calculator.py`
- 전투 데미지 계산 로직
- 포함 기능:
  - `calculate_player_damage()` - 플레이어 데미지 계산
  - `calculate_scarecrow_damage()` - 허수아비 공격 데미지
  - `calculate_skill_damage()` - 스킬 데미지
  - `calculate_reflected_damage()` - 반사 데미지
  - `calculate_instant_kill_damage()` - 즉사 공격 데미지
  - `calculate_healing()` - 회복량 계산
  - `calculate_mana_cost()` - 마나 소모량
  - `calculate_mana_recovery_from_damage()` - 데미지로부터 마나 회복
  - `calculate_life_steal()` - 흡혈 계산

## 사용 방법

### GameScreen에서 모듈 초기화
```python
from screens.game.rendering import TooltipRenderer, PopupRenderer, QuestRenderer, UIComponentRenderer
from screens.game.calculations import StatCalculator, PriceCalculator, DamageCalculator

class GameScreen:
    def __init__(self, width, height, user, db, character=None):
        # 기존 초기화 코드...
        
        # 렌더러 초기화
        self.tooltip_renderer = TooltipRenderer(self)
        self.popup_renderer = PopupRenderer(self)
        self.quest_renderer = QuestRenderer(self)
        self.ui_renderer = UIComponentRenderer(self)
        
        # 계산기 초기화
        self.stat_calculator = StatCalculator(self)
        self.price_calculator = PriceCalculator(self)
        self.damage_calculator = DamageCalculator(self)
```

### 기존 메서드를 모듈 호출로 교체
```python
# 이전
def draw_equipment_tooltip(self, screen, mouse_pos):
    # 복잡한 로직...
    pass

# 이후
def draw_equipment_tooltip(self, screen, mouse_pos):
    self.tooltip_renderer.draw_equipment_tooltip(screen, mouse_pos)

# 또는 draw 메서드에서 직접 호출
def draw(self, screen):
    # ... 기타 그리기 코드
    
    # 툴팁 그리기
    mouse_pos = pygame.mouse.get_pos()
    self.tooltip_renderer.draw_equipment_tooltip(screen, mouse_pos)
    self.tooltip_renderer.draw_inventory_tooltip(screen, mouse_pos)
```

## 웹 게임 이전 준비

### 장점
1. **명확한 책임 분리**: 각 모듈이 명확한 역할을 가짐
2. **재사용성 향상**: 웹 프론트엔드에서 비슷한 구조로 재사용 가능
3. **테스트 용이**: 각 모듈을 독립적으로 테스트 가능
4. **유지보수 개선**: 코드를 찾고 수정하기 쉬움

### 다음 단계
1. **API 설계**: 각 계산 로직을 RESTful API로 변환
   - `/api/calculate/damage` - 데미지 계산
   - `/api/calculate/price` - 가격 계산
   - `/api/calculate/stats` - 스탯 계산

2. **프론트엔드 구조 매핑**:
   ```
   렌더링 모듈 → React/Vue 컴포넌트
   - TooltipRenderer → TooltipComponent
   - PopupRenderer → PopupComponent
   - QuestRenderer → QuestComponent
   - UIRenderer → UI 컴포넌트 라이브러리
   ```

3. **상태 관리**:
   - 계산 로직 → 서버 API 또는 클라이언트 사이드 계산
   - 게임 상태 → Redux/Vuex 또는 Context API

4. **실시간 동기화**:
   - WebSocket을 통한 실시간 업데이트
   - 전투, 채팅, 레이드 등

## 참고사항

- 원본 `game_screen.py`는 `backup/` 폴더에 백업되어 있습니다
- Git에 커밋되어 있어 언제든지 복구 가능합니다
- 모든 렌더러와 계산기는 GameScreen 인스턴스를 참조하므로 기존 속성에 접근 가능합니다

## 개선 아이디어

### 추가 분할 가능한 영역
1. **이벤트 핸들러 모듈** (`screens/game/handlers/`)
   - `mouse_handler.py` - 마우스 입력 처리
   - `keyboard_handler.py` - 키보드 입력 처리
   - `ui_event_handler.py` - UI 이벤트 처리

2. **애니메이션 모듈** (`screens/game/animations/`)
   - `combat_animation.py` - 전투 애니메이션
   - `ui_animation.py` - UI 애니메이션
   - `effect_animation.py` - 이펙트 애니메이션

3. **데이터 관리 모듈** (`screens/game/data/`)
   - `save_manager.py` - 저장/로드
   - `cache_manager.py` - 캐싱
   - `sync_manager.py` - 서버 동기화

## 작업 완료 날짜
2025년 12월 15일
