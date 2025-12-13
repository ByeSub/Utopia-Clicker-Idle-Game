CREATE TABLE IF NOT EXISTS equipment_rarities (
    id INT PRIMARY KEY AUTO_INCREMENT,
    rarity_key VARCHAR(50) UNIQUE NOT NULL COMMENT '등급 키 (common, uncommon, rare, epic, legendary, artifact, mythic)',
    rarity_name VARCHAR(50) NOT NULL COMMENT '등급 이름 (언커먼, 커먼, 레어, 에픽, 레전드, 아티펙트, 미스틱)',
    color_r INT NOT NULL COMMENT 'RGB 색상 - R',
    color_g INT NOT NULL COMMENT 'RGB 색상 - G',
    color_b INT NOT NULL COMMENT 'RGB 색상 - B',
    drop_weight INT DEFAULT 1 COMMENT '드롭 가중치',
    min_stat_multiplier DECIMAL(3,2) DEFAULT 1.0 COMMENT '최소 스탯 배율',
    max_stat_multiplier DECIMAL(3,2) DEFAULT 1.0 COMMENT '최대 스탯 배율',
    display_order INT DEFAULT 0 COMMENT '표시 순서',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) COMMENT='장비 등급 정의 (색상, 드롭률, 스탯 배율)';

-- 2. 장비 접두사/접미사 테이블 (랜덤 이름 생성용)
CREATE TABLE IF NOT EXISTS equipment_name_affixes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    affix_type ENUM('prefix', 'suffix') NOT NULL COMMENT '접두사/접미사 구분',
    affix_text VARCHAR(50) NOT NULL COMMENT '접두사/접미사 텍스트',
    rarity_key VARCHAR(50) COMMENT '특정 등급 전용 (NULL=모든 등급)',
    slot_name VARCHAR(50) COMMENT '특정 슬롯 전용 (NULL=모든 슬롯)',
    weight INT DEFAULT 1 COMMENT '선택 가중치'
) COMMENT='랜덤 장비 이름 생성용 접두사/접미사';

-- 3. 세트 아이템 정의 테이블
CREATE TABLE IF NOT EXISTS equipment_sets (
    id INT PRIMARY KEY AUTO_INCREMENT,
    set_key VARCHAR(50) UNIQUE NOT NULL COMMENT '세트 키 (warrior_set, mage_set 등)',
    set_name VARCHAR(100) NOT NULL COMMENT '세트 이름 (전사의 용맹, 마법사의 지혜 등)',
    set_description TEXT COMMENT '세트 설명',
    min_rarity_key VARCHAR(50) DEFAULT 'common' COMMENT '최소 등급',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) COMMENT='세트 아이템 정의';

-- 4. 세트 효과 테이블 (n개 착용 시 효과)
CREATE TABLE IF NOT EXISTS equipment_set_bonuses (
    id INT PRIMARY KEY AUTO_INCREMENT,
    set_key VARCHAR(50) NOT NULL COMMENT '세트 키',
    pieces_required INT NOT NULL COMMENT '필요 착용 개수 (2, 3, 4, 5)',
    bonus_description TEXT NOT NULL COMMENT '효과 설명',
    stat_bonuses JSON COMMENT '스탯 보너스 {"strength": 50, "critical": 10}',
    special_effect VARCHAR(100) COMMENT '특수 효과 키 (코드에서 처리)',
    FOREIGN KEY (set_key) REFERENCES equipment_sets(set_key) ON DELETE CASCADE
) COMMENT='세트 효과 (n개 착용 시 보너스)';

-- 5. 세트 아이템 목록 테이블
CREATE TABLE IF NOT EXISTS equipment_set_items (
    id INT PRIMARY KEY AUTO_INCREMENT,
    set_key VARCHAR(50) NOT NULL COMMENT '세트 키',
    slot_name VARCHAR(50) NOT NULL COMMENT '슬롯',
    item_name VARCHAR(100) NOT NULL COMMENT '아이템 이름',
    base_stats JSON NOT NULL COMMENT '기본 스탯 {"strength": 20, "thievery": 15}',
    FOREIGN KEY (set_key) REFERENCES equipment_sets(set_key) ON DELETE CASCADE
) COMMENT='세트별 아이템 목록';

