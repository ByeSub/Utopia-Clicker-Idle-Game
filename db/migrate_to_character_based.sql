-- 캐릭터별 데이터 분리 마이그레이션
-- user_id는 유지하고 character_id를 추가하여 캐릭터별 데이터 관리

-- ==============================================
-- STEP 1: 모든 Foreign Key Constraint 제거
-- ==============================================
SET FOREIGN_KEY_CHECKS = 0;

-- ==============================================
-- STEP 1.5: 고아 데이터 정리 (캐릭터가 없는 user_id의 데이터 삭제)
-- ==============================================
DELETE pi FROM player_inventory pi LEFT JOIN characters c ON pi.user_id = c.user_id WHERE c.user_id IS NULL;
DELETE pe FROM player_equipment pe LEFT JOIN characters c ON pe.user_id = c.user_id WHERE c.user_id IS NULL;
DELETE pos FROM player_owned_skills pos LEFT JOIN characters c ON pos.user_id = c.user_id WHERE c.user_id IS NULL;
DELETE psc FROM player_skill_cooldowns psc LEFT JOIN characters c ON psc.user_id = c.user_id WHERE c.user_id IS NULL;
DELETE psc FROM player_skill_counters psc LEFT JOIN characters c ON psc.user_id = c.user_id WHERE c.user_id IS NULL;
DELETE pb FROM player_buffs pb LEFT JOIN characters c ON pb.user_id = c.user_id WHERE c.user_id IS NULL;
DELETE pae FROM player_active_effects pae LEFT JOIN characters c ON pae.user_id = c.user_id WHERE c.user_id IS NULL;
DELETE pa FROM player_achievements pa LEFT JOIN characters c ON pa.character_id = c.id WHERE c.id IS NULL;
DELETE pt FROM player_titles pt LEFT JOIN characters c ON pt.user_id = c.user_id WHERE c.user_id IS NULL;

-- ==============================================
-- STEP 2: player_inventory 테이블 수정
-- ==============================================
-- 기존 데이터를 첫 번째 캐릭터에 할당 (모든 행)
UPDATE player_inventory pi
JOIN (SELECT user_id, MIN(id) as first_char_id FROM characters GROUP BY user_id) c 
ON pi.user_id = c.user_id
SET pi.character_id = c.first_char_id;

-- id 컬럼의 AUTO_INCREMENT 제거
ALTER TABLE player_inventory MODIFY id INT NOT NULL;

-- PRIMARY KEY 추가 (기존에 없음)
ALTER TABLE player_inventory ADD PRIMARY KEY (character_id, item_id);

-- character_id를 NOT NULL로 설정
ALTER TABLE player_inventory MODIFY character_id INT NOT NULL;

-- ==============================================
-- STEP 3: player_equipment 테이블 수정
-- ==============================================
-- 기존 데이터를 첫 번째 캐릭터에 할당 (모든 행)
UPDATE player_equipment pe
JOIN (SELECT user_id, MIN(id) as first_char_id FROM characters GROUP BY user_id) c 
ON pe.user_id = c.user_id
SET pe.character_id = c.first_char_id;

-- 중복 데이터 정리 (같은 character_id, slot_name 조합에서 가장 최근 것만 유지)
DELETE pe1 FROM player_equipment pe1
INNER JOIN player_equipment pe2 
WHERE pe1.character_id = pe2.character_id 
AND pe1.slot_name = pe2.slot_name 
AND pe1.id < pe2.id;

-- id가 AUTO_INCREMENT이면 제거
ALTER TABLE player_equipment MODIFY id INT NOT NULL;

-- PRIMARY KEY 추가
ALTER TABLE player_equipment ADD PRIMARY KEY (character_id, slot_name);

-- character_id를 NOT NULL로 설정
ALTER TABLE player_equipment MODIFY character_id INT NOT NULL;

