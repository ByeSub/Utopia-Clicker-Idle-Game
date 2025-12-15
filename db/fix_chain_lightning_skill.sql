-- 연쇄 번개 스킬 수정
-- effect_target을 all_enemies에서 scarecrow로 변경
-- animation을 thunder_skill에서 lightning으로 변경 (하드코딩된 번개 이펙트)

UPDATE skills 
SET 
    effect_target = 'scarecrow',
    animation = 'lightning'
WHERE id = 'chain_lightning';

-- 결과 확인
SELECT id, name, effect_target, animation, cooldown, mana_cost, sound_effect 
FROM skills 
WHERE id = 'chain_lightning';
