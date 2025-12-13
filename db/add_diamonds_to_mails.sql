-- mails 테이블에 다이아 컬럼 추가
ALTER TABLE mails ADD COLUMN diamonds INT DEFAULT 0 COMMENT '다이아 수량' AFTER gold;
