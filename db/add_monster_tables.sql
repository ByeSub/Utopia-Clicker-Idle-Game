-- 허수아비 레벨 구간 설정 테이블 (레벨별 능력치 계산 공식)
CREATE TABLE IF NOT EXISTS scarecrow_level_configs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    level_min INT NOT NULL,
    level_max INT NOT NULL,
    description VARCHAR(200),
    image_path VARCHAR(255) COMMENT '허수아비 이미지 경로',
    base_hp INT DEFAULT 10,
    hp_growth_rate FLOAT DEFAULT 1.5 COMMENT 'HP 성장률 (곱셈)',
    defense_per_level FLOAT DEFAULT 0.5 COMMENT '레벨당 방어력',
    has_element BOOLEAN DEFAULT FALSE COMMENT '속성 저항 여부 (Lv200+)',
    has_sp BOOLEAN DEFAULT FALSE COMMENT 'SP 시스템 여부 (Lv300+)',
    sp_max INT DEFAULT 0,
    attack_per_level FLOAT DEFAULT 0 COMMENT '레벨당 공격력 (Lv300+)',
    critical_per_level FLOAT DEFAULT 0 COMMENT '레벨당 치명타% (Lv300+)',
    evasion_per_level FLOAT DEFAULT 0 COMMENT '레벨당 회피% (Lv300+)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 특수 허수아비 타입 테이블
