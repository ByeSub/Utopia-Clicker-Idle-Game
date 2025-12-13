-- 포션 자동 사용 임계값 설정 컬럼 추가

-- player_stats 테이블에 포션 자동 사용 임계값 컬럼 추가 (기본값 0.3 = 30%)
ALTER TABLE player_stats 
ADD COLUMN potion_auto_use_threshold DECIMAL(3, 2) DEFAULT 0.30 
COMMENT '포션 자동 사용 임계값 (0.1~0.9)';
