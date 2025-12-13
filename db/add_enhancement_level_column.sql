-- 장비 강화 레벨 컬럼 추가
ALTER TABLE player_equipment 
ADD COLUMN enhancement_level INT DEFAULT 0 COMMENT '장비 강화 레벨';