-- ==============================================
-- 3. player_owned_skills 테이블 수정
-- ==============================================
UPDATE player_owned_skills pos
JOIN (SELECT user_id, MIN(id) as first_char_id FROM characters GROUP BY user_id) c 
ON pos.user_id = c.user_id
SET pos.character_id = c.first_char_id;

ALTER TABLE player_owned_skills MODIFY id INT NOT NULL;
-- PRIMARY KEY 이미 (character_id, skill_id)로 설정됨, 건너뛰기
ALTER TABLE player_owned_skills MODIFY character_id INT NOT NULL;

-- ==============================================
-- 4. player_skill_cooldowns 테이블 수정
-- ==============================================
UPDATE player_skill_cooldowns psc
JOIN (SELECT user_id, MIN(id) as first_char_id FROM characters GROUP BY user_id) c 
ON psc.user_id = c.user_id
SET psc.character_id = c.first_char_id;

ALTER TABLE player_skill_cooldowns MODIFY id INT NOT NULL;
-- PRIMARY KEY를 user_id에서 character_id로 변경
ALTER TABLE player_skill_cooldowns DROP PRIMARY KEY;
ALTER TABLE player_skill_cooldowns ADD PRIMARY KEY (character_id, skill_id);
ALTER TABLE player_skill_cooldowns MODIFY character_id INT NOT NULL;

-- ==============================================
-- 5. player_skill_counters 테이블 수정
-- ==============================================
UPDATE player_skill_counters psc
JOIN (SELECT user_id, MIN(id) as first_char_id FROM characters GROUP BY user_id) c 
ON psc.user_id = c.user_id
SET psc.character_id = c.first_char_id;

ALTER TABLE player_skill_counters MODIFY id INT NOT NULL;
-- PRIMARY KEY를 user_id에서 character_id로 변경
ALTER TABLE player_skill_counters DROP PRIMARY KEY;
ALTER TABLE player_skill_counters ADD PRIMARY KEY (character_id, skill_id);
ALTER TABLE player_skill_counters MODIFY character_id INT NOT NULL;

-- ==============================================
-- 6. player_buffs 테이블 수정
-- ==============================================
UPDATE player_buffs pb
JOIN (SELECT user_id, MIN(id) as first_char_id FROM characters GROUP BY user_id) c 
ON pb.user_id = c.user_id
SET pb.character_id = c.first_char_id;

ALTER TABLE player_buffs MODIFY character_id INT NOT NULL;

-- ==============================================
-- 7. player_active_effects 테이블 수정
-- ==============================================
UPDATE player_active_effects pae
JOIN (SELECT user_id, MIN(id) as first_char_id FROM characters GROUP BY user_id) c 
ON pae.user_id = c.user_id
SET pae.character_id = c.first_char_id;

ALTER TABLE player_active_effects MODIFY character_id INT NOT NULL;

-- ==============================================
-- 8. player_achievements 테이블 수정
-- ==============================================
-- player_achievements는 이미 character_id만 있고 user_id가 없음, 업데이트 불필요

-- PRIMARY KEY 추가 (기존에 없음)
ALTER TABLE player_achievements ADD PRIMARY KEY (character_id, achievement_id);
ALTER TABLE player_achievements MODIFY character_id INT NOT NULL;

-- ==============================================
-- STEP 9: player_titles 테이블 수정
-- ==============================================
UPDATE player_titles pt
JOIN (SELECT user_id, MIN(id) as first_char_id FROM characters GROUP BY user_id) c 
ON pt.user_id = c.user_id
SET pt.character_id = c.first_char_id;

ALTER TABLE player_titles MODIFY id INT NOT NULL;
-- PRIMARY KEY를 user_id에서 character_id로 변경
ALTER TABLE player_titles DROP PRIMARY KEY;
ALTER TABLE player_titles ADD PRIMARY KEY (character_id, title_id);
ALTER TABLE player_titles MODIFY character_id INT NOT NULL;

-- ==============================================
-- FINAL STEP: Foreign Key 체크 다시 활성화
-- ==============================================
SET FOREIGN_KEY_CHECKS = 1;
