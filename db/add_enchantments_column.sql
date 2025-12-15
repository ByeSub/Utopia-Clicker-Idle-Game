-- 장비 마법부여 시스템 추가
-- player_equipment 테이블에 enchantments 컬럼 추가

ALTER TABLE player_equipment 
ADD COLUMN enchantments JSON DEFAULT NULL 
COMMENT '마법부여 정보 (JSON 형식: {"strength": 2.5, "critical": 1.3})';
