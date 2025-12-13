-- 게임 상수 및 설정값 테이블

-- 빌드 타입 테이블 (재주, 매력, 지혜 등 선택 가능한 빌드)
CREATE TABLE IF NOT EXISTS build_types (
    id INT PRIMARY KEY AUTO_INCREMENT,
    build_key VARCHAR(50) UNIQUE NOT NULL COMMENT '빌드 키 (talent, charm 등)',
    build_name VARCHAR(50) NOT NULL COMMENT '빌드명 (재주, 매력 등)',
    is_locked BOOLEAN DEFAULT FALSE COMMENT '선택 가능 여부',
    description TEXT COMMENT '빌드 설명',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) COMMENT='빌드 타입 마스터 테이블 (플레이어가 선택하는 재주, 매력 등)';

-- 빌드 조합 테이블 (2개 빌드 타입 조합 -> 최종 직업명)
CREATE TABLE IF NOT EXISTS build_combinations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    build1_key VARCHAR(50) NOT NULL COMMENT '첫 번째 빌드 키',
    build2_key VARCHAR(50) NOT NULL COMMENT '두 번째 빌드 키',
    result_job_name VARCHAR(50) NOT NULL COMMENT '결과 직업명 (character_job)',
    UNIQUE KEY unique_combination (build1_key, build2_key)
) COMMENT='빌드 조합 매핑 테이블 (2개 빌드 → 최종 직업명 예: 재주+매력=마녀)';

