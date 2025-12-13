-- items 테이블에 스킬북 관련 필드 추가

ALTER TABLE items
ADD COLUMN skill_id VARCHAR(100) DEFAULT NULL COMMENT '스킬북: 배울 스킬 ID',
ADD COLUMN required_level INT DEFAULT 1 COMMENT '스킬북: 필요 레벨',
ADD COLUMN required_job VARCHAR(50) DEFAULT NULL COMMENT '스킬북: 필요 직업',
ADD COLUMN consumable BOOLEAN DEFAULT TRUE COMMENT '사용 시 소멸 여부',
ADD COLUMN material_grade VARCHAR(20) DEFAULT NULL COMMENT '재료: 등급 (common, rare, epic 등)',
ADD COLUMN usage_description TEXT DEFAULT NULL COMMENT '재료: 사용처 설명',
ADD COLUMN effect_data TEXT DEFAULT NULL COMMENT '기타: 효과 데이터 (JSON)';

-- 외래키 추가 (선택사항)
-- ALTER TABLE items ADD FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE SET NULL;
