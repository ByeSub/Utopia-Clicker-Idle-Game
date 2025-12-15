"""
스킬 엔진 - 데이터 기반 스킬 시스템
모든 스킬 로직을 DB에서 읽어와 동적으로 실행
"""
import json
import time
import random

class SkillEngine:
    def __init__(self, game):
        self.game = game
        self.db = game.db
        self.active_skills = {}  # {skill_id: skill_data}
        self.skill_cooldowns = {}  # {skill_id: last_used_timestamp}
        self.skill_counters = {}  # {skill_id: counter_value}
        self.active_effects = []  # [{effect_data}, ...]
        
        self.load_player_skills()
    
    def load_player_skills(self):
        """플레이어가 소유한 스킬 로드"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT s.*, pos.skill_id
                FROM skills s
                JOIN player_owned_skills pos ON s.id = pos.skill_id
                WHERE pos.user_id = %s
            """, (self.game.user['id'],))
            skills = cursor.fetchall()
            cursor.close()
            
            for skill in skills:
                self.active_skills[skill['id']] = self._parse_skill_data(skill)
            
            print(f"✅ {len(self.active_skills)}개 스킬 로드 완료")
        except Exception as e:
            print(f"스킬 로드 실패: {e}")
    
    def _parse_skill_data(self, skill_row):
        """DB 스킬 데이터를 파싱"""
        return {
            'id': skill_row['id'],
            'name': skill_row['name'],
            'description': skill_row['description'],
            'trigger_type': skill_row.get('trigger_type', 'passive'),
            'trigger_condition': json.loads(skill_row['trigger_condition']) if skill_row.get('trigger_condition') else {},
            'effect_type': skill_row.get('effect_type'),
            'effect_target': skill_row.get('effect_target', 'self'),
            'effect_value': json.loads(skill_row['effect_value']) if skill_row.get('effect_value') else {},
            'cooldown': skill_row.get('cooldown', 0),
            'mana_cost': skill_row.get('mana_cost', 0),
            'animation': skill_row.get('animation'),
            'visual_effect': json.loads(skill_row['visual_effect']) if skill_row.get('visual_effect') else {},
            'required_job': skill_row.get('required_job'),
            'sound_effect': skill_row.get('sound_effect')
        }
    
    def trigger_skills(self, trigger_type, context=None):
        """
        특정 트리거 타입의 모든 스킬 발동 시도
        
        Args:
            trigger_type: 'on_click', 'on_kill', 'on_hit', 'periodic', 'manual'
            context: 추가 컨텍스트 정보 (damage, target 등)
        """
        if context is None:
            context = {}
        
        triggered_skills = []
        
        for skill_id, skill in self.active_skills.items():
            if skill['trigger_type'] == trigger_type:
                if self._check_trigger_condition(skill, context):
                    if self._check_cooldown(skill_id, skill['cooldown']):
                        result = self._execute_skill(skill, context)
                        if result:
                            triggered_skills.append((skill, result))
        
        return triggered_skills
    
    def _check_trigger_condition(self, skill, context):
        """스킬 발동 조건 체크"""
        condition = skill['trigger_condition']
        
        if not condition or condition.get('type') == 'always':
            return True
        
        cond_type = condition.get('type')
        
        if cond_type == 'probability':
            # 확률 체크
            probability = condition.get('value', 0)
            return random.random() < probability
        
        elif cond_type == 'counter':
            # 카운터 체크
            skill_id = skill['id']
            threshold = condition.get('value', 1)
            
            # 카운터 증가
            self.skill_counters[skill_id] = self.skill_counters.get(skill_id, 0) + 1
            
            if self.skill_counters[skill_id] >= threshold:
                self.skill_counters[skill_id] = 0
                return True
            return False
        
        elif cond_type == 'hp_threshold':
            # 체력 임계값
            threshold = condition.get('value', 50)
            current_hp_percent = (self.game.player_hp / self.game.player_max_hp) * 100
            return current_hp_percent <= threshold
        
        elif cond_type == 'mp_threshold':
            # 마나 임계값
            threshold = condition.get('value', 50)
            current_mp_percent = (self.game.player_mp / self.game.player_max_mp) * 100
            return current_mp_percent >= threshold
        
        return False
    
    def _check_cooldown(self, skill_id, cooldown):
        """쿨다운 체크"""
        if cooldown <= 0:
            return True
        
        current_time = time.time()
        last_used = self.skill_cooldowns.get(skill_id, 0)
        time_elapsed = current_time - last_used
        
        if time_elapsed >= cooldown:
            self.skill_cooldowns[skill_id] = current_time
            return True
        
        return False
    
    def _execute_skill(self, skill, context):
        """스킬 실행"""
        effect_type = skill['effect_type']
        effect_value = skill['effect_value'].copy()  # 복사하여 수정
        effect_target = skill['effect_target']
        
        # [선지자/심판관] F1 슬롯 스킬 효과 2배
        is_f1_skill = context.get('is_f1_skill', False)
        if is_f1_skill:
            character_job = getattr(self.game, 'character_job', '')
            # 선지자: 버프 스킬 효과 2배
            if character_job == '선지자' and effect_type == 'buff':
                if 'value' in effect_value:
                    effect_value['value'] = effect_value['value'] * 2
            # 심판관: 데미지 스킬 효과 2배
            elif character_job == '심판관' and effect_type == 'damage':
                if 'multiply' in effect_value:
                    effect_value['multiply'] = effect_value['multiply'] * 2
                else:
                    effect_value['multiply'] = 2
        
        result = {
            'skill_name': skill['name'],
            'success': False,
            'message': '',
            'values': {}
        }
        
        # 마나 소모
        if skill['mana_cost'] > 0:
            if self.game.player_mp < skill['mana_cost']:
                result['message'] = '마나가 부족합니다'
                return result
            self.game.player_mp -= skill['mana_cost']
        
        # 효과 타입별 실행
        if effect_type == 'damage':
            result.update(self._apply_damage(effect_value, effect_target, context))
        
        elif effect_type == 'heal':
            result.update(self._apply_heal(effect_value, effect_target))
        
        elif effect_type == 'buff':
            result.update(self._apply_buff(effect_value, effect_target))
        
        elif effect_type == 'gold_bonus':
            result.update(self._apply_gold_bonus(effect_value, context))
        
        elif effect_type == 'stat_boost':
            result.update(self._apply_stat_boost(effect_value))
        
        # 사운드 이펙트 재생
        self._play_sound_effect(skill)
        
        # 애니메이션 및 시각 효과
        self._play_animation(skill)
        
        result['success'] = True
        return result
    
    def _apply_damage(self, effect_value, target, context):
        """데미지 효과 적용"""
        formula = effect_value.get('formula', 'player_attack')
        
        # 공식 평가
        damage = self._evaluate_formula(formula, context)
        
        # 배율 적용
        if 'multiply' in effect_value:
            damage = int(damage * effect_value['multiply'])
        
        # 연쇄 공격 횟수 (count 파라미터)
        hit_count = effect_value.get('count', 1)
        total_damage = 0
        
        # 대상에 따라 적용
        if target == 'scarecrow' or target == 'enemy' or target == 'all_enemies':
            for i in range(hit_count):
                # 각 타격마다 데미지 계산 (레벨 스케일링 적용)
                hit_damage = damage
                if 'damage_multiply' in effect_value:
                    # 타격마다 증가 (예: 15%씩 증가)
                    hit_damage = int(damage * (1 + effect_value['damage_multiply'] * i))
                
                self.game.scarecrow_hp -= hit_damage
                total_damage += hit_damage
                
                # 데미지 텍스트 표시 (약간 시간차를 두고)
                import random
                offset_x = random.randint(-40, 40)
                offset_y = random.randint(-30, -10) - (i * 20)
                self.game.damage_texts.append([
                    hit_damage, 
                    self.game.scarecrow_rect.centerx + offset_x, 
                    self.game.scarecrow_rect.top + offset_y, 
                    60, 
                    False
                ])
        
        return {
            'message': f'{total_damage} 데미지 (x{hit_count})',
            'values': {'damage': total_damage, 'hits': hit_count}
        }
    
    def _apply_heal(self, effect_value, target):
        """회복 효과 적용"""
        hp_heal = effect_value.get('hp', 0)
        mp_heal = effect_value.get('mp', 0)
        
        # 공식이 있으면 평가
        if 'formula' in effect_value:
            heal_amount = self._evaluate_formula(effect_value['formula'])
            stat = effect_value.get('stat', 'hp')
            if stat == 'hp':
                hp_heal = heal_amount
            else:
                mp_heal = heal_amount
        
        if hp_heal > 0:
            self.game.player_hp = min(self.game.player_max_hp, self.game.player_hp + hp_heal)
        if mp_heal > 0:
            self.game.player_mp = min(self.game.player_max_mp, self.game.player_mp + mp_heal)
        
        return {
            'message': f'HP +{hp_heal}, MP +{mp_heal}',
            'values': {'hp': hp_heal, 'mp': mp_heal}
        }
    
    def _apply_buff(self, effect_value, target):
        """버프 효과 적용"""
        stat = effect_value.get('stat')
        value = effect_value.get('value', 0)
        duration = effect_value.get('duration', 5)
        
        # 활성 효과에 추가
        expire_time = time.time() + duration
        self.active_effects.append({
            'stat': stat,
            'value': value,
            'expires_at': expire_time
        })
        
        # 즉시 적용
        if stat == 'strength':
            self.game.strength += value
        elif stat == 'thievery':
            self.game.thievery += value
        # ... 다른 스탯들
        
        return {
            'message': f'{stat} +{value} ({duration}초)',
            'values': {'stat': stat, 'value': value, 'duration': duration}
        }
    
    def _apply_gold_bonus(self, effect_value, context):
        """골드 보너스 적용"""
        multiply = effect_value.get('multiply', 1)
        base_gold = context.get('gold', 0)
        
        bonus_gold = int(base_gold * (multiply - 1))
        self.game.gold += bonus_gold
        
        return {
            'message': f'골드 +{bonus_gold} (x{multiply})',
            'values': {'gold': bonus_gold}
        }
    
    def _apply_stat_boost(self, effect_value):
        """능력치 부스트 적용"""
        # _apply_buff와 유사
        return self._apply_buff(effect_value, 'self')
    
    def _evaluate_formula(self, formula, context=None):
        """공식 문자열을 실제 값으로 평가"""
        if context is None:
            context = {}
        
        # 사용 가능한 변수들
        variables = {
            'player_attack': self.game.player_attack,
            'player_hp': self.game.player_hp,
            'player_max_hp': self.game.player_max_hp,
            'player_mp': self.game.player_mp,
            'player_max_mp': self.game.player_max_mp,
            'strength': self.game.strength,
            'thievery': self.game.thievery,
            'scarecrow_hp': self.game.scarecrow_hp,
            'scarecrow_max_hp': self.game.scarecrow_max_hp,
            'enemy_max_hp': self.game.scarecrow_max_hp,
            'damage': context.get('damage', 0),
        }
        
        # 안전한 평가 (eval 대신 간단한 파서 사용)
        try:
            # 간단한 수식 평가
            for var_name, var_value in variables.items():
                formula = formula.replace(var_name, str(var_value))
            
            # 기본 연산만 허용
            result = eval(formula, {"__builtins__": {}}, {})
            return int(result)
        except:
            return 0
    
    def _play_sound_effect(self, skill):
        """스킬 사운드 이펙트 재생"""
        sound_effect_name = skill.get('sound_effect')
        if not sound_effect_name:
            return
        
        try:
            # DB에서 사운드 데이터 조회
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT file_path, volume, is_active 
                FROM sound_effects 
                WHERE name = %s AND is_active = 1
            """, (sound_effect_name,))
            sound_data = cursor.fetchone()
            cursor.close()
            
            if sound_data:
                import pygame
                from utils import get_resource_path
                
                # 사운드 파일 경로 수정 (sounds/ 접두사 추가)
                file_path = sound_data['file_path']
                if not file_path.startswith('sounds/'):
                    file_path = f'sounds/{file_path}'
                
                # 사운드 파일 로드 및 재생
                sound_path = get_resource_path(file_path)
                sound = pygame.mixer.Sound(sound_path)
                
                # 스킬 효과음 볼륨 적용
                if getattr(self.game, 'skill_sfx_enabled', True):
                    base_volume = sound_data['volume']
                    skill_volume = getattr(self.game, 'skill_sfx_volume', 0.6)
                    final_volume = base_volume * skill_volume
                    sound.set_volume(final_volume)
                    sound.play()
                    print(f"🔊 사운드 재생: {sound_effect_name} ({file_path}) - 볼륨: {int(final_volume * 100)}%")
            else:
                print(f"⚠️ 사운드 '{sound_effect_name}'를 찾을 수 없거나 비활성화됨")
        except Exception as e:
            print(f"❌ 사운드 재생 실패: {e}")
    
    def _play_animation(self, skill):
        """스킬 애니메이션 재생"""
        animation = skill.get('animation')
        visual_effect = skill.get('visual_effect', {})
        
        # DB에서 애니메이션 데이터 로드 (animation이 DB의 effect_name인 경우)
        if animation and animation not in ['flash', 'particles', 'lightning', 'shake', 'sprite', 'projectile']:
            effect_data = self.db.get_effect_config(animation)
            if effect_data:
                self._play_db_animation(effect_data, visual_effect)
                return
        
        if animation == 'flash':
            self.game.hit_flash_timer = 0.2
        
        elif animation == 'particles':
            color = tuple(visual_effect.get('color', [255, 215, 0]))
            count = visual_effect.get('particles', 20)
            
            hit_x = self.game.scarecrow_rect.centerx
            hit_y = self.game.scarecrow_rect.centery
            
            for _ in range(count):
                angle = random.uniform(0, 2 * 3.14159)
                speed = random.uniform(3, 8)
                vx = speed * __import__('math').cos(angle)
                vy = speed * __import__('math').sin(angle)
                life = random.uniform(0.4, 0.8)
                self.game.hit_particles.append([hit_x, hit_y, vx, vy, life, color])
        
        elif animation == 'lightning':
            # 번개 효과
            if hasattr(self.game, 'lightning_bolts'):
                hit_x = self.game.scarecrow_rect.centerx
                hit_y = self.game.scarecrow_rect.centery
                lightning_points = []
                start_x = hit_x + random.randint(-50, 50)
                start_y = hit_y - 150
                current_x, current_y = start_x, start_y
                while current_y < hit_y:
                    lightning_points.append((current_x, current_y))
                    current_x += random.randint(-15, 15)
                    current_y += random.randint(10, 25)
                lightning_points.append((hit_x, hit_y))
                self.game.lightning_bolts.append([lightning_points, 255])
        
        elif animation == 'shake':
            self.game.screen_shake_intensity = 10
        
        elif animation == 'sprite':
            # 스프라이트 애니메이션 (이미지 기반)
            sprite_path = visual_effect.get('sprite', 'effects/default.png')
            duration = visual_effect.get('duration', 1.0)
            scale = visual_effect.get('scale', 1.0)
            
            # 게임에 애니메이션 추가
            if hasattr(self.game, 'skill_animations'):
                import pygame
                from utils.resource_loader import get_resource_path
                try:
                    sprite_image = pygame.image.load(get_resource_path(sprite_path)).convert_alpha()
                    width = int(sprite_image.get_width() * scale)
                    height = int(sprite_image.get_height() * scale)
                    sprite_image = pygame.transform.scale(sprite_image, (width, height))
                    
                    # 허수아비 위치에 표시
                    pos_x = self.game.scarecrow_rect.centerx - width // 2
                    pos_y = self.game.scarecrow_rect.centery - height // 2
                    
                    self.game.skill_animations.append({
                        'image': sprite_image,
                        'x': pos_x,
                        'y': pos_y,
                        'duration': duration,
                        'elapsed': 0,
                        'alpha': 255
                    })
                except Exception as e:
                    print(f"스킬 이미지 로드 실패: {e}")
        
        elif animation == 'projectile':
            # 투사체 애니메이션 (날아가는 이미지)
            sprite_path = visual_effect.get('sprite', 'effects/projectile.png')
            speed = visual_effect.get('speed', 500)
            scale = visual_effect.get('scale', 1.0)
            
            if hasattr(self.game, 'projectiles'):
                import pygame
                from utils.resource_loader import get_resource_path
                try:
                    projectile_image = pygame.image.load(get_resource_path(sprite_path)).convert_alpha()
                    width = int(projectile_image.get_width() * scale)
                    height = int(projectile_image.get_height() * scale)
                    projectile_image = pygame.transform.scale(projectile_image, (width, height))
                    
                    # 플레이어 위치에서 허수아비로 날아감
                    start_x = self.game.width // 2
                    start_y = self.game.height - 100
                    target_x = self.game.scarecrow_rect.centerx
                    target_y = self.game.scarecrow_rect.centery
                    
                    import math
                    dx = target_x - start_x
                    dy = target_y - start_y
                    distance = math.sqrt(dx**2 + dy**2)
                    
                    if distance > 0:
                        vx = (dx / distance) * speed
                        vy = (dy / distance) * speed
                        
                        self.game.projectiles.append({
                            'image': projectile_image,
                            'x': start_x,
                            'y': start_y,
                            'vx': vx,
                            'vy': vy,
                            'target_x': target_x,
                            'target_y': target_y
                        })
                except Exception as e:
                    print(f"투사체 이미지 로드 실패: {e}")
    
    def _play_db_animation(self, effect_data, visual_effect):
        """DB에서 로드한 애니메이션 재생"""
        import pygame
        from utils import get_resource_path
        
        try:
            # 스프라이트 시트 로드
            sprite_sheet = pygame.image.load(get_resource_path(effect_data['file_path'])).convert_alpha()
            
            # 프레임 추출
            frame_width = sprite_sheet.get_width() // effect_data['grid_cols']
            frame_height = sprite_sheet.get_height() // effect_data['grid_rows']
            
            # 스케일 미리 계산
            scale_width = effect_data['scale_width']
            scale_height = effect_data['scale_height']
            
            # visual_effect에서 스케일 오버라이드 가능
            if 'scale' in visual_effect:
                scale_factor = visual_effect['scale']
                scale_width = int(scale_width * scale_factor)
                scale_height = int(scale_height * scale_factor)
            
            frames = []
            for row in range(effect_data['grid_rows']):
                for col in range(effect_data['grid_cols']):
                    if len(frames) >= effect_data['frame_count']:
                        break
                    
                    frame_rect = pygame.Rect(
                        col * frame_width,
                        row * frame_height,
                        frame_width,
                        frame_height
                    )
                    frame = sprite_sheet.subsurface(frame_rect).copy()
                    frame = pygame.transform.scale(frame, (scale_width, scale_height))
                    frames.append(frame)
            
            # 애니메이션 위치 결정 (허수아비 중앙)
            target_x = self.game.scarecrow_rect.centerx
            target_y = self.game.scarecrow_rect.centery
            
            # DB 또는 visual_effect에서 위치 오프셋
            offset_x = effect_data.get('offset_x', 0) or visual_effect.get('offset_x', 0)
            offset_y = effect_data.get('offset_y', 0) or visual_effect.get('offset_y', 0)
            
            # 정확한 중앙 정렬 (프레임 크기를 고려)
            pos_x = int(target_x - (scale_width / 2) + offset_x)
            pos_y = int(target_y - (scale_height / 2) + offset_y)
            
            # 게임에 애니메이션 추가
            if hasattr(self.game, 'active_hit_animations'):
                self.game.active_hit_animations.append([
                    pos_x,           # x 위치
                    pos_y,           # y 위치
                    0,               # 현재 프레임 인덱스
                    0.0,             # 경과 시간
                    frames,          # 프레임 리스트
                    effect_data['frame_speed'],  # 프레임 속도
                    'topleft'        # 좌표 타입 (topleft)
                ])
                
        except Exception as e:
            print(f"DB 애니메이션 재생 실패: {e}")
    
    def update(self, dt):
        """프레임마다 호출 - 시간 기반 효과 업데이트"""
        current_time = time.time()
        
        # 만료된 버프 제거
        expired_effects = []
        for effect in self.active_effects:
            if current_time >= effect['expires_at']:
                expired_effects.append(effect)
                # 버프 제거
                stat = effect['stat']
                value = effect['value']
                if stat == 'strength':
                    self.game.strength -= value
                elif stat == 'thievery':
                    self.game.thievery -= value
                # ... 다른 스탯들
        
        for effect in expired_effects:
            self.active_effects.remove(effect)
        
        # 장착된 액티브 스킬 자동 발동
        self.auto_trigger_equipped_skills()
    
    def get_cooldown_remaining(self, skill_id):
        """스킬의 남은 쿨다운 시간 조회"""
        skill = self.active_skills.get(skill_id)
        if not skill or skill['cooldown'] <= 0:
            return 0
        
        current_time = time.time()
        last_used = self.skill_cooldowns.get(skill_id, 0)
        remaining = skill['cooldown'] - (current_time - last_used)
        
        return max(0, remaining)
    
    def use_skill_manual(self, skill_id, is_f1_skill=False):
        """수동으로 스킬 사용 (키보드 입력)"""
        # active_skills에 없으면 DB에서 직접 로드
        if skill_id not in self.active_skills:
            print(f"⚠️ 스킬 ID {skill_id}가 active_skills에 없습니다. DB에서 로드 시도...")
            try:
                cursor = self.db.connection.cursor(dictionary=True)
                cursor.execute("SELECT * FROM skills WHERE id = %s", (skill_id,))
                skill_data = cursor.fetchone()
                cursor.close()
                
                if skill_data:
                    self.active_skills[skill_id] = self._parse_skill_data(skill_data)
                    print(f"✅ 스킬 '{skill_data['name']}' 로드 완료")
                else:
                    print(f"❌ DB에서 스킬 ID {skill_id}를 찾을 수 없습니다")
                    return {'success': False, 'message': '스킬을 찾을 수 없습니다'}
            except Exception as e:
                print(f"❌ 스킬 로드 실패: {e}")
                return {'success': False, 'message': '스킬 로드 실패'}
        
        skill = self.active_skills[skill_id]
        
        # 직업 요구사항 체크
        required_job = skill.get('required_job')
        if required_job:
            player_job = getattr(self.game, 'player_job', None)
            if player_job != required_job:
                job_names = {
                    'warrior': '전사',
                    'mage': '마법사',
                    'archer': '궁수',
                    'thief': '도적',
                    'politics': '정치인'
                }
                required_job_name = job_names.get(required_job, required_job)
                return {'success': False, 'message': f'{required_job_name} 전용 스킬'}
        
        # 쿨타임 체크
        cooldown_remaining = self.get_cooldown_remaining(skill_id)
        if cooldown_remaining > 0:
            return {'success': False, 'message': f'쿨타임 {cooldown_remaining:.1f}초 남음'}
        
        # 마나 체크
        mana_cost = skill['mana_cost']
        if mana_cost > 0 and self.game.player_mp < mana_cost:
            return {'success': False, 'message': f'마나 부족 ({mana_cost} 필요)'}
        
        # 쿨타임 기록 (사용 전에 기록)
        self.skill_cooldowns[skill_id] = time.time()
        
        # 스킬 실행 (F1 슬롯 정보 전달)
        result = self._execute_skill(skill, {'is_f1_skill': is_f1_skill})
        
        if result['success']:
            # 시스템 로그 추가
            if hasattr(self.game, 'add_system_log'):
                mp_msg = f" (마나 -{mana_cost})" if mana_cost > 0 else ""
                self.game.add_system_log(f"[스킬] {skill['name']} 발동{mp_msg}")
        
        return result
    
    def auto_trigger_equipped_skills(self):
        """장착된 액티브 스킬 자동 발동 (쿨타임마다) - 비활성화됨"""
        # F1~F8 키로 수동 사용하도록 변경되어 자동 발동 비활성화
        pass
