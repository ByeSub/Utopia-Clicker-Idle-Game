-- 서버 버전 관리 테이블
CREATE TABLE IF NOT EXISTS server_version (
    id INT AUTO_INCREMENT PRIMARY KEY,
    version VARCHAR(20) NOT NULL COMMENT '서버 버전 (예: 1.1.78)',
    min_client_version VARCHAR(20) NOT NULL COMMENT '최소 클라이언트 버전',
    force_update BOOLEAN DEFAULT TRUE COMMENT '강제 업데이트 여부',
    update_message TEXT COMMENT '업데이트 메시지',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 초기 버전 데이터 삽입
INSERT INTO server_version (version, min_client_version, force_update, update_message) 
VALUES ('1.1.78', '1.1.78', TRUE, '최신 업데이트를 적용하세요.')
ON DUPLICATE KEY UPDATE version = VALUES(version);
