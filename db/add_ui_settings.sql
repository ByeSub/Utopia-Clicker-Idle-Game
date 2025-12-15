-- UI 설정 관련 컬럼 추가
-- player_stats 테이블에 설정 컬럼들 추가

-- 그래픽 품질 설정 (0: 낮음, 1: 중간, 2: 높음, 3: 최고)
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'graphics_quality'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN graphics_quality TINYINT(1) DEFAULT 2 COMMENT ''그래픽 품질 (0: 낮음, 1: 중간, 2: 높음, 3: 최고)''',
    'SELECT ''graphics_quality 컬럼이 이미 존재합니다.'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 프레임 레이트 설정 (30, 60, 120, 144)
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'frame_rate'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN frame_rate INT DEFAULT 60 COMMENT ''프레임 레이트 (30, 60, 120, 144)''',
    'SELECT ''frame_rate 컬럼이 이미 존재합니다.'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 알림 설정 (활성화/비활성화)
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'notifications_enabled'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN notifications_enabled TINYINT(1) DEFAULT 1 COMMENT ''알림 활성화 여부''',
    'SELECT ''notifications_enabled 컬럼이 이미 존재합니다.'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 파티클 효과 활성화 여부
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'enable_particles'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN enable_particles TINYINT(1) DEFAULT 1 COMMENT ''파티클 효과 활성화''',
    'SELECT ''enable_particles 컬럼이 이미 존재합니다.'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 화면 흔들림 효과 활성화 여부
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'enable_screen_shake'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN enable_screen_shake TINYINT(1) DEFAULT 1 COMMENT ''화면 흔들림 효과 활성화''',
    'SELECT ''enable_screen_shake 컬럼이 이미 존재합니다.'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 데미지 텍스트 표시 여부
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'show_damage_text'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN show_damage_text TINYINT(1) DEFAULT 1 COMMENT ''데미지 텍스트 표시''',
    'SELECT ''show_damage_text 컬럼이 이미 존재합니다.'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 플로팅 메시지 표시 여부
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'show_floating_messages'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN show_floating_messages TINYINT(1) DEFAULT 1 COMMENT ''플로팅 메시지 표시''',
    'SELECT ''show_floating_messages 컬럼이 이미 존재합니다.'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 충격파 효과 활성화 여부
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'enable_impact_waves'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN enable_impact_waves TINYINT(1) DEFAULT 1 COMMENT ''충격파 효과 활성화''',
    'SELECT ''enable_impact_waves 컬럼이 이미 존재합니다.'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- UI 업데이트 간격 (프레임)
SET @column_exists = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = 'clicker_game' 
    AND TABLE_NAME = 'player_stats' 
    AND COLUMN_NAME = 'ui_update_interval'
);

SET @sql = IF(@column_exists = 0,
    'ALTER TABLE player_stats ADD COLUMN ui_update_interval INT DEFAULT 2 COMMENT ''UI 업데이트 간격 (프레임)''',
    'SELECT ''ui_update_interval 컬럼이 이미 존재합니다.'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;
