-- 신앙 빌드 및 관련 직업 추가

-- 신앙 빌드 타입 추가
INSERT INTO build_types (build_key, build_name, description, is_locked)
VALUES ('faith', '신앙', '신성한 힘을 다루는 빌드입니다.', FALSE)
ON DUPLICATE KEY UPDATE build_name = '신앙', description = '신성한 힘을 다루는 빌드입니다.';

-- 신앙 관련 빌드 조합 추가 (build_combinations)

-- 1. 성흔술사 (신앙 + 재주)
INSERT INTO build_combinations (build1_key, build2_key, result_job_name)
VALUES ('faith', 'skill', '성흔술사')
ON DUPLICATE KEY UPDATE result_job_name = '성흔술사';

-- 2. 선지자 (신앙 + 매력)
INSERT INTO build_combinations (build1_key, build2_key, result_job_name)
VALUES ('faith', 'charm', '선지자')
ON DUPLICATE KEY UPDATE result_job_name = '선지자';

-- 3. 연금술사 (신앙 + 지혜)
INSERT INTO build_combinations (build1_key, build2_key, result_job_name)
VALUES ('faith', 'wisdom', '연금술사')
ON DUPLICATE KEY UPDATE result_job_name = '연금술사';

-- 4. 심판관 (신앙 + 명중)
INSERT INTO build_combinations (build1_key, build2_key, result_job_name)
VALUES ('faith', 'accuracy', '심판관')
ON DUPLICATE KEY UPDATE result_job_name = '심판관';

-- 5. 성기사 (신앙 + 기교)
INSERT INTO build_combinations (build1_key, build2_key, result_job_name)
VALUES ('faith', 'dexterity', '성기사')
ON DUPLICATE KEY UPDATE result_job_name = '성기사';

-- 6. 신정군주 (신앙 + 정치)
INSERT INTO build_combinations (build1_key, build2_key, result_job_name)
VALUES ('faith', 'politics', '신정군주')
ON DUPLICATE KEY UPDATE result_job_name = '신정군주';


-- 신앙 관련 직업 패시브 스킬 추가 (job_passive_skills)

-- 1. 성흔술사 패시브
INSERT INTO job_passive_skills (job_name, skill_name, description, effect_key, effect_value)
VALUES (
    '성흔술사',
    '각인된 성흔',
    '허수아비에게 받는 피해가 5% 감소합니다. 신앙 숙련도 Lv1 당 1% 추가 감소',
    'stigmatist_protection',
    '{"damage_reduction_base": 5, "damage_reduction_per_level": 1}'
)
ON DUPLICATE KEY UPDATE 
    skill_name = '각인된 성흔',
    description = '허수아비에게 받는 피해가 5% 감소합니다. 신앙 숙련도 Lv1 당 1% 추가 감소';

-- 2. 선지자 패시브
INSERT INTO job_passive_skills (job_name, skill_name, description, effect_key, effect_value)
VALUES (
    '선지자',
    '광신의 설득',
    'F1에 등록된 액티브 버프 스킬의 효과가 2배로 증가합니다',
    'prophet_f1_buff',
    '{"f1_buff_multiplier": 2}'
)
ON DUPLICATE KEY UPDATE 
    skill_name = '광신의 설득',
    description = 'F1에 등록된 액티브 버프 스킬의 효과가 2배로 증가합니다';

-- 3. 연금술사 패시브
INSERT INTO job_passive_skills (job_name, skill_name, description, effect_key, effect_value)
VALUES (
    '연금술사',
    '금단의 혼합식',
    '체력 물약(체력 포션) 회복량이 50 증가합니다. 신앙 숙련도 Lv1 당 10 추가 증가',
    'alchemist_potion_boost',
    '{"potion_heal_base": 50, "potion_heal_per_level": 10}'
)
ON DUPLICATE KEY UPDATE 
    skill_name = '금단의 혼합식',
    description = '체력 물약(체력 포션) 회복량이 50 증가합니다. 신앙 숙련도 Lv1 당 10 추가 증가';

-- 4. 심판관 패시브
INSERT INTO job_passive_skills (job_name, skill_name, description, effect_key, effect_value)
VALUES (
    '심판관',
    '이단자 표식',
    'F1에 등록된 액티브 데미지 스킬의 효과가 2배로 증가합니다',
    'inquisitor_f1_damage',
    '{"f1_damage_multiplier": 2}'
)
ON DUPLICATE KEY UPDATE 
    skill_name = '이단자 표식',
    description = 'F1에 등록된 액티브 데미지 스킬의 효과가 2배로 증가합니다';

-- 5. 성기사 패시브
INSERT INTO job_passive_skills (job_name, skill_name, description, effect_key, effect_value)
VALUES (
    '성기사',
    '서약의 검',
    '허수아비 클릭 시 주는 피해가 5% 증가합니다. 신앙 숙련도 Lv1 당 1% 추가 증가',
    'paladin_click_damage',
    '{"click_damage_base": 5, "click_damage_per_level": 1}'
)
ON DUPLICATE KEY UPDATE 
    skill_name = '서약의 검',
    description = '허수아비 클릭 시 주는 피해가 5% 증가합니다. 신앙 숙련도 Lv1 당 1% 추가 증가';

-- 6. 신정군주 패시브
INSERT INTO job_passive_skills (job_name, skill_name, description, effect_key, effect_value)
VALUES (
    '신정군주',
    '교리 독점',
    '0.1% 확률로 다이아 1을 획득합니다. 신앙 숙련도 Lv1 당 0.1% 증가 (최대 1%)',
    'theocrat_diamond',
    '{"diamond_chance_base": 0.1, "diamond_chance_per_level": 0.1, "diamond_chance_max": 1.0}'
)
ON DUPLICATE KEY UPDATE 
    skill_name = '교리 독점',
    description = '0.1% 확률로 다이아 1을 획득합니다. 신앙 숙련도 Lv1 당 0.1% 증가 (최대 1%)';
