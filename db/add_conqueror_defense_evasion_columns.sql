-- 정복자 방어도 및 회피 포인트 컬럼 추가
-- 레벨 1000 이상: 방어도 (1포인트당 10 방어)
-- 레벨 1500 이상: 회피 (1포인트당 0.5% 회피)

ALTER TABLE player_stats
ADD COLUMN conqueror_defense INT DEFAULT 0 COMMENT '정복자 방어도 포인트 (레벨 1000+, 최대 100)',
ADD COLUMN conqueror_evasion INT DEFAULT 0 COMMENT '정복자 회피 포인트 (레벨 1500+, 최대 40)';
