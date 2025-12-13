-- 사용자 칭호 테이블 생성
CREATE TABLE IF NOT EXISTS user_titles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title_id VARCHAR(100) NOT NULL,
    is_active TINYINT(1) DEFAULT 0,
    obtained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (title_id) REFERENCES titles(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_title (user_id, title_id),
    INDEX idx_user_active (user_id, is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 사용자당 하나의 활성 칭호만 허용하는 트리거 (선택사항)
DELIMITER //
CREATE TRIGGER before_user_title_activate
BEFORE UPDATE ON user_titles
FOR EACH ROW
BEGIN
    IF NEW.is_active = 1 AND OLD.is_active = 0 THEN
        UPDATE user_titles 
        SET is_active = 0 
        WHERE user_id = NEW.user_id AND title_id != NEW.title_id;
    END IF;
END//
DELIMITER ;
