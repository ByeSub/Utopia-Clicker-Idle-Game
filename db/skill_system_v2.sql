-- 스킬 시스템 V2: 데이터 기반 스킬 시스템
-- 모든 스킬 로직을 DB에 저장하고 코드는 해석만 수행

-- 기존 skills 테이블 확장
-- 주의: 이미 컬럼이 존재하면 오류가 발생합니다. 
-- 처음 실행 시에만 사용하거나, 이미 실행했다면 이 부분을 주석 처리하세요.

-- 기존 컬럼들이 이미 존재하므로 모두 주석 처리
-- ALTER TABLE skills ADD COLUMN trigger_type VARCHAR(50) DEFAULT 'passive' COMMENT '발동 방식: passive, on_click, on_kill, on_hit, periodic, manual';
-- ALTER TABLE skills ADD COLUMN trigger_condition JSON DEFAULT NULL COMMENT '발동 조건: {type: "probability", value: 0.05} 또는 {type: "counter", value: 10}';
-- ALTER TABLE skills ADD COLUMN effect_type VARCHAR(50) DEFAULT NULL COMMENT '효과 타입: damage, heal, buff, debuff, stat_boost, gold_bonus';
-- ALTER TABLE skills ADD COLUMN effect_target VARCHAR(50) DEFAULT 'self' COMMENT '대상: self, enemy, all_enemies, scarecrow';
-- ALTER TABLE skills ADD COLUMN effect_value JSON DEFAULT NULL COMMENT '효과 값: {damage: 100, type: "percent"} 또는 {stat: "strength", value: 10, duration: 5}';
-- ALTER TABLE skills ADD COLUMN cooldown FLOAT DEFAULT 0 COMMENT '쿨타임 (초)';
-- ALTER TABLE skills ADD COLUMN mana_cost INT DEFAULT 0 COMMENT '마나 소모량';
-- ALTER TABLE skills ADD COLUMN animation VARCHAR(50) DEFAULT NULL COMMENT '애니메이션: flash, particles, shake, lightning';
-- ALTER TABLE skills ADD COLUMN sound VARCHAR(50) DEFAULT NULL COMMENT '사운드 효과';
-- ALTER TABLE skills ADD COLUMN visual_effect JSON DEFAULT NULL COMMENT '시각 효과 설정: {color: [255,100,100], size: 20, duration: 1.0}';
-- ALTER TABLE skills ADD COLUMN is_shop_item TINYINT(1) DEFAULT 0 COMMENT '상점 판매 여부';
-- ALTER TABLE skills ADD COLUMN shop_price_type VARCHAR(20) DEFAULT 'gold' COMMENT '가격 타입: gold, diamond, both';
-- ALTER TABLE skills ADD COLUMN shop_gold_price INT DEFAULT 0 COMMENT '골드 가격';
-- ALTER TABLE skills ADD COLUMN shop_diamond_price INT DEFAULT 0 COMMENT '다이아 가격';
-- ALTER TABLE skills ADD COLUMN max_level INT DEFAULT 1 COMMENT '최대 레벨 (업그레이드 가능)';
-- ALTER TABLE skills ADD COLUMN level_scaling JSON DEFAULT NULL COMMENT '레벨당 증가량: {damage: 10, cooldown: -0.5}';
-- ALTER TABLE skills ADD COLUMN required_level INT DEFAULT 1 COMMENT '구매 필요 레벨';
-- ALTER TABLE skills ADD COLUMN required_job VARCHAR(50) DEFAULT NULL COMMENT '구매 필요 직업 (NULL이면 제한 없음)';
-- ALTER TABLE skills ADD COLUMN category VARCHAR(50) DEFAULT 'general' COMMENT '스킬 카테고리: attack, defense, utility, passive';

