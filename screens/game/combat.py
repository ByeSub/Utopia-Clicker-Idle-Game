"""
전투 시스템 모듈

허수아비/몬스터 전투 관련 기능을 담당합니다:
- 허수아비 클릭 공격
- 용병 자동 공격
- 데미지 계산 (치명타, 속성, 스킬 효과)
- 허수아비 격파 및 보상
- 플레이어 사망/부활
- 특수 허수아비 시스템
"""

import pygame
import random
import math
from utils import get_resource_path


class CombatSystem:
    """전투 시스템을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스 (모든 게임 상태에 접근)
        """
        self.game = game_screen
        
    def calculate_damage(self, base_attack, equipped_items, character_job, 
                        is_special_scarecrow, special_ability, special_value,
                        scarecrow_defense, element_multiplier, skills, buffs):
        """
        데미지 계산
        
        Args:
            base_attack: 기본 공격력
            equipped_items: 장착 아이템 dict
            character_job: 캐릭터 직업
            is_special_scarecrow: 특수 허수아비 여부
            special_ability: 특수 능력
            special_value: 특수 능력 수치
            scarecrow_defense: 허수아비 방어력
            element_multiplier: 속성 배율
            skills: 스킬 목록
            buffs: 버프 dict
            
        Returns:
            (damage, is_critical): 최종 데미지와 치명타 여부
        """
        damage = base_attack
        is_critical = False
        
        # 치명타 확률 계산
        critical_chance = sum(item.get('critical', 0) for item in equipped_items.values())
        
        # 치명의 달인 스킬
        if 'critical_boost' in skills:
            critical_chance += 10
        
        # [패시브] 궁사: 정밀 사격 (치명타 확률 +5%)
        if character_job == '궁사':
            critical_chance += 5
        
        # 혼돈 디버프: 크리티컬 발동 불가
        if buffs.get('chaos_random_damage', 0) > 0:
            critical_chance = 0
        
        # 치명타 판정
        if random.random() * 100 < critical_chance:
            is_critical = True
            if character_job == '궁사':
                damage = damage * 2
            elif 'critical_boost' in skills:
                damage = damage * 3
            else:
                damage = damage * 2
        
        # 특수 허수아비 능력 처리
        if is_special_scarecrow:
            if special_ability == 'evasion':
                damage = max(1, damage - special_value)
            elif special_ability == 'reflect':
                # 반사는 별도 처리 필요
                pass
        
        # 허수아비 방어력 적용
        damage = max(1, damage - scarecrow_defense)
        
        # 속성 데미지 배율 적용
        damage = int(damage * element_multiplier)
        
        return damage, is_critical
    
    def create_hit_animations(self, x, y, is_critical=False):
        """
        타격 스프라이트 애니메이션 생성
        
        Args:
            x: X 좌표
            y: Y 좌표
            is_critical: 크리티컬 여부
        """
        g = self.game
        
        # 크리티컬 여부에 따라 다른 효과 사용
        if is_critical and len(g.critical_sprite_frames) > 0:
            frames = g.critical_sprite_frames
            speed = g.critical_frame_speed
        else:
            if len(g.hit_sprite_frames) == 0:
                return
            frames = g.hit_sprite_frames
            speed = g.hit_frame_speed
        
        # 이전 애니메이션 모두 제거하고 새로 생성 (중앙에 1개만)
        g.active_hit_animations = []
        g.active_hit_animations.append([x, y, 0, 0.0, frames, speed, 'center'])
    
    def create_impact_wave(self, x, y, count=1):
        """
        충격파 생성
        
        Args:
            x: X 좌표
            y: Y 좌표
            count: 충격파 개수 (크리티컬 시 3개)
        """
        for i in range(count):
            self.impact_waves.append([x, y, i * 20, 255])
    
    def create_lightning_effect(self, target_x, target_y):
        """
        번개 효과 생성 (크리티컬 전용)
        
        Args:
            target_x: 목표 X 좌표
            target_y: 목표 Y 좌표
        """
        lightning_points = []
        start_x = target_x + random.randint(-50, 50)
        start_y = target_y - 150
        current_x, current_y = start_x, start_y
        
        while current_y < target_y:
            lightning_points.append((current_x, current_y))
            current_x += random.randint(-15, 15)
            current_y += random.randint(10, 25)
        
        lightning_points.append((target_x, target_y))
        self.lightning_bolts.append([lightning_points, 255])
    
    def create_slash_effect(self, x, y):
        """
        용병 슬래시 이펙트 생성
        
        Args:
            x: X 좌표
            y: Y 좌표
        """
        slash_angle = random.uniform(-45, 45)
        slash_length = random.randint(80, 120)
        self.mercenary_slash_effects.append([x, y, slash_angle, 0.3, slash_length])
    
    def add_damage_text(self, damage, x, y, is_critical=False):
        """
        데미지 텍스트 추가
        
        Args:
            damage: 데미지 수치
            x: X 좌표
            y: Y 좌표
            is_critical: 크리티컬 여부
        """
        text_x = x + random.randint(-20, 20)
        text_y = y - 10
        self.damage_texts.append([damage, text_x, text_y, 60, is_critical])
    
    def update_effects(self, time_delta):
        """
        전투 효과 업데이트
        
        Args:
            time_delta: 프레임 간격 (초)
        """
        # 클릭 애니메이션
        if self.click_animation_timer > 0:
            self.click_animation_timer -= time_delta
            # 부드럽게 원래 크기로 복원
            target_scale = 1.0
            self.click_scale += (target_scale - self.click_scale) * 0.15
            
            # 회전도 부드럽게 복원
            self.click_rotation += (0 - self.click_rotation) * 0.15
            if abs(self.click_rotation) < 0.5:
                self.click_rotation = 0
        else:
            self.click_scale = 1.0
            self.click_rotation = 0
        
        # 용병 타격 애니메이션
        if self.mercenary_hit_animation_timer > 0:
            self.mercenary_hit_animation_timer -= time_delta
        
        # 화면 흔들림 감소
        if self.screen_shake_intensity > 0:
            self.screen_shake_intensity -= time_delta * 50
            if self.screen_shake_intensity < 0:
                self.screen_shake_intensity = 0
        
        # 타격 플래시
        if self.hit_flash_timer > 0:
            self.hit_flash_timer -= time_delta
        
        # 크리티컬 효과 업데이트
        self.critical_effects = [
            [e[0], e[1] - 50 * time_delta, e[2] - time_delta, e[3]]
            for e in self.critical_effects if e[2] > 0
        ]
        
        # 번개 효과 업데이트
        self.lightning_bolts = [
            [b[0], b[1] - 1000 * time_delta]
            for b in self.lightning_bolts if b[1] > 0
        ]
        
        # 슬래시 효과 업데이트
        self.mercenary_slash_effects = [
            [s[0], s[1], s[2], s[3] - time_delta, s[4]]
            for s in self.mercenary_slash_effects if s[3] > 0
        ]
        
        # 데미지 텍스트 업데이트
        self.damage_texts = [
            [d[0], d[1], d[2] - 1, d[3] - 1, d[4]]
            for d in self.damage_texts if d[3] > 0
        ]
    
    def apply_job_passive(self, character_job, damage, is_critical, counter_dict):
        """
        직업 패시브 스킬 적용
        
        Args:
            character_job: 캐릭터 직업
            damage: 기본 데미지
            is_critical: 크리티컬 여부
            counter_dict: 카운터 dict (예: {'wild_instinct_counter': 0})
            
        Returns:
            (modified_damage, notification_text): 수정된 데미지와 알림 텍스트
        """
        notification = None
        
        # 마녀: 마력 증폭 (치명타 발동시 다음 공격 데미지 20% 증가)
        if character_job == '마녀':
            if is_critical:
                counter_dict['magic_amplify_buff'] = True
            elif counter_dict.get('magic_amplify_buff', False):
                damage = int(damage * 1.2)
                counter_dict['magic_amplify_buff'] = False
                notification = ("마력 증폭!", (200, 150, 255))
        
        # 사냥꾼: 야생의 본능 (매 10타마다 다음 공격 2배 데미지)
        elif character_job == '사냥꾼':
            counter_dict['wild_instinct_counter'] = counter_dict.get('wild_instinct_counter', 0) + 1
            if counter_dict['wild_instinct_counter'] >= 10:
                damage = int(damage * 2)
                counter_dict['wild_instinct_counter'] = 0
                notification = ("야생의 본능!", (50, 200, 50))
        
        # 암살자: 암습 (5% 확률로 즉사 공격)
        elif character_job == '암살자':
            if random.random() < 0.05:
                # 허수아비 최대 HP의 10% 데미지는 외부에서 처리
                counter_dict['assassin_instant_kill'] = True
                notification = ("암습!", (150, 0, 150))
        
        # 선동가: 대중 선동 (공격시 5% 확률로 데미지 1.5배)
        elif character_job == '선동가':
            if random.random() < 0.05:
                damage = int(damage * 1.5)
                notification = ("대중 선동!", (255, 200, 100))
        
        # 독재자: 철권 통치 (공격시 5% 확률로 데미지 1.5배)
        elif character_job == '독재자':
            if random.random() < 0.05:
                damage = int(damage * 1.5)
                notification = ("철권 통치!", (200, 50, 50))
        
        return damage, notification
    
    def check_evasion(self, is_special, ability, value):
        """
        회피 체크
        
        Args:
            is_special: 특수 허수아비 여부
            ability: 특수 능력
            value: 회피 확률
            
        Returns:
            bool: 회피 성공 여부
        """
        if is_special and ability == 'evasion':
            return random.random() < (value / 100)
        return False
    
    def calculate_reflect_damage(self, damage, reflect_percent):
        """
        반사 데미지 계산
        
        Args:
            damage: 원본 데미지
            reflect_percent: 반사 비율 (%)
            
        Returns:
            int: 반사 데미지
        """
        return int(damage * reflect_percent / 100)
    
    def apply_life_drain(self, damage, drain_percent, current_hp, max_hp):
        """
        생명 흡수 적용
        
        Args:
            damage: 데미지
            drain_percent: 흡수 비율 (%)
            current_hp: 현재 HP
            max_hp: 최대 HP
            
        Returns:
            int: 회복된 HP
        """
        drain_amount = int(damage * drain_percent / 100)
        new_hp = min(max_hp, current_hp + drain_amount)
        return new_hp - current_hp
    
    def draw_scarecrow(self, screen, scarecrow_image, rect, is_special, 
                       click_animation_timer, mercenary_hit_timer, 
                       shake_offset_x=0, shake_offset_y=0):
        """
        허수아비/몬스터 그리기 (애니메이션 적용)
        
        Args:
            screen: Pygame 화면 객체
            scarecrow_image: 허수아비 이미지
            rect: 허수아비 영역
            is_special: 특수 허수아비 여부
            click_animation_timer: 클릭 애니메이션 타이머
            mercenary_hit_timer: 용병 타격 애니메이션 타이머
            shake_offset_x: 화면 흔들림 X 오프셋
            shake_offset_y: 화면 흔들림 Y 오프셋
        """
        if not scarecrow_image:
            return
        
        # 클릭 애니메이션 적용 (크기 변화 및 회전)
        scaled_width = int(scarecrow_image.get_width() * self.click_scale)
        scaled_height = int(scarecrow_image.get_height() * self.click_scale)
        scaled_image = pygame.transform.scale(scarecrow_image, (scaled_width, scaled_height))
        
        # 회전 적용
        if self.click_rotation != 0:
            scaled_image = pygame.transform.rotate(scaled_image, self.click_rotation)
        
        # 화면 흔들림 적용
        image_rect = scaled_image.get_rect(center=(rect.centerx + shake_offset_x, 
                                                   rect.centery + shake_offset_y))
        screen.blit(scaled_image, image_rect)
    
    def draw_damage_texts(self, screen, font, font_large):
        """
        데미지 텍스트 그리기
        
        Args:
            screen: Pygame 화면 객체
            font: 일반 폰트
            font_large: 큰 폰트 (크리티컬용)
        """
        for damage, x, y, timer, is_critical in self.damage_texts:
            alpha = int(255 * (timer / 60))
            
            if is_critical:
                # 크리티컬: 큰 글자, 빨간색/금색
                color = (255, 215, 0) if timer > 30 else (255, 50, 50)
                text = f"⚡{damage:,}⚡"
                damage_surface = font_large.render(text, True, color)
            else:
                # 일반: 흰색
                text = f"{damage:,}"
                damage_surface = font.render(text, True, (255, 255, 255))
            
            damage_surface.set_alpha(alpha)
            screen.blit(damage_surface, (x, y))
    
    def draw_slash_effects(self, screen, width, height):
        """
        슬래시 이펙트 그리기
        
        Args:
            screen: Pygame 화면 객체
            width: 화면 너비
            height: 화면 높이
        """
        for slash_x, slash_y, slash_angle, slash_timer, slash_length in self.mercenary_slash_effects:
            progress = 1.0 - (slash_timer / 0.3)
            current_length = int(slash_length * progress)
            slash_alpha = int(255 * (1.0 - progress))
            
            angle_rad = math.radians(slash_angle)
            start_x = slash_x - int(current_length / 2 * math.cos(angle_rad))
            start_y = slash_y - int(current_length / 2 * math.sin(angle_rad))
            end_x = slash_x + int(current_length / 2 * math.cos(angle_rad))
            end_y = slash_y + int(current_length / 2 * math.sin(angle_rad))
            
            slash_surface = pygame.Surface((width, height), pygame.SRCALPHA)
            
            for thickness in [16, 12, 9, 6, 3]:
                line_alpha = int(slash_alpha * (thickness / 16))
                line_color = (50, 255, 120)
                
                temp_surface = pygame.Surface((width, height), pygame.SRCALPHA)
                pygame.draw.line(temp_surface, line_color, 
                               (start_x, start_y), (end_x, end_y), thickness)
                temp_surface.set_alpha(line_alpha)
                slash_surface.blit(temp_surface, (0, 0))
            
            screen.blit(slash_surface, (0, 0))
    
    def handle_click_attack(self):
        """
        플레이어의 클릭 공격 처리 (기존 click_scarecrow 로직)
        """
        g = self.game  # 간단히 접근
        
        # 조롱 허수아비 처리
        is_taunt_scarecrow = (g.is_special_scarecrow and g.special_ability == 'taunt')
        has_taunt_debuff = ('taunt' in g.permanent_debuffs or g.player_debuffs.get('taunt', 0) > 0)
        
        if is_taunt_scarecrow or has_taunt_debuff:
            taunt_msg = random.choice(g.taunt_messages)
            g.add_notification(f"[조롱] {taunt_msg}", 2.0, (255, 200, 100))
        
        g.total_clicks += 1
        # 클릭 애니메이션 제거
        # g.click_animation_timer = 0.3
        # g.click_scale = 0.85
        # g.click_rotation = random.choice([-8, 8])
        g.screen_shake_intensity = 5
        g.hit_flash_timer = 0.1
        
        # 타격 스프라이트 애니메이션 생성 (위치 계산)
        hit_x = g.scarecrow_rect.centerx
        hit_y = g.scarecrow_rect.centery
        
        # 도벽 보너스 골드
        thievery_bonus = sum(item.get('thievery', 0) for item in g.equipped_items.values())
        if thievery_bonus > 0:
            g.gold = int(g.gold + thievery_bonus)
            g.db.update_quest_progress(g.user['id'], 'earn_gold', 'gold', int(thievery_bonus))
        
        # 데미지 계산
        damage = g.player_attack
        
        # 마녀 패시브
        if g.magic_amplify_buff:
            damage = int(damage * 1.2)
            g.magic_amplify_buff = False
            g.floating_messages.append(("마력 증폭!", g.width // 2 - 100, 220, 1.5, (200, 150, 255)))
        
        # 사냥꾼 패시브
        if g.character_job == '사냥꾼':
            g.wild_instinct_counter += 1
            if g.wild_instinct_counter >= 10:
                damage = int(damage * 2)
                g.wild_instinct_counter = 0
                g.floating_messages.append(("야생의 본능!", g.width // 2 - 100, 220, 1.5, (50, 200, 50)))
        
        # 스킬 효과
        g.apply_skill_effects_on_attack()
        
        if g.skill_power_buff_remaining > 0:
            damage += 10
            g.skill_power_buff_remaining -= 1
        
        # 암살자 패시브 (3% 확률로 즉사 공격, 최대 체력의 5%)
        if g.character_job == '암살자' and random.random() < 0.03:
            damage = int(g.scarecrow_max_hp * 0.05)
            g.floating_messages.append(("암습!", g.width // 2 - 100, 220, 1.5, (150, 0, 150)))
        
        # 선동가 패시브 (공격시 5% 확률로 데미지 1.5배)
        if g.character_job == '선동가' and random.random() < 0.05:
            damage = int(damage * 1.5)
            g.floating_messages.append(("대중 선동!", g.width // 2 - 100, 220, 1.5, (255, 200, 100)))
        
        # 독재자 패시브 (공격시 5% 확률로 데미지 1.5배)
        if g.character_job == '독재자' and random.random() < 0.05:
            damage = int(damage * 1.5)
            g.floating_messages.append(("철권 통치!", g.width // 2 - 100, 220, 1.5, (200, 50, 50)))
        
        # 치명타 계산
        critical_chance = sum(item.get('critical', 0) for item in g.equipped_items.values())
        if g.has_skill('critical_boost'):
            critical_chance += 10
        if g.character_job == '궁사':
            critical_chance += 5
        if g.player_debuffs.get('chaos_random_damage', 0) > 0:
            critical_chance = 0
        
        is_critical = random.random() * 100 < critical_chance
        if is_critical:
            if g.character_job == '마녀':
                g.magic_amplify_buff = True
            
            if g.character_job == '궁사':
                damage = damage * 2
            elif g.has_skill('critical_boost'):
                damage = damage * 3
            else:
                damage = damage * 2
            
            # 크리티컬 이펙트
            g.screen_shake_intensity = 15
            g.hit_flash_timer = 0.25
            # g.click_scale = 0.7
            # g.click_rotation = random.choice([-15, 15])
        
        # 특수 허수아비 능력
        if g.is_special_scarecrow:
            if g.special_ability == 'evasion':
                damage = max(1, damage - g.special_value)
            elif g.special_ability == 'reflect':
                reflect_damage = int(damage * g.special_value / 100)
                # 저항 능력치로 반사 데미지 감소
                reflect_damage = int(reflect_damage * (1 - g.total_resistance / 100))
                g.player_hp = max(0, g.player_hp - reflect_damage)
                g.update_top_info()
        
        # 방어력 및 속성 배율 적용 (불굴 능력치로 방어력 관통)
        effective_defense = g.scarecrow_defense * (1 - g.total_penetration / 100)
        damage = max(1, damage - effective_defense)
        element_multiplier = g.calculate_element_damage_multiplier()
        damage = int(damage * element_multiplier)
        
        # 허수아비 공격
        g.scarecrow_hp -= damage
        g.scarecrow_clicked = True
        g.click_animation_timer = 10
        
        # 타격 애니메이션 생성 (크리티컬 여부 반영, 마지막에 1번만)
        self.create_hit_animations(hit_x, hit_y, is_critical)
        
        # 특수 허수아비 진화
        if not g.is_special_scarecrow and random.random() < 0.01:
            g.evolve_to_special_scarecrow()
        
        # 데미지 텍스트
        damage_x = g.scarecrow_rect.centerx + random.randint(-20, 20)
        damage_y = g.scarecrow_rect.top - 10
        g.damage_texts.append([damage, damage_x, damage_y, 60, is_critical])
        
        # 타격음
        if g.hit_sound and getattr(g, 'attack_sfx_enabled', True):
            volume = getattr(g, 'attack_sfx_volume', 0.6)
            g.hit_sound.set_volume(volume)
            g.hit_sound.play()
        
        # 생명 흡수
        life_drain_amount = 0
        if g.has_skill('life_drain'):
            life_drain_amount += int(damage * 0.05)
        if life_drain_amount > 0:
            g.player_hp = min(g.player_max_hp, g.player_hp + life_drain_amount)
        
        # 마법사 패시브
        if g.character_job == '마법사':
            mana_drain = int(damage * 0.02)
            g.player_mp = min(g.player_max_mp, g.player_mp + mana_drain)
        
        # 사망 체크
        if g.player_hp <= 0 and not g.is_dead:
            g.player_death()
        
        # 허수아비 격파
        if g.scarecrow_hp <= 0:
            g.defeat_scarecrow()
        
        g.update_top_info()
    
    def handle_mercenary_attack(self):
        """
        용병 자동 공격 처리 (기존 mercenary_attack 로직)
        """
        g = self.game
        
        # 회피 체크
        if g.is_special_scarecrow and g.special_ability == 'evasion':
            if random.random() < (g.special_value / 100):
                miss_x = g.scarecrow_rect.centerx + random.randint(-30, 30)
                miss_y = g.scarecrow_rect.top + 20
                g.damage_texts.append(["용병: 회피!", miss_x, miss_y, 40, False])
                return
        
        # 용병 능력치
        merc_stats = g.get_mercenary_total_stats()
        base_damage = merc_stats['strength']
        
        # 공격력 감소 디버프
        attack_reduction = g.player_debuffs.get('attack_reduction', 0)
        if attack_reduction > 0:
            base_damage = int(base_damage * (1 - attack_reduction / 100))
        
        # 크리티컬 판정
        is_critical = random.random() < (merc_stats['critical'] / 100)
        damage = base_damage
        if is_critical:
            damage *= 3
        
        # 허수아비 체력 감소
        g.scarecrow_hp -= damage
        
        # 용병 타격 애니메이션 생성 (DB 기반 스프라이트)
        hit_x = g.scarecrow_rect.centerx
        hit_y = g.scarecrow_rect.centery
        
        if len(g.mercenary_hit_frames) > 0:
            g.active_hit_animations = []
            g.active_hit_animations.append([hit_x, hit_y, 0, 0.0, g.mercenary_hit_frames, g.mercenary_hit_speed, 'center'])
        
        # 사운드
        if hasattr(g, 'mercenary_hit_sound') and g.mercenary_hit_sound and getattr(g, 'mercenary_sfx_enabled', True):
            volume = getattr(g, 'mercenary_sfx_volume', 0.6)
            g.mercenary_hit_sound.set_volume(volume)
            g.mercenary_hit_sound.play()
    
    @staticmethod
    def calculate_scarecrow_defense(level):
        """
        허수아비 방어력 계산
        
        Args:
            level: 허수아비 레벨
            
        Returns:
            int: 계산된 방어력
        """
        if level < 100:
            # Lv 1-99: 방어력 없음
            return 0
        else:
            # Lv 100+: 레벨당 +2 방어력
            extra_levels = level - 100
            return extra_levels * 2
