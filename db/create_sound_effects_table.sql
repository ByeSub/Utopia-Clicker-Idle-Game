-- 스킬 사운드 이펙트 관리 테이블
CREATE TABLE IF NOT EXISTS sound_effects (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE COMMENT '사운드 이름 (skill에서 참조)',
    file_path VARCHAR(255) NOT NULL COMMENT '사운드 파일 경로 (sounds/ 기준)',
    description TEXT COMMENT '사운드 설명',
    volume FLOAT DEFAULT 1.0 COMMENT '볼륨 (0.0 ~ 1.0)',
    is_active TINYINT(1) DEFAULT 1 COMMENT '활성화 여부',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- skills 테이블에 sound_effect 컬럼 추가 (이미 존재하면 에러 발생하므로 수동으로 확인 필요)
-- ALTER TABLE skills ADD COLUMN sound_effect VARCHAR(100) NULL COMMENT '사운드 이펙트 이름 (sound_effects.name 참조)';

-- 안전하게 컬럼 추가 (존재하지 않을 때만)
SET @sql = IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
     WHERE TABLE_SCHEMA = 'game_db' 
     AND TABLE_NAME = 'skills' 
     AND COLUMN_NAME = 'sound_effect') = 0,
    'ALTER TABLE skills ADD COLUMN sound_effect VARCHAR(100) NULL COMMENT ''사운드 이펙트 이름 (sound_effects.name 참조)''',
    'SELECT ''sound_effect column already exists'' AS message'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 인덱스 추가
CREATE INDEX idx_sound_name ON sound_effects(name);
CREATE INDEX idx_sound_active ON sound_effects(is_active);

-- 기본 사운드 샘플 데이터 (실제 폴더 구조 기반)
-- se/ 폴더: 효과음 (Sound Effects)
-- me/ 폴더: 음악 효과 (Music Effects)
-- bgs/ 폴더: 배경음 (Background Sounds)

INSERT INTO sound_effects (name, file_path, description, volume) VALUES
-- 공격 사운드
('attack1', 'se/Attack1.ogg', '공격 소리 1', 0.8),
('attack2', 'se/Attack2.ogg', '공격 소리 2', 0.8),
('attack3', 'se/Attack3.ogg', '공격 소리 3', 0.8),
('slash1', 'se/Slash1.ogg', '베기 1', 0.8),
('slash2', 'se/Slash2.ogg', '베기 2', 0.8),
('slash3', 'se/Slash3.ogg', '베기 3', 0.8),
('sword1', 'se/Sword1.ogg', '검 소리 1', 0.8),
('sword2', 'se/Sword2.ogg', '검 소리 2', 0.8),

-- 마법 사운드
('magic1', 'se/Magic1.ogg', '마법 1', 0.7),
('magic2', 'se/Magic2.ogg', '마법 2', 0.7),
('magic3', 'se/Magic3.ogg', '마법 3', 0.7),
('magic4', 'se/Magic4.ogg', '마법 4', 0.7),

-- 스킬 사운드
('skill1', 'se/Skill1.ogg', '스킬 1', 0.8),
('skill2', 'se/Skill2.ogg', '스킬 2', 0.8),
('skill3', 'se/Skill3.ogg', '스킬 3', 0.8),

-- 힐 사운드
('heal1', 'se/Heal1.ogg', '힐 1', 0.6),
('heal2', 'se/Heal2.ogg', '힐 2', 0.6),
('heal3', 'se/Heal3.ogg', '힐 3', 0.6),
('recovery', 'se/Recovery.ogg', '회복', 0.6),

-- 번개/천둥 사운드
('thunder1', 'se/Thunder1.ogg', '번개 1', 0.8),
('thunder2', 'se/Thunder2.ogg', '번개 2', 0.8),
('thunder3', 'se/Thunder3.ogg', '번개 3', 0.8),
('thunder4', 'se/Thunder4.ogg', '번개 4', 0.8),
('thunder5', 'se/Thunder5.ogg', '번개 5', 0.8),

-- 폭발 사운드
('explosion1', 'se/Explosion1.ogg', '폭발 1', 0.9),
('explosion2', 'se/Explosion2.ogg', '폭발 2', 0.9),