-- 스킬 효과 템플릿 테이블 (재사용 가능한 효과 정의)
CREATE TABLE IF NOT EXISTS skill_effect_templates (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    effect_script JSON NOT NULL COMMENT '효과 스크립트: {actions: [{type: "damage", formula: "player_attack * 2"}, {type: "heal", formula: "damage * 0.1"}]}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 스킬 데이터 예시 삽입 (이미 존재하므로 주석 처리)
-- INSERT INTO skill_effect_templates (id, name, description, effect_script) VALUES
-- ('critical_damage', '치명타 데미지', '치명타 발동 시 3배 데미지', 
--  '{"actions": [{"type": "multiply_damage", "value": 3}]}'),
-- 
-- ('life_drain', '생명력 흡수', '데미지의 5% 체력 회복',
--  '{"actions": [{"type": "heal", "formula": "damage * 0.05", "stat": "hp"}]}'),
-- 
-- ('gold_rush', '골드 러시', '5% 확률로 골드 2배',
--  '{"actions": [{"type": "gold_multiply", "value": 2}], "condition": {"type": "probability", "value": 0.05}}'),
-- 
-- ('stat_boost', '능력치 증가', '일정 시간 능력치 증가',
--  '{"actions": [{"type": "buff", "stat": "strength", "value": 10, "duration": 5}]}'),
-- 
-- ('area_damage', '범위 공격', '모든 적에게 데미지',
--  '{"actions": [{"type": "damage", "target": "all_enemies", "formula": "player_attack * 0.5"}]}'),
-- 
-- ('mana_regen', '마나 재생', '마나 회복',
--  '{"actions": [{"type": "heal", "stat": "mp", "formula": "player_max_mp * 0.1"}]}'),
-- 
-- ('counter_attack', '반격', '10타마다 강력한 공격',
--  '{"actions": [{"type": "damage", "formula": "player_attack * 2"}], "condition": {"type": "counter", "value": 10}}'),
-- 
-- ('instant_kill', '즉사 공격', '확률적 즉사',
--  '{"actions": [{"type": "damage", "formula": "enemy_max_hp * 0.1"}], "condition": {"type": "probability", "value": 0.05}}'),
-- 
-- ('shield', '보호막', '데미지 흡수',
--  '{"actions": [{"type": "shield", "value": 100, "duration": 10}]}'),
-- 
-- ('burn', '화상', '지속 피해',
--  '{"actions": [{"type": "dot", "damage": 10, "duration": 5, "interval": 1}]}');

-- 실제 스킬 데이터 업데이트 (기존 스킬을 V2 형식으로 변환)
UPDATE skills SET
    trigger_type = 'on_click',
    trigger_condition = '{"type": "always"}',
    effect_type = 'damage',
    effect_target = 'scarecrow',
    effect_value = '{"multiply": 3}',
    animation = 'lightning',
    visual_effect = '{"color": [255, 215, 0], "particles": 30}'
WHERE id = 'critical_boost';

-- 새로운 스킬 추가 예시 (상점 판매 옵션 포함)
-- 아이콘 파일은 images/icons/ 폴더에 skill_{id}.png 형식으로 배치
INSERT INTO skills (
    id, name, description, price, skill_type, category, icon,
    trigger_type, trigger_condition, effect_type, effect_target, effect_value,
    cooldown, mana_cost, animation,
    is_shop_item, shop_price_type, shop_gold_price, shop_diamond_price,
    max_level, level_scaling, required_level, required_job
) VALUES
-- 공격 스킬
('fireball', '화염구', '강력한 화염구를 발사합니다', 5000, 'active', 'attack', 'images/icons/skill_fireball.png',
 'manual', '{"type": "always"}', 'damage', 'scarecrow', '{"formula": "player_attack * 3", "element": "fire"}',
 5.0, 20, 'particles',
 1, 'gold', 5000, 0,
 5, '{"damage_multiply": 0.2, "mana_cost": -2}', 10, NULL),

('chain_lightning', '연쇄 번개', '3마리의 적에게 번개 공격', 50, 'active', 'attack', 'images/icons/skill_lightning.png',
 'manual', '{"type": "always"}', 'damage', 'all_enemies', '{"formula": "player_attack * 1.5", "count": 3}',
 8.0, 30, 'lightning',
 1, 'diamond', 0, 50,
 3, '{"damage_multiply": 0.15, "target_count": 1}', 25, NULL),

('berserk', '광폭화', '10초간 공격력 50% 증가', 10000, 'active', 'attack', 'images/icons/skill_berserk.png',
 'manual', '{"type": "always"}', 'buff', 'self', '{"stat": "strength", "value": 50, "duration": 10}',
 30.0, 15, 'flash',
 1, 'gold', 10000, 0,
 5, '{"value": 10, "duration": 2}', 15, '야만전사'),

-- 회복 스킬
('healing_wave', '치유의 물결', '체력과 마나를 회복합니다', 3000, 'active', 'defense', 'images/icons/skill_heal.png',
 'manual', '{"type": "always"}', 'heal', 'self', '{"hp_percent": 30, "mp_percent": 20}',
 10.0, 0, 'flash',
 1, 'gold', 3000, 0,
 5, '{"hp_percent": 5, "mp_percent": 3}', 5, NULL),

('regeneration_aura', '재생 오라', '10초간 초당 최대 체력의 3% 회복', 8000, 'active', 'defense', 'images/icons/skill_regen.png',
 'manual', '{"type": "always"}', 'heal_over_time', 'self', '{"hp_percent_per_sec": 3, "duration": 10}',
 60.0, 40, 'flash',
 1, 'both', 8000, 30,
 3, '{"hp_percent_per_sec": 1, "duration": 2}', 20, '성직자'),

-- 패시브 스킬
('lucky_strike', '행운의 일격', '10% 확률로 골드 5배 획득', 8000, 'passive', 'utility', 'images/icons/skill_luck.png',
 'on_kill', '{"type": "probability", "value": 0.1}', 'gold_bonus', 'self', '{"multiply": 5}',
 0, 0, NULL,
 1, 'gold', 8000, 0,
 5, '{"multiply": 0.5}', 15, NULL),

('critical_master', '치명의 달인', '치명타 확률 +10%, 치명타 배율 +0.5배', 100, 'passive', 'attack', 'images/icons/skill_critical.png',
 'passive', '{"type": "always"}', 'stat_boost', 'self', '{"critical": 10, "critical_damage": 0.5}',
 0, 0, NULL,
 1, 'diamond', 0, 100,
 3, '{"critical": 2, "critical_damage": 0.1}', 30, NULL),

('thief_god', '도적의 신', '클릭 시 골드 획득량 +50', 12000, 'passive', 'utility', 'images/icons/skill_thief.png',
 'on_click', '{"type": "always"}', 'gold_bonus', 'self', '{"flat_bonus": 50}',
 0, 0, NULL,
 1, 'gold', 12000, 0,
 10, '{"flat_bonus": 10}', 10, NULL),

-- 유틸리티 스킬
('time_warp', '시간 왜곡', '5초간 모든 쿨타임 50% 감소', 150, 'active', 'utility', 'images/icons/skill_time.png',
 'manual', '{"type": "always"}', 'buff', 'self', '{"cooldown_reduction": 50, "duration": 5}',
 120.0, 50, 'flash',
 1, 'diamond', 0, 150,
 1, NULL, 50, NULL),

('gold_magnet', '골드 자석', '30초간 골드 획득량 2배', 15000, 'active', 'utility', 'images/icons/skill_gold.png',
 'manual', '{"type": "always"}', 'buff', 'self', '{"gold_multiply": 2, "duration": 30}',
 180.0, 30, NULL,
 1, 'both', 15000, 50,
 3, '{"duration": 10}', 25, NULL);

-- 스킬 쿨다운 추적 테이블
CREATE TABLE IF NOT EXISTS player_skill_cooldowns (
    user_id INT NOT NULL,
    skill_id VARCHAR(100) NOT NULL,
    last_used_at TIMESTAMP NOT NULL,
    cooldown_remaining FLOAT DEFAULT 0,
    PRIMARY KEY (user_id, skill_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
);

-- 스킬 카운터 추적 테이블 (counter 조건용)
CREATE TABLE IF NOT EXISTS player_skill_counters (
    user_id INT NOT NULL,
    skill_id VARCHAR(100) NOT NULL,
    counter_value INT DEFAULT 0,
    PRIMARY KEY (user_id, skill_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
);

-- 활성 버프/디버프 추적
CREATE TABLE IF NOT EXISTS player_active_effects (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    skill_id VARCHAR(100) NOT NULL,
    effect_type VARCHAR(50) NOT NULL,
    stat_name VARCHAR(50),
    value FLOAT NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
