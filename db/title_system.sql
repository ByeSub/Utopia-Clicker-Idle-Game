-- 칭호 시스템 테이블 생성

-- titles 테이블 (칭호 정의)
CREATE TABLE IF NOT EXISTS titles (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    icon VARCHAR(100),
    color VARCHAR(20),
    stat_bonus JSON,
    unlock_condition TEXT,
    rarity VARCHAR(20) DEFAULT 'common',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- user_titles 테이블 (사용자가 소유한 칭호)
CREATE TABLE IF NOT EXISTS user_titles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title_id VARCHAR(50) NOT NULL,
    unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (title_id) REFERENCES titles(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_title (user_id, title_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 기본 칭호 데이터 삽입
INSERT INTO titles (id, name, description, icon, color, stat_bonus, rarity) VALUES
('newbie', '초보자', '게임을 시작한 모험가', '🆕', '#AAAAAA', '{"hp": 10}', 'common'),
('warrior', '전사', '전투에 능한 자', '⚔️', '#FF5555', '{"attack": 5, "defense": 5}', 'uncommon'),
('mage', '마법사', '마법의 힘을 다루는 자', '🔮', '#5555FF', '{"magic_power": 10}', 'uncommon'),
('thief', '도적', '은밀함의 대가', '🗡️', '#555555', '{"critical": 10, "evasion": 5}', 'uncommon'),
('merchant', '상인', '거래의 달인', '💰', '#FFD700', '{"gold_bonus": 10}', 'rare'),
('hunter', '사냥꾼', '야생의 추적자', '🏹', '#00AA00', '{"attack": 8, "critical": 5}', 'rare'),
('legendary_hero', '전설의 영웅', '전설로 남은 영웅', '👑', '#FF00FF', '{"attack": 20, "defense": 20, "hp": 100}', 'legendary')
ON DUPLICATE KEY UPDATE name=VALUES(name);
