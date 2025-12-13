-- 정복자 포인트 시스템 컬럼 추가 (누락된 컬럼들)

ALTER TABLE player_stats 
ADD COLUMN IF NOT EXISTS conqueror_hp INT DEFAULT 0 COMMENT '정복자 체력 포인트 (최대 100, 1당 +10 HP)',
ADD COLUMN IF NOT EXISTS conqueror_mp INT DEFAULT 0 COMMENT '정복자 마력 포인트 (최대 200, 1당 +5 MP)',
ADD COLUMN IF NOT EXISTS conqueror_regeneration INT DEFAULT 0 COMMENT '정복자 재생 포인트 (최대 10, 1당 +10 재생)',
ADD COLUMN IF NOT EXISTS conqueror_luck INT DEFAULT 0 COMMENT '정복자 행운 포인트 (최대 10, 1당 +1%)',
ADD COLUMN IF NOT EXISTS conqueror_credit INT DEFAULT 0 COMMENT '정복자 신용 포인트 (최대 10, 1당 +1%)',
ADD COLUMN IF NOT EXISTS conqueror_critical INT DEFAULT 0 COMMENT '정복자 치명 포인트 (최대 10, 1당 +1%)',
ADD COLUMN IF NOT EXISTS conqueror_greed INT DEFAULT 0 COMMENT '정복자 인색 포인트 (최대 10, 1당 +1%)',
ADD COLUMN IF NOT EXISTS available_conqueror_points INT DEFAULT 0 COMMENT '사용 가능한 정복자 포인트',
ADD COLUMN IF NOT EXISTS total_conqueror_points_earned INT DEFAULT 0 COMMENT '총 획득한 정복자 포인트';
