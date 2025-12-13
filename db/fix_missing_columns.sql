-- 누락된 컬럼 추가 SQL
-- 실행: mysql -u root -p clicker_game < db/fix_missing_columns.sql

USE clicker_game;

-- 1. chat_messages 테이블에 color 컬럼 추가 (이미 존재하면 스킵)
-- ALTER TABLE chat_messages 
-- ADD COLUMN color_r INT DEFAULT 255,
-- ADD COLUMN color_g INT DEFAULT 255,
-- ADD COLUMN color_b INT DEFAULT 255;

-- 2. player_stats 테이블에 용병 데이터 컬럼 추가 (이미 존재하면 스킵)
-- ALTER TABLE player_stats 
-- ADD COLUMN mercenary_data TEXT;

-- 3. player_stats 테이블에 첫구매 패키지 컬럼 추가 (이미 존재하면 스킵)
-- ALTER TABLE player_stats 
-- ADD COLUMN first_purchase_pack_purchased TINYINT(1) DEFAULT 0;

-- 4. player_stats 테이블에 출석 데이터 컬럼 추가 (이미 존재하면 스킵)
-- ALTER TABLE player_stats 
-- ADD COLUMN last_attendance_date DATE,
-- ADD COLUMN attendance_count INT DEFAULT 0;

-- 5. player_stats 테이블에 보유 스킬 컬럼 추가 (이미 존재하면 스킵)
-- ALTER TABLE player_stats 
-- ADD COLUMN owned_skills TEXT;

-- 6. player_stats 테이블에 정복자 HP 컬럼 추가 (이미 존재하면 스킵)
-- ALTER TABLE player_stats 
-- ADD COLUMN conqueror_hp INT DEFAULT 0,
-- ADD COLUMN conqueror_mp INT DEFAULT 0,
-- ADD COLUMN conqueror_strength INT DEFAULT 0,
-- ADD COLUMN conqueror_thievery INT DEFAULT 0,
-- ADD COLUMN conqueror_experience INT DEFAULT 0,
-- ADD COLUMN conqueror_regeneration INT DEFAULT 0,
-- ADD COLUMN conqueror_luck INT DEFAULT 0,
-- ADD COLUMN conqueror_credit INT DEFAULT 0,
-- ADD COLUMN conqueror_critical INT DEFAULT 0,
-- ADD COLUMN conqueror_greed INT DEFAULT 0;

-- 7. player_achievements 테이블 생성 (없으면)
CREATE TABLE IF NOT EXISTS player_achievements (
    user_id INT NOT NULL,
    achievement_id VARCHAR(50) NOT NULL,
    progress INT DEFAULT 0,
    completed TINYINT(1) DEFAULT 0,
    completed_at TIMESTAMP NULL,
    PRIMARY KEY (user_id, achievement_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 8. player_titles 테이블 생성 (없으면)
CREATE TABLE IF NOT EXISTS player_titles (
    user_id INT NOT NULL,
    title_id VARCHAR(50) NOT NULL,
    unlocked TINYINT(1) DEFAULT 0,
    unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active TINYINT(1) DEFAULT 0,
    PRIMARY KEY (user_id, title_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 9. quests 테이블에 goal_count 컬럼 추가 (이미 존재하면 스킵)
-- ALTER TABLE quests 
-- ADD COLUMN goal_count INT DEFAULT 1;

-- 기존 퀘스트에 goal_count 업데이트 (NULL인 경우)
-- UPDATE quests SET goal_count = 1 WHERE goal_count IS NULL;

-- 10. quests 테이블에 level 컬럼 추가 (이미 존재하면 스킵)
-- ALTER TABLE quests 
-- ADD COLUMN level INT DEFAULT 1;

-- 11. achievements 테이블에 completed 컬럼 추가 (player_achievements와 별개)
-- CREATE TABLE IF NOT EXISTS achievements (
--     id VARCHAR(50) PRIMARY KEY,
--     name VARCHAR(100),
--     description TEXT,
--     goal_count INT DEFAULT 1,
--     completed TINYINT(1) DEFAULT 0
-- );

-- 12. player_stats 테이블에 저항 컬럼 추가 (이미 존재하면 스킵)
-- ALTER TABLE player_stats 
-- ADD COLUMN conqueror_resistance INT DEFAULT 0,
-- ADD COLUMN conqueror_penetration INT DEFAULT 0;

-- 13. player_stats 테이블에 빌드 선택 컬럼 추가
ALTER TABLE player_stats 
ADD COLUMN build_selection VARCHAR(100);

SELECT '✅ 누락된 컬럼 추가 완료!' AS result;