-- 6. 장비 베이스 스탯 템플릿 (슬롯별 기본 스탯 범위)
CREATE TABLE IF NOT EXISTS equipment_stat_templates (
    id INT PRIMARY KEY AUTO_INCREMENT,
    slot_name VARCHAR(50) NOT NULL COMMENT '슬롯',
    stat_name VARCHAR(50) NOT NULL COMMENT '스탯 이름 (strength, thievery 등)',
    min_value INT NOT NULL COMMENT '최소값',
    max_value INT NOT NULL COMMENT '최대값',
    weight INT DEFAULT 1 COMMENT '등장 가중치',
    UNIQUE KEY unique_slot_stat (slot_name, stat_name)
) COMMENT='슬롯별 랜덤 스탯 범위 정의';

-- 데이터 삽입

-- 등급 데이터
INSERT INTO equipment_rarities (rarity_key, rarity_name, color_r, color_g, color_b, drop_weight, min_stat_multiplier, max_stat_multiplier, display_order) VALUES
('uncommon', '언커먼', 100, 200, 100, 50, 0.8, 1.0, 1),
('common', '커먼', 150, 150, 150, 40, 1.0, 1.3, 2),
('rare', '레어', 100, 150, 255, 20, 1.3, 1.6, 3),
('epic', '에픽', 200, 100, 255, 10, 1.6, 2.0, 4),
('legendary', '레전드', 255, 180, 0, 0.5, 2.0, 2.5, 5),
('artifact', '아티펙트', 255, 100, 200, 0.1, 2.5, 3.0, 6),
('mythic', '미스틱', 255, 50, 50, 0.01, 3.0, 4.0, 7)
ON DUPLICATE KEY UPDATE drop_weight=VALUES(drop_weight);

-- 접두사 데이터
INSERT INTO equipment_name_affixes (affix_type, affix_text, rarity_key, slot_name, weight) VALUES
-- 일반 접두사
('prefix', '낡은', 'uncommon', NULL, 10),
('prefix', '평범한', 'uncommon', NULL, 10),
('prefix', '단단한', 'common', NULL, 8),
('prefix', '날카로운', 'common', NULL, 8),
('prefix', '빛나는', 'rare', NULL, 5),
('prefix', '강력한', 'rare', NULL, 5),
('prefix', '영웅의', 'epic', NULL, 3),
('prefix', '전설의', 'legendary', NULL, 2),
('prefix', '고대의', 'artifact', NULL, 1),
('prefix', '신성한', 'mythic', NULL, 1),
-- 접미사
('suffix', '투구', NULL, 'helmet', 10),
('suffix', '어깨갑옷', NULL, 'shoulder', 10),
('suffix', '갑옷', NULL, 'chest', 10),
('suffix', '허리갑옷', NULL, 'belt', 10),
('suffix', '바지갑옷', NULL, 'pants', 10),
('suffix', '팔갑옷', NULL, 'gloves', 10),
('suffix', '장화', NULL, 'boots', 10),
('suffix', '반지', NULL, 'ring1', 10),
('suffix', '반지', NULL, 'ring2', 10),
('suffix', '장신구', NULL, 'accessory1', 10),
('suffix', '장신구', NULL, 'accessory2', 10),
('suffix', '검', NULL, 'main_weapon', 10),
('suffix', '단검', NULL, 'sub_weapon', 10)
ON DUPLICATE KEY UPDATE affix_text=VALUES(affix_text);

-- 세트 아이템 정의
INSERT INTO equipment_sets (set_key, set_name, set_description, min_rarity_key) VALUES
('warrior', '전사의 용맹', '근접 전투에 특화된 전사 세트', 'uncommon'),
('mage', '마법사의 지혜', '마법 능력을 강화하는 마법사 세트', 'uncommon'),
('rogue', '도적의 민첩', '빠른 움직임과 치명타에 특화된 도적 세트', 'uncommon'),
('tank', '수호자의 의지', '방어와 생존에 특화된 탱커 세트', 'rare'),
('greed', '욕망의 황금', '골드와 아이템 획득에 특화된 세트', 'epic')
ON DUPLICATE KEY UPDATE set_name=VALUES(set_name);

