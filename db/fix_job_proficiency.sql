-- 직업별 숙련도 시스템 테이블 생성 (수정된 버전)
-- 기존 테이블이 있다면 삭제 후 재생성

DROP TABLE IF EXISTS job_proficiency;

CREATE TABLE job_proficiency (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    job_id VARCHAR(50) NOT NULL COMMENT '직업 키 (talent, charm, wisdom 등)',
    exp INT DEFAULT 0 COMMENT '현재 경험치',
    level INT DEFAULT 1 COMMENT '숙련도 레벨',
    total_exp INT DEFAULT 0 COMMENT '누적 경험치',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_job (user_id, job_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_job_id (job_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
