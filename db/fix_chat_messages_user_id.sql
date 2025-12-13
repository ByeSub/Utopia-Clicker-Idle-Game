-- chat_messages 테이블의 user_id를 NULL 허용으로 변경
-- 시스템 메시지는 user_id가 NULL이 될 수 있음

USE clicker_game;

-- 기존 외래 키 제약 조건 삭제
ALTER TABLE chat_messages DROP FOREIGN KEY IF EXISTS chat_messages_ibfk_1;

-- user_id 컬럼을 NULL 허용으로 변경
ALTER TABLE chat_messages 
MODIFY COLUMN user_id INT NULL;

-- 외래 키 제약 조건 재생성 (NULL 허용)
ALTER TABLE chat_messages 
ADD CONSTRAINT chat_messages_ibfk_1 
FOREIGN KEY (user_id) REFERENCES users(id) 
ON DELETE CASCADE;

-- 기존 user_id=0인 데이터가 있다면 NULL로 변경
UPDATE chat_messages SET user_id = NULL WHERE user_id = 0;
