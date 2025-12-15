-- 캐릭터 시스템 추가

-- 캐릭터 테이블 생성
CREATE TABLE IF NOT EXISTS characters (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    character_name VARCHAR(50) NOT NULL,
    character_slot TINYINT NOT NULL DEFAULT 1 COMMENT '캐릭터 슬롯 (1~3)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_played TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_slot (user_id, character_slot),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- player_stats 테이블에 character_id 컬럼 추가 (존재하지 않는 경우에만)
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'character_id'
);

SET @add_column_query = IF(
    @column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN character_id INT DEFAULT NULL AFTER user_id',
    'SELECT "Column character_id already exists"'
);

PREPARE stmt FROM @add_column_query;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 기존 외래 키 제약 조건 찾아서 삭제 (존재하는 경우)
SET @fk_user_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'user_id' 
    AND REFERENCED_TABLE_NAME = 'users'
);

SET @constraint_name = (
    SELECT CONSTRAINT_NAME 
    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'user_id' 
    AND REFERENCED_TABLE_NAME = 'users'
    LIMIT 1
);

SET @drop_fk_query = IF(
    @fk_user_exists > 0 AND @constraint_name IS NOT NULL,
    CONCAT('ALTER TABLE player_stats DROP FOREIGN KEY ', @constraint_name),
    'SELECT "No foreign key to drop"'
);

PREPARE stmt FROM @drop_fk_query;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- user_id UNIQUE 제약 조건 제거 (존재하는 경우)
SET @unique_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.STATISTICS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND INDEX_NAME = 'user_id'
);

SET @drop_unique_query = IF(
    @unique_exists > 0,
    'ALTER TABLE player_stats DROP INDEX user_id',
    'SELECT "Index user_id does not exist"'
);

PREPARE stmt FROM @drop_unique_query;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 외래 키 다시 추가 (존재하지 않는 경우에만)
SET @fk_user_new_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND CONSTRAINT_NAME = 'fk_player_stats_user'
);

SET @add_fk_user_query = IF(
    @fk_user_new_exists = 0,
    'ALTER TABLE player_stats ADD CONSTRAINT fk_player_stats_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE',
    'SELECT "Foreign key fk_player_stats_user already exists"'
);

PREPARE stmt FROM @add_fk_user_query;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @fk_character_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND CONSTRAINT_NAME = 'fk_player_stats_character'
);

SET @add_fk_character_query = IF(
    @fk_character_exists = 0,
    'ALTER TABLE player_stats ADD CONSTRAINT fk_player_stats_character FOREIGN KEY (character_id) REFERENCES characters(id) ON DELETE CASCADE',
    'SELECT "Foreign key fk_player_stats_character already exists"'
);

PREPARE stmt FROM @add_fk_character_query;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- character_id를 UNIQUE로 설정 (존재하지 않는 경우에만)
SET @uk_character_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.STATISTICS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND INDEX_NAME = 'uk_character_id'
);

SET @add_uk_query = IF(
    @uk_character_exists = 0,
    'ALTER TABLE player_stats ADD UNIQUE KEY uk_character_id (character_id)',
    'SELECT "Unique key uk_character_id already exists"'
);

PREPARE stmt FROM @add_uk_query;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 기존 데이터 마이그레이션: 기존 플레이어들에게 기본 캐릭터 생성
INSERT INTO characters (user_id, character_name, character_slot)
SELECT 
    ps.user_id, 
    CONCAT(u.nickname, '의 캐릭터'),
    1
FROM player_stats ps
INNER JOIN users u ON ps.user_id = u.id
WHERE NOT EXISTS (
    SELECT 1 FROM characters c WHERE c.user_id = ps.user_id
);

-- 기존 player_stats에 character_id 매핑
UPDATE player_stats ps
INNER JOIN characters c ON ps.user_id = c.user_id AND c.character_slot = 1
SET ps.character_id = c.id
WHERE ps.character_id IS NULL;

-- 인덱스 추가 (존재하지 않는 경우에만)
SET @idx1_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.STATISTICS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'characters' 
    AND INDEX_NAME = 'idx_characters_user_id'
);

SET @add_idx1_query = IF(
    @idx1_exists = 0,
    'CREATE INDEX idx_characters_user_id ON characters(user_id)',
    'SELECT "Index idx_characters_user_id already exists"'
);

PREPARE stmt FROM @add_idx1_query;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @idx2_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.STATISTICS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND INDEX_NAME = 'idx_player_stats_character_id'
);

SET @add_idx2_query = IF(
    @idx2_exists = 0,
    'CREATE INDEX idx_player_stats_character_id ON player_stats(character_id)',
    'SELECT "Index idx_player_stats_character_id already exists"'
);

PREPARE stmt FROM @add_idx2_query;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;
