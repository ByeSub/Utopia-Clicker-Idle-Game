-- player_equipment 테이블에 set_key 컬럼 추가
ALTER TABLE player_equipment 
ADD COLUMN set_key VARCHAR(50) NULL COMMENT '세트 아이템 키 (NULL = 일반 아이템)' AFTER greed;

-- 인덱스 추가 (세트 효과 계산 최적화)
ALTER TABLE player_equipment 
ADD INDEX idx_set_key (set_key);
