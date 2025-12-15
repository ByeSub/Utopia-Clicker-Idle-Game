-- player_stats 테이블에 오디오 설정 컬럼 추가
-- 주의: bgm_enabled, sfx_enabled, bgm_volume, sfx_volume은 이미 존재하므로 아래는 새로운 컬럼만 추가합니다.
-- 이미 컬럼이 존재하면 에러가 발생하니, 해당 라인은 주석처리하거나 삭제하세요.

-- 새로운 오디오 설정 (세분화된 효과음)
ALTER TABLE player_stats 
ADD COLUMN attack_sfx_volume DECIMAL(3,2) DEFAULT 0.60 COMMENT '공격 효과음 볼륨 (0.0 ~ 1.0)';

ALTER TABLE player_stats 
ADD COLUMN attack_sfx_enabled TINYINT(1) DEFAULT 1 COMMENT '공격 효과음 활성화 여부';

ALTER TABLE player_stats 
ADD COLUMN mercenary_sfx_volume DECIMAL(3,2) DEFAULT 0.60 COMMENT '용병 효과음 볼륨 (0.0 ~ 1.0)';

ALTER TABLE player_stats 
ADD COLUMN mercenary_sfx_enabled TINYINT(1) DEFAULT 1 COMMENT '용병 효과음 활성화 여부';

ALTER TABLE player_stats 
ADD COLUMN skill_sfx_volume DECIMAL(3,2) DEFAULT 0.60 COMMENT '스킬 효과음 볼륨 (0.0 ~ 1.0)';

ALTER TABLE player_stats 
ADD COLUMN skill_sfx_enabled TINYINT(1) DEFAULT 1 COMMENT '스킬 효과음 활성화 여부';