-- 세트 효과
INSERT INTO equipment_set_bonuses (set_key, pieces_required, bonus_description, stat_bonuses, special_effect) VALUES
-- 전사 세트
('warrior', 2, '근력 +30', '{"strength": 30}', NULL),
('warrior', 3, '근력 +30, 재생 +20', '{"strength": 30, "regeneration": 20}', NULL),
('warrior', 4, '근력 +50, 재생 +30, 불굴 +5%', '{"strength": 50, "regeneration": 30, "penetration": 5}', NULL),
('warrior', 5, '근력 +100, 재생 +50, 불굴 +10%, 특수: 피해 흡수 5%', '{"strength": 100, "regeneration": 50, "penetration": 10}', 'warrior_lifesteal'),
-- 마법사 세트
('mage', 2, '경험 +50', '{"experience": 50}', NULL),
('mage', 3, '경험 +50, 재생 +30', '{"experience": 50, "regeneration": 30}', NULL),
('mage', 4, '경험 +100, 재생 +50, 치명 +10', '{"experience": 100, "regeneration": 50, "critical": 10}', NULL),
('mage', 5, '경험 +200, 재생 +100, 치명 +20, 특수: 스킬 쿨타임 -10%', '{"experience": 200, "regeneration": 100, "critical": 20}', 'mage_cooldown'),
-- 도적 세트
('rogue', 2, '도벽 +30, 치명 +5', '{"thievery": 30, "critical": 5}', NULL),
('rogue', 3, '도벽 +50, 치명 +10', '{"thievery": 50, "critical": 10}', NULL),
('rogue', 4, '도벽 +80, 치명 +15, 행운 +5%', '{"thievery": 80, "critical": 15, "luck": 5}', NULL),
('rogue', 5, '도벽 +150, 치명 +25, 행운 +10%, 특수: 크리티컬 데미지 +50%', '{"thievery": 150, "critical": 25, "luck": 10}', 'rogue_crit_damage'),
-- 탱커 세트
('tank', 2, '재생 +50', '{"regeneration": 50}', NULL),
('tank', 3, '재생 +80, 근력 +30', '{"regeneration": 80, "strength": 30}', NULL),
('tank', 4, '재생 +120, 근력 +50, 불굴 +10%', '{"regeneration": 120, "strength": 50, "penetration": 10}', NULL),
('tank', 5, '재생 +200, 근력 +100, 불굴 +20%, 특수: 데미지 감소 15%', '{"regeneration": 200, "strength": 100, "penetration": 20}', 'tank_damage_reduction'),
-- 욕망 세트
('greed', 2, '인색 +20, 신용 +20', '{"greed": 20, "credit": 20}', NULL),
('greed', 3, '인색 +40, 신용 +40, 행운 +5%', '{"greed": 40, "credit": 40, "luck": 5}', NULL),
('greed', 4, '인색 +70, 신용 +70, 행운 +10%', '{"greed": 70, "credit": 70, "luck": 10}', NULL),
('greed', 5, '인색 +100, 신용 +100, 행운 +20%, 특수: 골드 획득 +30%', '{"greed": 100, "credit": 100, "luck": 20}', 'greed_gold_boost')
ON DUPLICATE KEY UPDATE bonus_description=VALUES(bonus_description);