-- 불 사운드
('fire1', 'se/Fire1.ogg', '불 1', 0.7),
('fire2', 'se/Fire2.ogg', '불 2', 0.7),
('fire3', 'se/Fire3.ogg', '불 3', 0.7),

-- 얼음 사운드
('ice1', 'se/Ice1.ogg', '얼음 1', 0.7),
('ice2', 'se/Ice2.ogg', '얼음 2', 0.7),
('ice3', 'se/Ice3.ogg', '얼음 3', 0.7),

-- 물 사운드
('water1', 'se/Water1.ogg', '물 1', 0.7),
('water2', 'se/Water2.ogg', '물 2', 0.7),
('water3', 'se/Water3.ogg', '물 3', 0.7),

-- 바람 사운드
('wind1', 'se/Wind1.ogg', '바람 1', 0.6),
('wind2', 'se/Wind2.ogg', '바람 2', 0.6),
('wind3', 'se/Wind3.ogg', '바람 3', 0.6),

-- 땅 사운드
('earth1', 'se/Earth1.ogg', '땅 1', 0.7),
('earth2', 'se/Earth2.ogg', '땅 2', 0.7),
('earth3', 'se/Earth3.ogg', '땅 3', 0.7),

-- 어둠 사운드
('darkness1', 'se/Darkness1.ogg', '어둠 1', 0.7),
('darkness2', 'se/Darkness2.ogg', '어둠 2', 0.7),
('darkness3', 'se/Darkness3.ogg', '어둠 3', 0.7),

-- 신성 사운드
('saint1', 'se/Saint1.ogg', '신성 1', 0.7),
('saint2', 'se/Saint2.ogg', '신성 2', 0.7),
('saint3', 'se/Saint3.ogg', '신성 3', 0.7),

-- 데미지 사운드
('damage1', 'se/Damage1.ogg', '피해 1', 0.7),
('damage2', 'se/Damage2.ogg', '피해 2', 0.7),
('damage3', 'se/Damage3.ogg', '피해 3', 0.7),

-- 흡수 사운드
('absorb1', 'se/Absorb1.ogg', '흡수 1', 0.7),
('absorb2', 'se/Absorb2.ogg', '흡수 2', 0.7),

-- 강화 사운드
('powerup', 'se/Powerup.ogg', '파워업', 0.7),
('equip1', 'se/Equip1.ogg', '장착 1', 0.6),
('equip2', 'se/Equip2.ogg', '장착 2', 0.6),

-- UI 사운드
('decision1', 'se/Decision1.ogg', '결정 1', 0.5),
('decision2', 'se/Decision2.ogg', '결정 2', 0.5),
('cursor1', 'se/Cursor1.ogg', '커서 1', 0.4),
('cursor2', 'se/Cursor2.ogg', '커서 2', 0.4),
('cancel1', 'se/Cancel1.ogg', '취소 1', 0.5),
('cancel2', 'se/Cancel2.ogg', '취소 2', 0.5),

-- 아이템 사운드
('item1', 'se/Item1.ogg', '아이템 1', 0.6),
('item2', 'se/Item2.ogg', '아이템 2', 0.6),
('item3', 'se/Item3.ogg', '아이템 3', 0.6),
('coin', 'se/Coin.ogg', '코인', 0.6),
('chest1', 'se/Chest1.ogg', '상자 열기 1', 0.7),
('chest2', 'se/Chest2.ogg', '상자 열기 2', 0.7),

-- 승리/패배 사운드
('victory1', 'me/Victory1.ogg', '승리 1', 0.7),
('victory2', 'me/Victory2.ogg', '승리 2', 0.7),
('defeat1', 'me/Defeat1.ogg', '패배 1', 0.6),
('defeat2', 'me/Defeat2.ogg', '패배 2', 0.6),

-- 팡파레
('fanfare1', 'me/Fanfare1.ogg', '팡파레 1', 0.7),
('fanfare2', 'me/Fanfare2.ogg', '팡파레 2', 0.7)

ON DUPLICATE KEY UPDATE file_path=VALUES(file_path), description=VALUES(description);
