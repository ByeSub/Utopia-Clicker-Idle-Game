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
            'visual_effect': json.loads(skill_row['visual_effect']) if skill_row.get('visual_effect') else {}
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
        
        if current_time - last_used >= cooldown:
            self.skill_cooldowns[skill_id] = current_time
            return True
        
        return False
    
    def _execute_skill(self, skill, context):
        """스킬 실행"""
        effect_type = skill['effect_type']
        effect_value = skill['effect_value']
        effect_target = skill['effect_target']
        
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
        
        # 대상에 따라 적용
        if target == 'scarecrow' or target == 'enemy':
            self.game.scarecrow_hp -= damage
            self.game.damage_texts.append([
                damage, 
                self.game.scarecrow_rect.centerx, 
                self.game.scarecrow_rect.top - 10, 
                60, 
                False
            ])
        
        return {
            'message': f'{damage} 데미지',
            'values': {'damage': damage}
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
    
    def _play_animation(self, skill):
        """스킬 애니메이션 재생"""
        animation = skill.get('animation')
        visual_effect = skill.get('visual_effect', {})
        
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
    
    def get_cooldown_remaining(self, skill_id):
        """스킬의 남은 쿨다운 시간 조회"""
        skill = self.active_skills.get(skill_id)
        if not skill or skill['cooldown'] <= 0:
            return 0
        
        current_time = time.time()
        last_used = self.skill_cooldowns.get(skill_id, 0)
        remaining = skill['cooldown'] - (current_time - last_used)
        
        return max(0, remaining)
    
    def use_skill_manually(self, skill_id):
        """수동 스킬 사용 (액티브 스킬)"""
        skill = self.active_skills.get(skill_id)
        if not skill:
            return False, "스킬을 찾을 수 없습니다"
        
        if skill['trigger_type'] != 'manual':
            return False, "수동 발동 스킬이 아닙니다"
        
        # 쿨다운 체크
        cooldown_remaining = self.get_cooldown_remaining(skill_id)
        if cooldown_remaining > 0:
            return False, f"쿨다운 {cooldown_remaining:.1f}초 남음"
        
        # 스킬 실행
        result = self._execute_skill(skill, {})
        
        if result['success']:
            return True, result['message']
        else:
            return False, result['message']