-- 세트 아이템 목록 (각 세트별 13개 부위)
INSERT INTO equipment_set_items (set_key, slot_name, item_name, base_stats) VALUES
-- 전사 세트
('warrior', 'main_weapon', '용맹의 대검', '{"strength": 40, "regeneration": 10}'),
('warrior', 'sub_weapon', '용맹의 방패', '{"strength": 20, "regeneration": 15}'),
('warrior', 'helmet', '용맹의 투구', '{"strength": 30, "regeneration": 15}'),
('warrior', 'shoulder', '용맹의 견갑', '{"strength": 25, "regeneration": 10}'),
('warrior', 'chest', '용맹의 갑옷', '{"strength": 35, "regeneration": 20}'),
('warrior', 'belt', '용맹의 허리띠', '{"strength": 20, "regeneration": 10}'),
('warrior', 'pants', '용맹의 각반', '{"strength": 25, "regeneration": 12}'),
('warrior', 'gloves', '용맹의 건틀릿', '{"strength": 25, "regeneration": 10}'),
('warrior', 'boots', '용맹의 전투화', '{"strength": 20, "regeneration": 15}'),
('warrior', 'ring1', '용맹의 반지', '{"strength": 15, "critical": 5}'),
('warrior', 'ring2', '용맹의 반지', '{"strength": 15, "critical": 5}'),
('warrior', 'accessory1', '용맹의 목걸이', '{"strength": 20, "penetration": 5}'),
('warrior', 'accessory2', '용맹의 귀걸이', '{"strength": 15, "regeneration": 8}'),
-- 마법사 세트
('mage', 'main_weapon', '지혜의 마법봉', '{"experience": 50, "regeneration": 20}'),
('mage', 'sub_weapon', '지혜의 보조서', '{"experience": 30, "critical": 5}'),
('mage', 'helmet', '지혜의 모자', '{"experience": 40, "regeneration": 15}'),
('mage', 'shoulder', '지혜의 견장', '{"experience": 30, "regeneration": 10}'),
('mage', 'chest', '지혜의 로브', '{"experience": 45, "regeneration": 25}'),
('mage', 'belt', '지혜의 허리띠', '{"experience": 25, "regeneration": 10}'),
('mage', 'pants', '지혜의 바지', '{"experience": 30, "regeneration": 12}'),
('mage', 'gloves', '지혜의 장갑', '{"experience": 35, "critical": 5}'),
('mage', 'boots', '지혜의 신발', '{"experience": 30, "regeneration": 10}'),
('mage', 'ring1', '지혜의 반지', '{"experience": 20, "critical": 8}'),
('mage', 'ring2', '지혜의 반지', '{"experience": 20, "critical": 8}'),
('mage', 'accessory1', '지혜의 목걸이', '{"experience": 25, "regeneration": 15}'),
('mage', 'accessory2', '지혜의 귀걸이', '{"experience": 20, "critical": 10}'),
-- 도적 세트
('rogue', 'main_weapon', '민첩의 단검', '{"thievery": 40, "critical": 10}'),
('rogue', 'sub_weapon', '민첩의 비수', '{"thievery": 25, "luck": 5}'),
('rogue', 'helmet', '민첩의 두건', '{"thievery": 30, "luck": 3}'),
('rogue', 'shoulder', '민첩의 견장', '{"thievery": 25, "critical": 5}'),
('rogue', 'chest', '민첩의 경갑', '{"thievery": 35, "critical": 8}'),
('rogue', 'belt', '민첩의 허리띠', '{"thievery": 20, "luck": 3}'),
('rogue', 'pants', '민첩의 바지', '{"thievery": 25, "critical": 5}'),
('rogue', 'gloves', '민첩의 장갑', '{"thievery": 25, "critical": 7}'),
('rogue', 'boots', '민첩의 경화', '{"thievery": 30, "luck": 5}'),
('rogue', 'ring1', '민첩의 반지', '{"thievery": 15, "critical": 10}'),
('rogue', 'ring2', '민첩의 반지', '{"thievery": 15, "critical": 10}'),
('rogue', 'accessory1', '민첩의 목걸이', '{"thievery": 20, "luck": 8}'),
('rogue', 'accessory2', '민첩의 귀걸이', '{"thievery": 18, "critical": 12}'),
-- 탱커 세트
('tank', 'main_weapon', '수호자의 망치', '{"regeneration": 40, "strength": 20}'),
('tank', 'sub_weapon', '수호자의 방패', '{"regeneration": 50, "penetration": 10}'),
('tank', 'helmet', '수호자의 투구', '{"regeneration": 35, "penetration": 5}'),
('tank', 'shoulder', '수호자의 견갑', '{"regeneration": 30, "strength": 15}'),
('tank', 'chest', '수호자의 중갑', '{"regeneration": 50, "strength": 25}'),
('tank', 'belt', '수호자의 허리띠', '{"regeneration": 25, "penetration": 5}'),
('tank', 'pants', '수호자의 각반', '{"regeneration": 30, "strength": 18}'),
('tank', 'gloves', '수호자의 건틀릿', '{"regeneration": 30, "strength": 15}'),
('tank', 'boots', '수호자의 중화', '{"regeneration": 35, "penetration": 8}'),
('tank', 'ring1', '수호자의 반지', '{"regeneration": 20, "penetration": 8}'),
('tank', 'ring2', '수호자의 반지', '{"regeneration": 20, "penetration": 8}'),
('tank', 'accessory1', '수호자의 목걸이', '{"regeneration": 25, "strength": 20}'),
('tank', 'accessory2', '수호자의 귀걸이', '{"regeneration": 22, "penetration": 10}'),
-- 욕망 세트
('greed', 'main_weapon', '황금의 낫', '{"greed": 40, "credit": 30}'),
('greed', 'sub_weapon', '황금의 곡괭이', '{"greed": 30, "luck": 8}'),
('greed', 'helmet', '황금의 왕관', '{"greed": 35, "luck": 10}'),
('greed', 'shoulder', '황금의 견장', '{"greed": 28, "credit": 22}'),
('greed', 'chest', '황금의 갑옷', '{"greed": 40, "credit": 35}'),
('greed', 'belt', '황금의 허리띠', '{"greed": 22, "luck": 6}'),
('greed', 'pants', '황금의 바지', '{"greed": 26, "credit": 24}'),
('greed', 'gloves', '황금의 장갑', '{"greed": 30, "luck": 8}'),
('greed', 'boots', '황금의 신발', '{"greed": 25, "credit": 25}'),
('greed', 'ring1', '황금의 반지', '{"greed": 18, "luck": 12}'),
('greed', 'ring2', '황금의 반지', '{"greed": 18, "luck": 12}'),
('greed', 'accessory1', '황금의 목걸이', '{"greed": 30, "credit": 28}'),
('greed', 'accessory2', '황금의 귀걸이', '{"greed": 24, "luck": 15}')
ON DUPLICATE KEY UPDATE item_name=VALUES(item_name);

