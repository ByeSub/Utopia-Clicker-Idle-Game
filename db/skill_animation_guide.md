# 스킬 애니메이션 시스템 가이드

## 1. DB 기반 애니메이션 (권장)

### effect_animations 테이블에 애니메이션 등록

```sql
INSERT INTO effect_animations (
    name,           -- 애니메이션 이름 (예: 'chain_lightning', 'fireball', 'ice_blast')
    description,    -- 설명
    file_path,      -- 이미지 파일 경로 (예: 'effects/lightning.png')
    frame_count,    -- 총 프레임 수
    grid_cols,      -- 가로 프레임 수
    grid_rows,      -- 세로 프레임 수
    scale_width,    -- 게임 내 너비
    scale_height,   -- 게임 내 높이
    frame_speed,    -- 프레임 전환 속도 (초)
    is_active       -- 사용 여부
) VALUES (
    'chain_lightning',
    '연쇄 번개 효과',
    'effects/lightning_sprite.png',
    8,              -- 8프레임 애니메이션
    4,              -- 가로 4개
    2,              -- 세로 2줄
    128,            -- 너비 128px
    128,            -- 높이 128px
    0.05,           -- 0.05초마다 프레임 전환
    1               -- 활성화
);
```

### skills 테이블에서 사용

```sql
UPDATE skills
SET animation = 'chain_lightning'  -- effect_animations의 name
WHERE id = 'chain_lightning';
```

## 2. 스프라이트 시트 준비

### 파일 위치
- `images/effects/` 폴더에 PNG 파일 배치
- 예: `images/effects/lightning_sprite.png`

### 스프라이트 시트 형식
```
[Frame1][Frame2][Frame3][Frame4]
[Frame5][Frame6][Frame7][Frame8]
```

- 각 프레임이 동일한 크기로 그리드 형태로 배치
- grid_cols=4, grid_rows=2 이면 4x2 = 8프레임

## 3. visual_effect로 커스터마이징 (선택)

```sql
UPDATE skills
SET visual_effect = '{
    "scale": 1.5,      -- 크기 1.5배
    "offset_x": 20,    -- x축으로 20px 이동
    "offset_y": -30    -- y축으로 -30px 이동
}'
WHERE id = 'chain_lightning';
```

## 4. 하드코딩된 애니메이션 (기본)

### 사용 가능한 기본 타입
- `flash`: 화면 플래시
- `particles`: 파티클 효과
- `lightning`: 번개 효과 (프로시저럴)
- `shake`: 화면 흔들림

```sql
UPDATE skills
SET animation = 'lightning',
    visual_effect = '{
        "color": [255, 255, 100],
        "particles": 30
    }'
WHERE id = 'my_skill';
```

## 5. 애니메이션 테스트

1. DB에 애니메이션 등록
2. 스프라이트 시트 파일 배치
3. 스킬에 animation 설정
4. 게임 실행하여 스킬 사용 시 확인

## 6. 디버깅

- 콘솔에서 "DB 애니메이션 재생 실패" 메시지 확인
- 파일 경로 확인: `get_resource_path()` 함수 사용
- 프레임 수 확인: grid_cols × grid_rows >= frame_count

## 7. 예제 스프라이트 시트 사이트

- OpenGameArt.org
- itch.io
- Kenney.nl

## 8. 권장 설정

- **크기**: 64x64 ~ 128x128px
- **프레임 속도**: 0.05 ~ 0.1초
- **프레임 수**: 4 ~ 12프레임
- **파일 형식**: PNG (투명 배경)
