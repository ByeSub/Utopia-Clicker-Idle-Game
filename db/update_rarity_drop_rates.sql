-- 레전드/아티펙트/미스틱 드롭률 대폭 감소
-- 기존: 레전드 4, 아티펙트 2, 미스틱 1
-- 변경: 레전드 0.5, 아티펙트 0.1, 미스틱 0.01

UPDATE equipment_rarities SET drop_weight = 50 WHERE rarity_key = 'uncommon';
UPDATE equipment_rarities SET drop_weight = 40 WHERE rarity_key = 'common';
UPDATE equipment_rarities SET drop_weight = 20 WHERE rarity_key = 'rare';
UPDATE equipment_rarities SET drop_weight = 10 WHERE rarity_key = 'epic';
UPDATE equipment_rarities SET drop_weight = 0.5 WHERE rarity_key = 'legendary';
UPDATE equipment_rarities SET drop_weight = 0.1 WHERE rarity_key = 'artifact';
UPDATE equipment_rarities SET drop_weight = 0.01 WHERE rarity_key = 'mythic';

-- 확률 확인 (참고용)
-- 총 가중치: 50 + 40 + 20 + 10 + 0.5 + 0.1 + 0.01 = 120.61
-- 언커먼: 41.45%
-- 커먼: 33.16%
-- 레어: 16.58%
-- 에픽: 8.29%
-- 레전드: 0.41% (기존 3.6%에서 감소)
-- 아티펙트: 0.08% (기존 1.8%에서 감소)
-- 미스틱: 0.008% (기존 0.9%에서 감소)
