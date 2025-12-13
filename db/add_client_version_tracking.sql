-- users 테이블에 클라이언트 버전 추적 컬럼 추가

ALTER TABLE users 
ADD COLUMN client_version VARCHAR(20) DEFAULT NULL COMMENT '마지막 로그인 클라이언트 버전';

ALTER TABLE users 
ADD COLUMN last_client_login TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '마지막 클라이언트 로그인 시각';
