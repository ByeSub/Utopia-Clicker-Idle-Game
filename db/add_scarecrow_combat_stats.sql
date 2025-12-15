-- 허수아비 전투 능력치 컬럼 추가 (레벨 300 이상)
ALTER TABLE player_stats
ADD COLUMN scarecrow_sp FLOAT DEFAULT 0 COMMENT '허수아비 SP (스킬 포인트)',
ADD COLUMN scarecrow_max_sp FLOAT DEFAULT 10 COMMENT '허수아비 최대 SP',
ADD COLUMN scarecrow_attack INT DEFAULT 0 COMMENT '허수아비 공격력',
ADD COLUMN scarecrow_critical FLOAT DEFAULT 0 COMMENT '허수아비 치명타 확률 (%)',
ADD COLUMN scarecrow_evasion FLOAT DEFAULT 0 COMMENT '허수아비 회피 확률 (%)',
ADD COLUMN scarecrow_hit_counter INT DEFAULT 0 COMMENT '허수아비 타격 카운터 (10회마다 반격)';
