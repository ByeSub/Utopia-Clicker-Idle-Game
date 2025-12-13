-- 설정 시스템 컬럼 추가
ALTER TABLE player_stats 
ADD COLUMN fps_limit INT DEFAULT 60 COMMENT 'FPS 제한 (60/120/144/240)',
ADD COLUMN effect_quality TINYINT DEFAULT 2 COMMENT '효과 품질 (0=끄기, 1=하, 2=중, 3=상, 4=최상)',
ADD COLUMN screen_brightness DECIMAL(3,2) DEFAULT 1.00 COMMENT '화면 밝기 (0.5~1.5)',
ADD COLUMN show_notifications BOOLEAN DEFAULT TRUE COMMENT '알림 표시',
ADD COLUMN show_damage_numbers BOOLEAN DEFAULT TRUE COMMENT '데미지 숫자 표시';
