-- game_settings 테이블 생성 (설정 키-값 저장)
CREATE TABLE IF NOT EXISTS game_settings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    setting_key VARCHAR(100) NOT NULL UNIQUE COMMENT '설정 키',
    setting_value TEXT NOT NULL COMMENT '설정 값',
    value_type VARCHAR(20) DEFAULT 'string' COMMENT '값 타입 (string, int, float, bool, json)',
    category VARCHAR(50) DEFAULT 'general' COMMENT '카테고리',
    description TEXT DEFAULT NULL COMMENT '설명',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 인덱스 추가
CREATE INDEX idx_category ON game_settings(category);
CREATE INDEX idx_updated ON game_settings(updated_at);
