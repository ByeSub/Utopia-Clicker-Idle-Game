-- 효과 애니메이션 설정 테이블
CREATE TABLE IF NOT EXISTS effect_animations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) UNIQUE NOT NULL COMMENT '효과 이름 (hit, critical, skill_fire 등)',
    description VARCHAR(255) COMMENT '효과 설명',
    file_path VARCHAR(255) NOT NULL COMMENT '이미지 파일 경로',
    frame_count INT NOT NULL DEFAULT 1 COMMENT '총 프레임 수',
    grid_cols INT NOT NULL DEFAULT 1 COMMENT '가로 프레임 수',
    grid_rows INT NOT NULL DEFAULT 1 COMMENT '세로 프레임 수',
    scale_width INT NOT NULL DEFAULT 64 COMMENT '게임 내 너비',
    scale_height INT NOT NULL DEFAULT 64 COMMENT '게임 내 높이',
    frame_speed FLOAT NOT NULL DEFAULT 0.05 COMMENT '프레임 전환 속도 (초)',
    is_active BOOLEAN NOT NULL DEFAULT TRUE COMMENT '사용 여부',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 기본 효과 데이터 삽입
INSERT INTO effect_animations (name, description, file_path, frame_count, grid_cols, grid_rows, scale_width, scale_height, frame_speed) VALUES
('hit', '타격 효과', 'images/skills/Effect Animation Sprite - hit.png', 7, 7, 1, 400, 400, 0.06),
('critical', '크리티컬 효과', 'images/skills/Effect Animation Sprite - hit.png', 7, 7, 1, 400, 400, 0.06),
('mercenary_hit', '용병 타격 효과', 'images/skills/Effect Animation Sprite - hit.png', 7, 7, 1, 150, 150, 0.05),
('mercenary_slash', '용병 베기 효과', 'images/skills/Effect Animation Sprite - hit.png', 7, 7, 1, 200, 200, 0.04)
ON DUPLICATE KEY UPDATE
    file_path = VALUES(file_path),
    frame_count = VALUES(frame_count),
    grid_cols = VALUES(grid_cols),
    grid_rows = VALUES(grid_rows),
    scale_width = VALUES(scale_width),
    scale_height = VALUES(scale_height),
    frame_speed = VALUES(frame_speed);

-- 인덱스 생성 (이미 존재하면 에러 무시)
-- CREATE INDEX idx_effect_name ON effect_animations(name);
-- CREATE INDEX idx_effect_active ON effect_animations(is_active);
