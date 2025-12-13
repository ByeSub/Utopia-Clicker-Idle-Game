-- 허수아비 클리커 게임 데이터베이스 스키마

CREATE DATABASE IF NOT EXISTS clicker_game CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE clicker_game;

-- 사용자 테이블
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    nickname VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 플레이어 게임 정보 테이블
CREATE TABLE IF NOT EXISTS player_stats (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT UNIQUE NOT NULL,
    gold INT DEFAULT 0,
    diamond INT DEFAULT 0,
    box_open_count INT DEFAULT 0,
    next_box_price INT DEFAULT 1,
    total_clicks INT DEFAULT 0,
    -- 플레이어 스탯
    player_hp INT DEFAULT 100,
    player_max_hp INT DEFAULT 100,
    player_mp INT DEFAULT 50,
    player_max_mp INT DEFAULT 50,
    player_attack INT DEFAULT 1,
    is_dead BOOLEAN DEFAULT FALSE,
    revive_cost INT DEFAULT 1000,
    -- 캐릭터 정보
    character_title VARCHAR(100) DEFAULT '',
    character_job VARCHAR(50) DEFAULT '초보자',
    -- 허수아비 정보
    scarecrow_level INT DEFAULT 1,
    scarecrow_hp INT DEFAULT 10,
    scarecrow_max_hp INT DEFAULT 10,
    scarecrows_defeated INT DEFAULT 0,
    -- 특수 허수아비 정보
    is_special_scarecrow BOOLEAN DEFAULT FALSE,
    scarecrow_prefix VARCHAR(50) DEFAULT '',
    special_ability VARCHAR(50) DEFAULT '',
    special_value INT DEFAULT 0,
    -- 정복자 시스템
    conqueror_penetration DECIMAL(5,2) DEFAULT 0,
    conqueror_resistance INT DEFAULT 0 COMMENT '정복자 저항 (1포인트당 0.5%)',
    conqueror_strength TINYINT UNSIGNED DEFAULT 0 COMMENT '정복자 근력 포인트 (최대 100)',
    conqueror_thievery TINYINT UNSIGNED DEFAULT 0 COMMENT '정복자 도벽 포인트 (최대 100)',
    conqueror_experience TINYINT UNSIGNED DEFAULT 0 COMMENT '정복자 경험 포인트 (최대 100)',
    -- 성향 시스템
    alignment INT DEFAULT 0 COMMENT '성향: -100(악) ~ 0(중립) ~ +100(선)',
    -- 유물상자
    artifact_box_open_count INT DEFAULT 0 COMMENT '유물상자 개수',
    -- 빌드 선택
    build_selection TEXT DEFAULT NULL COMMENT '빌드 선택 (JSON 형식)',
    -- 보유 스킬
    owned_skills TEXT DEFAULT NULL COMMENT '보유 스킬 목록 (JSON 형식)',
    -- 첫구매 패키지
    first_purchase_pack_purchased BOOLEAN DEFAULT FALSE,
    -- 출석체크
    last_attendance_date DATE DEFAULT NULL,
    -- 용병 시스템
    mercenary_data TEXT DEFAULT NULL COMMENT '용병 데이터 (JSON 형식)',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 장비 슬롯 테이블
CREATE TABLE IF NOT EXISTS equipment_slots (
    id INT PRIMARY KEY AUTO_INCREMENT,
    slot_name VARCHAR(50) UNIQUE NOT NULL,
    display_name VARCHAR(50) NOT NULL
);

-- 장비 슬롯 데이터 삽입
INSERT INTO equipment_slots (slot_name, display_name) VALUES
('helmet', '투구'),
('shoulder', '어깨갑옷'),
('chest', '갑옷'),
('belt', '허리갑옷'),
('pants', '바지갑옷'),
('gloves', '팔갑옷'),
('boots', '장화'),
('ring1', '반지1'),
('ring2', '반지2'),
('accessory1', '장신구1'),
('accessory2', '장신구2'),
('main_weapon', '주무기'),
('sub_weapon', '보조무기')
ON DUPLICATE KEY UPDATE display_name=VALUES(display_name);

-- 플레이어 장비 인벤토리 테이블
CREATE TABLE IF NOT EXISTS player_equipment (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    slot_name VARCHAR(50) NOT NULL,
    item_name VARCHAR(100) NOT NULL,
    -- 등급 정보
    rarity_name VARCHAR(20) DEFAULT 'uncommon',  -- 등급 이름
    rarity_color_r INT DEFAULT 150,              -- 등급 색상 R
    rarity_color_g INT DEFAULT 150,              -- 등급 색상 G
    rarity_color_b INT DEFAULT 150,              -- 등급 색상 B
    -- 장비 능력치
    strength INT DEFAULT 0,           -- 근력 (공격력 증가)
    thievery INT DEFAULT 0,           -- 도벽 (클릭 시 골드 증가)
    experience INT DEFAULT 0,         -- 경험 (격파 골드량 증가)
    regeneration INT DEFAULT 0,       -- 재생 (분당 체력 회복)
    luck DECIMAL(5,2) DEFAULT 0.00,   -- 행운 (등급 확률 증가 %)
    credit INT DEFAULT 0,             -- 신용 (상점 할인 %)
    critical INT DEFAULT 0,           -- 치명 (크리티컬 확률 1~10%)
    greed INT DEFAULT 0,              -- 인색 (폐기 시 골드 회수 %)
    penetration DECIMAL(5,2) DEFAULT 0.00 COMMENT '불굴 (방어력 무시 %)',
    enhancement_level INT DEFAULT 0,  -- 강화 레벨
    is_equipped BOOLEAN DEFAULT FALSE,
    obtained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (slot_name) REFERENCES equipment_slots(slot_name)
);

-- 채팅 메시지 테이블
CREATE TABLE IF NOT EXISTS chat_messages (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    username VARCHAR(50) NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ========================================
-- 게임 데이터 테이블
-- ========================================

-- 업적 마스터 테이블
CREATE TABLE IF NOT EXISTS achievements (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    goal INT NOT NULL,
    goal_type VARCHAR(50) NOT NULL,
    reward_gold INT DEFAULT 0,
    reward_diamond INT DEFAULT 0,
    title_reward VARCHAR(100) DEFAULT NULL,
    display_order INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 칭호 마스터 테이블
CREATE TABLE IF NOT EXISTS titles (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    effect TEXT NOT NULL,
    display_order INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 스킬 마스터 테이블
CREATE TABLE IF NOT EXISTS skills (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    price INT NOT NULL,
    skill_type VARCHAR(50) DEFAULT 'passive',
    icon VARCHAR(100) DEFAULT NULL,
    display_order INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 아이템 마스터 테이블
CREATE TABLE IF NOT EXISTS items (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    item_type VARCHAR(50) NOT NULL,
    base_price INT NOT NULL,
    heal_hp INT DEFAULT 0,
    heal_mp INT DEFAULT 0,
    max_stack INT DEFAULT 99,
    icon VARCHAR(100) DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 장비 템플릿 테이블
CREATE TABLE IF NOT EXISTS equipment_templates (
    id INT PRIMARY KEY AUTO_INCREMENT,
    item_name VARCHAR(100) NOT NULL,
    slot_name VARCHAR(50) NOT NULL,
    rarity_name VARCHAR(20) NOT NULL,
    rarity_color_r INT DEFAULT 255,
    rarity_color_g INT DEFAULT 255,
    rarity_color_b INT DEFAULT 255,
    min_strength INT DEFAULT 0,
    max_strength INT DEFAULT 0,
    min_thievery INT DEFAULT 0,
    max_thievery INT DEFAULT 0,
    min_experience INT DEFAULT 0,
    max_experience INT DEFAULT 0,
    min_regeneration INT DEFAULT 0,
    max_regeneration INT DEFAULT 0,
    min_luck DECIMAL(5,2) DEFAULT 0.00,
    max_luck DECIMAL(5,2) DEFAULT 0.00,
    min_credit INT DEFAULT 0,
    max_credit INT DEFAULT 0,
    min_critical INT DEFAULT 0,
    max_critical INT DEFAULT 0,
    min_greed INT DEFAULT 0,
    max_greed INT DEFAULT 0,
    min_penetration DECIMAL(5,2) DEFAULT 0.00,
    max_penetration DECIMAL(5,2) DEFAULT 0.00,
    element VARCHAR(20) DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (slot_name) REFERENCES equipment_slots(slot_name)
);

-- 플레이어 스킬 슬롯 테이블
CREATE TABLE IF NOT EXISTS player_skills (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    skill_id VARCHAR(100) NOT NULL,
    slot_index INT NOT NULL,
    equipped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_slot (user_id, slot_index),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id)
);

-- 플레이어 인벤토리 테이블
CREATE TABLE IF NOT EXISTS player_inventory (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    item_id VARCHAR(100) NOT NULL,
    count INT DEFAULT 1,
    auto_use BOOLEAN DEFAULT FALSE,
    threshold DECIMAL(3,2) DEFAULT 0.50,
    UNIQUE KEY unique_item (user_id, item_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES items(id)
);

-- ========================================
-- 강화 시스템
-- ========================================

-- 강화 기록 테이블
CREATE TABLE IF NOT EXISTS enhancement_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    equipment_id INT NOT NULL,
    enhancement_level INT NOT NULL,
    success BOOLEAN NOT NULL,
    destroyed BOOLEAN DEFAULT FALSE,
    materials_used JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 강화 성공률 설정 테이블
CREATE TABLE IF NOT EXISTS enhancement_rates (
    level INT PRIMARY KEY,
    success_rate DECIMAL(5,2) NOT NULL,
    destroy_on_fail BOOLEAN DEFAULT FALSE,
    materials_required JSON,
    gold_cost INT DEFAULT 0
);

-- ========================================
-- 통계 및 로그 테이블
-- ========================================

-- 플레이 세션 로그 테이블
CREATE TABLE IF NOT EXISTS play_sessions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    session_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    session_end TIMESTAMP NULL,
    duration_seconds INT DEFAULT 0,
    gold_earned INT DEFAULT 0,
    diamond_earned INT DEFAULT 0,
    scarecrows_defeated INT DEFAULT 0,
    clicks_count INT DEFAULT 0,
    boxes_opened INT DEFAULT 0,
    deaths_count INT DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_session (user_id, session_start)
);

-- 거래/상점 기록 테이블
CREATE TABLE IF NOT EXISTS transaction_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    transaction_type VARCHAR(50) NOT NULL,
    item_id VARCHAR(100) DEFAULT NULL,
    item_name VARCHAR(100) DEFAULT NULL,
    quantity INT DEFAULT 1,
    gold_spent INT DEFAULT 0,
    diamond_spent INT DEFAULT 0,
    gold_gained INT DEFAULT 0,
    additional_info TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_transaction (user_id, created_at),
    INDEX idx_transaction_type (transaction_type)
);

-- 일일 통계 테이블
CREATE TABLE IF NOT EXISTS daily_statistics (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    stat_date DATE NOT NULL,
    total_gold_earned INT DEFAULT 0,
    total_diamond_earned INT DEFAULT 0,
    total_scarecrows_defeated INT DEFAULT 0,
    total_clicks INT DEFAULT 0,
    total_boxes_opened INT DEFAULT 0,
    total_play_time_seconds INT DEFAULT 0,
    max_scarecrow_level INT DEFAULT 0,
    achievements_completed INT DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_date (user_id, stat_date),
    INDEX idx_stat_date (stat_date)
);

-- 플레이어 소유 스킬 테이블
CREATE TABLE IF NOT EXISTS player_owned_skills (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    skill_id VARCHAR(100) NOT NULL,
    purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_skill (user_id, skill_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
);

-- ========================================
-- 버프 시스템
-- ========================================

-- player_buffs 테이블: 시간제한 버프 저장
CREATE TABLE IF NOT EXISTS player_buffs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    buff_id VARCHAR(50) NOT NULL,
    buff_name VARCHAR(100) NOT NULL,
    buff_icon VARCHAR(10) DEFAULT '✨',
    expire_timestamp BIGINT NOT NULL,  -- Unix timestamp (초 단위)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_buff (user_id, buff_id),  -- 사용자당 버프 ID 중복 방지
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 인덱스 추가 (검색 최적화)
-- CREATE INDEX idx_user_buffs ON player_buffs(user_id, expire_timestamp);

-- ========================================
-- 성향 시스템 (Alignment System)
-- ========================================

-- 성향 이벤트 테이블 (랜덤 인카운터)
CREATE TABLE IF NOT EXISTS alignment_events (
    id INT PRIMARY KEY AUTO_INCREMENT,
    event_title VARCHAR(200) NOT NULL COMMENT '이벤트 제목',
    event_description TEXT NOT NULL COMMENT '이벤트 설명',
    min_level INT DEFAULT 250 COMMENT '최소 레벨 요구사항',
    choice_a_text VARCHAR(200) NOT NULL COMMENT '선택지 A 텍스트',
    choice_a_alignment INT NOT NULL COMMENT '선택지 A 성향 변화',
    choice_a_reward TEXT COMMENT '선택지 A 보상 (JSON)',
    choice_b_text VARCHAR(200) NOT NULL COMMENT '선택지 B 텍스트',
    choice_b_alignment INT NOT NULL COMMENT '선택지 B 성향 변화',
    choice_b_reward TEXT COMMENT '선택지 B 보상 (JSON)',
    rarity VARCHAR(20) DEFAULT 'common' COMMENT '이벤트 희귀도',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 성향 이벤트 로그 (플레이어 선택 기록)
CREATE TABLE IF NOT EXISTS alignment_event_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    event_id INT NOT NULL,
    choice VARCHAR(1) NOT NULL COMMENT 'A 또는 B',
    alignment_change INT NOT NULL COMMENT '성향 변화량',
    previous_alignment INT NOT NULL COMMENT '이전 성향',
    new_alignment INT NOT NULL COMMENT '새 성향',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (event_id) REFERENCES alignment_events(id) ON DELETE CASCADE
);

-- ========================================
-- 암상인 시스템
-- ========================================

-- 암상인 판매 아이템 테이블
CREATE TABLE IF NOT EXISTS black_market_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category ENUM('potion', 'equipment', 'material', 'misc') NOT NULL COMMENT '카테고리',
    item_name VARCHAR(100) NOT NULL COMMENT '아이템 이름',
    item_type VARCHAR(50) COMMENT '장비 타입 (장비인 경우)',
    item_grade ENUM('언커먼', '커먼', '레어', '에픽', '레전드', '아티팩트', '미스틱') COMMENT '장비 등급',
    price INT NOT NULL COMMENT '판매 가격 (골드)',
    stock INT NOT NULL DEFAULT 1 COMMENT '재고 수량',
    description TEXT COMMENT '아이템 설명',
    icon VARCHAR(50) COMMENT '아이템 아이콘',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ========================================
-- 사전(로어) 시스템
-- ========================================

-- 몬스터 정보 테이블
CREATE TABLE IF NOT EXISTS lore_monsters (
    id INT PRIMARY KEY AUTO_INCREMENT,
    monster_name VARCHAR(100) NOT NULL UNIQUE COMMENT '몬스터 이름',
    level INT NOT NULL COMMENT '레벨',
    description TEXT NOT NULL COMMENT '설명',
    location VARCHAR(100) COMMENT '출현 지역',
    drop_items TEXT COMMENT '드랍 아이템 목록',
    special_abilities TEXT COMMENT '특수 능력',
    weakness VARCHAR(100) COMMENT '약점',
    image_path VARCHAR(255) COMMENT '이미지 경로',
    discovered BOOLEAN DEFAULT FALSE COMMENT '발견 여부',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- NPC 정보 테이블
CREATE TABLE IF NOT EXISTS lore_npcs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    npc_name VARCHAR(100) NOT NULL UNIQUE COMMENT 'NPC 이름',
    location VARCHAR(100) NOT NULL COMMENT '위치',
    role VARCHAR(100) NOT NULL COMMENT '역할',
    description TEXT NOT NULL COMMENT '설명',
    dialogue TEXT COMMENT '대사',
    quest_giver BOOLEAN DEFAULT FALSE COMMENT '퀘스트 제공 여부',
    shop_keeper BOOLEAN DEFAULT FALSE COMMENT '상점 운영 여부',
    image_path VARCHAR(255) COMMENT '이미지 경로',
    discovered BOOLEAN DEFAULT FALSE COMMENT '발견 여부',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 세계관 정보 테이블
CREATE TABLE IF NOT EXISTS lore_world (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(200) NOT NULL UNIQUE COMMENT '제목',
    category ENUM('history', 'location', 'story', 'legend', 'event') NOT NULL COMMENT '카테고리',
    description TEXT NOT NULL COMMENT '내용',
    related_quests JSON COMMENT '관련 퀘스트 ID 배열',
    related_npcs JSON COMMENT '관련 NPC ID 배열',
    unlock_level INT DEFAULT 1 COMMENT '해금 레벨',
    image_path VARCHAR(255) COMMENT '이미지 경로',
    discovered BOOLEAN DEFAULT FALSE COMMENT '발견 여부',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 유저별 발견한 로어 기록
CREATE TABLE IF NOT EXISTS user_lore_discovered (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    lore_type ENUM('monster', 'npc', 'world') NOT NULL COMMENT '로어 타입',
    lore_id INT NOT NULL COMMENT '로어 ID',
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_lore (user_id, lore_type, lore_id)
);



-- ========================================
-- 직업 시스템
-- ========================================

-- 직업 마스터 테이블
CREATE TABLE IF NOT EXISTS jobs (
    id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    icon VARCHAR(100) DEFAULT NULL,
    
    -- 기본 능력치 보너스
    base_hp_bonus INT DEFAULT 0,
    base_mp_bonus INT DEFAULT 0,
    base_attack_bonus INT DEFAULT 0,
    
    -- 성장 보너스 (레벨당)
    hp_per_level INT DEFAULT 0,
    mp_per_level INT DEFAULT 0,
    attack_per_level INT DEFAULT 0,
    
    -- 특수 능력
    special_ability TEXT DEFAULT NULL, -- JSON 형태로 특수 능력 설정
    
    -- 장비 제한
    allowed_equipment TEXT DEFAULT NULL, -- JSON 형태로 착용 가능 장비 목록
    
    -- 스킬 제한
    allowed_skills TEXT DEFAULT NULL, -- JSON 형태로 사용 가능 스킬 목록
    
    unlock_requirement VARCHAR(100) DEFAULT NULL, -- 해금 조건 (업적 ID 등)
    display_order INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 플레이어 직업 정보 테이블
CREATE TABLE IF NOT EXISTS player_jobs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    job_id VARCHAR(100) NOT NULL,
    job_level INT DEFAULT 1,
    job_exp INT DEFAULT 0,
    is_active BOOLEAN DEFAULT FALSE, -- 현재 활성화된 직업
    unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_job (user_id, job_id),
    INDEX idx_active_job (user_id, is_active)
);

-- ========================================
-- 길드 시스템 (미래 확장용)
-- ========================================

-- 길드 테이블
CREATE TABLE IF NOT EXISTS guilds (
    id INT PRIMARY KEY AUTO_INCREMENT,
    guild_name VARCHAR(100) NOT NULL UNIQUE,
    guild_description TEXT DEFAULT NULL,
    guild_level INT DEFAULT 1,
    guild_exp INT DEFAULT 0,
    max_members INT DEFAULT 30,
    guild_gold INT DEFAULT 0,
    created_by INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE
);

-- 길드 멤버 테이블
CREATE TABLE IF NOT EXISTS guild_members (
    id INT PRIMARY KEY AUTO_INCREMENT,
    guild_id INT NOT NULL,
    user_id INT NOT NULL,
    role VARCHAR(50) DEFAULT 'member', -- 'master', 'officer', 'member'
    contribution_points INT DEFAULT 0,
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (guild_id) REFERENCES guilds(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_guild (user_id),
    INDEX idx_guild_members (guild_id)
);

-- ========================================
-- 랭킹 시스템 (미래 확장용)
-- ========================================

-- 랭킹 스냅샷 테이블 (주간/월간 랭킹 저장)
CREATE TABLE IF NOT EXISTS ranking_snapshots (
    id INT PRIMARY KEY AUTO_INCREMENT,
    ranking_type VARCHAR(50) NOT NULL, -- 'weekly', 'monthly', 'all_time'
    ranking_category VARCHAR(50) NOT NULL, -- 'level', 'gold', 'scarecrows', 'achievements'
    user_id INT NOT NULL,
    rank_position INT NOT NULL,
    rank_value BIGINT NOT NULL, -- 랭킹 기준 값
    snapshot_date DATE NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_ranking (ranking_type, ranking_category, snapshot_date, rank_position)
);

-- ========================================
-- 인덱스 생성
-- ========================================
-- 참고: FOREIGN KEY, UNIQUE KEY, 테이블 정의 내 INDEX는 자동으로 생성됩니다.
-- 중복 인덱스를 방지하기 위해 테이블에 없는 인덱스만 추가합니다.

-- 테이블 정의에 이미 있는 인덱스:
-- - play_sessions: idx_user_session
-- - transaction_logs: idx_user_transaction, idx_transaction_type
-- - daily_statistics: idx_stat_date
-- - player_jobs: idx_active_job
-- - guild_members: idx_guild_members
-- - ranking_snapshots: idx_ranking

-- 검색 최적화를 위한 추가 인덱스만 생성
CREATE INDEX idx_alignment_min_level ON alignment_events(min_level);
CREATE INDEX idx_alignment_rarity ON alignment_events(rarity);
CREATE INDEX idx_event_logs_created ON alignment_event_logs(created_at);
CREATE INDEX idx_monster_level ON lore_monsters(level);
CREATE INDEX idx_npc_location ON lore_npcs(location);
CREATE INDEX idx_world_category ON lore_world(category);
CREATE INDEX idx_user_buffs_expire ON player_buffs(expire_timestamp);

-- ========================================
-- 기본 데이터 삽입
-- ========================================

-- 업적 데이터 삽입
INSERT INTO achievements (id, name, description, goal, goal_type, reward_gold, reward_diamond, title_reward, display_order) VALUES
-- 기본 업적
('first_blood', '첫 사냥', '허수아비 1마리 처치', 1, 'scarecrows_defeated', 100, 0, NULL, 1),
('beginner_hunter', '초보 사냥꾼', '허수아비 10마리 처치', 10, 'scarecrows_defeated', 500, 0, NULL, 2),
('veteran_hunter', '베테랑 사냥꾼', '허수아비 100마리 처치', 100, 'scarecrows_defeated', 5000, 10, 'title_veteran', 3),
('master_hunter', '마스터 사냥꾼', '허수아비 1000마리 처치', 1000, 'scarecrows_defeated', 50000, 100, 'title_master', 4),
('legendary_hunter', '전설의 사냥꾼', '허수아비 10000마리 처치', 10000, 'scarecrows_defeated', 500000, 1000, 'title_legend', 5),

-- 레벨 업적
('level_50', '중급자', '허수아비 레벨 50 달성', 50, 'scarecrow_level', 0, 50, NULL, 6),
('level_100', '정복자 입문', '허수아비 레벨 100 달성', 100, 'scarecrow_level', 0, 100, 'title_conqueror', 7),
('level_500', '고수', '허수아비 레벨 500 달성', 500, 'scarecrow_level', 0, 500, 'title_expert', 8),

-- 골드 업적
('rich_man', '부자', '골드 10만 보유', 100000, 'gold', 0, 50, NULL, 9),
('millionaire', '백만장자', '골드 100만 보유', 1000000, 'gold', 0, 500, 'title_millionaire', 10),

-- 장비 업적
('equipment_collector', '장비 수집가', '장비 10개 획득', 10, 'total_equipment', 0, 30, NULL, 11),
('legendary_equipment', '전설의 장비', '전설 등급 장비 1개 획득', 1, 'legendary_equipment', 0, 100, 'title_legendary', 12),

-- 특수 업적
('death_survivor', '불사조', '사망 후 10번 부활', 10, 'revive_count', 0, 200, 'title_phoenix', 13),
('special_hunter', '특수 사냥꾼', '특수 허수아비 50마리 처치', 50, 'special_scarecrows', 0, 150, 'title_special_hunter', 14),
('skill_master', '스킬 마스터', '스킬 5개 보유', 5, 'total_skills', 0, 100, 'title_skill_master', 15)
ON DUPLICATE KEY UPDATE name=VALUES(name);

-- 칭호 데이터 삽입
INSERT INTO titles (id, name, description, effect, display_order) VALUES
('title_veteran', '베테랑', '100마리를 처치한 사냥꾼', '경험 능력치 +50', 1),
('title_master', '마스터', '1000마리를 처치한 숙련자', '경험 능력치 +100, 공격력 +5', 2),
('title_legend', '전설', '10000마리를 처치한 전설적인 존재', '경험 능력치 +200, 공격력 +10', 3),
('title_conqueror', '정복자', '레벨 100을 달성한 정복자', '근력 능력치 +50', 4),
('title_expert', '고수', '레벨 500을 달성한 고수', '모든 능력치 +10', 5),
('title_millionaire', '백만장자', '백만 골드를 보유한 부자', '골드 획득량 +10%', 6),
('title_legendary', '레전더리', '전설 장비를 획득한 자', '행운 +5%', 7),
('title_phoenix', '불사조', '10번 부활한 불굴의 의지', '최대 체력 +50', 8),
('title_special_hunter', '특수 사냥꾼', '특수 허수아비 전문가', '크리티컬 확률 +5%', 9),
('title_skill_master', '스킬 마스터', '5개의 스킬을 보유한 자', '스킬 효과 +10%', 10)
ON DUPLICATE KEY UPDATE name=VALUES(name);

-- 스킬 데이터 삽입
INSERT INTO skills (id, name, description, price, skill_type, icon, display_order) VALUES
('critical_boost', '치명의 달인', '크리티컬 확률 +10%, 크리티컬 데미지 3배', 100, 'passive', 'critical.png', 1),
('life_drain', '생명 흡수', '데미지의 5%만큼 체력 회복', 150, 'passive', 'lifedrain.png', 2),
('gold_rush', '골드 러시', '격파 골드 +50%', 200, 'passive', 'goldrush.png', 3),
('one_hit_teacher', '일타강사', '100번 공격 시 10회 동안 공격력 +10', 250, 'passive', 'teacher.png', 4),
('combo_master', '콤보 마스터', '5회 연속 공격 시 다음 공격 +50%', 300, 'passive', 'combo.png', 5)
ON DUPLICATE KEY UPDATE name=VALUES(name);

-- 아이템 데이터 삽입
INSERT INTO items (id, name, description, item_type, base_price, heal_hp, heal_mp, max_stack, icon) VALUES
-- 포션 아이템
('hp_potion_01', '체력 포션', '체력을 50 회복합니다', 'potion', 1000, 50, 0, 99, 'hp_potion_01.jpg'),
('mp_potion_01', '마력 포션', '마력을 30 회복합니다', 'potion', 80, 0, 30, 99, 'mp_potion_01.jpg'),

-- 강화 재료
('material_iron_ore', '철광석', '장비 강화에 사용되는 기본 재료', 'material', 100, 0, 0, 99, '[철]'),
('material_iron_ingot', '철괴', '제련된 철. 중급 강화에 필요', 'material', 500, 0, 0, 99, '[괴]'),
('material_magic_crystal', '마력 수정', '마력이 깃든 수정. 고급 강화에 필요', 'material', 1000, 0, 0, 99, '[정]'),
('material_enhancement_stone', '강화석', '강화 성공률을 높여주는 특수 재료', 'material', 2000, 0, 0, 99, '[강]'),
('material_dragon_scale', '드래곤 비늘', '전설의 재료. 최고급 강화에 필요', 'material', 5000, 0, 0, 99, '[용]')
ON DUPLICATE KEY UPDATE name=VALUES(name);

-- 강화 성공률 데이터 삽입
INSERT INTO enhancement_rates (level, success_rate, destroy_on_fail, materials_required, gold_cost) VALUES
(0, 100.00, FALSE, '{"material_iron_ore": 1}', 100),
(1, 95.00, FALSE, '{"material_iron_ore": 2}', 200),
(2, 90.00, FALSE, '{"material_iron_ore": 3}', 400),
(3, 85.00, FALSE, '{"material_iron_ingot": 1}', 800),
(4, 80.00, FALSE, '{"material_iron_ingot": 2}', 1600),
(5, 75.00, TRUE, '{"material_iron_ingot": 3, "material_magic_crystal": 1}', 3200),
(6, 70.00, TRUE, '{"material_magic_crystal": 2}', 6400),
(7, 65.00, TRUE, '{"material_magic_crystal": 3}', 12800),
(8, 60.00, TRUE, '{"material_magic_crystal": 4, "material_dragon_scale": 1}', 25600),
(9, 55.00, TRUE, '{"material_dragon_scale": 2}', 51200),
(10, 50.00, TRUE, '{"material_dragon_scale": 3, "material_enhancement_stone": 1}', 102400)
ON DUPLICATE KEY UPDATE success_rate=VALUES(success_rate);

-- 성향 이벤트 데이터 삽입
INSERT INTO alignment_events (event_title, event_description, min_level, 
    choice_a_text, choice_a_alignment, choice_a_reward,
    choice_b_text, choice_b_alignment, choice_b_reward, rarity) 
VALUES
-- 선/악 이벤트
('길 잃은 여행자', '길을 잃은 여행자가 도움을 요청합니다.', 250,
    '친절하게 길을 안내해준다', 10, '{"gold": 5000}',
    '무시하고 지나간다', -5, '{"gold": 0}', 'common'),

('상인의 물건', '상인이 물건을 떨어뜨렸습니다.', 250,
    '주워서 돌려준다', 15, '{"diamond": 10}',
    '슬쩍 챙긴다', -15, '{"gold": 10000}', 'common'),

('부상당한 허수아비', '부상당한 특수 허수아비를 발견했습니다.', 300,
    '치료해준다', 20, '{"hp": 50}',
    '마무리한다', -20, '{"gold": 8000}', 'uncommon'),

('고아원 기부', '고아원에서 기부를 요청합니다.', 350,
    '골드 10000을 기부한다', 25, '{"luck": 2}',
    '거절한다', -10, '{"gold": 0}', 'uncommon'),

('마을 방어', '마을이 몬스터의 습격을 받고 있습니다!', 400,
    '마을을 방어한다', 30, '{"diamond": 50, "gold": 20000}',
    '도망친다', -25, '{"gold": 5000}', 'rare'),

('도적단 습격', '도적단이 당신을 습격했습니다.', 450,
    '정당방위로 물리친다', 5, '{"gold": 15000}',
    '같이 악행을 저지른다', -30, '{"gold": 25000}', 'rare'),

('신비한 제단', '신비한 제단에서 힘을 느낍니다.', 500,
    '정의로운 힘을 받는다', 35, '{"strength": 20, "critical": 5}',
    '사악한 힘을 받는다', -35, '{"strength": 30, "greed": 10}', 'epic'),

('천사의 시험', '천사가 당신의 마음을 시험합니다.', 600,
    '순수한 마음을 보인다', 40, '{"diamond": 100, "luck": 5}',
    '거짓된 모습을 보인다', -20, '{"gold": 50000}', 'epic'),

('악마의 유혹', '악마가 강력한 힘을 제안합니다.', 700,
    '유혹을 거절한다', 50, '{"diamond": 150}',
    '유혹에 넘어간다', -50, '{"strength": 50, "critical": 10}', 'legendary'),

('세계의 균형', '세계의 균형이 무너지고 있습니다.', 800,
    '선의 편에 선다', 60, '{"diamond": 200, "regeneration": 50}',
    '악의 편에 선다', -60, '{"gold": 100000, "penetration": 5}', 'legendary')
ON DUPLICATE KEY UPDATE event_title=VALUES(event_title);

-- 암상인 아이템 샘플 데이터
INSERT INTO black_market_items (category, item_name, item_type, item_grade, price, stock, description, icon) VALUES
-- 포션
('potion', '고급 체력 포션', NULL, NULL, 500, 3, 'HP +150 회복', '🧪'),
('potion', '고급 마력 포션', NULL, NULL, 400, 3, 'MP +80 회복', '💧'),
('potion', '전설 체력 포션', NULL, NULL, 2000, 1, 'HP 완전 회복', '⚗️'),
('potion', '전설 마력 포션', NULL, NULL, 1500, 1, 'MP 완전 회복', '🔮'),

-- 장비 (랜덤 능력치로 생성될 예정)
('equipment', '흑시장 투구', '투구', '에픽', 15000, 1, '암상인이 몰래 가져온 투구', '🎩'),
('equipment', '흑시장 갑옷', '갑옷', '에픽', 20000, 1, '암상인이 몰래 가져온 갑옷', '👕'),
('equipment', '흑시장 무기', '주무기', '레전드', 50000, 1, '암상인이 몰래 가져온 무기', '⚔️'),
('equipment', '흑시장 반지', '반지', '에픽', 12000, 1, '암상인이 몰래 가져온 반지', '💍'),

-- 재료
('material', '강화석 (중급)', NULL, NULL, 3000, 5, '장비 강화에 사용', '💎'),
('material', '강화석 (고급)', NULL, NULL, 10000, 2, '고급 장비 강화에 사용', '💠'),
('material', '신비한 파편', NULL, NULL, 5000, 3, '특별한 용도로 사용 가능', '✨'),

-- 기타
('misc', '행운의 부적', NULL, NULL, 8000, 1, '1시간 동안 행운 +5%', '🍀'),
('misc', '경험의 책', NULL, NULL, 6000, 2, '1시간 동안 경험치 획득 +20%', '📖'),
('misc', '황금 열쇠', NULL, NULL, 15000, 1, '특별한 보상 상자를 열 수 있음', '🔑')
ON DUPLICATE KEY UPDATE item_name=VALUES(item_name);

-- 로어 몬스터 샘플 데이터
INSERT INTO lore_monsters (monster_name, level, description, location, drop_items, special_abilities, weakness, discovered) VALUES
('썩은쥐', 1, '하수구에 서식하는 오염된 쥐. 약하지만 빠르게 움직인다.', '하수구 던전', '썩은 고기, 쥐가죽', '질병 전파 (5% 확률)', '화염', TRUE),
('머미', 5, '고대 무덤에서 깨어난 언데드. 느리지만 강한 방어력을 가진다.', '고대 무덤', '붕대, 고대 유물', '저주 (10초간 공격력 -20%)', '신성 속성', TRUE),
('해골', 10, '저주받은 전사의 유골. 검술에 능하며 빠른 공격을 한다.', '묘지', '뼈조각, 낡은 검', '연속 공격 (3타)', '둔기', TRUE),
('플라워', 3, '독성 꽃 몬스터. 독 공격을 사용한다.', '하수구 던전', '독성 꽃잎, 씨앗', '중독 (5초간 HP -10/초)', '불', TRUE),
('고블린', 15, '작지만 영리한 몬스터. 집단으로 행동한다.', '숲', '고블린 코인, 조잡한 무기', '무리 소환 (2~3마리)', '광역 공격', FALSE),
('오크', 25, '강력한 힘을 가진 전사. 공격력이 높다.', '산', '오크 가죽, 전사의 도끼', '분노 (HP 50% 이하 시 공격력 +50%)', '마법', FALSE),
('드래곤', 100, '전설의 용. 강력한 화염 브레스를 사용한다.', '용의 둥지', '용의 비늘, 용의 심장', '화염 브레스 (광역 피해)', '얼음', FALSE)
ON DUPLICATE KEY UPDATE monster_name=monster_name;

-- 로어 NPC 샘플 데이터
INSERT INTO lore_npcs (npc_name, location, role, description, dialogue, quest_giver, shop_keeper, discovered) VALUES
('대장간 주인', '마을', '대장장이', '장비를 강화해주는 숙련된 대장장이. 수십 년간 마을을 지켜왔다.', '어서오게! 무기를 강화해드리죠.', FALSE, TRUE, TRUE),
('상인 길드', '시장', '상인', '희귀한 아이템을 거래하는 상인 조합. 다양한 물품을 취급한다.', '좋은 물건 많습니다!', FALSE, TRUE, TRUE),
('마을 촌장', '마을', '촌장', '마을의 지도자. 용사를 찾고 있다.', '용사님, 마을을 구해주십시오!', TRUE, FALSE, TRUE),
('연금술사', '마을', '연금술사', '포션과 마법 물약을 제조하는 연금술사.', '마법의 힘이 필요하신가요?', TRUE, TRUE, FALSE),
('수호자', '신전', '수호자', '고대 신전을 지키는 신비로운 존재.', '시련을 통과하라...', TRUE, FALSE, FALSE)
ON DUPLICATE KEY UPDATE npc_name=npc_name;

-- 로어 세계관 샘플 데이터
INSERT INTO lore_world (title, category, description, unlock_level, discovered) VALUES
('유토피아의 역사', 'history', '오래전 번영했던 왕국이 악의 세력에 의해 몰락했다. 왕국의 마지막 희망인 허수아비가 저주를 받아 괴물로 변했고, 용사가 나타나 저주를 풀어줘야 한다.', 1, TRUE),
('허수아비의 저주', 'legend', '마을을 지키던 허수아비가 사악한 마법사의 저주를 받았다. 저주를 풀기 위해서는 7개의 고대 유물을 모아야 한다.', 1, TRUE),
('하수구 던전', 'location', '마을 지하에 위치한 버려진 하수구. 오염된 괴물들이 서식하고 있다. 레벨 100 이상부터 입장 가능.', 100, TRUE),
('고대 유물', 'story', '왕국 시대의 강력한 마법이 담긴 유물들. 각각 고유한 능력을 가지고 있다.', 50, FALSE),
('용의 둥지', 'location', '전설의 용이 살고 있는 화산. 레벨 1000 이상의 용사만 도전할 수 있다.', 1000, FALSE),
('대재앙', 'event', '500년 전 일어난 대재앙으로 왕국이 멸망했다. 그 흔적이 여전히 곳곳에 남아있다.', 200, FALSE)
ON DUPLICATE KEY UPDATE title=title;

