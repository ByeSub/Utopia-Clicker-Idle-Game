-- 일일 퀘스트 데이터
INSERT INTO quests (quest_name, quest_type, category, description, objective_type, objective_target, objective_count, reward_gold, reward_exp, required_level) VALUES
('허수아비 처치 I', 'daily', '사냥', '허수아비 10마리를 처치하세요', 'kill_monster', 'scarecrow', 10, 1000, 500, 1),
('허수아비 처치 II', 'daily', '사냥', '허수아비 25마리를 처치하세요', 'kill_monster', 'scarecrow', 25, 2500, 1200, 5),
('허수아비 처치 III', 'daily', '사냥', '허수아비 50마리를 처치하세요', 'kill_monster', 'scarecrow', 50, 5000, 2500, 10),
('허수아비 처치 IV', 'daily', '사냥', '허수아비 100마리를 처치하세요', 'kill_monster', 'scarecrow', 100, 10000, 5000, 15),
('골드 수집 I', 'daily', '수집', '골드 5000을 획득하세요', 'earn_gold', 'gold', 5000, 2000, 1000, 1),
('골드 수집 II', 'daily', '수집', '골드 10000을 획득하세요', 'earn_gold', 'gold', 10000, 4000, 2000, 10),
('골드 수집 III', 'daily', '수집', '골드 50000을 획득하세요', 'earn_gold', 'gold', 50000, 15000, 7500, 15),
('특수 허수아비 사냥', 'daily', '전투', '특수 허수아비 5마리를 처치하세요', 'kill_special', 'special_scarecrow', 5, 8000, 4000, 20);

-- 주간 퀘스트 데이터
INSERT INTO quests (quest_name, quest_type, category, description, objective_type, objective_target, objective_count, reward_gold, reward_exp, required_level) VALUES
('주간 허수아비 대학살', 'weekly', '사냥', '허수아비 500마리를 처치하세요', 'kill_monster', 'scarecrow', 500, 50000, 30000, 1),
('주간 골드 수집가', 'weekly', '수집', '골드 100000을 획득하세요', 'earn_gold', 'gold', 100000, 50000, 25000, 10),
('주간 허수아비 정복', 'weekly', '사냥', '허수아비 1000마리를 처치하세요', 'kill_monster', 'scarecrow', 1000, 150000, 75000, 15),
('주간 특수 사냥꾼', 'weekly', '사냥', '특수 허수아비 20마리를 처치하세요', 'kill_special', 'special_scarecrow', 20, 100000, 50000, 15),
('주간 부자되기', 'weekly', '수집', '골드 500000을 획득하세요', 'earn_gold', 'gold', 500000, 200000, 100000, 25);

-- 서브 퀘스트 데이터
INSERT INTO quests (quest_name, quest_type, category, description, objective_type, objective_target, objective_count, reward_gold, reward_exp, required_level) VALUES
('모험의 시작', 'sub', '튜토리얼', '첫 번째 허수아비를 처치하세요', 'kill_monster', 'scarecrow', 1, 500, 200, 1),
('초보 사냥꾼', 'sub', '사냥', '허수아비 100마리를 처치하세요', 'kill_monster', 'scarecrow', 100, 10000, 5000, 1),
('골드 모으기 초급', 'sub', '수집', '골드 10000을 모으세요', 'earn_gold', 'gold', 10000, 5000, 2500, 1),
('허수아비 학살자', 'sub', '사냥', '허수아비 500마리를 처치하세요', 'kill_monster', 'scarecrow', 500, 50000, 25000, 10),
('부의 축적', 'sub', '수집', '골드 100000을 모으세요', 'earn_gold', 'gold', 100000, 40000, 20000, 5),
('골드 마스터', 'sub', '수집', '골드 500000을 모으세요', 'earn_gold', 'gold', 500000, 150000, 75000, 15),
('허수아비 마스터', 'sub', '사냥', '허수아비 1000마리를 처치하세요', 'kill_monster', 'scarecrow', 1000, 150000, 75000, 20);

-- 메인 퀘스트 데이터
INSERT INTO quests (quest_name, quest_type, category, description, objective_type, objective_target, objective_count, reward_gold, reward_exp, required_level) VALUES
('허수아비 헌터', 'main', '스토리', '허수아비 3000마리를 처치하세요', 'kill_monster', 'scarecrow', 3000, 500000, 250000, 1),
('부의 시작', 'main', '스토리', '골드 100000을 모으세요', 'earn_gold', 'gold', 100000, 100000, 50000, 1),
('골드 백만장자', 'main', '스토리', '골드 1000000을 모으세요', 'earn_gold', 'gold', 1000000, 500000, 300000, 15),
('허수아비 전설', 'main', '스토리', '허수아비 10000마리를 처치하세요', 'kill_monster', 'scarecrow', 10000, 2000000, 1000000, 30),
('억만장자', 'main', '스토리', '골드 10000000을 모으세요', 'earn_gold', 'gold', 10000000, 5000000, 2500000, 30);
