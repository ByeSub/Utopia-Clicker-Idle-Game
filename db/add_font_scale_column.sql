-- 폰트 크기 설정 컬럼 추가
ALTER TABLE player_stats 
ADD COLUMN font_scale DECIMAL(3,2) DEFAULT 1.00 COMMENT '폰트 크기 배율 (0.85=작게, 1.00=보통, 1.15=크게)';