-- 직업 패시브 스킬 테이블
CREATE TABLE IF NOT EXISTS job_passive_skills (
    id INT PRIMARY KEY AUTO_INCREMENT,
    job_name VARCHAR(50) UNIQUE NOT NULL COMMENT '직업명',
    skill_name VARCHAR(100) NOT NULL COMMENT '패시브 스킬명',
    description TEXT NOT NULL COMMENT '패시브 스킬 설명',
    effect_key VARCHAR(50) NOT NULL COMMENT '효과 키 (코드에서 사용)',
    effect_value TEXT COMMENT '효과 값 (JSON 형식)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) COMMENT='직업별 패시브 스킬 정보 (character_job 기반, 예: 마녀-마력증폭)';

-- 조롱 메시지 테이블
CREATE TABLE IF NOT EXISTS taunt_messages (
    id INT PRIMARY KEY AUTO_INCREMENT,
    message TEXT NOT NULL COMMENT '조롱 메시지',
    weight INT DEFAULT 1 COMMENT '출현 가중치',
    is_active BOOLEAN DEFAULT TRUE COMMENT '활성 상태',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) COMMENT='특수 허수아비 조롱 메시지 풀 (가중치 기반 랜덤 선택)';

-- 게임 설정 테이블 (Key-Value 형식)
CREATE TABLE IF NOT EXISTS game_settings (
    id INT PRIMARY KEY AUTO_INCREMENT,
    setting_key VARCHAR(100) UNIQUE NOT NULL COMMENT '설정 키',
    setting_value TEXT NOT NULL COMMENT '설정 값',
    value_type VARCHAR(20) DEFAULT 'string' COMMENT '값 타입 (string, int, float, bool, json)',
    category VARCHAR(50) DEFAULT 'general' COMMENT '카테고리',
    description TEXT COMMENT '설명',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) COMMENT='게임 설정 Key-Value 스토어 (FPS, 볼륨, 최적화 옵션 등)';

-- 빌드 타입 데이터 삽입
INSERT INTO build_types (build_key, build_name, is_locked, description) VALUES
('talent', '재주', FALSE, '다재다능한 능력을 가진 빌드'),
('charm', '매력', FALSE, '카리스마와 매력으로 승부하는 빌드'),
('wisdom', '지혜', FALSE, '지식과 지혜를 바탕으로 하는 빌드'),
('accuracy', '명중', FALSE, '정확한 공격을 구사하는 빌드'),
('dexterity', '기교', FALSE, '민첩하고 기술적인 전투 스타일'),
('courage', '용기', TRUE, '용맹한 전사 (선택 불가)'),
('faith', '신앙', TRUE, '신성한 힘을 다루는 빌드 (선택 불가)'),
('politics', '정치', TRUE, '전략과 정치력을 사용 (선택 불가)'),
('shamanism', '주술', TRUE, '주술과 저주를 다루는 빌드 (선택 불가)'),
('miracle', '기적', TRUE, '기적을 일으키는 빌드 (선택 불가)')
ON DUPLICATE KEY UPDATE build_name=VALUES(build_name), is_locked=VALUES(is_locked);

-- 빌드 조합 데이터 삽입 (결과는 character_job에 저장됨)
INSERT INTO build_combinations (build1_key, build2_key, result_job_name) VALUES
('talent', 'charm', '마녀'),
('charm', 'talent', '마녀'),
('talent', 'wisdom', '현자'),
('wisdom', 'talent', '현자'),
('talent', 'accuracy', '궁사'),
('accuracy', 'talent', '궁사'),
('talent', 'dexterity', '암살자'),
('dexterity', 'talent', '암살자'),
('charm', 'wisdom', '마법사'),
('wisdom', 'charm', '마법사'),
('charm', 'accuracy', '사냥꾼'),
('accuracy', 'charm', '사냥꾼'),
('charm', 'dexterity', '음유시인'),
('dexterity', 'charm', '음유시인'),
('wisdom', 'accuracy', '영혼술사'),
('accuracy', 'wisdom', '영혼술사'),
('wisdom', 'dexterity', '흑마법사'),
('dexterity', 'wisdom', '흑마법사'),
('accuracy', 'dexterity', '야만전사'),
('dexterity', 'accuracy', '야만전사')
ON DUPLICATE KEY UPDATE result_job_name=VALUES(result_job_name);

-- 직업 패시브 스킬 데이터 삽입
INSERT INTO job_passive_skills (job_name, skill_name, description, effect_key, effect_value) VALUES
('마녀', '마력 증폭', '치명타 발동 시 다음 공격의 데미지가 20% 증가', 'witch_amplify', '{"damage_multiplier": 1.2}'),
('현자', '지혜의 축복', '경험 100, 도벽 100 증가', 'sage_blessing', '{"experience": 100, "thievery": 100}'),
('궁사', '정밀 사격', '치명타 확률이 5% 증가하고 치명타 배율 2배', 'archer_precision', '{"crit_chance": 5, "crit_multiplier": 2}'),
('암살자', '암습', '5% 확률로 즉사 공격 (허수아비 최대 체력의 10% 데미지)', 'assassin_ambush', '{"chance": 5, "damage_percent": 10}'),
('마법사', '마나 흡수', '공격 시 데미지의 2%만큼 마나 회복', 'mage_mana_drain', '{"mana_recovery_percent": 2}'),
('사냥꾼', '야생의 본능', '매 10타마다 다음 공격 2배 데미지', 'hunter_instinct', '{"hit_count": 10, "damage_multiplier": 2}'),
('음유시인', '고무적인 멜로디', '재생 100, 인색 100 증가', 'bard_melody', '{"regeneration": 100, "greed": 100}'),
('영혼술사', '영혼 수확', '허수아비 격파 시 최대 체력과 마나 +1 추가', 'necromancer_harvest', '{"hp_bonus": 1, "mp_bonus": 1}'),
('흑마법사', '어둠의 힘', '재생 +100, 행운 +5%', 'warlock_dark_power', '{"regeneration": 100, "luck": 5}'),
('야만전사', '광전사의 분노', '불굴 +5%, 근력 +100', 'berserker_rage', '{"penetration": 5, "strength": 100}')
ON DUPLICATE KEY UPDATE 
    skill_name=VALUES(skill_name), 
    description=VALUES(description), 
    effect_key=VALUES(effect_key),
    effect_value=VALUES(effect_value);

-- 조롱 메시지 데이터 삽입
INSERT INTO taunt_messages (message, weight) VALUES
('할만한 수준이네요 ㅎㅎ', 1),
('이 정도밖에 안돼요?', 1),
('더 세게 클릭하세요!', 1),
('저를 잡을 수 있을까요?', 1),
('너무 약하신데요?', 1),
('허수아비한테 지시겠어요?', 1),
('그게 전부예요? ㅋㅋ', 1),
('손가락 운동이세요?', 1),
('마우스가 고장났나봐요~', 1),
('좀 더 열심히 해보세요', 1),
('이 정도론 안되는데요?', 1),
('아직 멀었어요 ㅎㅎ', 1),
('재미없는데요? 더 세게!', 1),
('졸린데 언제 끝나요?', 1),
('이게 최선인가요? ㅋ', 1),
('장비를 바꿔보세요~', 1),
('포기하시는 건 어때요?', 1),
('오늘은 제가 이긴 것 같네요', 1),
('다음에 다시 도전해보세요', 1),
('허수아비도 지루해요...', 1)
ON DUPLICATE KEY UPDATE message=VALUES(message);

-- 게임 설정 기본값 삽입
INSERT INTO game_settings (setting_key, setting_value, value_type, category, description) VALUES
-- 오디오 설정
('bgm_enabled', 'true', 'bool', 'audio', '배경음악 활성화'),
('sfx_enabled', 'true', 'bool', 'audio', '효과음 활성화'),
('bgm_volume', '0.3', 'float', 'audio', '배경음악 볼륨 (0.0 ~ 1.0)'),
('sfx_volume', '0.5', 'float', 'audio', '효과음 볼륨 (0.0 ~ 1.0)'),

-- 화면 설정
('screen_brightness', '1.0', 'float', 'display', '화면 밝기 (0.5 ~ 1.0)'),
('target_fps', '120', 'int', 'display', '목표 FPS'),
('fps_options', '[30, 60, 90, 120, 144]', 'json', 'display', '선택 가능한 FPS 옵션'),

-- 게임플레이 설정
('show_notifications', 'true', 'bool', 'gameplay', '알림 표시'),
('show_damage_numbers', 'true', 'bool', 'gameplay', '데미지 숫자 표시'),
('auto_save_interval', '10', 'int', 'gameplay', '자동저장 간격 (초)'),
('auto_hunt_enabled', 'true', 'bool', 'gameplay', '자동사냥 활성화'),

-- 이펙트 설정
('enable_particles', 'false', 'bool', 'effects', '파티클 이펙트 활성화'),
('enable_screen_shake', 'false', 'bool', 'effects', '화면 흔들림 활성화'),
('enable_impact_waves', 'false', 'bool', 'effects', '충격파 이펙트 활성화'),
('max_floating_messages', '10', 'int', 'effects', '최대 플로팅 메시지 수'),

-- 시스템 설정
('update_check_interval', '600', 'int', 'system', '업데이트 확인 간격 (초)'),
('free_revive_time', '60', 'int', 'system', '무료 부활 대기 시간 (초)'),
('text_cache_max_size', '200', 'int', 'system', '텍스트 렌더링 캐시 최대 크기'),
('ui_update_interval', '2', 'int', 'system', 'UI 업데이트 간격 (프레임)'),

-- 상자 설정
('initial_box_price', '1', 'int', 'shop', '초기 상자 가격'),
('initial_artifact_box_price', '100', 'int', 'shop', '초기 유물 상자 가격 (다이아)'),

-- 럭키가이 설정
('lucky_guy_check_interval', '10.0', 'float', 'events', '럭키가이 출현 체크 간격 (초)'),
('lucky_guy_min_discount', '5', 'int', 'events', '럭키가이 최소 할인율 (%)'),
('lucky_guy_max_discount', '20', 'int', 'events', '럭키가이 최대 할인율 (%)'),

-- 보안 설정
('auto_click_block_duration', '60', 'int', 'security', '자동 클릭 차단 지속 시간 (초)')

ON DUPLICATE KEY UPDATE 
    setting_value=VALUES(setting_value),
    description=VALUES(description);
