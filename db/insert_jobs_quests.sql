-- 퀘스트 데이터 삽입
-- 직업은 빌드 시스템(능력치 조합)으로 자동 결정됨

USE clicker_game;

-- ========================================
-- 퀘스트 데이터
-- ========================================

INSERT INTO quests (id, name, description, quest_type, goal_type, goal_count,
                    reward_gold, reward_diamond, reward_exp, min_level, display_order) VALUES

-- 일일 퀘스트
('daily_hunt_10', '일일 사냥', '허수아비 10마리를 처치하세요', 'daily', 'defeat_scarecrow', 10,
 5000, 5, 100, 1, 1),

('daily_box_5', '일일 상자 개봉', '상자를 5개 개봉하세요', 'daily', 'open_box', 5,
 10000, 10, 200, 1, 2),

('daily_gold_50k', '일일 골드 획득', '골드를 50,000 이상 획득하세요', 'daily', 'collect_gold', 50000,
 20000, 20, 300, 10, 3),

-- 주간 퀘스트
('weekly_hunt_100', '주간 사냥', '허수아비 100마리를 처치하세요', 'weekly', 'defeat_scarecrow', 100,
 50000, 50, 1000, 1, 4),

('weekly_special_10', '주간 특수 사냥', '특수 허수아비 10마리를 처치하세요', 'weekly', 'defeat_special_scarecrow', 10,
 100000, 100, 2000, 20, 5),

-- 메인 퀘스트
('main_reach_level_50', '중급자의 길', '레벨 50에 도달하세요', 'main', 'reach_level', 50,
 50000, 100, 2000, 1, 7),

('main_unlock_all_slots', '완전무장', '모든 장비 슬롯을 채우세요', 'main', 'equip_all_slots', 13,
 100000, 200, 5000, 30, 8);
