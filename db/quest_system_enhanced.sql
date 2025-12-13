-- 퀘스트 시스템 DB 연동 강화
-- 버전 1.1.14에서 개선됨

-- 1. 퀘스트 테이블 컬럼 추가 (안전한 방법)
DELIMITER $$
CREATE PROCEDURE IF NOT EXISTS add_quest_columns()
BEGIN
    -- quest_category 컬럼 추가
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        AND TABLE_NAME = 'quests'
        AND COLUMN_NAME = 'quest_category'
    ) THEN
        ALTER TABLE quests ADD COLUMN quest_category ENUM('main', 'side', 'daily', 'weekly', 'hidden') DEFAULT 'side' COMMENT '퀘스트 카테고리';
    END IF;
    
    -- prerequisite_quest_id 컬럼 추가
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        AND TABLE_NAME = 'quests'
        AND COLUMN_NAME = 'prerequisite_quest_id'
    ) THEN
        ALTER TABLE quests ADD COLUMN prerequisite_quest_id INT DEFAULT NULL COMMENT '선행 퀘스트 ID';
    END IF;
    
    -- reward_items 컬럼 추가
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        AND TABLE_NAME = 'quests'
        AND COLUMN_NAME = 'reward_items'
    ) THEN
        ALTER TABLE quests ADD COLUMN reward_items JSON COMMENT '보상 아이템 (JSON)';
    END IF;
    
    -- quest_icon 컬럼 추가
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        AND TABLE_NAME = 'quests'
        AND COLUMN_NAME = 'quest_icon'
    ) THEN
        ALTER TABLE quests ADD COLUMN quest_icon VARCHAR(255) COMMENT '퀘스트 아이콘 경로';
    END IF;
    
    -- 인덱스 추가 (이미 존재하면 에러 무시)
    SET @index_exists = 0;
    SELECT COUNT(1) INTO @index_exists
    FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'quests'
    AND INDEX_NAME = 'idx_category';
    
    IF @index_exists = 0 THEN
        ALTER TABLE quests ADD INDEX idx_category (quest_category);
    END IF;
    
    SET @index_exists = 0;
    SELECT COUNT(1) INTO @index_exists
    FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'quests'
    AND INDEX_NAME = 'idx_prerequisite';
    
    IF @index_exists = 0 THEN
        ALTER TABLE quests ADD INDEX idx_prerequisite (prerequisite_quest_id);
    END IF;
END$$
DELIMITER ;

CALL add_quest_columns();
DROP PROCEDURE IF EXISTS add_quest_columns;

-- 2. user_quests 테이블 생성 (먼저 생성)
-- quest_id 타입을 quests 테이블의 id 타입과 일치시킴 (VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci)
CREATE TABLE IF NOT EXISTS user_quests (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    quest_id VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
    status ENUM('accepted', 'in_progress', 'completed', 'failed') DEFAULT 'in_progress' COMMENT '퀘스트 상태',
    progress INT DEFAULT 0 COMMENT '현재 진행도',
    accepted_at TIMESTAMP NULL COMMENT '수락 시간',
    completed_at TIMESTAMP NULL COMMENT '완료 시간',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (quest_id) REFERENCES quests(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_quest (user_id, quest_id),
    INDEX idx_user (user_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2-1. 유저 퀘스트 테이블 컬럼 추가 (안전한 방법)
DELIMITER $$
CREATE PROCEDURE IF NOT EXISTS add_user_quest_columns()
BEGIN
    -- progress_data 컬럼 추가
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        AND TABLE_NAME = 'user_quests'
        AND COLUMN_NAME = 'progress_data'
    ) THEN
        ALTER TABLE user_quests ADD COLUMN progress_data JSON COMMENT '상세 진행 데이터 (JSON)';
    END IF;
    
    -- failed_count 컬럼 추가
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        AND TABLE_NAME = 'user_quests'
        AND COLUMN_NAME = 'failed_count'
    ) THEN
        ALTER TABLE user_quests ADD COLUMN failed_count INT DEFAULT 0 COMMENT '실패 횟수';
    END IF;
    
    -- retry_available 컬럼 추가
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        AND TABLE_NAME = 'user_quests'
        AND COLUMN_NAME = 'retry_available'
    ) THEN
        ALTER TABLE user_quests ADD COLUMN retry_available BOOLEAN DEFAULT TRUE COMMENT '재시도 가능 여부';
    END IF;
    
    -- 인덱스 추가
    SET @index_exists = 0;
    SELECT COUNT(1) INTO @index_exists
    FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME = 'user_quests'
    AND INDEX_NAME = 'idx_status_user';
    
    IF @index_exists = 0 THEN
        ALTER TABLE user_quests ADD INDEX idx_status_user (status, user_id);
    END IF;
