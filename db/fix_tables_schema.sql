-- 테이블 스키마 최종 수정 SQL
-- 실행: mysql -u root -p clicker_game < db/fix_tables_schema.sql

USE clicker_game;

-- 1. player_achievements에 PRIMARY KEY 추가 (이미 있으면 스킵)
-- ALTER TABLE player_achievements 
-- ADD PRIMARY KEY (user_id, achievement_id);

-- 2. player_titles 테이블 재생성 (컬럼명 변경이 복잡함)
-- 기존 백업 테이블 삭제 (있으면)
DROP TABLE IF EXISTS player_titles_backup;

-- 기존 데이터 백업
CREATE TABLE player_titles_backup AS SELECT * FROM player_titles;

-- 테이블 삭제
DROP TABLE player_titles;

-- 올바른 스키마로 재생성
CREATE TABLE player_titles (
    user_id INT NOT NULL,
    title_id VARCHAR(50) NOT NULL,
    unlocked TINYINT(1) DEFAULT 0,
    unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active TINYINT(1) DEFAULT 0,
    PRIMARY KEY (user_id, title_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 데이터 복구 (user_id로 복사)
INSERT INTO player_titles (user_id, title_id, unlocked, unlocked_at, is_active)
SELECT user_id, title_id, unlocked, unlocked_at, is_active 
FROM player_titles_backup;

-- 백업 테이블 삭제
DROP TABLE player_titles_backup;

-- 3. player_stats 테이블에 누락된 컬럼 추가
ALTER TABLE player_stats 
ADD COLUMN available_conqueror_points INT DEFAULT 0,
ADD COLUMN total_conqueror_points_earned INT DEFAULT 0;

SELECT '✅ 테이블 스키마 수정 완료!' AS result;
