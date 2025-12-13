-- player_stats 테이블에 설정 컬럼 추가

ALTER TABLE player_stats 
ADD COLUMN bgm_enabled BOOLEAN DEFAULT TRUE COMMENT '배경음 활성화 여부' AFTER total_conqueror_points_earned;

ALTER TABLE player_stats 
ADD COLUMN sfx_enabled BOOLEAN DEFAULT TRUE COMMENT '효과음 활성화 여부' AFTER bgm_enabled;

ALTER TABLE player_stats 
ADD COLUMN bgm_volume DECIMAL(3,2) DEFAULT 0.30 COMMENT '배경음 볼륨 (0.0 ~ 1.0)' AFTER sfx_enabled;

ALTER TABLE player_stats 
ADD COLUMN sfx_volume DECIMAL(3,2) DEFAULT 0.50 COMMENT '효과음 볼륨 (0.0 ~ 1.0)' AFTER bgm_volume;
