-- 캐릭터별 데이터 분리 마이그레이션 V2
-- 모든 player_* 테이블을 user_id에서 character_id로 변경

-- Foreign Key 체크 비활성화
SET FOREIGN_KEY_CHECKS = 0;

-- ==============================================
-- 1. player_inventory
-- ==============================================
ALTER TABLE player_inventory ADD COLUMN character_id INT NULL;
UPDATE player_inventory pi JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c ON pi.user_id = c.user_id SET pi.character_id = c.fid WHERE pi.character_id IS NULL;
ALTER TABLE player_inventory DROP PRIMARY KEY;
ALTER TABLE player_inventory ADD PRIMARY KEY (character_id, item_id);
ALTER TABLE player_inventory DROP COLUMN user_id;

-- ==============================================
-- 2. player_equipment
-- ==============================================
ALTER TABLE player_equipment ADD COLUMN character_id INT NULL;
UPDATE player_equipment pe JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c ON pe.user_id = c.user_id SET pe.character_id = c.fid WHERE pe.character_id IS NULL;
ALTER TABLE player_equipment MODIFY id INT NOT NULL;
ALTER TABLE player_equipment DROP PRIMARY KEY;
ALTER TABLE player_equipment ADD PRIMARY KEY (character_id, equipment_slot);
ALTER TABLE player_equipment DROP COLUMN user_id;

-- ==============================================
-- 3. player_owned_skills
-- ==============================================
ALTER TABLE player_owned_skills ADD COLUMN character_id INT NULL;
UPDATE player_owned_skills pos JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c ON pos.user_id = c.user_id SET pos.character_id = c.fid WHERE pos.character_id IS NULL;
ALTER TABLE player_owned_skills MODIFY id INT NOT NULL;
ALTER TABLE player_owned_skills DROP PRIMARY KEY;
ALTER TABLE player_owned_skills ADD PRIMARY KEY (character_id, skill_id);
ALTER TABLE player_owned_skills DROP COLUMN user_id;

-- ==============================================
-- 4. player_skill_cooldowns
-- ==============================================
ALTER TABLE player_skill_cooldowns ADD COLUMN character_id INT NULL;
UPDATE player_skill_cooldowns psc JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c ON psc.user_id = c.user_id SET psc.character_id = c.fid WHERE psc.character_id IS NULL;
ALTER TABLE player_skill_cooldowns MODIFY id INT NOT NULL;
ALTER TABLE player_skill_cooldowns DROP PRIMARY KEY;
ALTER TABLE player_skill_cooldowns ADD PRIMARY KEY (character_id, skill_id);
ALTER TABLE player_skill_cooldowns DROP COLUMN user_id;

-- ==============================================
-- 5. player_skill_counters
-- ==============================================
ALTER TABLE player_skill_counters ADD COLUMN character_id INT NULL;
UPDATE player_skill_counters psc JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c ON psc.user_id = c.user_id SET psc.character_id = c.fid WHERE psc.character_id IS NULL;
ALTER TABLE player_skill_counters MODIFY id INT NOT NULL;
ALTER TABLE player_skill_counters DROP PRIMARY KEY;
ALTER TABLE player_skill_counters ADD PRIMARY KEY (character_id, skill_id);
ALTER TABLE player_skill_counters DROP COLUMN user_id;

-- ==============================================
-- 6. player_buffs
-- ==============================================
ALTER TABLE player_buffs ADD COLUMN character_id INT NULL;
UPDATE player_buffs pb JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c ON pb.user_id = c.user_id SET pb.character_id = c.fid WHERE pb.character_id IS NULL;
ALTER TABLE player_buffs DROP COLUMN user_id;

-- ==============================================
-- 7. player_active_effects
-- ==============================================
ALTER TABLE player_active_effects ADD COLUMN character_id INT NULL;
UPDATE player_active_effects pae JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c ON pae.user_id = c.user_id SET pae.character_id = c.fid WHERE pae.character_id IS NULL;
ALTER TABLE player_active_effects DROP COLUMN user_id;

-- ==============================================
-- 8. player_achievements
-- ==============================================
ALTER TABLE player_achievements ADD COLUMN character_id INT NULL;
UPDATE player_achievements pa JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c ON pa.user_id = c.user_id SET pa.character_id = c.fid WHERE pa.character_id IS NULL;
ALTER TABLE player_achievements DROP PRIMARY KEY;
ALTER TABLE player_achievements ADD PRIMARY KEY (character_id, achievement_id);
ALTER TABLE player_achievements DROP COLUMN user_id;

-- ==============================================
-- 9. player_titles
-- ==============================================
ALTER TABLE player_titles ADD COLUMN character_id INT NULL;
UPDATE player_titles pt JOIN (SELECT user_id, MIN(id) as fid FROM characters GROUP BY user_id) c ON pt.user_id = c.user_id SET pt.character_id = c.fid WHERE pt.character_id IS NULL;
ALTER TABLE player_titles MODIFY id INT NOT NULL;
ALTER TABLE player_titles DROP PRIMARY KEY;
ALTER TABLE player_titles ADD PRIMARY KEY (character_id, title_id);
ALTER TABLE player_titles DROP COLUMN user_id;

-- Foreign Key 체크 다시 활성화
SET FOREIGN_KEY_CHECKS = 1;
