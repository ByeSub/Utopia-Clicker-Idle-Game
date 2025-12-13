    -- 히든 빌드 "정치" 해금 및 조합 추가

    -- 정치가 조합 패시브 스킬 (너프 버전)
    INSERT INTO job_passive_skills (job_name, skill_name, description, effect_key, effect_value) VALUES
    ('독재자', '통솔의 권능', '공격 시 5% 확률로 데미지 1.5배 + 공격력 10% 증가', 'speech_warrior', '{"stun_chance": 0.05, "attack_bonus": 0.1, "damage_multiplier": 1.5}'),
    ('선동가', '뱀의 혀', '공격 시 5% 확률로 데미지 1.5배 + 경험치 15% 증가', 'speech_mage', '{"stun_chance": 0.05, "exp_bonus": 0.15, "damage_multiplier": 1.5}'),
    ('권력가', '협상의 달인', '상점 10% 할인, 폐기 골드 10% 추가, 골드 획득 20% 증가', 'negotiation_rogue', '{"shop_discount": 0.1, "scrap_bonus": 0.1, "gold_bonus": 0.2}'),
    ('부패자', '부패한 본능', '골드 획득 15% 증가 + 크리티컬 확률 5% 증가', 'corruption_hunter', '{"gold_bonus": 0.15, "crit_chance": 5}'),
    ('철의 방패', '싸늘한 심장', '상점 10% 할인, 폐기 골드 10% 추가 + 받는 피해 10% 감소', 'negotiation_tank', '{"shop_discount": 0.1, "scrap_bonus": 0.1, "damage_reduction": 0.1}'),
    ('흑막', '암흑의 지배자', '골드 획득 15% 증가 + 모든 능력치 5% 증가', 'corruption_witch', '{"gold_bonus": 0.15, "all_stats": 0.05}')
    ON DUPLICATE KEY UPDATE 
        description = VALUES(description),
        effect_value = VALUES(effect_value);

    -- 정치 빌드의 잠금 해제
    UPDATE build_types SET is_locked = FALSE WHERE build_key = 'politics';

    -- 정치 + 다른 빌드 조합 추가
    INSERT INTO build_combinations (build1_key, build2_key, result_job_name) VALUES
    -- 정치 + 재주 = 권력가
    ('politics', 'talent', '권력가'),
    ('talent', 'politics', '권력가'),
    -- 정치 + 매력 = 흑막
    ('politics', 'charm', '흑막'),
    ('charm', 'politics', '흑막'),
    -- 정치 + 지혜 = 선동가
    ('politics', 'wisdom', '선동가'),
    ('wisdom', 'politics', '선동가'),
    -- 정치 + 명중 = 부패자
    ('politics', 'accuracy', '부패자'),
    ('accuracy', 'politics', '부패자'),
    -- 정치 + 기교 = 독재자
    ('politics', 'dexterity', '독재자'),
    ('dexterity', 'politics', '독재자')
    ON DUPLICATE KEY UPDATE 
        result_job_name = VALUES(result_job_name);
