-- 우편 시스템 테이블
CREATE TABLE IF NOT EXISTS mails (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sender_id INT NOT NULL COMMENT '발신자 ID (0=시스템)',
    recipient_id INT NOT NULL COMMENT '수신자 ID',
    subject VARCHAR(100) NOT NULL COMMENT '제목',
    content TEXT COMMENT '내용',
    gold INT DEFAULT 0 COMMENT '첨부 골드',
    items JSON COMMENT '첨부 아이템 목록 [{"item_id": 1, "quantity": 1}, ...]',
    is_read BOOLEAN DEFAULT FALSE COMMENT '읽음 여부',
    received BOOLEAN DEFAULT FALSE COMMENT '첨부물 수령 여부',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '발송 시간',
    expires_at TIMESTAMP NULL COMMENT '만료 시간 (NULL=무제한)',
    deleted BOOLEAN DEFAULT FALSE COMMENT '삭제 여부',
    INDEX idx_recipient (recipient_id, deleted, created_at),
    INDEX idx_sender (sender_id),
    FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='우편 시스템';
