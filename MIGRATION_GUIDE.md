# 게임 데이터 모듈화 및 DB 마이그레이션 가이드

## 개요
하드코딩된 게임 상수 및 설정값을 데이터베이스로 이전하여 유지보수성과 확장성을 향상시켰습니다.

## 변경 사항

### 1. 새로운 파일들

#### `core/game_data.py`
- **GameDataLoader 클래스**: DB에서 게임 데이터를 로드하고 캐싱
- 직업, 직업 조합, 패시브 스킬, 조롱 메시지, 게임 설정 로드
- 싱글톤 패턴으로 구현
- DB 로드 실패 시 폴백(fallback) 기본값 제공

#### `db/game_constants.sql`
- 게임 상수 테이블 스키마
  - `build_types`: 빌드 타입 정보 (재주, 매력, 지혜 등)
  - `build_combinations`: 빌드 조합 매핑 (결과는 character_job에 저장)
  - `job_passive_skills`: 직업별 패시브 스킬 (character_job 기반)
  - `taunt_messages`: 조롱 메시지
  - `game_settings`: Key-Value 형식의 게임 설정

#### `db/migrate_game_constants.py`
- DB 마이그레이션 스크립트
- 테이블 생성 및 초기 데이터 삽입
- 롤백 기능 포함

### 2. 수정된 파일

#### `game_screen.py`
변경 전 (하드코딩):
```python
self.bgm_volume = 0.3
self.target_fps = 120
self.available_jobs = {'talent': '재주', 'charm': '매력', ...}
self.taunt_messages = ["할만한 수준이네요 ㅎㅎ", ...]
```

변경 후 (DB 로드):
```python
from core.game_data import initialize_game_data

self.game_data = initialize_game_data(db)
self.bgm_volume = self.game_data.get_setting('bgm_volume', 0.3)
self.target_fps = self.game_data.get_setting('target_fps', 120)
self.available_jobs = self.game_data.get_available_jobs()
self.taunt_messages = self.game_data.get_taunt_messages()
```

## 마이그레이션 방법

### 단계 1: DB 백업 (권장)
```powershell
# MySQL 백업
mysqldump -u root -p clicker_game > backup_before_migration.sql
```

### 단계 2: 마이그레이션 실행
```powershell
cd d:\프로젝트\유토피아\db
python migrate_game_constants.py
```

출력 예시:
```
============================================================
게임 상수 DB 마이그레이션 시작
============================================================
✅ 테이블 생성: build_types
✅ 테이블 생성: build_combinations
✅ 데이터 삽입: build_types
✅ 데이터 삽입: build_combinations
...
```

### 단계 3: 마이그레이션 확인
스크립트가 자동으로 데이터 확인을 수행합니다:
```
📊 데이터 확인:
------------------------------------------------------------
  빌드 타입: 10개
  빌드 조합: 20개
  패시브 스킬: 10개
  조롱 메시지: 20개
  게임 설정: 24개
------------------------------------------------------------
```

### 단계 4: 게임 실행 및 테스트
```powershell
cd d:\프로젝트\유토피아
python main.py
```

## 롤백 방법

문제가 발생한 경우 마이그레이션 롤백:
```powershell
python migrate_game_constants.py --rollback
```

## 장점

### 1. 유지보수성 향상
- 코드 수정 없이 DB에서 직접 값 변경 가능
- 설정값 변경 시 재빌드 불필요

### 2. 확장성
- 새로운 직업, 스킬 추가가 용이
- 다국어 지원 준비 완료 (메시지 테이블)

### 3. 동적 업데이트
- 게임 실행 중 설정값 변경 가능 (reload_data() 호출)
- A/B 테스트 가능

### 4. 관리 편의성
- 관리자 페이지에서 설정 관리 가능
- 통계 및 분석 용이

## DB에서 설정 변경 예시

### FPS 변경
```sql
UPDATE game_settings 
SET setting_value = '144' 
WHERE setting_key = 'target_fps';
```

### 새로운 조롱 메시지 추가
```sql
INSERT INTO taunt_messages (message, weight) 
VALUES ('새로운 조롱 메시지!', 1);
```

### 빌드 타입 잠금 해제
```sql
UPDATE build_types 
SET is_locked = FALSE 
WHERE build_key = 'courage';
```

### 패시브 스킬 밸런스 조정
```sql
UPDATE job_passive_skills 
SET effect_value = '{"damage_multiplier": 1.3}' 
WHERE job_name = '마녀';
```

## 성능 고려사항

### 캐싱
- GameDataLoader는 초기화 시 모든 데이터를 메모리에 캐싱
- 게임 실행 중 DB 쿼리 없이 캐시에서 데이터 로드
- 필요시 `reload_data()` 메서드로 재로드

### 폴백 메커니즘
- DB 로드 실패 시 기본값 사용
- 게임 중단 없이 안전하게 동작

## 향후 개선 사항

1. **설정 UI 추가**: 게임 내에서 설정값 변경 가능
2. **핫 리로드**: 게임 재시작 없이 설정 업데이트
3. **버전 관리**: 설정값 변경 이력 추적
4. **다국어 지원**: 메시지 테이블에 언어 컬럼 추가

## 문제 해결

### 마이그레이션 실패
```powershell
# 테이블이 이미 존재하는 경우
python migrate_game_constants.py --rollback
python migrate_game_constants.py
```

### 게임 시작 오류
1. DB 연결 확인: `database.py` 설정 확인
2. 테이블 확인: MySQL에서 테이블 존재 확인
3. 로그 확인: 콘솔 출력에서 오류 메시지 확인

### 데이터 불일치
```sql
-- 기본값으로 재설정
DELETE FROM game_settings;
DELETE FROM taunt_messages;
-- 그 후 마이그레이션 재실행
```

## 추가 리소스

- `core/game_data.py`: 데이터 로더 구현
- `db/game_constants.sql`: 전체 스키마 및 초기 데이터
- `db/migrate_game_constants.py`: 마이그레이션 스크립트
