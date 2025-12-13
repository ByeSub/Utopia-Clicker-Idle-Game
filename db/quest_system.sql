-- 퀘스트 테이블
CREATE TABLE IF NOT EXISTS quests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    quest_name VARCHAR(100) NOT NULL,
    quest_type ENUM('daily', 'weekly', 'sub', 'main') NOT NULL,
    category VARCHAR(50),
    description TEXT,
    objective_type VARCHAR(50), -- 'kill_monster', 'collect_item', 'reach_level', 'earn_gold' 등
    objective_target VARCHAR(100), -- 몬스터 이름, 아이템 이름 등
    objective_count INT DEFAULT 1,
    reward_gold INT DEFAULT 0,
    reward_exp INT DEFAULT 0,
    reward_items JSON, -- [{"item_id": 1, "quantity": 2}]
    required_level INT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 유저 퀘스트 진행 상태 테이블
CREATE TABLE IF NOT EXISTS user_quests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    quest_id INT NOT NULL,
    status ENUM('available', 'in_progress', 'completed', 'abandoned') DEFAULT 'available',
    progress INT DEFAULT 0, -- 현재 진행도
    accepted_at TIMESTAMP NULL,
    completed_at TIMESTAMP NULL,
    reset_date DATE NULL, -- 일일/주간 퀘스트 리셋 기준 날짜
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (quest_id) REFERENCES quests(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 인덱스 추가
CREATE INDEX idx_user_quest_status ON user_quests(user_id, status);
CREATE INDEX idx_quest_type ON quests(quest_type);
CREATE INDEX idx_reset_date ON user_quests(reset_date);