END$$
DELIMITER ;

CALL add_user_quest_columns();
DROP PROCEDURE IF EXISTS add_user_quest_columns;

-- 3. 퀘스트 진행 로그 테이블 (새로 생성)
CREATE TABLE IF NOT EXISTS quest_progress_log (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    quest_id VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
    action_type ENUM('accept', 'progress', 'complete', 'fail', 'abandon') NOT NULL,
    progress_before INT DEFAULT 0,
    progress_after INT DEFAULT 0,
    log_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (quest_id) REFERENCES quests(id) ON DELETE CASCADE,
    INDEX idx_user_quest (user_id, quest_id),
    INDEX idx_action_type (action_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. 퀘스트 보상 지급 프로시저
DELIMITER $$
CREATE PROCEDURE IF NOT EXISTS grant_quest_reward(
    IN p_user_id INT,
    IN p_quest_id VARCHAR(100)
)
BEGIN
    DECLARE quest_gold INT;
    DECLARE quest_exp INT;
    DECLARE quest_items JSON;
    DECLARE user_level INT;
    
    -- 퀘스트 보상 정보 가져오기
    SELECT reward_gold, reward_exp, reward_items, required_level
    INTO quest_gold, quest_exp, quest_items, user_level
    FROM quests
    WHERE id = p_quest_id;
    
    -- 골드 지급
    IF quest_gold > 0 THEN
        UPDATE users 
        SET gold = gold + quest_gold 
        WHERE id = p_user_id;
    END IF;
    
    -- 경험치 지급 (레벨업 체크는 애플리케이션에서 처리)
    IF quest_exp > 0 THEN
        UPDATE users 
        SET total_clicks = total_clicks + quest_exp 
        WHERE id = p_user_id;
    END IF;
    
    -- 퀘스트 완료 상태 업데이트
    UPDATE user_quests
    SET status = 'completed',
        completed_at = NOW()
    WHERE user_id = p_user_id AND quest_id = p_quest_id;
    
    -- 로그 기록
    INSERT INTO quest_progress_log (user_id, quest_id, action_type, log_message)
    VALUES (p_user_id, p_quest_id, 'complete', CONCAT('보상 지급: ', quest_gold, ' 골드, ', quest_exp, ' 경험치'));
    
END$$
DELIMITER ;

-- 5. 퀘스트 진행도 업데이트 프로시저
DELIMITER $$
CREATE PROCEDURE IF NOT EXISTS update_quest_progress(
    IN p_user_id INT,
    IN p_quest_id VARCHAR(100),
    IN p_progress_increment INT
)
BEGIN
    DECLARE current_progress INT;
    DECLARE goal_count INT;
    DECLARE new_progress INT;
    
    -- 현재 진행도와 목표치 가져오기
    SELECT uq.progress, q.goal_count
    INTO current_progress, goal_count
    FROM user_quests uq
    JOIN quests q ON uq.quest_id = q.id
    WHERE uq.user_id = p_user_id AND uq.quest_id = p_quest_id;
    
    -- 진행도 증가
    SET new_progress = LEAST(current_progress + p_progress_increment, goal_count);
    
    -- 업데이트
    UPDATE user_quests
    SET progress = new_progress
    WHERE user_id = p_user_id AND quest_id = p_quest_id;
    
    -- 로그 기록
    INSERT INTO quest_progress_log (user_id, quest_id, action_type, progress_before, progress_after, log_message)
    VALUES (p_user_id, p_quest_id, 'progress', current_progress, new_progress, CONCAT('+', p_progress_increment, ' 진행'));
    
    -- 완료 체크
    IF new_progress >= goal_count THEN
        CALL grant_quest_reward(p_user_id, p_quest_id);
    END IF;
    
END$$
DELIMITER ;

-- 6. 퀘스트 수락 프로시저
DELIMITER $$
CREATE PROCEDURE IF NOT EXISTS accept_quest(
    IN p_user_id INT,
    IN p_quest_id VARCHAR(100)
)
BEGIN
    DECLARE user_level INT;
    DECLARE required_level INT;
    DECLARE prerequisite_id VARCHAR(100);
    DECLARE prerequisite_completed BOOLEAN;
    
    -- 유저 레벨 확인
    SELECT scarecrow_level INTO user_level FROM users WHERE id = p_user_id;
    
    -- 퀘스트 요구 레벨 및 선행 퀘스트 확인
    SELECT q.required_level, q.prerequisite_quest_id
    INTO required_level, prerequisite_id
    FROM quests q
    WHERE q.id = p_quest_id;
    
    -- 레벨 체크
    IF user_level < required_level THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = '레벨이 부족합니다';
    END IF;
    
    -- 선행 퀘스트 완료 체크
    IF prerequisite_id IS NOT NULL THEN
        SELECT EXISTS(
            SELECT 1 FROM user_quests 
            WHERE user_id = p_user_id 
            AND quest_id = prerequisite_id 
            AND status = 'completed'
        ) INTO prerequisite_completed;
        
        IF NOT prerequisite_completed THEN
            SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = '선행 퀘스트를 완료해야 합니다';
        END IF;
    END IF;
    
    -- 퀘스트 수락
    INSERT INTO user_quests (user_id, quest_id, status, progress, accepted_at)
    VALUES (p_user_id, p_quest_id, 'in_progress', 0, NOW())
    ON DUPLICATE KEY UPDATE 
        status = 'in_progress',
        accepted_at = NOW(),
        progress = 0;
    
    -- 로그 기록
    INSERT INTO quest_progress_log (user_id, quest_id, action_type, log_message)
    VALUES (p_user_id, p_quest_id, 'accept', '퀘스트 수락');
    
END$$
DELIMITER ;

-- 7. 샘플 퀘스트 데이터 추가 (기존 데이터 보강)
INSERT INTO quests (id, name, description, quest_type, goal_type, goal_count, reward_gold, reward_exp, min_level, quest_category) VALUES
('quest_beginner_1', '초보자의 첫걸음', '허수아비를 10번 클릭하세요', 'click', 'click', 10, 100, 50, 1, 'main'),
('quest_beginner_2', '수련의 시작', '허수아비를 100번 클릭하세요', 'click', 'click', 100, 500, 200, 5, 'main'),
('quest_dungeon_1', '하수구 탐험', '하수구 던전에서 썩은쥐를 처치하세요', 'kill_monster', 'kill', 10, 5000, 2000, 100, 'side'),
('quest_daily_1', '일일 훈련', '오늘 허수아비를 50번 클릭하세요', 'click', 'click', 50, 1000, 500, 10, 'daily'),
('quest_collect_1', '장비 수집가', '장비를 5개 획득하세요', 'collect_item', 'collect', 5, 3000, 1000, 20, 'side'),
('quest_gold_1', '골드 수집가', '골드 10000을 모으세요', 'collect_gold', 'gold', 10000, 5000, 2000, 30, 'side'),
('quest_level_1', '레벨업 도전', '레벨 50에 도달하세요', 'reach_level', 'level', 50, 10000, 5000, 1, 'main'),
('quest_box_1', '상자 개봉', '상자를 20개 개봉하세요', 'open_box', 'open', 20, 2000, 1000, 15, 'side')
ON DUPLICATE KEY UPDATE name=name;

-- 8. 유저별 진행 중인 퀘스트 조회 뷰
CREATE OR REPLACE VIEW user_active_quests AS
SELECT 
    uq.user_id,
    q.id AS quest_id,
    q.name AS quest_name,
    q.description,
    q.quest_type,
    q.quest_category,
    q.min_level,
    q.goal_count,
    q.reward_gold,
    q.reward_exp,
    q.reward_items,
    uq.status,
    uq.progress,
    uq.accepted_at,
    uq.completed_at,
    CONCAT(uq.progress, '/', q.goal_count) AS progress_display,
    ROUND((uq.progress / q.goal_count) * 100, 2) AS progress_percent
FROM user_quests uq
JOIN quests q ON uq.quest_id = q.id
WHERE uq.status IN ('in_progress', 'accepted')
ORDER BY q.quest_category, q.min_level;