-- 스탯 템플릿 (슬롯별 랜덤 스탯 범위)
INSERT INTO equipment_stat_templates (slot_name, stat_name, min_value, max_value, weight) VALUES
-- 주무기 (공격 중심)
('main_weapon', 'strength', 25, 60, 10),
('main_weapon', 'thievery', 20, 50, 8),
('main_weapon', 'critical', 8, 20, 6),
('main_weapon', 'penetration', 5, 15, 4),
-- 보조무기 (보조 공격)
('sub_weapon', 'strength', 15, 40, 8),
('sub_weapon', 'regeneration', 15, 40, 7),
('sub_weapon', 'thievery', 12, 35, 6),
('sub_weapon', 'critical', 5, 15, 5),
-- 투구 (균형)
('helmet', 'strength', 10, 30, 5),
('helmet', 'regeneration', 10, 30, 5),
('helmet', 'experience', 15, 40, 5),
('helmet', 'luck', 2, 8, 3),
-- 어깨갑옷 (방어)
('shoulder', 'regeneration', 15, 35, 7),
('shoulder', 'strength', 10, 28, 5),
('shoulder', 'penetration', 3, 10, 3),
-- 갑옷 (방어/재생 중심)
('chest', 'regeneration', 25, 60, 10),
('chest', 'strength', 18, 45, 7),
('chest', 'penetration', 6, 18, 4),
-- 허리갑옷 (보조 방어)
('belt', 'regeneration', 12, 30, 6),
('belt', 'strength', 8, 25, 5),
('belt', 'luck', 2, 8, 3),
-- 바지갑옷 (방어)
('pants', 'regeneration', 18, 40, 7),
('pants', 'strength', 12, 32, 6),
('pants', 'penetration', 4, 12, 3),
-- 팔갑옷 (특수 능력)
('gloves', 'thievery', 18, 45, 8),
('gloves', 'critical', 6, 18, 7),
('gloves', 'luck', 4, 12, 5),
('gloves', 'greed', 12, 35, 4),
-- 장화 (이동/보조)
('boots', 'regeneration', 12, 35, 6),
('boots', 'credit', 12, 35, 5),
('boots', 'experience', 18, 40, 5),
('boots', 'luck', 3, 10, 4),
-- 반지1 (특수 능력 집중)
('ring1', 'critical', 8, 20, 8),
('ring1', 'luck', 5, 15, 7),
('ring1', 'thievery', 10, 28, 6),
('ring1', 'experience', 10, 28, 5),
-- 반지2 (특수 능력 집중)
('ring2', 'critical', 8, 20, 8),
('ring2', 'luck', 5, 15, 7),
('ring2', 'thievery', 10, 28, 6),
('ring2', 'experience', 10, 28, 5),
-- 장신구1 (스탯 부스트)
('accessory1', 'strength', 12, 32, 6),
('accessory1', 'regeneration', 12, 32, 6),
('accessory1', 'greed', 15, 38, 5),
('accessory1', 'credit', 15, 38, 5),
-- 장신구2 (스탯 부스트)
('accessory2', 'strength', 12, 32, 6),
('accessory2', 'regeneration', 12, 32, 6),
('accessory2', 'greed', 15, 38, 5),
('accessory2', 'credit', 15, 38, 5)
ON DUPLICATE KEY UPDATE min_value=VALUES(min_value);