CREATE TABLE IF NOT EXISTS special_scarecrow_types (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    prefix VARCHAR(50) NOT NULL,
    ability_type VARCHAR(50) NOT NULL COMMENT 'evasion, escape, reflect, fear, blind, curse, freeze, poison, etc',
    ability_value FLOAT NOT NULL,
    spawn_chance FLOAT DEFAULT 0.1 COMMENT '출현 확률 (0.0~1.0)',
    min_level INT DEFAULT 1 COMMENT '출현 최소 레벨',
    description TEXT,
    icon_path VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 던전 몬스터 타입 테이블
CREATE TABLE IF NOT EXISTS dungeon_monster_types (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    base_hp INT NOT NULL,
    base_attack INT NOT NULL,
    base_defense INT DEFAULT 0,
    special_ability VARCHAR(50) COMMENT 'high_evasion, high_defense, curse, etc',
    ability_value FLOAT DEFAULT 0,
    rarity VARCHAR(20) DEFAULT 'common',
    image_path VARCHAR(255),
    gold_reward_min INT DEFAULT 100,
    gold_reward_max INT DEFAULT 500,
    exp_reward INT DEFAULT 50,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 레이드 보스 타입 테이블
CREATE TABLE IF NOT EXISTS raid_boss_types (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    tier INT DEFAULT 1 COMMENT '티어 (1~10)',
    base_hp BIGINT NOT NULL,
    base_attack INT NOT NULL,
    base_defense INT DEFAULT 0,
    special_abilities JSON COMMENT '특수 능력 목록',
    phase_count INT DEFAULT 1 COMMENT '페이즈 수',
    image_path VARCHAR(255),
    gold_reward INT DEFAULT 10000,
    diamond_reward INT DEFAULT 100,
    unique_drop_item VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 허수아비 레벨 구간 설정
INSERT INTO scarecrow_level_configs (level_min, level_max, description, image_path, base_hp, hp_growth_rate, defense_per_level, has_element, has_sp, sp_max, attack_per_level, critical_per_level, evasion_per_level) VALUES
(1, 199, 'Lv1~199: 기본 허수아비', 'images/scarecrow.png', 10, 1.5, 0.5, FALSE, FALSE, 0, 0, 0, 0),
(200, 299, 'Lv200~299: 속성 허수아비 (속성 저항 200%까지)', 'images/scarecrow_element.png', 10, 1.5, 0.5, TRUE, FALSE, 0, 0, 0, 0),
(300, 9999, 'Lv300+: SP 허수아비 (공격력, 치명타, 회피)', 'images/scarecrow_sp.png', 10, 1.5, 0.5, TRUE, TRUE, 10, 0.5, 0.1, 0.05);

-- 특수 허수아비 데이터 삽입
INSERT INTO special_scarecrow_types (name, prefix, ability_type, ability_value, spawn_chance, min_level, description, icon_path) VALUES
('회피형', '민첩한', 'evasion', 30.0, 0.15, 50, '높은 회피율을 가진 허수아비', 'images/scarecrow_evasion.png'),
('도주형', '겁쟁이', 'escape', 50.0, 0.10, 100, '도주할 확률이 있는 허수아비', 'images/scarecrow_escape.png'),
('반사형', '가시', 'reflect', 20.0, 0.08, 150, '공격을 일부 반사하는 허수아비', 'images/scarecrow_reflect.png'),
('공포형', '무서운', 'fear', 30.0, 0.12, 200, '플레이어를 공포에 빠뜨리는 허수아비', 'images/scarecrow_fear.png'),
('실명형', '눈부신', 'blind', 40.0, 0.10, 250, '플레이어를 실명시키는 허수아비', 'images/scarecrow_blind.png'),
('저주형', '저주받은', 'curse', 50.0, 0.08, 300, '저주를 거는 허수아비', 'images/scarecrow_curse.png'),
('빙결형', '얼음', 'freeze', 60.0, 0.07, 350, '플레이어를 얼리는 허수아비', 'images/scarecrow_freeze.png'),
('독성형', '독', 'poison', 70.0, 0.06, 400, '독 데미지를 주는 허수아비', 'images/scarecrow_poison.png'),
('암흑형', '어둠', 'blackout', 50.0, 0.08, 450, '화면을 어둡게 만드는 허수아비', 'images/scarecrow_blackout.png'),
('도발형', '도발하는', 'taunt', 60.0, 0.07, 500, '도발 메시지를 출력하는 허수아비', 'images/scarecrow_taunt.png'),
('강탈형', '도적', 'thief', 70.0, 0.06, 550, '골드를 훔치는 허수아비', 'images/scarecrow_thief.png');

-- 던전 몬스터 데이터 삽입
INSERT INTO dungeon_monster_types (name, description, base_hp, base_attack, base_defense, special_ability, ability_value, rarity, image_path, gold_reward_min, gold_reward_max, exp_reward) VALUES
('슬라임', '약한 던전 몬스터', 100, 5, 0, NULL, 0, 'common', 'images/monster_slime.png', 10, 50, 10),
('고블린', '작지만 교활한 몬스터', 150, 10, 5, NULL, 0, 'common', 'images/monster_goblin.png', 20, 80, 15),
('오크', '강력한 전사 몬스터', 300, 25, 15, NULL, 0, 'uncommon', 'images/monster_orc.png', 50, 150, 30),
('트롤', '재생력이 강한 몬스터', 500, 40, 25, 'high_defense', 30, 'rare', 'images/monster_troll.png', 100, 300, 50),
('와이번', '하늘을 나는 용족 몬스터', 800, 70, 40, 'high_evasion', 40, 'rare', 'images/monster_wyvern.png', 300, 600, 80),
('드래곤', '전설의 몬스터', 1500, 120, 60, 'curse', 50, 'legendary', 'images/monster_dragon.png', 500, 1000, 100),
('리치', '언데드 마법사', 1200, 100, 50, 'life_drain', 60, 'legendary', 'images/monster_lich.png', 600, 1200, 120);

-- 레이드 보스 데이터 삽입
INSERT INTO raid_boss_types (name, description, tier, base_hp, base_attack, base_defense, special_abilities, phase_count, image_path, gold_reward, diamond_reward, unique_drop_item) VALUES
('고블린 왕', '고블린들의 왕', 1, 10000, 50, 20, '["summon_minions", "berserk"]', 2, 'images/boss_goblin_king.png', 5000, 50, 'goblin_crown'),
('오크 군주', '오크 부족의 최강자', 2, 30000, 100, 50, '["war_cry", "charge", "bloodlust"]', 2, 'images/boss_orc_warlord.png', 10000, 100, 'orc_axe'),
('드래곤 로드', '고대 드래곤', 3, 50000, 150, 80, '["fire_breath", "flying", "rage"]', 3, 'images/boss_dragon_lord.png', 20000, 200, 'dragon_scale'),
('데몬 로드', '지옥의 군주', 4, 80000, 180, 100, '["hellfire", "corruption", "demon_summon"]', 3, 'images/boss_demon_lord.png', 35000, 350, 'demon_horn'),
('리치 왕', '언데드의 지배자', 5, 120000, 220, 120, '["death_aura", "summon_undead", "life_drain"]', 3, 'images/boss_lich_king.png', 50000, 500, 'lich_phylactery'),
('하이드라', '9개 머리의 괴수', 6, 200000, 300, 150, '["multi_head", "regeneration", "poison_breath"]', 4, 'images/boss_hydra.png', 80000, 700, 'hydra_fang'),
('타이탄', '고대의 거인', 7, 350000, 450, 250, '["earthquake", "stomp", "titan_rage"]', 4, 'images/boss_titan.png', 120000, 1000, 'titan_core'),
('피닉스', '불사조', 8, 500000, 600, 300, '["rebirth", "flame_aura", "solar_flare"]', 4, 'images/boss_phoenix.png', 200000, 1500, 'phoenix_feather'),
('크라켄', '심해의 지배자', 9, 800000, 800, 400, '["tentacle_attack", "whirlpool", "water_prison"]', 5, 'images/boss_kraken.png', 350000, 2500, 'kraken_eye'),
('세계 파괴자', '세계를 멸망시키는 존재', 10, 2000000, 1500, 800, '["world_destruction", "time_stop", "void", "chaos"]', 5, 'images/boss_world_destroyer.png', 1000000, 10000, 'world_heart');
