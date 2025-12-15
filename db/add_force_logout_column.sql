-- 강제 로그아웃 기능 추가
-- users 테이블에 force_logout 컬럼 추가

ALTER TABLE users 
ADD COLUMN force_logout TINYINT(1) DEFAULT 0 
COMMENT '강제 로그아웃 플래그 (1=강제종료 대기중)';
