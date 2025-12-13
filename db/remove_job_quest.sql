-- 직업 선택 퀘스트 삭제
-- 빌드 시스템(능력치 조합)으로 직업이 자동 결정되므로 불필요

USE clicker_game;

-- main_first_job 퀘스트 삭제
DELETE FROM quests WHERE id = 'main_first_job';

-- 해당 퀘스트를 진행 중이거나 완료한 유저 데이터 삭제
DELETE FROM user_quests WHERE quest_id = 'main_first_job';

SELECT '직업 선택 퀘스트가 삭제되었습니다.' AS result;
