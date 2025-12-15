# -*- coding: utf-8 -*-
import pygame
import pygame_gui
import random
import math
import os
import sys
import time
import io
from database import Database
from utils import get_resource_path
from config.constants import *

# UTF-8 출력 보장
if sys.platform == 'win32':
    try:
        if sys.stdout.encoding != 'utf-8':
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        if sys.stderr.encoding != 'utf-8':
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except:
        pass
from config.settings import GameSettings
from core.game_data import initialize_game_data, get_game_data
from core.monster_data import MonsterData

# Phase 2-3 리팩토링
from screens.game.ui import UIRenderer
from screens.game.combat import CombatSystem
from screens.game.inventory import InventoryManager
from screens.game.equipment import EquipmentManager
from screens.game.shop import ShopManager, EventManager
from screens.game.stats import StatsCalculator
from screens.game.build import BuildSystem
from screens.game.lore import LoreSystem
from screens.game.skills import SkillSystem
from screens.game.mail import MailSystem
from screens.game.items import ItemSystem
from screens.game.settings import SettingsManager
from screens.game.system_log import SystemLogManager
from screens.game.scarecrow_system import ScarecrowSystem
from screens.game.dungeon_system import DungeonSystem, RaidSystem
from screens.game.mercenary_system import MercenarySystem
from systems.effect_manager import EffectManager
from screens.game.title_system import TitleSystem
from screens.game.alignment_system import AlignmentSystem
from screens.game.enchantment import EnchantmentSystem
from systems.chat import ChatSystem

class GameScreen:
    def __init__(self, width, height, user, db, character=None):
        self.width = width
        self.height = height
        self.user = user
        self.db = db
        self.character = character  # 선택된 캐릭터 정보
        
        # 중요 속성 미리 초기화 (예외 발생 시에도 접근 가능하도록)
        self.manager = None
        self.last_force_logout_check = time.time()
        self.force_logout_check_interval = 5.0
        self.potion_button_pressed = None
        self.potion_button_hold_time = 0
        self.potion_purchase_interval = 0.1
        self.enhancement_in_progress = False
        self.enhancement_start_time = 0
        self.enhancement_sound = None
        self.passive_animation_angle = 0
        self.click_scale = 1.0
        self.click_rotation = 0
        self.screen_shake_intensity = 0
        self.active_hit_animations = []
        self.critical_effects = []
        self.is_dead = False
        self.death_flash_timer = 0
        self.floating_messages = []
        self.max_floating_messages = 30
        self.notifications = []
        self.auto_click_blocked = False
        self.block_start_time = 0
        self.block_duration = 0
        self.warning_count = 0
        self.suspicious_clicks = 0
        self.click_timestamps = []
        self.last_update_check_time = time.time()
        self.update_check_interval = 600
        
        # 스킬 애니메이션 시스템 초기화
        self.skill_animations = []
        self.projectiles = []
        self.damage_texts = []
        
        # 게임 데이터 로드 초기화
        try:
            self.game_data = initialize_game_data(db)
            self.monster_data = MonsterData(db)
        except Exception as e:
            print(f"게임 데이터 초기화 오류: {e}")
            import traceback
            traceback.print_exc()
            raise
        
        # 설정값 초기화 - DB에서 로드 시도
        temp_stats = None
        if self.character:
            temp_stats = self.db.get_player_stats_by_character(self.character['id'])
        else:
            temp_stats = self.db.get_player_stats(self.user['id'])
        
        # 오디오 설정
        if temp_stats:
            self.bgm_enabled = temp_stats.get('bgm_enabled') if temp_stats.get('bgm_enabled') is not None else True
            self.sfx_enabled = temp_stats.get('sfx_enabled') if temp_stats.get('sfx_enabled') is not None else True
            self.bgm_volume = float(temp_stats.get('bgm_volume') or 0.3)
            self.sfx_volume = float(temp_stats.get('sfx_volume') or 0.5)
            self.graphics_quality = temp_stats.get('graphics_quality') or 2
            self.fps_limit = temp_stats.get('frame_rate') or 60
            self.show_notifications = temp_stats.get('notifications_enabled') if temp_stats.get('notifications_enabled') is not None else True
            self.show_damage_numbers = temp_stats.get('show_damage_text') if temp_stats.get('show_damage_text') is not None else True
        else:
            self.bgm_enabled = True
            self.sfx_enabled = True
            self.bgm_volume = 0.3
            self.sfx_volume = 0.5
            self.graphics_quality = 2
            self.fps_limit = 60
            self.show_notifications = True
            self.show_damage_numbers = True
        
        # 기타 설정 (기본값)
        self.effect_quality = 2
        self.screen_brightness = 1.0
        self.auto_save_interval = 10
        self.potion_auto_use_threshold = 0.3
        
        # 배경음 볼륨 적용
        if self.bgm_enabled:
            pygame.mixer.music.set_volume(self.bgm_volume)
        else:
            pygame.mixer.music.set_volume(0)
        
        self.music_playlist = []  # 음악 재생 목록
        self.current_music_index = 0  # 현재 재생 중인 곡 인덱스
        self.load_background_music()
        
        # 유물 상태
        self.gold = 0
        self.diamond = 0
        self.total_clicks = 0
        self.box_open_count = 0
        self.next_box_price = self.game_data.get_setting('initial_box_price', 1)
        self.current_box_price = 0  # 유물 상태
        self.box_level = 1  # 골드 상자 레벨 (초기값 1)
        self.box_total_spent = 0  # 골드 상자에 사용한 총 골드
        
        # 유물 상태
        self.artifact_box_open_count = 0
        self.next_artifact_box_price = self.game_data.get_setting('initial_artifact_box_price', 100)
        self.artifact_box_sale_disabled = True  # 유물상자 판매 중단 플래그
        
        # 유물 인벤토리
        self.artifact_inventory = []  # [{'id': str, 'name': str, 'duration': int, 'effect': dict}, ...]
        
        # 로그아웃 확인 창
        self.show_logout_confirm = False
        
        # 메시지 시스템
        self.floating_messages = []  # [(text, x, y, timer, color), ...]
        self.max_floating_messages = self.game_data.get_setting('max_floating_messages', 10)
        
        # 알림 시스템 (우상단 띄는 알림 표시)
        self.notifications = []  # [(text, timer, color), ...]
        
        # 럭키가이 시스템
        self.lucky_guy_active = False
        self.lucky_guy_timer = 0
        self.lucky_guy_discount = 0
        
        # 암상인 시스템
        self.black_merchant_active = False
        self.black_merchant_timer = 0
        self.black_merchant_items = []  # 현재 판매 중인 아이템 목록
        self.lucky_guy_discount = 0  # 현재 할인 할인율
        self.lucky_guy_check_timer = 0  # 럭키가이 발생 체크 타이머
        self.lucky_guy_check_interval = self.game_data.get_setting('lucky_guy_check_interval', 10.0)
        self.lucky_guy_image = None
        try:
            self.lucky_guy_image = pygame.image.load(get_resource_path('images/luckyguy.png'))
            self.lucky_guy_image = pygame.transform.scale(self.lucky_guy_image, (80, 80))
        except:
            pass
        
        # 암상인 이미지
        self.black_merchant_image = None
        try:
            self.black_merchant_image = pygame.image.load(get_resource_path('images/black_market.png'))
            self.black_merchant_image = pygame.transform.scale(self.black_merchant_image, (80, 80))
        except:
            pass
        
        # 상자 이미지
        self.box_image = None
        try:
            self.box_image = pygame.image.load(get_resource_path('images/box.png')).convert_alpha()
            self.box_image = pygame.transform.scale(self.box_image, (120, 120))
        except:
            pass
        
        # 유물 상태 이미지
        self.artifact_box_image = None
        try:
            self.artifact_box_image = pygame.image.load(get_resource_path('images/box2.png')).convert_alpha()
            self.artifact_box_image = pygame.transform.scale(self.artifact_box_image, (120, 120))
        except:
            pass
        
        # 우편 아이콘 이미지
        self.mail_gold_icon = None
        self.mail_diamond_icon = None
        self.mail_item_icon = None
        try:
            self.mail_gold_icon = pygame.image.load(get_resource_path('images/icon/INV_Misc_Coin_01.PNG')).convert_alpha()
            self.mail_gold_icon = pygame.transform.scale(self.mail_gold_icon, (20, 20))
        except:
            pass
        
        try:
            self.mail_diamond_icon = pygame.image.load(get_resource_path('images/icon/INV_Misc_Gem_Diamond_01.PNG')).convert_alpha()
            self.mail_diamond_icon = pygame.transform.scale(self.mail_diamond_icon, (20, 20))
        except:
            pass
        
        try:
            self.mail_item_icon = pygame.image.load(get_resource_path('images/icon/Item_Shop_GiftBox01.PNG')).convert_alpha()
            self.mail_item_icon = pygame.transform.scale(self.mail_item_icon, (20, 20))
        except:
            pass
        
        # 스킬 슬롯 이미지
        self.background_image = None
        try:
            self.background_image = pygame.image.load(get_resource_path('images/game_background.png')).convert()
            self.background_image = pygame.transform.scale(self.background_image, (self.width, self.height))
        except:
            pass
        
        # 허수아비 이미지
        self.scarecrow_image = None
        self.scarecrow_special_image = None
        try:
            self.scarecrow_image = pygame.image.load(get_resource_path('images/scarecrow.png')).convert_alpha()
            self.scarecrow_image = pygame.transform.scale(self.scarecrow_image, (280, 280))
        except:
            pass
        
        try:
            self.scarecrow_special_image = pygame.image.load(get_resource_path('images/scarecrow_special.png')).convert_alpha()
            self.scarecrow_special_image = pygame.transform.scale(self.scarecrow_special_image, (280, 280))
        except:
            pass
        
        # 특수 허수아비 버프받은 이미지
        self.special_scarecrow_images = {}
        self.load_special_scarecrow_images()
        
        # 허수아비 클릭 애니메이션
        self.click_scale = 1.0  # 클릭 시 크기 변화
        self.click_rotation = 0  # 클릭 시 회전
        self.screen_shake_intensity = 0  # 화면 흔들림 강도
        self.hit_flash_timer = 0  # 타격 플래시 타이머
        self.impact_waves = []  # 충격파 [(x, y, radius, alpha), ...]
        self.critical_effects = []  # 크리티컬 효과 [(x, y, timer, effect_type), ...]
        self.lightning_bolts = []  # 번개 효과 [(points, alpha), ...]
        
        # 효과 애니메이션 프레임
        self.effect_manager = EffectManager(self.db)
        self.hit_sprite_frames = []
        self.hit_frame_speed = 0.06
        self.critical_sprite_frames = []
        self.critical_frame_speed = 0.06
        self.mercenary_hit_frames = []
        self.mercenary_hit_speed = 0.05
        self.load_effects()
        self.active_hit_animations = []  # [(x, y, frame_index, timer, frames, speed), ...] - 히트/크리티컬/용병타격 애니메이션 상태
        
        # 허수아비 이미지 캐시 (성능 최적화)
        self.scarecrow_scaled_cache = None
        self.scarecrow_cache_scale = 1.0
        self.scarecrow_cache_rotation = 0
        
        # 충격파 애니메이션 최적화 (UI에서 N프레임마다 업데이트)
        self.frame_counter = 0
        self.ui_update_interval = self.game_data.get_setting('ui_update_interval', 2)
        self.max_floating_messages = 30  # floating_messages 최대 개수 (성능 최적화)
        
        # 스프라이트 최적화 모드 (DB에서 로드)
        if temp_stats:
            self.enable_particles = temp_stats.get('enable_particles', True)
            self.enable_screen_shake = temp_stats.get('enable_screen_shake', True)
            self.enable_impact_waves = temp_stats.get('enable_impact_waves', True)
            self.show_floating_messages = temp_stats.get('show_floating_messages', True)
            self.ui_update_interval = temp_stats.get('ui_update_interval', 2)
        else:
            self.enable_particles = True
            self.enable_screen_shake = True
            self.enable_impact_waves = True
            self.show_floating_messages = True
            self.ui_update_interval = 2
        
        # 자동사냥 시스템 (초기값, 나중에 레벨 로드 후 업데이트)
        self.auto_hunt_enabled = True  # 기본값 True, 레벨 로드 후 조정
        self.auto_hunt_timer = 0
        self.auto_hunt_count = 0  # 자동사냥 횟수 (10회까지 가능)
        
        # 퀘스트 진행 상치 업데이트
        self.pending_gold_quest = 0  # 골드 획득 퀘스트 진행
        
        # 재생 시스템 (1분마다 재생 능력치만큼 HP 회복)
        self.regeneration_timer = 0
        
        # 빌드 시스템 (DB에서 로드)
        self.available_jobs = self.game_data.get_available_jobs()
        self.locked_jobs = self.game_data.get_locked_jobs()
        self.job_combinations = self.game_data.get_job_combinations()
        self.build_selection = [None, None]  # 충격파의 2개 선택
        self.build_reset_count = 0  # 초기화 횟수
        
        # 직업별 숙련도 시스템
        self.job_proficiency = {}  # {job_id: {'exp': int, 'level': int, 'total_exp': int}}
        self.proficiency_per_kill = 10  # 허수아비 처치당 기본 숙련도 경험치
        self.max_proficiency_level = 50  # 최대 숙련도 레벨
        
        # 유물 상태 이미지
        self.auto_hunt_button_clicks = 0  # 자동사냥 버튼 클릭 횟수
        self.hidden_build_unlocked = False  # 유물 상태 닫힘 여부
        
        # 충격파의 패시브 스킬 (DB에서 로드)
        self.job_passive_skills = self.game_data.get_job_passive_skills()
        
        # 패시브 스킬 효과 상태
        self.magic_amplify_buff = False  # 마법사: 마법 증폭 버프
        self.wild_instinct_counter = 0  # 야수꾼: 연속타격 카운트
        
        # 충격파의 스킬 트리 상태 (UI에서)
        self.skill_tree_nodes = {}  # 스킬트리 노드
        self.skill_tree_points = 0  # 남은 가용한 포인트
        self.skill_tree_offset = [0, 0]  # 스크롤 오프셋
        self.skill_tree_reset_count = 0  # 스킬트리 초기화 횟수
        
        # 로어 시스템 (LoreSystem 클래스로 이동됨)
        # self.lore_category, self.lore_data는 lore_system에서 관리
        
        # 충격파의 업데이트 확인 상태
        self.update_check_timer = 300.0  # 5분마다 업데이트 확인
        self.update_notified = False  # 이미 이번에 이미 알림을 받았는지
        self.force_update_required = False  # 유물 상태에서 강제 업데이트 필요 여부
        self.update_countdown = 30.0  # 30초 카운트다운
        self.new_update_detected = False  # 새로운 업데이트 감지
        self.current_version = self.load_current_version()  # 즉시 로드 후 최초 업데이트 체크
        
        # 스킬 시스템 (패시브 분리, 8개 장착 가능)
        self.equipped_skills = [None] * 8  # 충격파의 스킬 (최대 8개)
        self.owned_skills = []  # 소유 스킬 목록 (인벤토리 역할)
        self.pending_skill = None  # 충격파의 스킬 대기
        self.dragging_skill = None  # 드래그 중인 스킬
        self.dragging_from = None  # 드래그 시작 위치 ('equipped' or 'owned')
        
        # 버프 시스템 (시간제한 버프, 4개 표시)
        self.buff_slots = []  # [(buff_id, buff_name, icon, expire_timestamp), ...]
        
        # 스킬 효과 누적 변수들
        self.skill_hit_count = 0  # 메타몽: 공격 횟수 카운트
        self.skill_power_buff_remaining = 0  # 메타몽: 강화 남은 횟수
        
        # 패시브 스킬 애니메이션
        self.passive_animation_angle = 0  # 회전 각도
        
        # 스킬 아이콘 캐시 (성능 향상)
        self.skill_icons = {}
        
        # 포션 이미지 캐시
        self.hp_potion_img_cached = None
        self.mp_potion_img_cached = None
        
        # load_potion_icon을 사용하여 포션 아이콘 로드
        hp_potion_icon = self.load_potion_icon('hp_potion_01')
        if hp_potion_icon:
            self.hp_potion_img_cached = pygame.transform.scale(hp_potion_icon, (46, 46))
        
        mp_potion_icon = self.load_potion_icon('mp_potion_01')
        if mp_potion_icon:
            self.mp_potion_img_cached = pygame.transform.scale(mp_potion_icon, (46, 46))
        
        # 다이아몬드 아이콘 이미지 캐시
        self.diamond_icon_img = None
        try:
            diamond_img = pygame.image.load(get_resource_path('images/icon/INV_Misc_Gem_Diamond_01.PNG'))
            self.diamond_icon_img = pygame.transform.scale(diamond_img, (20, 20))
        except:
            pass
        
        # 골드 아이콘 이미지 캐시
        self.gold_icon_img = None
        try:
            gold_img = pygame.image.load(get_resource_path('images/icon/INV_Misc_Coin_01.PNG'))
            self.gold_icon_img = pygame.transform.scale(gold_img, (20, 20))
        except:
            pass
        
        # 강화 시스템
        self.enhancement_target = None  # 강화할 장비 슬롯
        self.enhancement_in_progress = False  # 강화 진행 중 여부
        self.enhancement_sound = None  # 강화 사운드
        self.enhancement_start_time = 0  # 강화 사운드
        
        # 퀘스트 시스템
        self.show_quest_window = False
        self.quest_category = 'daily'  # daily, weekly, sub, main
        self.available_quests = []  # 유물 상태에서 퀘스트 목록
        self.accepted_quests = []  # 충격파의 퀘스트 목록
        self.quest_scroll_offset = 0
        self.quest_hover_index = -1
        self.last_quest_reset_check = 0  # 유물 상태에서 퀘스트 초기화 확인 타이머
        
        # 강화 사운드
        try:
            self.enhancement_sound = pygame.mixer.Sound('sounds/enhancement.mp3')
            self.enhancement_sound.set_volume(0.5)
        except:
            self.enhancement_sound = None
        
        # 상단 메뉴바
        self.menu_bar_rects = {}  # 메뉴바 버튼 영역
        self.menu_bar_open = None  # 현재 열려있는 메뉴
        self.menu_dropdown_rects = {}  # 메뉴바 드롭다운 영역
        # 마우스 클릭 기록 타이머
        self.click_timestamps = []  # 최근 클릭 시간 기록
        self.suspicious_clicks = 0  # 의심스러운 클릭 횟수
        
        # 충격파의 업데이트 확인 상태
        self.last_update_check_time = time.time()  # 충격파의 업데이트 확인 시간
        self.update_check_interval = self.game_data.get_setting('update_check_interval', 600)
        self.show_update_alert = False  # 충격파의 알림 표시 여부
        self.new_version_available = None  # 새 버전 정보
        self.auto_click_blocked = False  # 자동 클릭 차단 상태
        self.block_start_time = 0  # 유물 상태 시작 시간
        self.block_duration = self.game_data.get_setting('auto_click_block_duration', 60)
        self.warning_count = 0  # 경고 횟수
        
        # 강제 로그아웃 체크
        self.last_force_logout_check = time.time()
        self.force_logout_check_interval = 5.0  # 5초마다 체크
        
        # 업적 UI 인터페이스 상태
        self.achievement_category = 'all'  # 'all', 'completed', 'incomplete'
        
        # 장비 슬롯 UI 인터페이스 상태
        self.hovered_equipment_slot = None
        self.equipment_slot_rects = {}
        self.hovered_popup_stat = None  # 팝업 스탯 툴팁 인터페이스 상태
        self.popup_stat_rects = {}  # 팝업 스탯 영역
        self.hovered_skill_slot = None  # 스킬 슬롯 인터페이스 상태
        self.skill_slot_rects = {}  # 스킬 슬롯 영역
        self.hovered_buff_slot = None  # 버프 슬롯 인터페이스 상태
        self.buff_slot_rects = {}  # 버프 슬롯 영역
        
        # 플레이어 상태
        self.player_hp = 100
        self.player_max_hp = 100
        self.player_mp = 50
        self.player_max_mp = 50
        self.player_attack = 1
        self.is_dead = False  # 플레이어 사망
        self.revive_cost = 1000  # 부활 비용 (기본 부활 1000골드)
        self.death_timer = 0  # 사망 경과 시간 (초 단위)
        self.free_revive_time = self.game_data.get_setting('free_revive_time', 60)
        self.death_flash_timer = 0  # 사망 깜빡임 타이머
        
        # 충격파의 상태 (최대 100포인트, 10포인트 단위로 증가)
        self.conqueror_hp = 0  # 추가 체력
        self.conqueror_mp = 0  # 추가 마나
        self.conqueror_action = 0  # 행동력 (스킬 사용 횟수 제한)
        self.conqueror_penetration = 0  # 관통력 (방어력 무시)
        self.conqueror_resistance = 0  # 저항력 (상태이상/디버프 저항 확률)
        self.conqueror_defense = 0  # 방어도 (레벨 1000+, 1포인트당 10 방어)
        self.conqueror_evasion = 0  # 회피 (레벨 1500+, 1포인트당 0.5% 회피)
        self.available_conqueror_points = 0  # 남은 가용한 포인트
        self.total_conqueror_points_earned = 0  # 총 획득한 포인트
        
        # 캐릭터 정보
        self.character_title = ""  # 칭호
        self.character_job = "초보자"  # 직업
        
        # 허수아비 상태
        self.scarecrow_level = 1
        self.player_level = 1  # player_level은 scarecrow_level의 별칭
        self.scarecrow_hp = 10
        self.scarecrow_max_hp = 10
        self.scarecrow_sp = 0  # SP (스킬 포인트/스탠스 포인트)
        self.scarecrow_max_sp = 10  # 최대 SP
        self.scarecrow_defense = 0  # 방어력
        self.scarecrow_attack = 0  # 공격력
        self.scarecrow_critical = 0  # 치명타 확률 (%)
        self.scarecrow_evasion = 0  # 회피 확률 (%)
        self.scarecrow_hit_counter = 0  # 타격 카운터 (10번 당하면 1번 공격)
        self.scarecrows_defeated = 0
        self.is_special_scarecrow = False
        self.special_ability = None  # 'evasion', 'escape', 'reflect'
        self.special_value = 0
        self.scarecrow_prefix = ""  # 허수아비 접두사 문자열 (예: "강력한", "빠른")
        
        # 허수아비 속성 저항 (200%까지 중첩)
        self.scarecrow_element = None  # 'fire', 'ice', 'nature', 'lightning', 'dark', 'holy'
        self.scarecrow_resistances = {
            'fire': 0,
            'ice': 0,
            'nature': 0,
            'lightning': 0,
            'dark': 0,
            'holy': 0
        }
        
        # 플레이어 버프 상태
        self.player_buffs = []  # [{'strength': 10, 'duration': 30, ...}, ...]
        
        # 플레이어 디버프 상태
        self.player_debuffs = {
            'attack_reduction': 0,  # 공격력 감소 %
            'gold_reduction': 0,    # 골드 획득 감소 %
            'damage_over_time': 0,  # 지속 피해
            'slow': 0,              # 이동 속도 감소 (이동 불가 포함)
            'blackout': 0,          # 암흑 (화면 어둡게)
            'taunt': 0,             # 도발 (허수아비 대사출력)
            'thief': 0              # 강탈 (골드 훔침)
        }
        self.debuff_timer = 0  # 시간 경과 디버프 누적 시간 (damage_over_time 등)
        self.permanent_debuffs = {}  # 영구 디버프 (허수아비 죽을 때까지 유지)
        self.taunt_flicker_timer = 0  # 도발 깜빡임 타이머
        self.thief_steal_timer = 0    # 강탈 훔침 타이머
        self.taunt_messages = self.game_data.get_taunt_messages()  # DB에서 로드
        self.current_taunt = ""
        
        # 상점 카테고리
        self.shop_category = 'skill'  # 'skill', 'title', 'artifact', 'potion'
        self.shop_scroll_offset = 0  # 상점 스크롤 오프셋
        
        # 물약 연속 구매 (마우스 꾹 누르기)
        self.potion_button_pressed = None  # 현재 누르고 있는 버튼 ID
        self.potion_button_hold_time = 0  # 버튼을 누르고 있는 시간
        self.potion_purchase_interval = 0.15  # 구매 간격 (초)
        
        # 인벤토리 시스템 (물약)
        self.inventory = {}  # {item_id: {'name': str, 'count': int, 'auto_use': bool, 'threshold': float}}
        self.hovered_inventory_slot = None
        self.inventory_slot_rects = []  # 클릭 영역들 (item_id, rect) 리스트
        self.dragging_item = None  # 드래그 중인 아이템 ID
        self.dragging_item_index = None  # 드래그 시작 인덱스
        
        # 장비 슬롯 (DB에서 로드)
        self.equipment_slots = self._load_equipment_slots()
        
        self.equipped_items = {}
        self.pending_equipment = None  # 획득한 장비 임시 저장
        self.pending_artifact = None  # 획득한 유물 임시 저장
        self.selected_equipment = None  # 클릭한 장비 장비 슬롯 (옵션 창용)
        self.pending_inventory_item = None  # 클릭한 인벤토리 아이템 (사용/폐기 선택용)
        
        # 아코디언 접기 상태
        self.equipment_accordion_open = True  # 착용 장비 펼침/접힘
        self.stats_accordion_open = True  # 능력치 총합 펼침/접힘
        
        # 채팅 시스템
        self.chat_system = ChatSystem(self)
        
        # 출석체크 시스템
        self.last_attendance_date = None  # 마지막 출석 날짜 (YYYY-MM-DD)
        self.attendance_checked_today = False  # 오늘 출석 완료 여부
        
        # 세트 아이템 시스템
        self.set_bonuses = {}  # 현재 적용 중인 세트 보너스 정보
        
        # 업적 시스템
        self.achievements = self.get_achievements_list()
        self.completed_achievements = []  # 달성한 업적 ID 리스트
        self.achievement_progress = {}  # 업적 진행도 {achievement_id: current_value}
        
        # 칭호 시스템
        self.unlocked_titles = []  # 획득한 칭호 ID 리스트
        self.active_title = None  # 현재 활성화된 칭호 ID
        
        # 업적 시스템 (Alignment System)
        self.alignment = 0  # -100(악) ~ 0(중립) ~ +100(선)
        self.alignment_event_popup = None  # 정렬 이벤트 팝업 표시 이벤트
        self.last_alignment_event_level = 0  # 충격파레벨 이벤트가 마지막으로 발생한 레벨
        
        # 용병 시스템
        self.mercenaries = []  # 유물 상태의 용병 목록 (최대 3명) [{'name': str, 'grade': str, 'stats': dict, 'attack_timer': float}, ...]
        self.mercenary_draw_count = 0  # 용병 드로우 횟수
        
        # 첫 구매 팩 상태
        self.first_purchase_pack_purchased = False  # 첫 구매 팩 구매 여부
        self.first_purchase_pack_icon = None  # 첫 구매 팩 아이콘
        try:
            first_pack_path = get_resource_path('images/store/First.png')
            self.first_purchase_pack_icon = pygame.image.load(first_pack_path).convert_alpha()
            self.first_purchase_pack_icon = pygame.transform.scale(self.first_purchase_pack_icon, (80, 80))
            print("첫 구매 팩 아이콘 로드 성공")
        except Exception as e:
            print(f"첫 구매 팩 아이콘 로드 실패: {e}")
        
        # 던전 시스템
        self.in_dungeon = False  # 던전 입장 여부
        self.current_dungeon = None  # 현재 던전 ID
        self.dungeon_monster_image = None  # 던전 몬스터 이미지
        self.dungeon_monster_name = ''  # 던전 몬스터 이름
        self.dungeon_monster_hp = 0  # 던전 몬스터 체력
        self.dungeon_monster_max_hp = 0  # 던전 몬스터 최대 체력
        self.dungeon_monster_level = 1  # 던전 몬스터 레벨
        self.dungeon_monster_special = None  # 던전 몬스터 효과
        
        # UI 시스템
        import os
        try:
            font_path = os.path.join(os.path.dirname(__file__), 'fonts', 'NanumGothic.ttf')
            self.manager = pygame_gui.UIManager((width, height), 'theme.json')
            # UIManager에 폰트 추가
            self.manager.add_font_paths('NanumGothic', font_path)
            self.manager.preload_fonts([{'name': 'NanumGothic', 'point_size': 14, 'style': 'regular'}])
        except Exception as e:
            print(f"pygame_gui UIManager 초기화 실패: {e}")
            # theme.json 없이 다시 시도
            try:
                self.manager = pygame_gui.UIManager((width, height))
            except:
                # 최후의 수단: 더미 매니저
                self.manager = None
        
        # 자동저장 타이머 (1초 = 60프레임)
        self.auto_save_timer = 60.0
        self.last_save_message_timer = 0
        
        # 한글 폰트 로드 (Nanum Gothic 폰트 로드) - 성능 최적화: 필요한 모든 크기 미리 로드
        font_path = get_resource_path('fonts/NanumGothic.ttf')
        self.korean_font_micro = pygame.font.Font(font_path, 9)  # 9px 추가
        self.korean_font_mini = pygame.font.Font(font_path, 10)  # 10px 추가
        self.korean_font_tiny = pygame.font.Font(font_path, 12)
        self.korean_font_small = pygame.font.Font(font_path, 14)
        self.korean_font = pygame.font.Font(font_path, 16)
        self.korean_font_medium = pygame.font.Font(font_path, 18)  # 18px 추가
        self.korean_font_medium_20 = pygame.font.Font(font_path, 20)  # 20px 추가
        self.korean_font_large = pygame.font.Font(font_path, 24)
        self.korean_font_xl = pygame.font.Font(font_path, 28)  # 28px 추가
        self.korean_font_xxl = pygame.font.Font(font_path, 48)  # 48px 추가 (카운트다운용)
        
        # 이모지 폰트 로드
        emoji_font_path = get_resource_path('fonts/NotoColorEmoji-Regular.ttf')
        try:
            self.emoji_font_small = pygame.font.Font(emoji_font_path, 14)
            self.emoji_font = pygame.font.Font(emoji_font_path, 16)
            self.emoji_font_medium = pygame.font.Font(emoji_font_path, 20)
            self.emoji_font_large = pygame.font.Font(emoji_font_path, 24)
            self.add_system_log("이모지 폰트 로드 완료")
        except:
            # 이모지 폰트 로드 실패 시 기본 폰트 사용
            self.emoji_font_small = self.korean_font_small
            self.emoji_font = self.korean_font
            self.emoji_font_medium = self.korean_font_medium
            self.emoji_font_large = self.korean_font_large
            self.add_system_log("이모지 폰트 로드 실패, 기본 폰트 사용")
        
        # Phase 2-3 시스템 초기화 (시스템 별 초기화 작업 수행)
        self.ui_renderer = UIRenderer(self)
        self.combat_system = CombatSystem(self)
        self.inventory_manager = InventoryManager(self)
        self.equipment_manager = EquipmentManager(self)
        self.shop_manager = ShopManager(self)
        self.event_manager = EventManager(self)
        self.stats_calculator = StatsCalculator(self)
        self.build_system = BuildSystem(self)
        self.lore_system = LoreSystem(self)
        self.skill_system = SkillSystem(self)
        self.mail_system = MailSystem(self)
        self.item_system = ItemSystem(self)
        self.settings_manager = SettingsManager(self)
        self.system_log_manager = SystemLogManager(self)
        self.scarecrow_system = ScarecrowSystem(self)
        self.dungeon_system = DungeonSystem(self)
        self.raid_system = RaidSystem(self)
        self.mercenary_system = MercenarySystem(self)
        self.title_system = TitleSystem(self)
        self.alignment_system = AlignmentSystem(self)
        self.enchantment_system = EnchantmentSystem(self)
        
        # 스킬 엔진 초기화 (데이터 기반 스킬 시스템)
        from systems.skill_engine import SkillEngine
        self.skill_engine = SkillEngine(self)
        
        self.add_system_log("Phase 2-3 시스템 초기화 완료")
        
        # UI 생성
        self.create_ui()
        
        # 충격파 시스템 초기화
        self.load_player_data()
        
        # 기본 마우스 커서 설정
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
        
        # 허수아비 위치 및 크기 (화면 중앙에서 왼쪽으로 치우친 위치)
        # 허수아비 위치
        scarecrow_x = (self.width // 2) - 400  # 화면 좌측에서 약간 왼쪽으로 치우친 위치
        scarecrow_y = 150
        self.scarecrow_rect = pygame.Rect(scarecrow_x, scarecrow_y, 250, 350)
        self.scarecrow_clicked = False
        self.click_animation_timer = 0
        
        # 히트 사운드 (플레이어 공격 효과음)
        try:
            hit_sound_path = get_resource_path('sounds/hit.wav')
            self.hit_sound = pygame.mixer.Sound(hit_sound_path)
            self.hit_sound.set_volume(self.sfx_volume if self.sfx_enabled else 0)
            self.add_system_log(f"히트 사운드 로드 완료 (볼륨: {self.sfx_volume}, 활성화: {self.sfx_enabled})")
        except Exception as e:
            self.hit_sound = None
            print(f"히트 사운드 로드 실패: {e}")
        
        # 용병 히트 사운드 (플레이어 공격 효과음)
        try:
            mercenary_hit_sound_path = get_resource_path('sounds/chit.wav')
            self.mercenary_hit_sound = pygame.mixer.Sound(mercenary_hit_sound_path)
            self.mercenary_hit_sound.set_volume((self.sfx_volume * 0.5) if self.sfx_enabled else 0)
            self.add_system_log("용병 히트 사운드 로드 완료")
        except Exception as e:
            self.mercenary_hit_sound = None
            self.add_system_log(f"용병 히트 사운드 로드 실패: {e}")
        
        # 플레이어 닉네임 추가 (채팅 메시지)
        player_nickname = self.user.get('nickname', self.user.get('username', '플레이어'))
        self.add_chat_message('시스템', f'{player_nickname} 님이 접속하셨습니다.', (150, 255, 150))
    
    def add_floating_message(self, text, x, y, duration, color):
        """플로팅 메시지 추가 (설정에 따라 표시 여부 결정)"""
        if self.show_floating_messages:
            self.floating_messages.append((text, x, y, duration, color))
            
            # 최대 개수 제한
            if len(self.floating_messages) > self.max_floating_messages:
                self.floating_messages.pop(0)
    
    def load_special_scarecrow_images(self):
        """특수 디버프 상태 허수아비 이미지 로드"""
        debuff_types = [
            'fear', 'blind', 'curse', 'freeze', 'poison',
            'darkness', 'chaos', 'blackout', 'taunt', 'thief',
            'evasion', 'escape', 'reflect'
        ]
        
        for debuff in debuff_types:
            try:
                image_path = get_resource_path(f'images/scarecrow_{debuff}.png')
                image = pygame.image.load(image_path).convert_alpha()
                image = pygame.transform.scale(image, (280, 280))
                self.special_scarecrow_images[debuff] = image
                print(f"{debuff} 특수 디버프 이미지 로드 완료")
            except:
                # 이미지 로드 실패 시 None으로 설정 (기본 이미지 사용)
                self.special_scarecrow_images[debuff] = None
    
    def load_effects(self):
        """효과 이펙트 DB에서 로드"""
        # 히트 효과 로드
        hit_effect = self.effect_manager.load_effect('hit')
        if hit_effect:
            self.hit_sprite_frames = hit_effect['frames']
            self.hit_frame_speed = hit_effect['speed']
            print(f"DB에서 히트 효과 로드 완료")
        else:
            print(f"DB에서 히트 효과 로드 실패")
        
        # 크리티컬 효과 로드
        critical_effect = self.effect_manager.load_effect('critical')
        if critical_effect:
            self.critical_sprite_frames = critical_effect['frames']
            self.critical_frame_speed = critical_effect['speed']
            print(f"DB에서 크리티컬 효과 로드 완료")
        else:
            print(f"DB에서 크리티컬 효과 로드 실패")
        
        # 용병 히트 효과 로드
        mercenary_hit_effect = self.effect_manager.load_effect('mercenary_hit')
        if mercenary_hit_effect:
            self.mercenary_hit_frames = mercenary_hit_effect['frames']
            self.mercenary_hit_speed = mercenary_hit_effect['speed']
            print(f"DB에서 용병 히트 효과 로드 완료")
        else:
            self.mercenary_hit_frames = []
            self.mercenary_hit_speed = 0.05
    
    def reload_effects(self):
        """효과 이펙트 (DB에서 다시 로드)"""
        self.effect_manager.reload_all()
        self.load_effects()
        print("효과 이펙트 다시 로드 완료")
    
    
    def load_skill_icon(self, skill_id, icon_filename=None):
        """스킬 아이콘 이미지 로드 (DB에서 로드)"""
        if skill_id in self.skill_icons:
            return self.skill_icons[skill_id]
        
        try:
            # icon_filename을 지정하지 않으면 DB에서 가져옴
            if not icon_filename:
                skill_data = self.db.get_skill_by_id(skill_id)
                if skill_data and skill_data.get('icon'):
                    icon_filename = skill_data['icon']
                else:
                    icon_filename = f'{skill_id}.png'
            
            # 아이콘 이미지 폴더 경로
            icon_dir = get_resource_path('images/icon')
            if os.path.exists(icon_dir):
                # 폴더 내 파일 검색
                matching_files = [f for f in os.listdir(icon_dir) if f.lower() == icon_filename.lower()]
                
                if matching_files:
                    # 아이콘 이미지 로드
                    icon_path = os.path.join(icon_dir, matching_files[0])
                    icon_image = pygame.image.load(icon_path)
                    self.skill_icons[skill_id] = pygame.transform.scale(icon_image, (36, 36))
                    print(f"스킬 아이콘 로드 완료: {skill_id} ({matching_files[0]})")
                    return self.skill_icons[skill_id]
        except Exception as e:
            print(f"스킬 아이콘 로드 실패: {skill_id} - {e}")
        
        return None
    
    def load_potion_icon(self, potion_id):
        """포션 아이콘 이미지 로드"""
        if not hasattr(self, 'potion_icons'):
            self.potion_icons = {}
        
        if potion_id in self.potion_icons:
            return self.potion_icons[potion_id]
        
        try:
            # 포션 ID에 따른 아이콘 파일명 매핑
            icon_mapping = {
                'hp_potion': 'INV_Alchemy_80_Potion01Red.PNG',
                'hp_potion_01': 'INV_Alchemy_80_Potion01Red.PNG',
                'mp_potion': 'INV_Alchemy_80_Potion01Blue.PNG',
                'mp_potion_01': 'INV_Alchemy_80_Potion01Blue.PNG'
            }
            
            # HP/MP 포션 자동 감지
            if 'hp' in potion_id.lower():
                icon_filename = 'INV_Alchemy_80_Potion01Red.PNG'
            elif 'mp' in potion_id.lower():
                icon_filename = 'INV_Alchemy_80_Potion01Blue.PNG'
            else:
                icon_filename = icon_mapping.get(potion_id, 'INV_Alchemy_80_Potion01Red.PNG')
            icon_dir = get_resource_path('images/icon')
            icon_path = os.path.join(icon_dir, icon_filename)
            
            if os.path.exists(icon_path):
                icon_image = pygame.image.load(icon_path)
                self.potion_icons[potion_id] = icon_image
                print(f"포션 아이콘 로드 완료: {potion_id} ({icon_filename})")
                return self.potion_icons[potion_id]
            else:
                print(f"포션 아이콘 파일을 찾을 수 없음: {icon_path}")
        except Exception as e:
            print(f"포션 아이콘 로드 실패: {e}")
        
        return None
    
    def get_achievements_list(self):
        """업적 목록 (DB에서 로드)"""
        # DB에서 모든 업적 데이터 로드
        achievements_data = self.db.get_all_achievements()
        
        # 유물 상태로 변환
        achievements = []
        for ach in achievements_data:
            reward = {}
            if ach.get('reward_gold', 0) > 0:
                reward['gold'] = ach['reward_gold']
            if ach.get('reward_diamond', 0) > 0:
                reward['diamond'] = ach['reward_diamond']
            
            achievements.append({
                'id': ach['id'],
                'name': ach['name'],
                'description': ach['description'],
                'goal': ach['goal'],
                'goal_type': ach['goal_type'],
                'reward': reward,
                'title': ach.get('title_reward')
            })
        
        # DB에서 업적 데이터가 없으면 기본 업적 목록 반환
        if not achievements:
            return [
            # 기본 업적
            {
                'id': 'first_blood',
                'name': '첫사냥',
                'description': '첫번째 허수아비를 토벌하였다.',
                'goal': 1,
                'goal_type': 'scarecrows_defeated',
                'reward': {'gold': 100},
                'title': None
            },
            {
                'id': 'beginner_hunter',
                'name': '초보 사냥꾼',
                'description': '허수아비 10마리 토벌',
                'goal': 10,
                'goal_type': 'scarecrows_defeated',
                'reward': {'gold': 500},
                'title': None
            },
            {
                'id': 'veteran_hunter',
                'name': '숙련된 사냥꾼',
                'description': '허수아비 100마리 토벌',
                'goal': 100,
                'goal_type': 'scarecrows_defeated',
                'reward': {'gold': 5000, 'diamond': 10},
                'title': 'title_veteran'
            },
            {
                'id': 'master_hunter',
                'name': '마스터 사냥꾼',
                'description': '허수아비 1000마리 토벌',
                'goal': 1000,
                'goal_type': 'scarecrows_defeated',
                'reward': {'gold': 50000, 'diamond': 100},
                'title': 'title_master'
            },
            {
                'id': 'legendary_hunter',
                'name': '전설의 사냥꾼',
                'description': '허수아비 10000마리 토벌',
                'goal': 10000,
                'goal_type': 'scarecrows_defeated',
                'reward': {'gold': 500000, 'diamond': 1000},
                'title': 'title_legend'
            },
            
            # 유물 상태
            {
                'id': 'level_50',
                'name': '중급자',
                'description': '허수아비 레벨 50 달성',
                'goal': 50,
                'goal_type': 'scarecrow_level',
                'reward': {'diamond': 50},  # 다이아몬드 50개 보상
                'title': None
            },
            {
                'id': 'level_100',
                'name': '고급자',
                'description': '허수아비 레벨 100 달성',
                'goal': 100,
                'goal_type': 'scarecrow_level',
                'reward': {'diamond': 100},
                'title': 'title_conqueror'
            },
            {
                'id': 'level_500',
                'name': '전문가',
                'description': '허수아비 레벨 500 달성',
                'goal': 500,
                'goal_type': 'scarecrow_level',
                'reward': {'diamond': 500},
                'title': 'title_expert'
            },
            
            # 골드 수집
            {
                'id': 'rich_man',
                'name': '부자',
                'description': '골드 10만 획득',
                'goal': 100000,
                'goal_type': 'gold',
                'reward': {'diamond': 50},
                'title': None
            },
            {
                'id': 'millionaire',
                'name': '백만장자',
                'description': '골드 100만 획득',
                'goal': 1000000,
                'goal_type': 'gold',
                'reward': {'diamond': 500},
                'title': 'title_millionaire'
            },
            
            # 장비 수집
            {
                'id': 'equipment_collector',
                'name': '장비 수집가',
                'description': '장비 10개 획득',
                'goal': 10,
                'goal_type': 'total_equipment',
                'reward': {'diamond': 30},
                'title': None
            },
            {
                'id': 'legendary_equipment',
                'name': '전설의 장비',
                'description': '전설 장비 1개 획득',
                'goal': 1,
                'goal_type': 'legendary_equipment',
                'reward': {'diamond': 100},
                'title': 'title_legendary'
            },
            
            # 부활 생존자
            {
                'id': 'death_survivor',
                'name': '부활 생존자',
                'description': '부활 횟수 10회 달성',
                'goal': 10,
                'goal_type': 'revive_count',
                'reward': {'diamond': 200},
                'title': 'title_phoenix'
            },
            {
                'id': 'special_hunter',
                'name': '특별한 사냥꾼',
                'description': '특별 허수아비 50마리 토벌',
                'goal': 50,
                'goal_type': 'special_scarecrows',
                'reward': {'diamond': 150},
                'title': 'title_special_hunter'
            },
            {
                'id': 'skill_master',
                'name': '기술 마스터',
                'description': '기술 5개 획득',
                'goal': 5,
                'goal_type': 'total_skills',
                'reward': {'diamond': 100},
                'title': 'title_skill_master'
            }
        ]
        
        return achievements
    
    def get_titles_list(self):
        """칭호 목록 (DB에서 불러오기)"""
        return self.title_system.get_titles_list()
    
    def get_skill_list(self):
        """기술 목록을 데이터베이스에서 불러오기"""
        # DB에서 기술 데이터를 불러오기
        skills_data = self.db.get_all_skills()
        
        # 상태를 변환 (DB의 형식에 맞게)
        skills = []
        for skill in skills_data:
            # is_shop_item이 0이거나 가격이 0 이하인 경우 제외
            if not skill.get('is_shop_item', 0) or skill['price'] <= 0:
                continue
                
            # 설명에 줄바꿈 문자 적용
            description = skill['description']
            
            skills.append({
                'id': skill['id'],
                'name': skill['name'],
                'description': description,
                'price': skill['price'],
                'icon': skill.get('icon', 'O'),
                'type': skill.get('skill_type', 'passive'),
                'shop_price_type': skill.get('shop_price_type', 'diamond'),
                'shop_gold_price': skill.get('shop_gold_price', 0),
                'shop_diamond_price': skill.get('shop_diamond_price', skill['price'])
            })
        
        # DB에서 기술 데이터를 불러오지 못한 경우 기본 기술 목록 반환
        if not skills:
            return [
            {
                'id': 'one_hit_teacher',
                'name': '일타 강사',
                'description': '100번 적 처치\n콤보 10회 달성\n공격력 +10',
                'price': 5500,  # 가격
                'icon': 'one_hit_teacher',
                'type': 'passive'
            },
            {
                'id': 'gold_rush',
                'name': '골드 러시',
                'description': '골드 획득량 증가\n5% 확률로\n골드 2배 획득',
                'price': 5500,
                'icon': 'gold_rush.png',
                'type': 'passive'
            },
            {
                'id': 'life_drain',
                'name': '생명 흡수',
                'description': '공격 시\n5% 확률로\nHP 회복',
                'price': 5500,
                'icon': 'life_drain.png',
                'type': 'passive'
            },
            {
                'id': 'combo_master',
                'name': '콤보 마스터',
                'description': '콤보 횟수 증가\n5회 달성\n콤보 공격력 +50%',
                'price': 5500,
                'icon': 'combo_master.png',
                'type': 'passive'
            },
            {
                'id': 'critical_boost',
                'name': '치명타 강화',
                'description': '치명타 확률 증가\n+10%\n치명타 피해량 3배',
                'price': 5500,
                'icon': 'Ability_CriticalStrike.PNG',
                'type': 'passive'
            }
        ]
        
        return skills
    
    def get_mercenary_grades(self):
        """용병 등급 목록"""
        return self.mercenary_system.get_mercenary_grades()
    
    def draw_mercenary_card(self, grade):
        """용병 카드 뽑기"""
        return self.mercenary_system.draw_mercenary_card(grade)
    
    def draw_random_mercenary(self):
        """랜덤 용병 카드 뽑기"""
        return self.mercenary_system.draw_random_mercenary()
    
    def get_mercenary_draw_cost(self):
        """용병 카드 뽑기 비용"""
        return self.mercenary_system.get_mercenary_draw_cost()
    
    def add_mercenary(self, mercenary):
        """용병 추가 (최대 3명)"""
        self.mercenary_system.add_mercenary(mercenary)
    
    def replace_mercenary(self, index):
        """용병 교체"""
        self.mercenary_system.replace_mercenary(index)
    
    def get_fastest_mercenary_cooldown(self):
        """용병 중 가장 빠른 쿨타임 반환"""
        return self.mercenary_system.get_fastest_mercenary_cooldown()
    
    def get_mercenary_total_stats(self):
        """용병들의 총 능력치 반환"""
        return self.mercenary_system.get_mercenary_total_stats()
    

    def get_top_info_text(self):
        """상단 정보 텍스트 생성 (HP/MP 포함)"""
        # 장비 능력치 합산
        total_strength = sum(item.get('strength', 0) for item in self.equipped_items.values())
        total_luck = sum(float(item.get('luck', 0)) for item in self.equipped_items.values())
        total_experience = sum(item.get('experience', 0) for item in self.equipped_items.values())
        
        # 닉네임 표시 (닉네임이 없으면 사용자 이름)
        display_name = self.user.get('nickname', self.user['username'])
        
        # 칭호 표시 (활성 칭호)
        active_title_name = ""
        if self.active_title:
            titles_list = self.get_titles_list()
            if self.active_title in titles_list:
                active_title_name = f" - ({titles_list[self.active_title]['name']})"
        
        info = f"플레이어: {display_name} - ({self.character_job}){active_title_name} / "
        info += f"허수아비 Lv: {self.scarecrow_level} / "
        info += f"골드: {self.format_number(self.gold)} / 다이아몬드: {self.diamond} / 상자레벨: Lv.{self.box_level}"
        
        # 능력치 요약
        if self.debuff_timer > 0:
            info += f" 남은 디버프 {int(self.debuff_timer)}초"
        
        return info
    
    def format_number(self, num):
        """숫자 간략화 (예: 1.5K, 2.3M)"""
        if num < 1000:
            return str(int(num))
        elif num < 1000000:
            return f"{num/1000:.1f}K"
        elif num < 1000000000:
            return f"{num/1000000:.1f}M"
        elif num < 1000000000000:
            return f"{num/1000000000:.1f}B"
        else:
            return f"{num/1000000000000:.1f}T"
    
    def draw_gradient_rect(self, surface, rect, color_top, color_bottom, border_radius=0):
        """그라데이션 사각형 그리기 (현재 구현중: 임시로 단색)"""
        rect = pygame.Rect(rect)
        
        # 그라데이션 대신 평균 색상 채우기 (임시 5-10프레임 정도)
        avg_color = tuple((color_top[i] + color_bottom[i]) // 2 for i in range(3))
        pygame.draw.rect(surface, avg_color, rect, border_radius=border_radius)
        return  # 충격파 상태 표시 임시 중단
        
        # 충격파 색상 변환 (0-255 범위 유지)
        def clamp_color(c):
            return tuple(max(0, min(255, int(val))) for val in c[:3])
        
        color_top = clamp_color(color_top)
        color_bottom = clamp_color(color_bottom)
        
        for y in range(rect.height):
            ratio = y / rect.height
            r = int(color_top[0] + (color_bottom[0] - color_top[0]) * ratio)
            g = int(color_top[1] + (color_bottom[1] - color_top[1]) * ratio)
            b = int(color_top[2] + (color_bottom[2] - color_top[2]) * ratio)
            pygame.draw.line(surface, (r, g, b), 
                           (rect.x, rect.y + y), 
                           (rect.x + rect.width, rect.y + y))
        
        if border_radius > 0:
            # 모서리 반경 마스크
            mask_surface = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(mask_surface, (255, 255, 255, 0), mask_surface.get_rect(), border_radius=border_radius)
    
    # draw_menu_bar를 UIRenderer로 이동
    
    def check_legitimate_click(self):
        """자동 클릭 여부 확인 (최적화 및 개선된 매크로 감지)"""
        current_time = time.time()
        
        # 자동 클릭 차단 확인
        if self.auto_click_blocked:
            elapsed = current_time - self.block_start_time
            if elapsed >= self.block_duration:
                # update 메서드에서 해제 처리
                pass
            else:
                # 메시지 표시 빈도 감소 (5초마다)
                if not hasattr(self, '_last_block_msg') or current_time - self._last_block_msg > 5:
                    remaining = int(self.block_duration - elapsed)
                    self.floating_messages.append((
                        f'⚠️ 클릭 차단 ({remaining}초)',
                        self.width // 2 - 100, 300, 1.0, (255, 50, 50)
                    ))
                    self._last_block_msg = current_time
                return False
        
        # 클릭 타임스탬프 기록 (최근 30개로 감소하여 메모리 최적화)
        self.click_timestamps.append(current_time)
        if len(self.click_timestamps) > 30:
            self.click_timestamps.pop(0)
        
        # 최근 15개 클릭 분석 (분석 빈도 감소)
        if len(self.click_timestamps) >= 15 and self.total_clicks % 5 == 0:
            recent_clicks = self.click_timestamps[-15:]
            
            # 1. 클릭 간격 계산 (벡터화 최적화)
            intervals = [recent_clicks[i] - recent_clicks[i-1] for i in range(1, len(recent_clicks))]
            avg_interval = sum(intervals) / len(intervals)
            
            # 2. 표준편차 계산 (변동성 측정)
            variance = sum((x - avg_interval) ** 2 for x in intervals) / len(intervals)
            std_dev = variance ** 0.5
            
            # 3. 1초당 클릭 횟수
            clicks_in_1sec = sum(1 for t in self.click_timestamps if current_time - t <= 1.0)
            
            # 4. 매크로 패턴 감지 (개선된 알고리즘)
            suspicious = False
            reason = ''
            penalty = 0
            
            # 초당 30회 이상 (물리적으로 불가능)
            if clicks_in_1sec >= 30:
                suspicious = True
                reason = f'초당 {clicks_in_1sec}회 (매크로)'
                penalty = 5  # 즉시 차단급
            
            # 초당 20회 이상 (매우 의심)
            elif clicks_in_1sec >= 20:
                suspicious = True
                reason = f'초당 {clicks_in_1sec}회 (고속)'
                penalty = 3
            
            # 평균 간격 0.025초 미만 (40 CPS 이상)
            elif avg_interval < 0.025:
                suspicious = True
                reason = f'간격 {int(1/avg_interval)}CPS'
                penalty = 3
            
            # 표준편차 0.005 미만 + 평균 0.1초 미만 (로봇 패턴)
            elif std_dev < 0.005 and avg_interval < 0.1:
                suspicious = True
                reason = f'패턴 일정 (σ={std_dev:.4f})'
                penalty = 2
            
            # 표준편차 0.01 미만 + 평균 0.08초 미만 (의심)
            elif std_dev < 0.01 and avg_interval < 0.08:
                suspicious = True
                reason = f'패턴 유사 (σ={std_dev:.3f})'
                penalty = 1
            
            
            if suspicious:
                self.suspicious_clicks += penalty
                
                # 즉시 차단 (penalty 5 이상)
                if penalty >= 5:
                    self.auto_click_blocked = True
                    self.block_start_time = current_time
                    self.block_duration = 300  # 5분 차단
                    self.warning_count = 3
                    self.add_notification(
                        f'❌ 매크로 감지! {self.block_duration}초 차단',
                        5.0, (255, 0, 0)
                    )
                    print(f'[차단] 매크로 감지: {self.user["username"]} - {reason}')
                    return False
                
                # 경고 단계 (누적 6회마다)
                if self.suspicious_clicks >= 6 and self.warning_count < 3:
                    self.warning_count += 1
                    self.suspicious_clicks = 0
                    self.add_notification(
                        f'⚠️ 클릭 패턴 경고 {self.warning_count}/3: {reason}',
                        3.0, (255, 150, 0)
                    )
                
                # 3회 경고 후 차단
                elif self.warning_count >= 3:
                    self.auto_click_blocked = True
                    self.block_start_time = current_time
                    self.block_duration = 180  # 3분 차단
                    self.add_notification(
                        f'❌ 클릭 차단! {self.block_duration}초 대기',
                        5.0, (255, 0, 0)
                    )
                    self.floating_messages.append((
                        '자동 클릭 감지',
                        self.width // 2 - 80, 280, 4.0, (255, 50, 50)
                    ))
                    # 로그 출력
                    print(f'[경고] 자동 클릭 차단: 사용자 {self.user["username"]} - {reason}')
                    return False
        
        return True
    
    def load_background_music(self):
        """배경음악 로드 및 재생 설정"""
        music_folder = get_resource_path('music')
        
        # music 폴더가 있는지 확인
        if os.path.exists(music_folder):
            # mp3, ogg, wav 파일 찾기 (정렬된 순서)
            for file in sorted(os.listdir(music_folder)):
                if file.endswith(('.mp3', '.ogg', '.wav')):
                    self.music_playlist.append(os.path.join(music_folder, file))
        
        # 음악 재생 목록이 있는 경우
        if self.music_playlist:
            try:
                # 첫 번째 음악 로드
                pygame.mixer.music.load(self.music_playlist[0])
                if len(self.music_playlist) == 1:
                    # 1곡만 있을 때 반복 재생
                    pygame.mixer.music.play(-1)
                    print(f"배경음악 재생 (반복 재생): {self.music_playlist[0]}")
                else:
                    # 음악 재생 목록이 1곡 이상일 때 (반복 재생 아님)
                    pygame.mixer.music.play(0)
                    pygame.mixer.music.set_endevent(pygame.USEREVENT + 10)  # 유물 상태 이벤트 설정 (음악 재생 종료 번호)
                    print(f"배경음악 재생 목록 ({len(self.music_playlist)}곡): {self.music_playlist[0]}")
            except Exception as e:
                print(f"배경음악 로드 오류: {e}")
        else:
            print("배경음악 파일을 찾을 수 없습니다. music/ 폴더에 음악 파일을 추가해주세요.")
    
    def play_next_music(self):
        """다음 곡 재생 (랜덤)"""
        if len(self.music_playlist) > 1:
            import random
            # 현재 곡과 다른 곡을 랜덤으로 선택
            available_indices = [i for i in range(len(self.music_playlist)) if i != self.current_music_index]
            self.current_music_index = random.choice(available_indices)
            try:
                pygame.mixer.music.load(self.music_playlist[self.current_music_index])
                pygame.mixer.music.play(0)
                print(f"랜덤 곡 재생: {self.music_playlist[self.current_music_index]}")
            except Exception as e:
                print(f"다음 곡 로드 오류: {e}")
    
    def load_current_version(self):
        """현재 버전 정보 로드 및 서버 업데이트 여부 확인"""
        import json
        from pathlib import Path
        import urllib.request
        import ssl
        
        # exe 디렉토리의 version.json 경로
        exe_dir_version = Path(sys.executable).parent / 'version.json' if getattr(sys, 'frozen', False) else Path('version.json')
        
        local_version = '0.0.0'
        try:
            if exe_dir_version.exists():
                with open(exe_dir_version, 'r', encoding='utf-8') as f:
                    local_version = json.load(f).get('version', '0.0.0')
        except:
            pass
        
        # exe 디렉토리에 version.json이 없을 때
        if local_version == '0.0.0':
            try:
                with open('version.json', 'r', encoding='utf-8') as f:
                    local_version = json.load(f).get('version', '0.0.0')
            except:
                pass
        
        # 서버 버전 정보 확인 (업데이트 여부 확인)
        try:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            url = "http://scarecrow.pics/updates/version.json"
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, context=ctx, timeout=5) as response:
                data = response.read()
                server_info = json.loads(data.decode('utf-8'))
                server_version = server_info.get('version', '0.0.0')
                force_update = server_info.get('force_update', False)
                
                # 버전 비교
                local_ver = tuple(map(int, local_version.split('.')))
                server_ver = tuple(map(int, server_version.split('.')))
                
                if server_ver > local_ver:
                    if force_update:
                        # 강제 업데이트 필요
                        self.force_update_required = True
                        self.new_update_detected = True
                        print(f"강제 업데이트 필요: {local_version} -> {server_version}")
                    else:
                        # 선택적 업데이트
                        self.new_update_detected = True
                        print(f"선택적 업데이트 필요: {local_version} -> {server_version}")
        except Exception as e:
            print(f"버전 확인 오류: {e}")
        
        return local_version
    
    def check_for_game_updates(self):
        """게임 업데이트 여부 확인 (선택적)"""
        import json
        import urllib.request
        import ssl
        
        try:
            # SSL 인증서 검증 비활성화
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            url = "http://scarecrow.pics/updates/version.json"
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, context=ctx, timeout=5) as response:
                data = response.read()
                server_info = json.loads(data.decode('utf-8'))
                server_version = server_info.get('version', '0.0.0')
                force_update = server_info.get('force_update', False)
                
                # 버전 비교
                current_ver = tuple(map(int, self.current_version.split('.')))
                server_ver = tuple(map(int, server_version.split('.')))
                
                if server_ver > current_ver and not self.update_notified:
                    # 새 업데이트 감지
                    if force_update:
                        # 강제 업데이트 필요 - 30초 카운트다운
                        self.force_update_required = True
                        self.new_update_detected = True
                        self.update_countdown = 30.0
                        self.notifications.append((f"강제 업데이트 {server_version} 필요! 30초 내에 업데이트 해주세요.", 30.0, (255, 100, 100)))
                        print(f"강제 업데이트 필요: {self.current_version} -> {server_version}")
                    else:
                        # 선택적 업데이트
                        self.notifications.append((f"선택적 업데이트 {server_version} 필요! 게임을 종료 후 업데이트하세요.", 10.0, (100, 255, 100)))
                        print(f"선택적 업데이트 필요: {self.current_version} -> {server_version}")
                    self.update_notified = True
                elif server_ver <= current_ver:
                    # 최신 버전이거나 동일한 버전
                    self.update_notified = False
        except Exception as e:
            print(f"버전 확인 오류: {e}")
    
    def update_top_info(self):
        """상단 정보 업데이트"""
        # pygame.font를 사용할 때 폰트가 없으면 기본 폰트로 대체
        pass
    
    def calculate_box_price(self, box_count):
        """상자 가격 계산 (기본 가격 + 행운이 적용된 가격)"""
        if box_count == 0:
            # 첫 번째 상자: 10골드
            base_price = 10
        elif box_count < 50:
            # 2~50번째: 100골드씩 증가 (100, 200, 300, ..., 5000)
            base_price = box_count * 100
        elif box_count < 100:
            # 51~100번째: 500골드씩 증가 (5500, 6000, 6500, ..., 30000)
            base_price = 5000 + (box_count - 49) * 500
        else:
            # 101번째 이후: 1000골드씩 증가 (31000, 32000, 33000, ...)
            base_price = 30000 + (box_count - 99) * 1000
        
        # 행운이 적용된 가격 계산
        if self.lucky_guy_active:
            discount_amount = int(base_price * self.lucky_guy_discount / 100)
            return max(1, base_price - discount_amount)  # 최소 1 골드
        
        return base_price
    
    def calculate_artifact_box_price(self, box_count):
        """유물 상자 가격 계산 (기본 가격)"""
        if box_count == 0:
            return 100  # 첫 번째 상자: 100 골드
        elif box_count < 10:
            # 2~10번째: 10 골드씩 증가 (110, 120, ..., 190)
            return 100 + box_count * 10
        elif box_count < 30:
            # 11~30번째: 20 골드씩 증가 (210, 230, ..., 590)
            return 190 + (box_count - 9) * 20
        else:
            # 31번째 이후: 50 골드씩 증가 (640, 690, ...)
            return 590 + (box_count - 29) * 50
    
    def add_chat_message(self, username, message, color=(200, 200, 200)):
        """채팅 메시지 추가"""
        import time
        timestamp = time.time()
        self.chat_system.chat_messages.append((username, message, timestamp, color))
        
        # 오래된 메시지 삭제
        if len(self.chat_system.chat_messages) > 100:
            self.chat_system.chat_messages.pop(0)
        
        # 새 메시지가 추가될 때 스크롤 위치를 맨 아래로 이동 (최신 메시지 표시)
        line_height = 20
        message_height = 200 - 55  # 채팅창 높이 - 입력창 높이
        total_message_height = len(self.chat_system.chat_messages) * line_height
        self.chat_system.chat_scroll_offset = max(0, total_message_height - message_height)
    
    def load_chat_messages(self):
        """DB에서 최근 채팅 메시지 불러오기"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT username, message, id
                FROM chat_messages
                ORDER BY id DESC
                LIMIT 50
            """)
            messages = cursor.fetchall()
            cursor.close()
            
            # 메시지 순서 뒤집기 (최신 메시지 아래)
            messages.reverse()
            
            for msg in messages:
                # 관리자 메시지 회색, 일반 메시지 색깔 랜덤 지정
                if msg['username'] == '관리자':
                    color = (180, 180, 180)
                else:
                    import hashlib
                    hash_value = int(hashlib.md5(msg['username'].encode()).hexdigest(), 16)
                    color = (
                        150 + (hash_value % 106),
                        150 + ((hash_value >> 8) % 106),
                        150 + ((hash_value >> 16) % 106)
                    )
                self.chat_system.chat_messages.append((msg['username'], msg['message'], msg['id'], color))
        except Exception as e:
            print(f"채팅 메시지 불러오기 오류: {e}")
    
    def refresh_chat_messages(self):
        """DB에서 새로운 채팅 메시지 불러오기"""
        try:
            # 유물 상태 최신 채팅 메시지 ID
            last_id = 0
            if self.chat_system.chat_messages:
                last_id = max(msg[2] for msg in self.chat_system.chat_messages)
            
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT username, message, id
                FROM chat_messages
                WHERE id > %s
                ORDER BY id ASC
            """, (last_id,))
            new_messages = cursor.fetchall()
            cursor.close()
            
            # 새로운 메시지 추가
            for msg in new_messages:
                # 관리자 메시지 회색, 일반 메시지 색깔 랜덤 지정
                if msg['username'] == '관리자':
                    color = (180, 180, 180)
                else:
                    import hashlib
                    hash_value = int(hashlib.md5(msg['username'].encode()).hexdigest(), 16)
                    color = (
                        150 + (hash_value % 106),
                        150 + ((hash_value >> 8) % 106),
                        150 + ((hash_value >> 16) % 106)
                    )
                
                # 중복 메시지 방지)
                if not any(m[1] == msg['message'] and m[2] == msg['id'] for m in self.chat_system.chat_messages):
                    self.add_chat_message(msg['username'], msg['message'], color)
            
            # 온라인 사용자 상태 최신화
            self.check_online_users()
        except Exception as e:
            print(f"채팅 메시지 불러오기 오류: {e}")
    
    def check_online_users(self):
        """온라인 사용자 상태 최신화 및 알림 메시지 추가"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT u.id, u.nickname, u.username
                FROM users u
                WHERE u.last_activity >= DATE_SUB(NOW(), INTERVAL 10 SECOND)
                AND u.id != %s
            """, (self.user['id'],))
            current_online = cursor.fetchall()
            cursor.close()
            
            current_online_ids = {user['id'] for user in current_online}
            
            # 온라인 사용자 상태 최신화
            for user in current_online:
                if user['id'] not in self.known_online_users:
                    nickname = user.get('nickname', user.get('username', '알 수 없음'))
                    # 관리자 메시지 회색, 일반 메시지 색깔 랜덤 지정 (DB 저장 안 함)
                    self.add_chat_message('관리자', f"{nickname} 님이 접속하셨습니다.", (180, 180, 180))
            
            # 현재 온라인 사용자 상태 최신화
            self.known_online_users = current_online_ids
            
        except Exception as e:
            print(f"온라인 사용자 상태 확인 오류: {e}")
    
    def send_login_system_message(self):
        """로그인 시스템 메시지 전송"""
        try:
            nickname = self.user.get('nickname', self.user.get('username', '알 수 없음'))
            cursor = self.db.connection.cursor()
            # DB에 시스템 메시지 삽입
            cursor.execute("""
                INSERT INTO chat_messages (user_id, username, message)
                VALUES (%s, %s, %s)
            """, (self.user['id'], '관리자', f"{nickname} 님이 접속하셨습니다."))
            self.db.connection.commit()
            cursor.close()
        except Exception as e:
            # 예외 처리 추가: 로그인 시스템 메시지 전송 실패 시 로그 출력
            print(f"로그인 시스템 메시지 전송 오류: {e}")
    
    def check_attendance(self):
        """출석 체크 및 보상 지급"""
        import datetime
        
        # 이미 출석 체크했는지 확인
        if self.attendance_checked_today:
            self.add_notification("오늘은 이미 출석하셨습니다!", 2.0, (255, 200, 100))
            return
        
        # 현재 날짜
        today = datetime.datetime.now()
        today_str = today.strftime('%Y-%m-%d')
        is_weekend = today.weekday() >= 5  # 토요일(5), 일요일(6)
        
        # 유물 상태
        if is_weekend:
            reward_diamond = 10
            reward_msg = "주말 출석 보상: 10개 획득!"
            reward_color = (255, 100, 255)
        else:
            reward_diamond = 5
            reward_msg = "출석 보상: 5개 획득!"
            reward_color = (100, 255, 150)
        
        self.diamond += reward_diamond
        self.attendance_checked_today = True
        self.last_attendance_date = today_str
        
        # DB에 저장
        self.db.save_attendance(self.user['id'], today_str)
        self.update_gold_db()
        
        # 알림 표시
        self.add_notification(reward_msg, 3.0, reward_color)
        self.floating_messages.append((f"다이아+{reward_diamond}", self.width // 2 - 50, 300, 2.0, reward_color))
        
        print(f"출석 체크 완료: {today_str} (다이아 +{reward_diamond})")
    
    def use_skill_by_slot(self, slot_index):
        """슬롯 번호로 스킬 사용 (F1~F8)"""
        if slot_index < 0 or slot_index >= len(self.equipped_skills):
            return
        
        skill_data = self.equipped_skills[slot_index]
        if skill_data is None:
            self.add_notification(f"F{slot_index + 1}: 스킬이 장착되지 않음", 1.5, (255, 100, 100))
            return
        
        # F1 슬롯 여부 전달 (선지자/심판관 패시브 적용)
        is_f1 = (slot_index == 0)
        
        # 스킬 엔진으로 스킬 사용
        result = self.skill_engine.use_skill_manual(skill_data['id'], is_f1_skill=is_f1)
        
        if result['success']:
            # 성공 메시지
            bonus_msg = ""
            if is_f1 and self.character_job in ['선지자', '심판관']:
                bonus_msg = " (효과 2배!)"
            self.add_notification(f"⚡ {skill_data['name']}{bonus_msg}", 1.5, (100, 255, 100))
        else:
            # 실패 메시지 (쿨타임, 마나 부족 등)
            self.add_notification(result['message'], 1.5, (255, 100, 100))
    
    def send_chat_message(self):
        """채팅 메시지 전송"""
        if not self.chat_system.chat_input.strip():
            return
        
        message = self.chat_system.chat_input.strip()
        nickname = self.user.get('nickname', self.user.get('username', '알 수 없음'))
        
        # 유저 색상 (닉네임 해시 기반)
        import hashlib
        hash_value = int(hashlib.md5(nickname.encode()).hexdigest(), 16)
        color = (
            150 + (hash_value % 106),
            150 + ((hash_value >> 8) % 106),
            150 + ((hash_value >> 16) % 106)
        )
        
        try:
            # DB에 저장
            cursor = self.db.connection.cursor()
            cursor.execute("""
                INSERT INTO chat_messages (user_id, username, message)
                VALUES (%s, %s, %s)
            """, (self.user['id'], nickname, message))
            self.db.connection.commit()
            cursor.close()
            
            # 채팅창에 바로 추가
            self.add_chat_message(nickname, message, color)
        except Exception as e:
            print(f"채팅 메시지 전송 오류: {e}")
        
        # 입력 창 초기화
        self.chat_system.chat_input = ''
    
    def add_system_log(self, message):
        """시스템 로그 추가"""
        if hasattr(self, 'system_log_manager'):
            self.system_log_manager.add_log(message)
        else:
            # 초기화 안 됐을 때 임시로 출력
            print(message)
    
    def load_job_proficiency(self):
        """직업별 숙련도 불러오기"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT job_id, exp, level, total_exp 
                FROM job_proficiency 
                WHERE user_id = %s
            """, (self.user['id'],))
            
            rows = cursor.fetchall()
            for row in rows:
                job_id_str = str(row['job_id'])  # 문자열로 변환
                self.job_proficiency[job_id_str] = {
                    'exp': row['exp'],
                    'level': row['level'],
                    'total_exp': row['total_exp']
                }
            cursor.close()
            self.add_system_log(f"직업 숙련도 로드 완료: {len(self.job_proficiency)}개 직업")
        except Exception as e:
            self.add_system_log(f"직업 숙련도 로드 실패: {e}")
    
    def save_job_proficiency(self):
        """직업별 숙련도 저장"""
        try:
            cursor = self.db.connection.cursor()
            for job_id, data in self.job_proficiency.items():
                cursor.execute("""
                    INSERT INTO job_proficiency (user_id, job_id, exp, level, total_exp)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        exp = VALUES(exp),
                        level = VALUES(level),
                        total_exp = VALUES(total_exp)
                """, (self.user['id'], job_id, data['exp'], data['level'], data['total_exp']))
            self.db.connection.commit()
            cursor.close()
        except Exception as e:
            self.add_system_log(f"직업 숙련도 저장 실패: {e}")
    
    def gain_job_proficiency(self):
        """직업 숙련도 경험치 획득 (빌드로 선택한 직업들에게만)"""
        # 빌드 선택된 직업들에게 경험치 지급
        for job_id in self.build_selection:
            if job_id is not None:
                # 해당 직업의 숙련도가 없으면 초기화
                if job_id not in self.job_proficiency:
                    self.job_proficiency[job_id] = {
                        'exp': 0,
                        'level': 1,
                        'total_exp': 0
                    }
                
                prof = self.job_proficiency[job_id]
                
                # 경험치 획득량 계산 (기본 10)
                exp_gain = self.proficiency_per_kill
                
                # 경험치 보너스 (정복자 경험치 능력치)
                exp_bonus = 1 + (self.conqueror_experience * 0.01)  # 1당 1% 증가
                exp_gain = int(exp_gain * exp_bonus)
                
                prof['exp'] += exp_gain
                prof['total_exp'] += exp_gain
                
                # 레벨업 체크
                required_exp = self.calculate_proficiency_exp_required(prof['level'])
                while prof['exp'] >= required_exp and prof['level'] < self.max_proficiency_level:
                    prof['exp'] -= required_exp
                    prof['level'] += 1
                    
                    # 레벨업 알림
                    job_name = self.available_jobs.get(job_id, f'직업 {job_id}')
                    self.add_notification(f"{job_name} 숙련도 Lv.{prof['level']} 달성!", 3.0, (100, 255, 100))
                    self.floating_messages.append((
                        f"{job_name} 숙련도 레벨업!",
                        self.width // 2 - 150, 250, 2.5, (100, 255, 200)
                    ))
                    
                    required_exp = self.calculate_proficiency_exp_required(prof['level'])
    
    def calculate_proficiency_exp_required(self, level):
        """숙련도 레벨업에 필요한 경험치 계산"""
        # 레벨당 100 경험치씩 증가 (1레벨: 100, 2레벨: 200, 3레벨: 300...)
        return level * 100
    
    def get_job_proficiency_bonus(self, job_id):
        """특정 직업의 숙련도 보너스 계산"""
        if job_id not in self.job_proficiency:
            return {}
        
        prof_level = self.job_proficiency[job_id]['level']
        
        # 레벨당 보너스 (레벨당 1%씩 증가)
        bonus_percent = prof_level * 1  # 레벨당 1%
        
        # 직업별 보너스 효과 (해당 직업 특화 능력치 강화)
        bonuses = {
            'damage': bonus_percent,       # 공격력 증가
            'critical': bonus_percent * 0.5,  # 치명타 확률 증가
            'defense': bonus_percent * 0.5,   # 방어력 증가
            'exp': bonus_percent * 0.5,       # 경험치 획득량 증가
            'gold': bonus_percent * 0.5       # 골드 획득량 증가
        }
        
        return bonuses
    
    def load_player_data(self):
        """플레이어 데이터 로드"""
        # 캐릭터 정보가 있으면 캐릭터 ID로 로드, 없으면 user_id로 로드 (기존 호환성)
        if self.character:
            stats = self.db.get_player_stats_by_character(self.character['id'])
        else:
            stats = self.db.get_player_stats(self.user['id'])
        if stats:
            self.gold = stats['gold']
            self.diamond = stats.get('diamond', 0)
            self.total_clicks = stats['total_clicks']
            self.box_open_count = stats['box_open_count']
            # 골드 상자 다음 가격
            self.next_box_price = self.calculate_box_price(self.box_open_count)
            
            # 골드 상자 레벨 관련 데이터 로드 (DB에 없으면 계산)
            self.box_total_spent = stats.get('box_total_spent', 0)
            self.box_level = self.calculate_box_level()
            
            # 유물 상자 개수 및 가격 로드
            self.artifact_box_open_count = stats.get('artifact_box_open_count', 0)
            self.next_artifact_box_price = self.calculate_artifact_box_price(self.artifact_box_open_count)
            
            # 플레이어 정보
            self.player_hp = stats['player_hp']
            self.player_max_hp = stats['player_max_hp']
            self.player_mp = stats['player_mp']
            self.player_max_mp = stats['player_max_mp']
            self.player_attack = stats['player_attack']
            
            # 플레이어 사망 및 부활 비용
            self.is_dead = stats.get('is_dead', False)
            self.revive_cost = stats.get('revive_cost', 1000)
            
            # 플레이어 최대 체력/마력/공격력 저장
            self.original_max_hp = stats.get('original_max_hp', self.player_max_hp)
            self.original_max_mp = stats.get('original_max_mp', self.player_max_mp)
            self.original_attack = stats.get('original_attack', self.player_attack)
            
            # 플레이어가 사망한 경우 최대 체력/마력/공격력을 10배로 증가
            if self.is_dead:
                # 10배로 증가
                if self.original_max_hp <= self.player_max_hp:
                    self.original_max_hp = self.player_max_hp * 10
                if self.original_max_mp <= self.player_max_mp:
                    self.original_max_mp = self.player_max_mp * 10
                if self.original_attack <= self.player_attack:
                    self.original_attack = self.player_attack * 10
                
                # 부활 버튼 표시
                self.revive_button.show()
            
            # 캐릭터 칭호
            self.character_title = stats.get('character_title', '')
            self.character_job = stats.get('character_job', '초보자')
            
            # 빌드 선택 (JSON 형식)
            build_data = stats.get('build_selection', '')
            if build_data:
                import json
                try:
                    self.build_selection = json.loads(build_data)
                    # 빌드 선택에 따라 현재 직업 이름 업데이트
                    self.character_job = self.get_current_job_name()
                except:
                    self.build_selection = [None, None]
            else:
                self.build_selection = [None, None]
            
            # 허수아비 상태
            self.scarecrow_level = stats['scarecrow_level']
            self.player_level = self.scarecrow_level  # player_level은 scarecrow_level의 별칭
            self.scarecrow_hp = stats['scarecrow_hp']
            self.scarecrow_max_hp = stats['scarecrow_max_hp']
            self.scarecrow_sp = stats.get('scarecrow_sp', 0)
            self.scarecrow_max_sp = stats.get('scarecrow_max_sp', 10)
            
            # 자동사냥 설정 (레벨 1000 이하는 강제 ON)
            if self.player_level < 1000:
                self.auto_hunt_enabled = True
            else:
                self.auto_hunt_enabled = self.game_data.get_setting('auto_hunt_enabled', True)
            self.scarecrow_attack = stats.get('scarecrow_attack', 0)
            self.scarecrow_critical = stats.get('scarecrow_critical', 0)
            self.scarecrow_evasion = stats.get('scarecrow_evasion', 0)
            self.scarecrow_hit_counter = stats.get('scarecrow_hit_counter', 0)
            self.scarecrows_defeated = stats['scarecrows_defeated']
            
            # 허수아비 방어력 계산 (CombatSystem 사용)
            self.scarecrow_defense = self.combat_system.calculate_scarecrow_defense(self.scarecrow_level)
            
            # 레벨 300 이상일 때 허수아비 능력치 계산
            if self.scarecrow_level >= 300:
                self.calculate_scarecrow_stats()
            
            # 특수 허수아비 상태 설정
            self.is_special_scarecrow = stats.get('is_special_scarecrow', False)
            self.scarecrow_prefix = stats.get('scarecrow_prefix', '')
            self.special_ability = stats.get('special_ability', None)
            self.special_value = stats.get('special_value', 0)
            
            # 특수 허수아비 디버프 복원
            if self.is_special_scarecrow and self.special_ability:
                self.restore_special_scarecrow_debuff()
            
            # 정복자 능력치 설정
            self.conqueror_hp = stats.get('conqueror_hp', 0)
            self.conqueror_mp = stats.get('conqueror_mp', 0)
            self.conqueror_strength = stats.get('conqueror_strength', 0)
            self.conqueror_thievery = stats.get('conqueror_thievery', 0)
            self.conqueror_experience = stats.get('conqueror_experience', 0)
            self.conqueror_regeneration = stats.get('conqueror_regeneration', 0)
            self.conqueror_luck = stats.get('conqueror_luck', 0)
            self.conqueror_credit = stats.get('conqueror_credit', 0)
            self.conqueror_critical = stats.get('conqueror_critical', 0)
            self.conqueror_greed = stats.get('conqueror_greed', 0)
            self.conqueror_penetration = float(stats.get('conqueror_penetration', 0))
            self.conqueror_resistance = stats.get('conqueror_resistance', 0)
            self.conqueror_defense = stats.get('conqueror_defense', 0)
            self.conqueror_evasion = stats.get('conqueror_evasion', 0)
            self.available_conqueror_points = stats.get('available_conqueror_points', 0)
            self.total_conqueror_points_earned = stats.get('total_conqueror_points_earned', 0)
            
            # 성향
            self.alignment = stats.get('alignment', 0)
            
            # 설정 값 (불러온 설정 값이 없으면 기본값 사용)
            if 'bgm_enabled' in stats and stats['bgm_enabled'] is not None:
                self.bgm_enabled = bool(stats['bgm_enabled'])
            else:
                self.bgm_enabled = True
            if 'sfx_enabled' in stats and stats['sfx_enabled'] is not None:
                self.sfx_enabled = bool(stats['sfx_enabled'])
            else:
                self.sfx_enabled = True
            if 'bgm_volume' in stats and stats['bgm_volume'] is not None:
                self.bgm_volume = float(stats['bgm_volume'])
            else:
                self.bgm_volume = 0.30
            if 'sfx_volume' in stats and stats['sfx_volume'] is not None:
                self.sfx_volume = float(stats['sfx_volume'])
            else:
                self.sfx_volume = 0.50
            if 'effect_quality' in stats and stats['effect_quality'] is not None:
                self.effect_quality = int(stats['effect_quality'])
            else:
                self.effect_quality = 2  # 기본값: 중간
            if 'screen_brightness' in stats and stats['screen_brightness'] is not None:
                self.screen_brightness = float(stats['screen_brightness'])
            else:
                self.screen_brightness = 1.0
            if 'show_notifications' in stats and stats['show_notifications'] is not None:
                self.show_notifications = bool(stats['show_notifications'])
            else:
                self.show_notifications = True
            if 'show_damage_numbers' in stats and stats['show_damage_numbers'] is not None:
                self.show_damage_numbers = bool(stats['show_damage_numbers'])
            else:
                self.show_damage_numbers = True
            if 'fps_limit' in stats and stats['fps_limit'] is not None:
                self.fps_limit = int(stats['fps_limit'])
            else:
                self.fps_limit = 60
            if 'font_scale' in stats and stats['font_scale'] is not None:
                self.font_scale = float(stats['font_scale'])
                # 폰트 크기 변경 시 폰트 다시 로드
                self.settings_manager.reload_fonts()
            else:
                self.font_scale = 1.0
            if 'potion_auto_use_threshold' in stats and stats['potion_auto_use_threshold'] is not None:
                self.potion_auto_use_threshold = float(stats['potion_auto_use_threshold'])
            else:
                self.potion_auto_use_threshold = 0.3
            
            # 새로운 오디오 설정 (player_stats 테이블)
            if 'attack_sfx_volume' in stats and stats['attack_sfx_volume'] is not None:
                self.attack_sfx_volume = float(stats['attack_sfx_volume'])
            else:
                self.attack_sfx_volume = 0.6
            
            if 'attack_sfx_enabled' in stats and stats['attack_sfx_enabled'] is not None:
                self.attack_sfx_enabled = bool(stats['attack_sfx_enabled'])
            else:
                self.attack_sfx_enabled = True
            
            if 'mercenary_sfx_volume' in stats and stats['mercenary_sfx_volume'] is not None:
                self.mercenary_sfx_volume = float(stats['mercenary_sfx_volume'])
            else:
                self.mercenary_sfx_volume = 0.6
            
            if 'mercenary_sfx_enabled' in stats and stats['mercenary_sfx_enabled'] is not None:
                self.mercenary_sfx_enabled = bool(stats['mercenary_sfx_enabled'])
            else:
                self.mercenary_sfx_enabled = True
            
            if 'skill_sfx_volume' in stats and stats['skill_sfx_volume'] is not None:
                self.skill_sfx_volume = float(stats['skill_sfx_volume'])
            else:
                self.skill_sfx_volume = 0.6
            
            if 'skill_sfx_enabled' in stats and stats['skill_sfx_enabled'] is not None:
                self.skill_sfx_enabled = bool(stats['skill_sfx_enabled'])
            else:
                self.skill_sfx_enabled = True
            
            # 효과 품질 설정
            effect_quality = getattr(self, 'effect_quality', 2)
            self.enable_particles = (effect_quality > 0)
            self.enable_screen_shake = (effect_quality >= 2)
            self.enable_impact_waves = (effect_quality >= 3)
            
            # 음악 재생 목록 초기화
            if self.bgm_enabled:
                pygame.mixer.music.set_volume(self.bgm_volume)
            else:
                pygame.mixer.music.set_volume(0)
            
            # 용병 불러오기
            self.load_mercenaries()
            
            # 첫 구매 팩 구매 여부 불러오기
            self.first_purchase_pack_purchased = self.db.get_first_purchase_pack_status(self.user['id'])
            
            # 출석 체크 정보 불러오기
            import datetime
            attendance_date = self.db.get_last_attendance(self.user['id'])
            today_str = datetime.datetime.now().strftime('%Y-%m-%d')
            
            # 날짜 비교 (문자열 기준)
            if attendance_date:
                attendance_date_str = str(attendance_date).strip()
                self.add_system_log(f"출석 날짜: DB={attendance_date_str}, 오늘={today_str}")
                if attendance_date_str == today_str:
                    self.attendance_checked_today = True
                    self.last_attendance_date = attendance_date_str
                    self.add_system_log("오늘 이미 출석 완료")
                else:
                    self.attendance_checked_today = False
                    self.last_attendance_date = attendance_date_str
                    self.add_system_log(f"출석 미완료 (마지막 출석: {attendance_date_str})")
            else:
                self.attendance_checked_today = False
                self.last_attendance_date = None
                print(f"오늘 출석 기록이 없습니다.")
            
            # 플레이어 HP/MP 값 조정
            self.player_hp = max(1, min(self.player_hp, self.player_max_hp))
            self.player_mp = max(0, min(self.player_mp, self.player_max_mp))
        
        # 장착 아이템 불러오기 (캐릭터별)
        load_id = self.character['id'] if self.character else self.user['id']
        use_character_id = self.character is not None
        equipped = self.db.get_equipped_items(load_id, use_character_id=use_character_id)
        for item in equipped:
            # 장착 아이템에 기본 희귀도 설정 (희귀도 정보가 없으면)
            if 'rarity_name' not in item or item['rarity_name'] is None:
                item['rarity_name'] = 'uncommon'
            if 'rarity_color' not in item or item['rarity_color'] is None:
                item['rarity_color'] = (150, 150, 150)
            self.equipped_items[item['slot_name']] = item
        
        self.calculate_total_stats()
        
        # 스킬 불러오기 (DB에서)
        self.load_skills()
        
        # 인벤토리 불러오기 (DB에서)
        self.load_inventory()
        
        # 버프 불러오기
        self.load_buffs()
        
        # 업적/칭호 불러오기
        self.load_achievements_data()
        self.load_titles_data()
        
        # 직업별 숙련도 불러오기
        self.load_job_proficiency()
    
    def load_buffs(self):
        """버프 상태 불러오기"""
        buffs = self.db.load_buffs(self.user['id'])
        
        # 유물 상태: (buff_id, buff_name, icon, expire_timestamp)
        self.buff_slots = [
            (buff['buff_id'], buff['buff_name'], buff['buff_icon'], buff['expire_timestamp'])
            for buff in buffs
        ]
        
        self.add_system_log(f"{len(self.buff_slots)}개의 버프를 불러왔습니다.")
    
    def load_achievements_data(self):
        """업적 데이터 불러오기 (캐릭터별)"""
        load_id = self.character['id'] if self.character else self.user['id']
        use_character_id = self.character is not None
        achievements = self.db.load_achievements(load_id, use_character_id=use_character_id)
        self.completed_achievements = []
        self.achievement_progress = {}
        
        for achievement in achievements:
            achievement_id = achievement['achievement_id']
            if achievement['completed']:
                self.completed_achievements.append(achievement_id)
            self.achievement_progress[achievement_id] = achievement['progress']
        
        self.add_system_log(f"{len(self.completed_achievements)}개의 업적을 불러왔습니다.")
    
    def load_titles_data(self):
        """칭호 데이터 불러오기"""
        self.title_system.load_titles_data()
        self.add_system_log(f"{len(self.unlocked_titles)}개의 칭호를 불러왔습니다.")
        if self.active_title:
            self.add_system_log(f"활성화된 칭호: {self.active_title}")
    
    def use_artifact(self, artifact):
        """유물 사용 (버프 활성화)"""
        # 유물 인벤토리에 추가
        self.artifact_inventory.append(artifact)
        
        # 버프 효과 추가 (5분)
        effect = artifact['effect']
        duration_minutes = artifact['duration']
        duration_seconds = duration_minutes * 60
        
        # 효과 통계 한글 이름 매핑
        stat_korean = {
            'strength': '근력',
            'luck': '행운',
            'experience': '경험',
            'regeneration': '재생',
            'greed': '인색',
            'critical': '치명',
            'credit': '신용'
        }
        
        # 버프 ID, 이름, 아이콘, 만료시간
        stat_name_kr = stat_korean.get(effect['stat'], effect['stat'])
        buff_id = f"artifact_{stat_name_kr}"  # 유물 버프 ID 생성
        buff_name = f"{stat_name_kr} +{effect['percent']}%"
        icon = 'O'
        
        # 유물 상태 데이터 생성 (형식: stat:percent 문자열)
        buff_data = f"{stat_name_kr}:{effect['percent']}"
        self.add_buff(buff_id, buff_name, icon, duration_seconds, buff_data)
        print(f"{artifact['name']} 사용! {buff_name} ({duration_minutes}분)")
    
    def add_buff(self, buff_id, buff_name, icon, duration_seconds, buff_data=''):
        """버프 추가 (시간제한)"""
        expire_timestamp = int(time.time() + duration_seconds)
        
        # 최대 4개까지
        if len(self.buff_slots) < 4:
            # buff_data가 있으면 이름에 포함 (구분자 |)
            full_buff_name = f"{buff_name}|{buff_data}" if buff_data else buff_name
            self.buff_slots.append((buff_id, full_buff_name, icon, expire_timestamp))
            
            # DB에 저장
            self.db.save_buff(self.user['id'], buff_id, full_buff_name, icon, expire_timestamp)
            
            hours = duration_seconds // 3600
            minutes = (duration_seconds % 3600) // 60
            if hours > 0:
                time_str = f"{hours}시간 {minutes}분"
            else:
                time_str = f"{minutes}분"
            
            print(f"버프 획득: {buff_name} ({time_str})")
            self.add_notification(f"버프 획득: {buff_name} ({time_str})", 5.0, (100, 200, 255))
    
    def remove_expired_buffs(self):
        """만료된 버프 제거"""
        current_time = time.time()
        
        before_count = len(self.buff_slots)
        self.buff_slots = [buff for buff in self.buff_slots if buff[3] > current_time]
        
        if len(self.buff_slots) < before_count:
            removed_count = before_count - len(self.buff_slots)
            print(f"{removed_count}개의 만료된 버프가 제거되었습니다.")
            # DB에서도 만료된 버프 제거
            self.db.remove_expired_buffs(self.user['id'], current_time)
    
    def create_ui(self):
        """UI 요소 및 UI 관련 초기화"""
        # 상자 버튼 (화면 왼쪽 아래) - 클릭 영역은 별도, 텍스트는 없음
        self.box_button_rect = pygame.Rect((self.width // 4 - 75, self.height - 120), (150, 80))
        self.box_button = pygame_gui.elements.UIButton(
            relative_rect=self.box_button_rect,
            text='',  # 텍스트, 아이콘 없음
            manager=self.manager
        )
        
        # 유물 상태 버튼 (화면 왼쪽 아래, 상자 버튼 옆)
        self.artifact_box_button_rect = pygame.Rect((self.width // 4 - 75 + 210, self.height - 120), (150, 80))
        self.artifact_box_button = pygame_gui.elements.UIButton(
            relative_rect=self.artifact_box_button_rect,
            text='',  # 텍스트, 아이콘 없음
            manager=self.manager
        )
        
        # 장비 라벨 (pygame.font로 텍스트 표시)
        self.equipment_labels = {}  # 장비 슬롯별 라벨 사전
        
        # 부활 버튼 (메뉴 오른쪽 아래)
        menu_x = self.width - 500
        button_y = 140
        button_height = 35
        button_spacing = 40
        self.revive_button_rect = pygame.Rect((menu_x, button_y + button_spacing * 10), (200, button_height))
        self.revive_button = pygame_gui.elements.UIButton(
            relative_rect=self.revive_button_rect,
            text='',  # 텍스트, 아이콘 없음
            manager=self.manager
        )
        self.revive_button.hide()  # 기본적으로 숨김
        
        # 팝업 상태
        self.active_popup = None  # 'dungeon', 'raid', 'shop', 'market', 'settings'
        
        # 인벤토리 슬롯 (8개)
        self.inventory_slots = [None] * 8  # 인벤토리 슬롯
        self.inventory_slot_rects = []  # 클릭 영역들 (item_id, rect) 리스트
        
        # 스킬 슬롯 (4개)
        self.skill_slots = [None] * 4  # 스킬 슬롯
        
        # 팝업 스크롤 위치 및 최대 스크롤
        self.popup_scroll_offset = 0
        self.popup_max_scroll = 0
    
    def handle_event(self, event):
        """이벤트 처리"""
        # 업데이트 알림 클릭 처리
        if self.show_update_alert and event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # 왼쪽 클릭
                if hasattr(self, 'update_alert_button') and self.update_alert_button.collidepoint(event.pos):
                    # 웹사이트로 이동
                    import webbrowser
                    webbrowser.open('http://scarecrow.pics/')
                    return
        
        # UI 버튼 이벤트 처리 (팝업이 활성화된 경우 제외)
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            # 팝업이 활성화된 경우 버튼 클릭 무시 (팝업 닫기 버튼 제외)
            if self.active_popup or self.pending_skill or self.pending_equipment or self.selected_equipment:
                # 팝업 닫기 버튼 클릭 처리
                if hasattr(self, 'popup_close_button') and event.ui_element == self.popup_close_button:
                    self.close_popup()
                return
            
            if event.ui_element == self.box_button:
                self.open_box()
            elif event.ui_element == self.artifact_box_button:
                if self.artifact_box_sale_disabled:
                    self.add_notification("유물상자는 현재 판매 중단되었습니다.", 3.0, (255, 100, 100))
                else:
                    self.open_artifact_box()
            elif event.ui_element == self.revive_button:
                self.revive_player()
            elif hasattr(self, 'popup_close_button') and event.ui_element == self.popup_close_button:
                self.close_popup()
            return
        
        if self.manager:
            self.manager.process_events(event)
        
        # 키보드 입력 이벤트 처리
        if event.type == pygame.KEYDOWN:
            # 채팅 입력 활성화 상태인 경우
            if self.chat_system.chat_input_active:
                if event.key == pygame.K_RETURN:
                    # 엔터 키: 채팅 전송
                    self.chat_system.send_chat_message()
                    self.chat_system.chat_input_active = False
                    return
                elif event.key == pygame.K_ESCAPE:
                    # ESC 키: 입력 취소
                    self.chat_system.chat_input = ''
                    self.chat_system.chat_input_active = False
                    return
                elif event.key == pygame.K_BACKSPACE:
                    # 백스페이스: 한 글자 삭제
                    self.chat_system.chat_input = self.chat_system.chat_input[:-1]
                    return
                # 채팅 입력 중 TEXTINPUT 이벤트 무시
                return
            
            # ESC 키 입력 (취소)
            if event.key == pygame.K_ESCAPE:
                # 장비 보류 상태 취소
                if self.pending_equipment:
                    self.discard_pending_item()
                # 유물 보류 상태 취소
                elif self.pending_artifact:
                    self.pending_artifact = None
                # 인벤토리 아이템 선택 취소
                elif self.pending_inventory_item:
                    self.pending_inventory_item = None
                # 스킬 구매 보류 상태 취소
                elif self.pending_skill:
                    self.cancel_skill_purchase()
                # 선택된 장비 보류 상태 취소
                elif self.selected_equipment:
                    self.selected_equipment = None
                # 활성화된 팝업 닫기
                elif self.active_popup:
                    self.close_popup()
                # 퀘스트 창 닫기
                elif self.show_quest_window:
                    self.show_quest_window = False
                # 로그아웃 확인창 닫기
                elif self.show_logout_confirm:
                    self.show_logout_confirm = False
                # 로그아웃 확인창 표시
                else:
                    self.show_logout_confirm = True
            
            # 팝업이 활성화 상태가 아니고 채팅 입력 중이 아닐 때만 키보드 입력 활성화
            elif not self.active_popup and not self.pending_skill and not self.pending_equipment and not self.chat_system.chat_input_active:
                # F1~F8 스킬 단축키
                if event.key == pygame.K_F1:
                    self.use_skill_by_slot(0)
                elif event.key == pygame.K_F2:
                    self.use_skill_by_slot(1)
                elif event.key == pygame.K_F3:
                    self.use_skill_by_slot(2)
                elif event.key == pygame.K_F4:
                    self.use_skill_by_slot(3)
                elif event.key == pygame.K_F5:
                    self.use_skill_by_slot(4)
                elif event.key == pygame.K_F6:
                    self.use_skill_by_slot(5)
                elif event.key == pygame.K_F7:
                    self.use_skill_by_slot(6)
                elif event.key == pygame.K_F8:
                    self.use_skill_by_slot(7)
                elif event.key == pygame.K_c:
                    self.active_popup = 'mercenary'
                elif event.key == pygame.K_i:
                    self.open_inventory_popup()
                elif event.key == pygame.K_q:
                    self.open_quest_popup()
                elif event.key == pygame.K_k:
                    self.active_popup = 'skill_shop'  # 스킬 상점 팝업 열기
                elif event.key == pygame.K_b:
                    if self.active_popup == 'build':
                        self.active_popup = None
                    else:
                        self.open_build_popup()  # 빌드 팝업 열기
                elif event.key == pygame.K_l:
                    if self.active_popup == 'lore':
                        self.active_popup = None
                    else:
                        self.open_lore_popup()  # 로어 팝업 열기
                elif event.key == pygame.K_d:
                    # 디버그 메시지 출력
                    self.add_notification("던전이 준비중입니다.", 2.0, (255, 200, 100))
                elif event.key == pygame.K_r:
                    self.floating_messages.append(('레이드가 준비중입니다.', self.width // 2 - 70, 300, 2.0, (255, 200, 100)))
                elif event.key == pygame.K_m:
                    self.open_conqueror_popup()
                elif event.key == pygame.K_u:
                    self.open_achievement_popup()
                elif event.key == pygame.K_t:
                    self.open_title_popup()
                elif event.key == pygame.K_g:
                    self.floating_messages.append(('길드 시스템이 준비중입니다.', self.width // 2 - 60, 300, 2.0, (255, 200, 100)))
                elif event.key == pygame.K_p:
                    self.floating_messages.append(('파티 시스템이 준비중입니다.', self.width // 2 - 60, 300, 2.0, (255, 200, 100)))
                elif event.key == pygame.K_s:
                    self.open_shop_popup()
                elif event.key == pygame.K_o:
                    # 우편함 단축키
                    if self.active_popup == 'mail':
                        self.active_popup = None
                    else:
                        self.active_popup = 'mail'
                elif event.key == pygame.K_q:
                    self.show_quest_window = not self.show_quest_window
                    if self.show_quest_window:
                        self.load_quests()
        
        # 채팅 입력 이벤트 (텍스트 입력 처리)
        if event.type == pygame.TEXTINPUT:
            if self.chat_system.chat_input_active:
                if len(self.chat_system.chat_input) < 100:  # 최대 100자
                    self.chat_system.chat_input += event.text
                return
        
        # 마우스 휠 이벤트 (스크롤 처리)
        if event.type == pygame.MOUSEWHEEL:
            # 퀘스트 창 스크롤
            if self.show_quest_window:
                if self.handle_quest_event(event):
                    return
            
            mouse_pos = pygame.mouse.get_pos()
            # 채팅 창 스크롤
            if hasattr(self, 'chat_area_rect') and self.chat_area_rect.collidepoint(mouse_pos):
                self.chat_system.chat_scroll_offset -= event.y * 20  # 스크롤 속도
                return
            
            # 상점 창 스크롤
            if self.active_popup == 'shop' and hasattr(self, 'popup_rect'):
                if self.popup_rect.collidepoint(mouse_pos):
                    self.shop_scroll_offset -= event.y * 30
                    # 스크롤 속도
                    self.shop_scroll_offset = max(0, min(self.shop_scroll_offset, self.shop_max_scroll))
                    return
            
            # 팝업 창 스크롤
            if self.active_popup and hasattr(self, 'popup_rect'):
                if self.popup_rect.collidepoint(mouse_pos):
                    # 스크롤 속도
                    self.popup_scroll_offset -= event.y * 30
                    self.popup_scroll_offset = max(0, min(self.popup_scroll_offset, self.popup_max_scroll))
                    return
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = pygame.mouse.get_pos()
            
            # 퀘스트 창 이벤트 처리 (마우스 클릭)
            if self.show_quest_window:
                if self.handle_quest_event(event):
                    return
            
            if self.show_quest_window:
                if self.handle_quest_event(event):
                    return
            
            # 로그아웃 확인창
            if self.show_logout_confirm:
                if hasattr(self, 'logout_yes_button_rect') and self.logout_yes_button_rect.collidepoint(mouse_pos):
                    # 예 버튼 클릭 - 로그아웃
                    return 'logout'
                elif hasattr(self, 'logout_no_button_rect') and self.logout_no_button_rect.collidepoint(mouse_pos):
                    # 아니요 버튼 클릭 - 창 닫기
                    self.show_logout_confirm = False
                return  # 확인창 외의 영역 클릭 시 창 닫기
            
            # 첫 구매 팩 버튼 클릭
            if not self.first_purchase_pack_purchased and hasattr(self, 'first_purchase_pack_rect'):
                if self.first_purchase_pack_rect.collidepoint(mouse_pos):
                    self.show_first_pack_confirm = True
                    return
            
            # 첫 구매 팩 확인창
            if hasattr(self, 'show_first_pack_confirm') and self.show_first_pack_confirm:
                if hasattr(self, 'first_pack_yes_button_rect') and self.first_pack_yes_button_rect.collidepoint(mouse_pos):
                    # 예 버튼 - 구매
                    self.purchase_first_pack()
                    self.show_first_pack_confirm = False
                    return
                elif hasattr(self, 'first_pack_no_button_rect') and self.first_pack_no_button_rect.collidepoint(mouse_pos):
                    # 아니요 버튼 - 취소
                    self.show_first_pack_confirm = False
                    return
                return  # 확인창 외의 영역 클릭 시 창 닫기
            
            # 인벤토리 아이템 사용/폐기 선택창
            if self.pending_inventory_item:
                if hasattr(self, 'inventory_use_button') and self.inventory_use_button.collidepoint(mouse_pos):
                    # 사용 버튼
                    self.use_potion(self.pending_inventory_item)
                    self.pending_inventory_item = None
                    return
                elif hasattr(self, 'inventory_discard_button') and self.inventory_discard_button.collidepoint(mouse_pos):
                    # 폐기 버튼
                    if self.pending_inventory_item in self.inventory:
                        item_name = self.inventory[self.pending_inventory_item]['name']
                        del self.inventory[self.pending_inventory_item]
                        self.save_inventory()
                        self.add_notification(f"{item_name} 폐기됨", 2.0, (255, 100, 100))
                    self.pending_inventory_item = None
                    return
                return  # 확인창 외의 영역 클릭 시 창 닫기
            
            # 유물 사용 확인창
            if self.pending_artifact:
                if hasattr(self, 'artifact_use_button') and self.artifact_use_button.collidepoint(mouse_pos):
                    # 예 버튼 - 사용 활성화
                    self.use_artifact(self.pending_artifact)
                    self.pending_artifact = None
                    return
                elif hasattr(self, 'artifact_discard_button') and self.artifact_discard_button.collidepoint(mouse_pos):
                    # 아니요 버튼 - 폐기
                    self.pending_artifact = None
                    return
                return  # 확인창 외의 영역 클릭 시 창 닫기
            
            # 1. 던전 나가기 버튼 클릭 처리
            if self.in_dungeon and hasattr(self, 'dungeon_exit_button') and self.dungeon_exit_button.collidepoint(mouse_pos):
                self.exit_dungeon()
                return
            
            # 2. 메뉴 바 클릭 확인 (대기 중인 스킬 또는 장비 없음)
            if not self.pending_skill and not self.pending_equipment:
                for menu_id, menu_rect in self.menu_bar_rects.items():
                    if menu_rect.collidepoint(mouse_pos):
                        if menu_id == 'character':
                            self.floating_messages.append(('캐릭터 창', self.width // 2 - 80, 300, 2.0, (255, 200, 100)))
                        elif menu_id == 'inventory':
                            if self.active_popup == 'inventory':
                                self.active_popup = None
                            else:
                                self.open_inventory_popup()
                        elif menu_id == 'quest':
                            if self.active_popup == 'quest':
                                self.active_popup = None
                            else:
                                self.open_quest_popup()
                        elif menu_id == 'skills':
                            if self.active_popup == 'skill_shop':
                                self.active_popup = None
                            else:
                                self.active_popup = 'skill_shop'
                        elif menu_id == 'build':
                            if self.active_popup == 'build':
                                self.active_popup = None
                            else:
                                self.open_build_popup()
                        elif menu_id == 'lore':
                            if self.active_popup == 'lore':
                                self.active_popup = None
                            else:
                                self.open_lore_popup()
                        elif menu_id == 'dungeon':
                            # 던전이 준비중이므로 메시지만 표시
                            self.add_notification("던전 시스템을 준비중입니다.", 2.0, (255, 200, 100))
                        elif menu_id == 'conqueror':
                            if self.active_popup == 'conqueror':
                                self.active_popup = None
                            else:
                                self.open_conqueror_popup()
                        elif menu_id == 'achievement':
                            if self.active_popup == 'achievement':
                                self.active_popup = None
                            else:
                                self.open_achievement_popup()
                        elif menu_id == 'title':
                            if self.active_popup == 'title':
                                self.active_popup = None
                            else:
                                self.open_title_popup()
                        elif menu_id == 'mercenary':
                            if self.active_popup == 'mercenary':
                                self.active_popup = None
                            else:
                                self.active_popup = 'mercenary'
                        elif menu_id == 'shop':
                            if self.active_popup == 'shop':
                                self.active_popup = None
                            else:
                                self.open_shop_popup()
                        elif menu_id == 'market':
                            # 우편함
                            if self.active_popup == 'mail':
                                self.active_popup = None
                            else:
                                self.active_popup = 'mail'
                        elif menu_id == 'settings':
                            if self.active_popup == 'settings':
                                self.active_popup = None
                            else:
                                self.active_popup = 'settings'
                        return
                
                # 메뉴 바 닫기 버튼 클릭 처리
                if self.menu_bar_open and mouse_pos[1] > 30:
                    self.menu_bar_open = None
            
            # ===== 퀘스트 창 이벤트 처리: 퀘스트 창 외부 영역 클릭 =====
            # 1. 스킬 구매 대기 중인지 확인 (대기 중인 스킬)
            if self.pending_skill:
                # 스킬 구매 대기 중인 경우 스킬 장착 버튼 클릭 처리
                if hasattr(self, 'skill_equip_buttons'):
                    for slot_idx, button_rect in self.skill_equip_buttons.items():
                        if button_rect.collidepoint(mouse_pos):
                            self.equip_skill_to_slot(slot_idx)
                            return
                if hasattr(self, 'skill_cancel_button_rect') and self.skill_cancel_button_rect.collidepoint(mouse_pos):
                    self.cancel_skill_purchase()
                    return
                # 팝업 외부 영역 클릭 시 팝업 닫기
                self.cancel_skill_purchase()
                return
            
            # 2. 장비 구매 대기 중인지 확인 (대기 중인 장비)
            if self.pending_equipment:
                # 장비 구매 대기 중인 경우 장비 장착 버튼 클릭 처리
                if hasattr(self, 'equip_button_rect') and self.equip_button_rect.collidepoint(mouse_pos):
                    self.equip_pending_item()
                    return
                elif hasattr(self, 'discard_button_rect') and self.discard_button_rect.collidepoint(mouse_pos):
                    self.discard_pending_item()
                    return
                # 팝업 외부 영역 클릭 시 팝업 닫기
                return
            
            # 3. 선택된 장비 팝업 확인
            if self.selected_equipment:
                # 선택된 장비 팝업 내 버튼 클릭 처리
                if hasattr(self, 'equipment_enhance_button_rect') and self.equipment_enhance_button_rect.collidepoint(mouse_pos):
                    self.enhance_equipment()
                    return
                elif hasattr(self, 'equipment_enchant_button_rect') and self.equipment_enchant_button_rect.collidepoint(mouse_pos):
                    self.enchant_equipment()
                    return
                elif hasattr(self, 'equipment_option_close_rect') and self.equipment_option_close_rect.collidepoint(mouse_pos):
                    self.selected_equipment = None
                    return
                # 팝업 외부 영역 클릭 시 팝업 닫기
                self.selected_equipment = None
                return
            
            # 4. 팝업 확인
            if self.active_popup and hasattr(self, 'popup_rect'):
                popup_clicked = self.popup_rect.collidepoint(mouse_pos)
                
                # 팝업 닫기 버튼 클릭
                if hasattr(self, 'popup_close_rect') and self.popup_close_rect.collidepoint(mouse_pos):
                    self.close_popup()
                    return
                
                if not popup_clicked:
                    # 팝업 외부 영역 클릭 시 팝업 닫기
                    self.close_popup()
                    return
                
                # 팝업 내부 영역 클릭 시 팝업 유지 및 return
                # (예: 확인, 취소 등 버튼 클릭 시 처리 완료)
            
            
            # 팝업별 이벤트 처리 (팝업 종류별로 이벤트 처리)
            
            if self.active_popup == 'settings':
                # 설정 팝업 내 버튼 클릭 처리
                if self.settings_manager.handle_settings_click(mouse_pos):
                    return
                return  # 설정 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'mercenary':
                # 용병 팝업 내 버튼 클릭 처리
                if hasattr(self, 'popup_rect') and self.popup_rect.collidepoint(mouse_pos):
                    # 용병 폐기 버튼
                    if hasattr(self, 'mercenary_discard_rects'):
                        for index, rect in self.mercenary_discard_rects.items():
                            if rect.collidepoint(mouse_pos):
                                # 용병 폐기
                                discarded_merc = self.mercenaries.pop(index)
                                self.add_notification(f"[{discarded_merc['name']}] 용병이 퇴출되었습니다.", 2.0, (255, 150, 150))
                                self.save_mercenaries()
                                return
                    
                    # 용병 뽑기 버튼
                    if hasattr(self, 'mercenary_draw_button_rect') and self.mercenary_draw_button_rect.collidepoint(mouse_pos):
                        draw_cost = self.get_mercenary_draw_cost()
                        if self.gold >= draw_cost:
                            self.gold -= draw_cost
                            self.mercenary_draw_count += 1
                            new_mercenary = self.draw_random_mercenary()
                            self.add_mercenary(new_mercenary)
                            
                            # 용병이 3명일 때 전체 교체 팝업 표시 (add_mercenary에서 호출)
                            # 3명 용병이 모두 찼을 때 교체 팝업 표시
                            if self.active_popup != 'mercenary_replace':
                                self.pending_mercenary_result = new_mercenary
                                self.active_popup = 'mercenary_result'
                        return
                return  # 용병 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'mercenary_result':
                if hasattr(self, 'popup_rect') and self.popup_rect.collidepoint(mouse_pos):
                    if hasattr(self, 'mercenary_result_confirm_rect') and self.mercenary_result_confirm_rect.collidepoint(mouse_pos):
                        self.active_popup = 'mercenary'
                        if hasattr(self, 'pending_mercenary_result'):
                            del self.pending_mercenary_result
                        return
                return
            
            if self.active_popup == 'mercenary_replace':
                if hasattr(self, 'popup_rect') and self.popup_rect.collidepoint(mouse_pos):
                    if hasattr(self, 'mercenary_replace_rects'):
                        for index, rect in self.mercenary_replace_rects.items():
                            if rect.collidepoint(mouse_pos):
                                self.replace_mercenary(index)
                                self.active_popup = 'mercenary'
                                if hasattr(self, 'pending_mercenary'):
                                    del self.pending_mercenary
                                return
                    
                    if hasattr(self, 'mercenary_replace_cancel_rect') and self.mercenary_replace_cancel_rect.collidepoint(mouse_pos):
                        self.active_popup = 'mercenary'
                        if hasattr(self, 'pending_mercenary'):
                            del self.pending_mercenary
                        return
                return
            
            if self.active_popup == 'shop':
                # 상점 팝업 내 버튼 클릭 처리
                if hasattr(self, 'popup_rect') and self.popup_rect.collidepoint(mouse_pos):
                    # 상점 카테고리 탭 클릭
                    if hasattr(self, 'shop_tab_rects'):
                        for cat_id, tab_rect in self.shop_tab_rects.items():
                            if tab_rect.collidepoint(mouse_pos):
                                self.shop_category = cat_id
                                self.shop_scroll_offset = 0  # 스크롤 위치 초기화
                                return
                    
                    # 스킬 구매 버튼 클릭
                    if self.shop_category == 'skill' and hasattr(self, 'shop_skill_rects'):
                        for skill_id, button_rect in self.shop_skill_rects.items():
                            if button_rect.collidepoint(mouse_pos):
                                self.buy_skill(skill_id)
                                return
                    
                    # 포션 구매 버튼 클릭 (일괄구매 처리)
                    if self.shop_category == 'potion' and hasattr(self, 'shop_potion_rects'):
                        for potion_id, count_buttons in self.shop_potion_rects.items():
                            if isinstance(count_buttons, dict):
                                # 새로운 일괄구매 버튼 (1개, 10개, 100개)
                                for count, button_rect in count_buttons.items():
                                    if button_rect.collidepoint(mouse_pos):
                                        self.buy_potion_bulk(potion_id, count)
                                        return
                            else:
                                # 구버전 호환성 (단일 버튼)
                                if count_buttons.collidepoint(mouse_pos):
                                    self.buy_potion(potion_id)
                                    return
                return  # 상점 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'dungeon':
                # 유물 상태 버튼 클릭 (예: 던전 입장 버튼)
                if hasattr(self, 'dungeon_enter_buttons'):
                    for dungeon_id, button_rect in self.dungeon_enter_buttons.items():
                        if button_rect.collidepoint(mouse_pos):
                            self.enter_dungeon(dungeon_id)
                            return
                return
            
            if self.active_popup == 'inventory':
                # 인벤토리 팝업 내 버튼 클릭 처리
                if hasattr(self, 'popup_rect') and self.popup_rect.collidepoint(mouse_pos):
                    # 인벤토리 슬롯 클릭 - 아이템 선택창 표시
                    if hasattr(self, 'inventory_slot_rects') and isinstance(self.inventory_slot_rects, list):
                        for idx, (item_id, slot_rect) in enumerate(self.inventory_slot_rects):
                            if slot_rect.collidepoint(mouse_pos):
                                # 아이템 선택창 표시
                                self.pending_inventory_item = item_id
                                return
                return  # 인벤토리 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'skill_shop':
                # 스킬 상점 팝업 내 버튼 클릭 처리
                if hasattr(self, 'popup_rect') and self.popup_rect.collidepoint(mouse_pos):
                    # 유물 상태 버튼
                    if hasattr(self, 'equipped_slot_rects'):
                        for slot_idx, slot_rect in self.equipped_slot_rects.items():
                            if slot_rect.collidepoint(mouse_pos):
                                if self.dragging_skill:
                                    # 패시브 스킬 드래그 금지
                                    if self.dragging_skill.get('type') == 'passive':
                                        self.floating_messages.append(("패시브 스킬은 이동할 수 없습니다", mouse_pos[0], mouse_pos[1], 2.0, (255, 100, 100)))
                                        self.dragging_skill = None
                                        self.dragging_from = None
                                        return
                                    
                                    # 교체: 기존에 장착된 스킬 저장
                                    old_skill = self.equipped_skills[slot_idx]
                                    self.equipped_skills[slot_idx] = self.dragging_skill
                                    
                                    # 교체: 기존에 장착된 스킬 저장
                                    if self.dragging_from == 'equipped' and old_skill:
                                        # 이전 위치에 복원
                                        self.equipped_skills[self.dragging_from_idx] = old_skill
                                    elif self.dragging_from == 'equipped' and not old_skill:
                                        # 이전 위치에 복원할 스킬이 없음
                                        pass
                                    
                                    self.dragging_skill = None
                                    self.dragging_from = None
                                    self.save_skills()
                                    return
                                else:
                                    # 스킬 해제
                                    if self.equipped_skills[slot_idx]:
                                        self.equipped_skills[slot_idx] = None
                                        self.save_skills()
                                        print(f"슬롯 {slot_idx + 1} 스킬 해제")
                                        return
                    
                    # 소유한 스킬 클릭 (드래그 시작 - 스킬 선택)
                    if hasattr(self, 'owned_skill_rects'):
                        for idx, (skill_rect, skill) in self.owned_skill_rects.items():
                            if skill_rect.collidepoint(mouse_pos):
                                if not self.dragging_skill:
                                    # 스킬 선택 시작
                                    self.dragging_skill = skill
                                    self.dragging_from = 'owned'
                                    self.dragging_from_idx = idx
                                    return
                    
                    # 드래그 중인 스킬 처리
                    if self.dragging_skill:
                        # 드래그 중인 스킬을 원래 위치에 복원
                        if self.dragging_from == 'equipped':
                            self.equipped_skills[self.dragging_from_idx] = self.dragging_skill
                        self.dragging_skill = None
                        self.dragging_from = None
                        return
                return  # 스킬 상점 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'conqueror':
                # 탭 클릭 처리
                tabs = ['기본', '공격', '방어', '지원']
                for tab_name in tabs:
                    if hasattr(self, f'conqueror_tab_{tab_name}_rect'):
                        tab_rect = getattr(self, f'conqueror_tab_{tab_name}_rect')
                        if tab_rect.collidepoint(mouse_pos):
                            self.conqueror_tab = tab_name
                            self.popup_scroll_offset = 0
                            return
                
                # 초기화 버튼 클릭 처리
                if hasattr(self, 'conqueror_reset_button_rect') and self.conqueror_reset_button_rect.collidepoint(mouse_pos):
                    # 체력/마력 감소 (정복자 포인트로 증가한 만큼)
                    hp_decrease = self.conqueror_hp * 10
                    mp_decrease = self.conqueror_mp * 5
                    self.player_max_hp = max(10, self.player_max_hp - hp_decrease)
                    self.player_max_mp = max(5, self.player_max_mp - mp_decrease)
                    self.player_hp = min(self.player_hp, self.player_max_hp)
                    self.player_mp = min(self.player_mp, self.player_max_mp)
                    
                    # 모든 정복자 스탯 초기화
                    self.available_conqueror_points = self.total_conqueror_points_earned
                    self.conqueror_hp = 0
                    self.conqueror_mp = 0
                    self.conqueror_strength = 0
                    self.conqueror_thievery = 0
                    self.conqueror_experience = 0
                    self.conqueror_regeneration = 0
                    self.conqueror_luck = 0
                    self.conqueror_credit = 0
                    self.conqueror_critical = 0
                    self.conqueror_greed = 0
                    self.conqueror_penetration = 0
                    self.conqueror_resistance = 0
                    self.conqueror_defense = 0
                    self.conqueror_evasion = 0
                    self.calculate_total_stats()
                    self.save_all_data()
                    return
                
                # 능력치 버튼 클릭 처리 - 모든 버튼을 하나의 리스트로 통합
                all_stat_buttons = [
                    ('hp', 'conqueror_hp', 1000, lambda: setattr(self, 'player_max_hp', self.player_max_hp + 10) or setattr(self, 'player_hp', self.player_hp + 10)),
                    ('mp', 'conqueror_mp', 1000, lambda: setattr(self, 'player_max_mp', self.player_max_mp + 5) or setattr(self, 'player_mp', self.player_mp + 5)),
                    ('strength', 'conqueror_strength', 500, None),
                    ('thievery', 'conqueror_thievery', 500, None),
                    ('experience', 'conqueror_experience', 500, None),
                    ('regeneration', 'conqueror_regeneration', 10, None),
                    ('luck', 'conqueror_luck', 10, None),
                    ('credit', 'conqueror_credit', 10, None),
                    ('critical', 'conqueror_critical', 10, None),
                    ('greed', 'conqueror_greed', 10, None),
                    ('penetration', 'conqueror_penetration', 10, None),
                    ('resistance', 'conqueror_resistance', 100 if self.scarecrow_level > 500 else 10, None),
                    ('defense', 'conqueror_defense', 100, None) if self.scarecrow_level > 1000 else None,
                    ('evasion', 'conqueror_evasion', 40, None) if self.scarecrow_level > 1500 else None
                ]
                
                # None 항목 제거 (레벨 조건 미충족 시)
                all_stat_buttons = [item for item in all_stat_buttons if item is not None]
                
                for stat_id, stat_attr, max_points, extra_action in all_stat_buttons:
                    button_attr = f'conqueror_{stat_id}_button_rect'
                    if hasattr(self, button_attr) and getattr(self, button_attr).collidepoint(mouse_pos):
                        current_value = getattr(self, stat_attr)
                        if self.available_conqueror_points > 0 and current_value < max_points:
                            setattr(self, stat_attr, current_value + 1)
                            self.available_conqueror_points -= 1
                            if extra_action:
                                extra_action()
                            self.calculate_total_stats()
                            self.save_all_data()
                        return  # 버튼을 찾았으면 처리 여부와 관계없이 종료
                return  # 정복자 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'title':
                # 칭호 활성/비활성 버튼 클릭
                if hasattr(self, 'title_button_rects'):
                    for title_id, button_rect in self.title_button_rects.items():
                        if button_rect.collidepoint(mouse_pos):
                            if self.active_title == title_id:
                                # 비활성
                                self.active_title = None
                                self.db.set_active_title(self.user['id'], None)
                                self.floating_messages.append(('칭호 비활성', self.width // 2 - 60, 300, 1.5, (255, 150, 150)))
                            else:
                                # 활성 (다른 칭호가 이미 활성화된 경우)
                                self.active_title = title_id
                                self.db.set_active_title(self.user['id'], title_id)
                                titles = self.get_titles_list()
                                title_name = titles[title_id]['name']
                                self.floating_messages.append((f'{title_name} 활성', self.width // 2 - 80, 300, 1.5, (150, 255, 150)))
                            
                            # 칭호 상태 변경 후 능력치 재계산
                            self.calculate_total_stats()
                            self.save_all_data()
                            return
                return  # 칭호 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'black_merchant_shop':
                # 암상인 탭 클릭
                if hasattr(self, 'black_merchant_tab_rects'):
                    for cat_id, tab_rect in self.black_merchant_tab_rects.items():
                        if tab_rect.collidepoint(mouse_pos):
                            self.black_merchant_category = cat_id
                            return
                return  # 암상인 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'enhancement':
                # 강화 닫기 버튼 클릭
                if hasattr(self, 'enhancement_close_button_rect') and self.enhancement_close_button_rect.collidepoint(mouse_pos):
                    self.active_popup = None
                    return
                
                # 팝업 내부 클릭 여부
                if hasattr(self, 'popup_rect') and self.popup_rect.collidepoint(mouse_pos):
                    # 강화 시도 버튼 클릭
                    if hasattr(self, 'enhancement_button_rect') and self.enhancement_button_rect.collidepoint(mouse_pos):
                        self.attempt_enhancement()
                        return
                return  # 강화 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'enchantment':
                # 마법부여 닫기 버튼 클릭
                if hasattr(self, 'enchantment_close_button_rect') and self.enchantment_close_button_rect.collidepoint(mouse_pos):
                    self.active_popup = None
                    return
                
                # 팝업 내부 클릭 여부
                if hasattr(self, 'popup_rect') and self.popup_rect.collidepoint(mouse_pos):
                    # 속성 선택 버튼 클릭
                    if hasattr(self, 'enchant_stat_rects'):
                        for stat, stat_rect in self.enchant_stat_rects.items():
                            if stat_rect.collidepoint(mouse_pos):
                                self.enchantment_system.selected_stat = stat
                                return
                    
                    # 마법부여 시도 버튼 클릭
                    if hasattr(self, 'enchantment_button_rect') and self.enchantment_button_rect.collidepoint(mouse_pos):
                        if self.enchantment_system.get_magic_stone_count() > 0 and self.enchantment_system.selected_stat:
                            success, msg = self.enchantment_system.attempt_enchant()
                            self.add_notification(msg, 3.0, (100, 255, 100) if success else (255, 100, 100))
                        return
                return  # 마법부여 팝업 외부 영역 클릭 시 이벤트 처리 종료
            
            if self.active_popup == 'build':
                # 빌드 팝업 클릭
                # 초기화 버튼 클릭 여부
                if hasattr(self, 'build_reset_button') and self.build_reset_button.collidepoint(mouse_pos):
                    self.reset_build()
                    return
                # 직업 선택 버튼 클릭 여부
                if hasattr(self, 'build_job_rects'):
                    for job_id, job_rect in self.build_job_rects.items():
                        if job_rect.collidepoint(mouse_pos):
                            self.select_build_job(job_id)
                            return
                return
            
            if self.active_popup == 'lore':
                # 로어 팝업 클릭
                # 탭 클릭 여부
                if hasattr(self, 'lore_tab_rects'):
                    for cat_id, tab_rect in self.lore_tab_rects.items():
                        if tab_rect.collidepoint(mouse_pos):
                            self.lore_system.switch_category(cat_id)
                            return
                return
            
            if self.active_popup == 'mail':
                # 우편 팝업 클릭
                if hasattr(self, 'mail_rects'):
                    for idx, (rect, mail) in self.mail_rects.items():
                        if rect.collidepoint(mouse_pos):
                            self.mail_system.read_mail(mail['id'])
                            return
                
                # 수신 버튼
                if hasattr(self, 'mail_receive_btn') and self.mail_receive_btn.collidepoint(mouse_pos):
                    if self.mail_system.selected_mail:
                        success, msg = self.mail_system.receive_attachments(self.mail_system.selected_mail['id'])
                        self.floating_messages.append((msg, mouse_pos[0], mouse_pos[1], 2.0,
                                                      (100, 255, 100) if success else (255, 100, 100)))
                        if success:
                            self.mail_system.load_mails()  # 최신 메일 불러오기
                    return
                
                # 삭제 버튼
                if hasattr(self, 'mail_delete_btn') and self.mail_delete_btn.collidepoint(mouse_pos):
                    if self.mail_system.selected_mail:
                        if self.mail_system.delete_mail(self.mail_system.selected_mail['id']):
                            self.floating_messages.append(("메일이 삭제되었습니다", mouse_pos[0], mouse_pos[1], 2.0, (255, 200, 100)))
                            self.mail_system.load_mails()  # 최신 메일 불러오기
                    return
                return
            
            if self.active_popup == 'achievement':
                # 업적 팝업 클릭
                # 카테고리 탭 클릭 여부
                if hasattr(self, 'achievement_category_rects'):
                    for cat_id, tab_rect in self.achievement_category_rects.items():
                        if tab_rect.collidepoint(mouse_pos):
                            self.achievement_category = cat_id
                            self.popup_scroll_offset = 0  # 스크롤 초기화
                            return
                return
            
            if self.active_popup == 'quest':
                # 퀘스트 팝업 클릭
                return
            
            # 다른 팝업이 활성화되어 있을 때 이벤트 처리 중지
            if self.active_popup:
                return
            
            # ===== 팝업 외부 클릭 시 이벤트 처리 중지 =====
            
            # 채팅 입력 창 클릭
            if hasattr(self.chat_system, 'chat_input_rect') and self.chat_system.chat_input_rect.collidepoint(mouse_pos):
                self.chat_system.chat_input_active = True
                return
            
            # 채팅 전송 버튼 클릭
            if hasattr(self, 'chat_send_button_rect') and self.chat_send_button_rect.collidepoint(mouse_pos):
                self.chat_system.send_chat_message()
                self.chat_system.chat_input_active = False
                return
            
            # 출석 체크 버튼 클릭
            if hasattr(self, 'attendance_button_rect') and self.attendance_button_rect.collidepoint(mouse_pos):
                self.check_attendance()
                return
            
            # 흑상인 버튼 클릭 (NPC 상점)
            if hasattr(self, 'black_merchant_rect') and self.black_merchant_rect.collidepoint(mouse_pos):
                if self.black_merchant_active:
                    self.open_black_merchant_shop()
                    return
            
            # 허수아비 클릭 (팝업이 없을 때만)
            if not self.active_popup and self.scarecrow_rect.collidepoint(mouse_pos):
                self.click_scarecrow()
            
            # 자동 사냥 버튼 클릭
            if hasattr(self, 'auto_hunt_button_rect') and self.auto_hunt_button_rect.collidepoint(mouse_pos):
                # 레벨 1000 이상 시에만 작동
                if self.player_level >= 1000:
                    self.toggle_auto_hunt()
                else:
                    # 레벨 부족 알림
                    self.floating_messages.append(('레벨 1000 이상 필요', self.width // 2 - 80, 300, 2.0, (255, 100, 100)))
            
            # 장비 슬롯 클릭 (장비 해제 용)
            if hasattr(self, 'equipment_slot_rects'):
                for slot_key, slot_rect in self.equipment_slot_rects.items():
                    if slot_rect.collidepoint(mouse_pos) and slot_key in self.equipped_items:
                        self.selected_equipment = slot_key
                        break
        
            # 인벤토리 슬롯 클릭
            if hasattr(self, 'inventory_slot_rects') and isinstance(self.inventory_slot_rects, list):
                for item_id, slot_rect in self.inventory_slot_rects:
                    if slot_rect.collidepoint(mouse_pos):
                        self.use_potion(item_id)
                        return
            
            # 채팅 입력 창 활성화 여부에 따른 이벤트 처리 중지
            if self.chat_system.chat_input_active:
                self.chat_system.chat_input_active = False
        
        # 마우스 오른쪽 버튼 이벤트
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            mouse_pos = pygame.mouse.get_pos()
            
            # 스킬샵 팝업 클릭
            if self.active_popup == 'skill_shop':
                if hasattr(self, 'popup_rect') and self.popup_rect.collidepoint(mouse_pos):
                    # 스킬 슬롯 칸 
                    if hasattr(self, 'equipped_slot_rects'):
                        for slot_idx, slot_rect in self.equipped_slot_rects.items():
                            if slot_rect.collidepoint(mouse_pos):
                                if self.equipped_skills[slot_idx]:
                                    # 스킬 해제
                                    self.equipped_skills[slot_idx] = None
                                    self.save_skills()
                                    print(f"스킬 {slot_idx + 1} 해제")
                                    return
                return
            
            # 인벤토리 팝업 클릭: 물약 자동 사용
            if self.active_popup == 'inventory':
                if hasattr(self, 'inventory_slot_rects') and isinstance(self.inventory_slot_rects, list):
                    for item_id, slot_rect in self.inventory_slot_rects:
                        if slot_rect.collidepoint(mouse_pos):
                            # 물약 자동 사용 토글
                            self.toggle_potion_auto_use(item_id)
                            return
                return
            
            # 다른 팝업이 활성화되어 있을 때 이벤트 처리 중지
            if self.active_popup or self.pending_skill or self.pending_equipment or self.selected_equipment:
                return
            
            # 인벤토리 슬롯 클릭: 물약 자동 사용
            if hasattr(self, 'inventory_slot_rects') and isinstance(self.inventory_slot_rects, list):
                for item_id, slot_rect in self.inventory_slot_rects:
                    if slot_rect.collidepoint(mouse_pos):
                        self.toggle_potion_auto_use(item_id)
                        return
        
        # 마우스 왼쪽 버튼 이벤트
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.potion_button_pressed is not None:
                self.potion_button_pressed = None
                self.potion_button_hold_time = 0
            
            # 인벤토리 아이템 드래그 종료
            if self.dragging_item is not None:
                mouse_pos = pygame.mouse.get_pos()
                # 드롭 위치 확인
                if hasattr(self, 'inventory_slot_rects') and isinstance(self.inventory_slot_rects, list):
                    for idx, (target_item_id, slot_rect) in enumerate(self.inventory_slot_rects):
                        if slot_rect.collidepoint(mouse_pos):
                            # 위치 교환
                            self.swap_inventory_items(self.dragging_item_index, idx)
                            break
                    else:
                        # 슬롯 밖에 드롭 시 아이템 사용
                        if self.active_popup == 'inventory':
                            self.use_potion(self.dragging_item)
                
                self.dragging_item = None
                self.dragging_item_index = None
        
        return None
    
    def click_scarecrow(self):
        """허수아비 클릭"""
        if self.is_dead:
            return
        
        # 음악 재생 목록에 따른 처리
        if self.in_dungeon:
            self.attack_dungeon_monster()
            return
        
        # 합법적인 클릭인지 확인
        if not self.check_legitimate_click():
            return
        
        # Phase 2: CombatSystem 처리
        self.combat_system.handle_click_attack()
        
        # 유물 상태에 따른 특수 효과 처리 (100% 확인)
        # 1) 허수아비가 특수 상태인지 확인
        # 2) 플레이어가 특수 상태인지 확인
        is_taunt_scarecrow = (self.is_special_scarecrow and self.special_ability == 'taunt')
        has_taunt_debuff = ('taunt' in self.permanent_debuffs or self.player_debuffs.get('taunt', 0) > 0)
        
        if is_taunt_scarecrow or has_taunt_debuff:
            taunt_msg = random.choice(self.taunt_messages)
            self.add_notification(f"[조롱] {taunt_msg}", 2.0, (255, 200, 100))
            print(f"[조롱] {taunt_msg}")
        
        self.total_clicks += 1
        
        # 허수아비 클릭 이벤트 처리 (CombatSystem과 연동)
        
        # 도벽 보너스 계산 (특수 능력 - 골드 획득 증가)
        thievery_bonus = self.total_thievery
        
        # 황금의 접두사: 골드 획득이 2배 증가
        if self.is_special_scarecrow and self.special_ability == 'evasion' and self.scarecrow_prefix == '황금의':
            gold_gain = thievery_bonus * 2
            if gold_gain > 0:
                self.gold = int(self.gold + gold_gain)
                # 100 골드 이상일 때만 메시지 표시 (성능 최적화)
                if gold_gain >= 100 and self.total_clicks % 5 == 0:
                    self.floating_messages.append((f"+{gold_gain:,} 골드 (황금의x2)", self.width // 2 - 100, 180, 1.5, (255, 215, 0)))
                self.pending_gold_quest += int(gold_gain)
        elif thievery_bonus > 0:
            self.gold = int(self.gold + thievery_bonus)
            self.pending_gold_quest += int(thievery_bonus)
        
        # 10회 클릭마다 퀘스트 진행도 DB 업데이트 (골드 획득)
        if self.total_clicks % 10 == 0 and self.pending_gold_quest > 0:
            self.db.update_quest_progress(self.user['id'], 'earn_gold', 'gold', self.pending_gold_quest)
            self.pending_gold_quest = 0
        
        # [신정군주] 교리 독점: 0.1% 확률로 다이아 1 + 신앙 숙련도당 0.1% 증가 (최대 1%)
        if self.character_job == '신정군주':
            faith_data = self.job_proficiency.get('faith', {})
            faith_level = faith_data.get('level', 0) if isinstance(faith_data, dict) else 0
            diamond_chance = min(0.1 + faith_level * 0.1, 1.0)  # 최대 1%
            if random.random() * 100 < diamond_chance:
                self.diamond += 1
                if self.total_clicks % 5 == 0:  # 메시지 표시 빈도 감소
                    self.floating_messages.append(("+1 다이아 (교리 독점)", self.width // 2 - 100, 180, 1.5, (100, 200, 255)))
        
        # 데미지 
        damage = self.player_attack
        
        # [성기사] 서약의 검: 허수아비 클릭 피해 5% 증가 + 신앙 숙련도당 1% 증가
        if self.character_job == '성기사':
            faith_data = self.job_proficiency.get('faith', {})
            faith_level = faith_data.get('level', 0) if isinstance(faith_data, dict) else 0
            damage_bonus = 5 + faith_level  # 5% + 숙련도 Lv당 1%
            damage = int(damage * (1 + damage_bonus / 100))
        
        # [마녀] 증폭: 마법 공격력 20% 증가
        if self.magic_amplify_buff:
            damage = int(damage * 1.2)
            self.magic_amplify_buff = False
            # 10회마다만 메시지 표시 (성능 최적화)
            if self.total_clicks % 10 == 0:
                self.floating_messages.append(("마법 증폽!", self.width // 2 - 100, 220, 1.5, (200, 150, 255)))
        
        # [사냥꾼] 본능: 사냥꾼 직업 특성/버프 효과 처리
        
        # [사냥꾼] 야생 본능: 데미지 2배 (10회 클릭마다)
        if self.character_job == '사냥꾼':
            self.wild_instinct_counter += 1
            if self.wild_instinct_counter >= 10:
                damage = int(damage * 2)
                self.wild_instinct_counter = 0
                # 50% 확률로만 메시지 표시 (성능 최적화)
                if random.random() < 0.5:
                    self.floating_messages.append(("야생 본능!", self.width // 2 - 100, 220, 1.5, (50, 200, 50)))
        
        # 스킬 효과 적용
        self.apply_skill_effects_on_attack()
        
        # 스킬 파워 버프: 데미지 증가
        if self.skill_power_buff_remaining > 0:
            damage += 10
            self.skill_power_buff_remaining -= 1
        
        # [마녀]
        if self.character_job == '마녀' and random.random() < 0.05:
            damage = int(self.scarecrow_max_hp * 0.1)
            # 메시지 표시 빈도 감소 (성능 최적화)
            if self.total_clicks % 3 == 0:
                self.floating_messages.append(("마녀!", self.width // 2 - 100, 220, 1.5, (150, 0, 150)))
        
        # [마녀] 치명타 강화: 치명타 확률 증가 (5% 확률로 데미지 1.5배)
        if self.character_job in ['마녀', '마녀']:
            if random.random() < 0.05:
                # 치명타/마법 공격 강화 (데미지 1.5배)
                damage = int(damage * 1.5)
                # 메시지 표시 빈도 감소 (성능 최적화)
                if self.total_clicks % 5 == 0:
                    self.floating_messages.append(("치명타 강화!", self.width // 2 - 100, 220, 1.5, (255, 215, 0)))
        
        # 치명타 확률 계산 (기본 확률 포함)
        critical_chance = self.total_critical
        
        # 치명타 확률 증가 스킬
        if self.has_skill('critical_boost'):
            critical_chance += 10
        
        # [마녀] 치명타 확률 5% 증가
        if self.character_job == '마녀':
            critical_chance += 5
        
        # 혼돈 디버프: 치명타 확률 0%
        if self.player_debuffs.get('chaos_random_damage', 0) > 0:
            critical_chance = 0
        
        # 치명타 판정
        is_critical = random.random() * 100 < critical_chance
        if is_critical:
            # [마녀] 증폭: 마법 공격력 20% 증가
            if self.character_job == '마녀':
                self.magic_amplify_buff = True
            
            # [허수아비] 허수아비: 데미지 2배 (치명타 시)
            if self.character_job == '허수아비':
                damage = damage * 2
            elif self.has_skill('critical_boost'):
                damage = damage * 3  # 치명타 강화: 3배
            else:
                damage = damage * 2  # 기본: 2배
            
            # 치명타 상태 확인 및 CombatSystem 호출 (추가 예정)
        
        # 특수 허수아비 효과 적용
        if self.is_special_scarecrow:
            if self.special_ability == 'evasion':
                # 회피: 데미지 감소
                damage = max(1, damage - self.special_value)
            elif self.special_ability == 'reflect':
                # 반사: 플레이어에게 데미지 반사
                reflect_damage = int(damage * self.special_value / 100)
                self.player_hp = max(0, self.player_hp - reflect_damage)
                self.update_top_info()
        
        # 레벨 300 이상: 허수아비 회피 체크
        if self.scarecrow_level >= 300 and self.scarecrow_evasion > 0:
            if random.random() * 100 < self.scarecrow_evasion:
                # 회피 성공
                self.floating_messages.append(('회피!', self.scarecrow_rect.centerx - 30, self.scarecrow_rect.top - 20, 1.5, (255, 255, 100)))
                return
        
        # 허수아비 방어력 적용 (최소 1)
        damage = max(1, damage - self.scarecrow_defense)
        
        # 원소 속성에 따른 데미지 배율 적용 (기본 1.0)
        element_multiplier = self.calculate_element_damage_multiplier()
        damage = int(damage * element_multiplier)
        
        # 허수아비 체력 감소
        self.scarecrow_hp -= damage
        self.scarecrow_clicked = True
        # 애니메이션 타이머 단축 (성능 최적화)
        self.click_animation_timer = 3
        
        # 레벨 300 이상: SP 증가 및 반격
        if self.scarecrow_level >= 300:
            # SP 증가 (타격당할 때마다 1 증가)
            self.scarecrow_sp = min(self.scarecrow_max_sp, self.scarecrow_sp + 1)
            
            # SP가 10이 되면 플레이어 공격
            if self.scarecrow_sp >= 10:
                self.scarecrow_counter_attack()
        
        # 특수 허수아비 진화 확인 (기본 허수아비에서 1% 확률)
        if not self.is_special_scarecrow and random.random() < 0.01:
            self.evolve_to_special_scarecrow()
        
        # 충격파 텍스트 추가 (데미지 텍스트 표시, 위치 랜덤으로 약간 이동)
        damage_x = self.scarecrow_rect.centerx + random.randint(-40, 40)
        damage_y = self.scarecrow_rect.top + random.randint(-30, -10)
        # 충격파 텍스트 데이터 형식: [damage, x, y, timer, is_critical]
        self.damage_texts.append([damage, damage_x, damage_y, 60, is_critical])  # 60프레임 동안 표시
        
        # 히트 사운드 재생
        if self.hit_sound and self.sfx_enabled:
            self.hit_sound.set_volume(self.sfx_volume)
            self.hit_sound.play()
        
        # 생명력 흡수 효과 적용
        life_drain_amount = 0
        if self.has_skill('life_drain'):
            life_drain_amount += int(damage * 0.05)
        
        if life_drain_amount > 0:
            self.player_hp = min(self.player_max_hp, self.player_hp + life_drain_amount)
        
        # [마녀] 마나 회복: 데미지의 2% 만큼 마나 회복 (동적 효과)
        if self.character_job == '마녀':
            mana_drain = int(damage * 0.02)
            self.player_mp = min(self.player_max_mp, self.player_mp + mana_drain)
        
        # 플레이어 사망 여부 확인
        if self.player_hp <= 0 and not self.is_dead:
            self.player_death()
        
        # 허수아비 사망 여부 확인
        if self.scarecrow_hp <= 0:
            self.defeat_scarecrow()
    
    def mercenary_attack_single(self, merc):
        """사냥꾼 단일 공격"""
        if self.is_dead:
            return
        
        # Phase 2: CombatSystem 호출
        self.combat_system.handle_mercenary_attack()
        
        # 기본 공격력 (사냥꾼 특성 반영)
        base_damage = merc['stats']['strength']
        
        # 디버프에 의한 공격력 감소
        attack_reduction = self.player_debuffs.get('attack_reduction', 0)
        if attack_reduction > 0:
            base_damage = int(base_damage * (1 - attack_reduction / 100))
        
        # 치명타 판정 (사냥꾼 특성 포함)
        is_critical = random.random() < (merc['stats']['critical'] / 100)
        
        # 치명타 데미지 계산
        defense_reduction = self.scarecrow_defense / (self.scarecrow_defense + 100)
        damage = int(base_damage * (1 - defense_reduction))
        
        # 치명타 데미지 증가
        if is_critical:
            damage = int(damage * 3)  # 치명타 강화: 3배
        
        # 허수아비 체력 감소
        self.scarecrow_hp -= damage
        
        # 타격 위치 계산 (허수아비 중심 좌표)
        hit_x = self.scarecrow_rect.centerx
        hit_y = self.scarecrow_rect.centery
        
        # 사냥꾼 히트 애니메이션 처리 (DB 크기/속도 적용)
        if len(self.mercenary_hit_frames) > 0:
            self.active_hit_animations = []
            self.active_hit_animations.append([hit_x, hit_y, 0, 0.0, self.mercenary_hit_frames, self.mercenary_hit_speed])
        
        # 사냥꾼 히트 사운드 재생
        if hasattr(self, 'mercenary_hit_sound') and self.mercenary_hit_sound and self.sfx_enabled:
            self.mercenary_hit_sound.set_volume(self.sfx_volume)
            self.mercenary_hit_sound.play()
        
        # 충격파 텍스트 추가 (사냥꾼 이름 표시, 데미지 텍스트 위치)
        damage_x = self.scarecrow_rect.centerx + random.randint(-50, 50)
        damage_y = self.scarecrow_rect.top + random.randint(10, 40)
        merc_display_name = merc['name'].split()[0]  # 이름 표시
        self.damage_texts.append([f"{merc_display_name}: {damage}", damage_x, damage_y, 60, is_critical])
        
        # 골드 획득 및 퀘스트 진행 상황 업데이트
        gold_earned = merc['stats']['strength']
        self.gold += gold_earned
        # 퀘스트 진행 상황 업데이트 (골드 획득)
        if gold_earned > 0:
            self.db.update_quest_progress(self.user['id'], 'earn_gold', 'gold', int(gold_earned))
        
        # 허수아비 처치
        if self.scarecrow_hp <= 0:
            # 추가 골드/경험치 획득
            extra_gold = merc['stats']['experience'] + merc['stats']['thievery']
            self.gold += extra_gold
            # 퀘스트 진행 상황 업데이트 (골드 획득)
            if extra_gold > 0:
                self.db.update_quest_progress(self.user['id'], 'earn_gold', 'gold', int(extra_gold))
            
            self.defeat_scarecrow()
    
    def defeat_scarecrow(self):
        """허수아비 처치"""
        self.scarecrows_defeated += 1
        
        # 퀘스트 진행 상황 업데이트 (허수아비 처치)
        self.db.update_quest_progress(self.user['id'], 'kill_monster', 'scarecrow', 1)
        
        # 특수 허수아비 처치 퀘스트 진행 상황 업데이트
        if self.is_special_scarecrow:
            self.db.update_quest_progress(self.user['id'], 'kill_special', 'special_scarecrow', 1)
        
        # [1단계] 도발 디버프 발동 (처치 시)
        if self.permanent_debuffs and 'taunt' in self.permanent_debuffs:
            defeat_taunt = random.choice(self.taunt_messages)
            self.add_notification(f"[도발] {defeat_taunt}", 3.0, (255, 150, 50))
        
        # 허수아비 디버프 초기화
        self.scarecrow_system.clear_debuffs()
        self.calculate_total_stats()
        
        # [2단계] 특수 허수아비 디버프 적용 (처치 시)
        if self.is_special_scarecrow and hasattr(self, 'pending_debuff') and self.pending_debuff:
            # 특수 디버프 발동 알림
            self.add_notification(f"{self.scarecrow_prefix} 디버프 발동!", 3.0, (255, 200, 0))
            debuff = self.pending_debuff
            debuff_type = debuff['type']
            debuff_value = debuff['value']
            duration = debuff['duration']
            
            # 혼돈 디버프 발동
            if debuff_type == 'curse_damage':
                curse_damage = int(self.player_max_hp * (debuff_value / 100))
                self.player_hp = max(1, self.player_hp - curse_damage)
                self.add_notification(f"혼돈 디버프 발동! -{curse_damage} HP", 4.0, (150, 0, 200))
                self.floating_messages.append((f"-{curse_damage} HP (혼돈!)", self.width // 2 - 100, 200, 2.0, (150, 0, 200)))
                print(f"혼돈 디버프 발동! 현재 체력 {debuff_value}% ({curse_damage} HP) 감소!")
                if self.player_hp <= 0:
                    self.player_death()
            
            # 독 디버프 발동
            elif debuff_type == 'poison_damage':
                poison_damage = int(self.player_max_mp * (debuff_value / 100))
                self.player_mp = max(0, self.player_mp - poison_damage)
                self.add_notification(f"독 디버프 발동! -{poison_damage} MP", 4.0, (100, 200, 100))
                self.floating_messages.append((f"-{poison_damage} MP (독!)", self.width // 2 - 100, 200, 2.0, (100, 200, 100)))
                print(f"독 디버프 발동! 현재 마나 {debuff_value}% ({poison_damage} MP) 감소!")
            
            # 지속 피해 디버프 발동
            elif debuff_type == 'damage_over_time':
                self.player_debuffs[debuff_type] = debuff_value
                self.debuff_timer = duration
                self.add_notification(f"{debuff['description']}", 4.0, (255, 100, 100))
                print(f"{self.scarecrow_prefix} 지속 피해 디버프 발동! {debuff['description']} ({duration}초)")
            
            # 기타 특수 디버프 적용 (유물 상태 반영)
            else:
                self.player_debuffs[debuff_type] = debuff_value
                if duration > 0:
                    # 시간제한 있음
                    self.permanent_debuffs[debuff_type] = {'value': debuff_value, 'timer': duration}
                    self.add_notification(f"{debuff['description']}", 4.0, (255, 150, 0))
                    print(f"{self.scarecrow_prefix} 특수 디버프 발동! {debuff['description']} ({duration}초)")
                else:
                    # 영구 지속
                    self.permanent_debuffs[debuff_type] = {'value': debuff_value, 'timer': -1}
                    self.add_notification(f"{debuff['description']}", 4.0, (255, 100, 0))
                    print(f"{self.scarecrow_prefix} 특수 디버프 발동! {debuff['description']} (영구 지속 상태)")
                
                # 디버프 상태에 따른 추가 효과
                if debuff_type == 'taunt':
                    self.current_taunt = random.choice(self.taunt_messages)
                    # 도발 메시지를 알림으로 표시
                    self.add_notification(f"[조롱] {self.current_taunt}", 4.0, (255, 150, 50))
                    print(f"[조롱의 허수아비] {self.current_taunt}")
                
                # 혼돈 디버프
                if debuff_type == 'chaos_random_damage':
                    self.add_notification("혼돈 디버프! 랜덤 피해 발생", 4.0, (200, 100, 255))
                    print("혼돈 디버프! 1~ 최대 체력의 랜덤 피해가 발생합니다!")
                
                self.calculate_total_stats()  #  능력치 재계산
        
        # 골드 획득 (기본 10 + 경험치 보너스 - 골드 감소 디버프)
        base_gold = 10
        exp_bonus = self.total_experience
        
        gold_earned = base_gold + exp_bonus
        
        # [직업] 골드 획득 보너스 적용
        if self.character_job == '권력가':
            gold_earned = int(gold_earned * 1.2)  # 20% 증가
        elif self.character_job == '흑막':
            gold_earned = int(gold_earned * 1.15)  # 15% 증가
        elif self.character_job == '부패자':
            gold_earned = int(gold_earned * 1.15)  # 15% 증가
        
        # 골드 감소 디버프 적용
        if self.player_debuffs['gold_reduction'] > 0:
            gold_earned = int(gold_earned * (1 - self.player_debuffs['gold_reduction'] / 100))
        
        # 골드 러시 스킬: 5% 확률로 2배 골드 획득
        if self.has_skill('gold_rush') and random.random() < 0.05:
            gold_earned *= 2
        
        # 정복자 행운 (1당 0.5%)
        luck_bonus = 1 + (self.conqueror_luck * 0.005)
        gold_earned *= luck_bonus
        
        self.gold = int(self.gold + gold_earned)
        
        # 퀘스트 진행 상황 업데이트 (골드 획득)
        self.db.update_quest_progress(self.user['id'], 'earn_gold', 'gold', int(gold_earned))
        
        # 퀘스트 진행 상황 업데이트 (허수아비 처치)
        self.update_quest_progress('defeat_scarecrow', 1)
        
        # 허수아비 레벨 업
        self.scarecrow_level += 1
        
        # 정렬 이벤트 발생 여부 확인 (Lv 250+, 50레벨마다 5% 확률)
        if (self.scarecrow_level >= 250 and 
            self.scarecrow_level % 50 == 0 and 
            self.scarecrow_level != self.last_alignment_event_level and
            random.random() < 0.05):
            self.trigger_alignment_event()
        
        # 허수아비 레벨 업 보너스 (체력 +5, 마나 +1)
        hp_bonus = 5
        mp_bonus = 1
        
        # [직업] 현자 보너스: 현자 직업 (기본 체력 +1 추가)
        if self.character_job == '현자':
            hp_bonus += 1
            mp_bonus += 1
        
        # [직업] 영혼술사 패시브: 허수아비 격파시 최대 체력과 마나 +1 추가
        if self.character_job == '영혼술사':
            hp_bonus += 1
            mp_bonus += 1
        
        self.player_max_hp += hp_bonus
        self.player_max_mp += mp_bonus
        self.player_hp = min(self.player_hp + hp_bonus, self.player_max_hp)  # 플레이어 체력 + 보너스 + 최대체력
        self.player_mp = min(self.player_mp + mp_bonus, self.player_max_mp)  # 플레이어 마나 + 보너스 + 최대마나
        self.calculate_total_stats()  # 유물 상태
        
        # 허수아비 최대 체력 계산: HP(n) = 10n(n+1)/2
        n = self.scarecrow_level
        self.scarecrow_max_hp = (10 * n * (n + 1)) // 2
        
        self.scarecrow_hp = self.scarecrow_max_hp
        
        # 허수아비 방어력 계산
        if self.scarecrow_level <= 100:
            # Lv 1-100: 5레벨마다 5씩 증가
            defense_levels = self.scarecrow_level // 5
            self.scarecrow_defense = defense_levels * 1
        elif self.scarecrow_level <= 155:
            # Lv 101-155: 기본 100 + 5레벨마다 3씩 증가
            base_defense = 100  # Lv 100기준 방어력
            extra_levels = (self.scarecrow_level - 100) // 5
            self.scarecrow_defense = base_defense + (extra_levels * 3)
        else:
            # Lv 156+: 기본 133 + 5레벨마다 1씩 증가
            base_defense = 133  # Lv 155기준 방어력
            extra_levels = (self.scarecrow_level - 155) // 5
            self.scarecrow_defense = base_defense + extra_levels
        
        # 방어력이 플레이어 근력의 70%를 초과하지 않도록 제한
        max_defense = max(1, int(self.total_strength * 0.7))
        self.scarecrow_defense = min(self.scarecrow_defense, max_defense)
        
        # 부활 비용
        self.revive_cost = 1000
        
        # 10레벨마다 특수 허수아비 출현 또는 5% 확률로 특별 허수아비 출현
        # 단, 이미 특수 허수아비인 경우 다음은 일반 허수아비로 생성
        if not self.is_special_scarecrow and (self.scarecrow_level % 10 == 0 or random.random() < 0.05):
            special_data = self.monster_data.get_special_scarecrow(self.scarecrow_level)
            if special_data:
                self.is_special_scarecrow = True
                self.special_ability = special_data.get('ability_type')
                self.scarecrow_prefix = special_data.get('prefix', '')
                # 특수 허수아비 이미지 로드
                image_path = special_data.get('image_path', 'images/scarecrow_special.png')
                try:
                    special_image = pygame.image.load(get_resource_path(image_path)).convert_alpha()
                    special_image = pygame.transform.scale(special_image, (280, 280))
                    self.current_special_image = special_image
                    self.scarecrow_scaled_cache = None
                except Exception as e:
                    print(f"특수 허수아비 이미지 로드 실패: {image_path}, {e}")
                    self.current_special_image = self.scarecrow_special_image
            else:
                self.is_special_scarecrow = False
                self.special_ability = None
                self.scarecrow_prefix = ""
                self.current_special_image = None
                self.scarecrow_scaled_cache = None
        else:
            # 이미 특수 허수아비였으면 다음은 일반 허수아비로
            self.is_special_scarecrow = False
            self.special_ability = None
            self.scarecrow_prefix = ""
            self.current_special_image = None  # 특수 허수아비 이미지
            self.scarecrow_scaled_cache = None  # 이미지 캐시 초기화
        
        # 200레벨 이상 허수아비 속성 부여
        if self.scarecrow_level >= 200:
            self.assign_scarecrow_element()
        else:
            self.scarecrow_element = None
            self.scarecrow_resistances = {key: 0 for key in self.scarecrow_resistances}
        
        # 300레벨 이상 허수아비 능력치 계산
        if self.scarecrow_level >= 300:
            self.calculate_scarecrow_stats()
            self.scarecrow_sp = 0
            self.scarecrow_max_sp = 10
        
        # 정복자 포인트 획득 (레벨 100부터 레벨당 1포인트씩 증가)
        if self.scarecrow_level >= 100:
            self.available_conqueror_points += 1
            self.total_conqueror_points_earned += 1
        
        # 특수 허수아비 업적 진행
        if self.is_special_scarecrow:
            self.achievement_progress['special_scarecrows'] = self.achievement_progress.get('special_scarecrows', 0) + 1
        
        # 업적 확인
        self.check_achievements()
        
        # 직업별 숙련도 경험치 획득 (빌드로 선택한 각 직업에 대해)
        self.gain_job_proficiency()
        
        # UI 업데이트
        self.update_top_info()
    
    def player_death(self):
        """플레이어 사망 처리"""
        if not self.is_dead:  # 이미 사망한 상태가 아니면 처리
            # 원래 체력 저장 (부활 시 복구용)
            self.original_max_hp = self.player_max_hp
            self.original_max_mp = self.player_max_mp
            self.original_attack = self.player_attack
        
        self.is_dead = True
        self.player_hp = 0
        
        # 부활의 시약 자동사용 체크
        if 'reagent_potion_01' in self.inventory:
            potion = self.inventory['reagent_potion_01']
            if potion.get('auto_use', False) and potion['count'] > 0:
                self.use_potion('reagent_potion_01')
                return  # 부활했으므로 사망 처리 중단
        
        # 플레이어 디버프 초기화
        self.player_debuffs = {
            'attack_reduction': 0,
            'gold_reduction': 0,
            'damage_over_time': 0,
            'slow': 0,
            'blackout': 0,
            'taunt': 0,
            'thief': 0
        }
        self.permanent_debuffs.clear()
        self.debuff_timer = 0
        self.taunt_flicker_timer = 0
        self.thief_steal_timer = 0
        
        # 체력, 마나, 공격력 90% 감소 (10%는 유지)
        self.player_max_hp = max(10, int(self.original_max_hp * 0.1))
        self.player_max_mp = max(5, int(self.original_max_mp * 0.1))
        self.player_attack = max(1, int(self.original_attack * 0.1))
        
        # 총 체력도 90% 감소 (사망 상태 전체에 적용되도록 유지)
        # 실제 calculate_total_stats에서 is_dead 확인함
        
        # 부활 버튼 표시
        self.revive_button.show()
        
        # UI 업데이트
        self.update_top_info()
        self.calculate_total_stats()
    
    def calculate_scarecrow_stats(self):
        """허수아비 능력치 계산 및 이미지 로드"""
        # MonsterData에서 허수아비 데이터 가져오기
        scarecrow_stats = self.monster_data.get_scarecrow_stats(self.scarecrow_level)
        
        # 능력치 적용
        self.scarecrow_attack = scarecrow_stats.get('attack', 0)
        self.scarecrow_critical = scarecrow_stats.get('critical', 0)
        self.scarecrow_evasion = scarecrow_stats.get('evasion', 0)
        self.scarecrow_max_sp = scarecrow_stats.get('sp_max', 10)
        
        # 이미지 로드
        image_path = scarecrow_stats.get('image_path', 'images/scarecrow.png')
        try:
            new_image = pygame.image.load(get_resource_path(image_path)).convert_alpha()
            new_image = pygame.transform.scale(new_image, (280, 280))
            self.scarecrow_image = new_image
            self.scarecrow_scaled_cache = None  # 캐시 초기화
        except Exception as e:
            print(f"허수아비 이미지 로드 실패: {image_path}, {e}")
    
    def scarecrow_counter_attack(self):
        """허수아비 반격 (SP 10 모으면 10 소모하고 1회 공격)"""
        if self.scarecrow_level < 300 or self.is_dead:
            return
        
        # SP 10 소모
        sp_cost = 10
        if self.scarecrow_sp < sp_cost:
            return
        
        self.scarecrow_sp -= sp_cost
        
        # 허수아비 공격력 계산
        base_damage = self.scarecrow_attack
        
        # 치명타 체크
        is_critical = random.random() * 100 < self.scarecrow_critical
        if is_critical:
            base_damage = int(base_damage * 2.0)
        
        # 플레이어 회피 체크 (레벨 1500+)
        if self.scarecrow_level > 1500 and self.conqueror_evasion > 0:
            evasion_chance = self.conqueror_evasion * 0.5  # 1포인트당 0.5%
            if random.random() * 100 < evasion_chance:
                # 회피 성공
                self.floating_messages.append(('회피!', self.width // 2 - 30, self.height // 2 - 50, 1.5, (100, 255, 100)))
                self.scarecrow_sp = 0  # SP는 소모되지만 데미지는 없음
                return
        
        # 플레이어 방어도 적용 (레벨 1000+)
        defense_value = 0
        if self.scarecrow_level > 1000 and self.conqueror_defense > 0:
            defense_value = self.conqueror_defense * 10  # 1포인트당 10 방어
        
        final_damage = max(1, int(base_damage * 0.9) - defense_value)
        
        # [성흔술사] 각인된 성흔: 허수아비에게 받는 피해 5% 감소 + 신앙 숙련도당 1% 증가
        if self.character_job == '성흔술사':
            faith_proficiency = self.job_proficiency.get('faith', 0)
            damage_reduction = 5 + faith_proficiency  # 5% + 숙련도 Lv당 1%
            final_damage = int(final_damage * (1 - damage_reduction / 100))
            final_damage = max(1, final_damage)  # 최소 1 데미지
        
        # 플레이어 피해
        self.player_hp -= final_damage
        
        # 데미지 텍스트 표시
        damage_x = self.width // 2 + random.randint(-40, 40)
        damage_y = self.height // 2 + random.randint(-30, -10)
        color = (255, 100, 100) if is_critical else (255, 150, 150)
        self.damage_texts.append([final_damage, damage_x, damage_y, 60, is_critical])
        
        # 플로팅 메시지
        msg = f"허수아비 반격! {final_damage}"
        self.floating_messages.append((msg, self.width // 2 - 100, self.height // 2 - 50, 2.0, (255, 100, 100)))
        
        # 플레이어 사망 체크
        if self.player_hp <= 0 and not self.is_dead:
            self.player_death()
    
    def revive_player(self):
        """플레이어 부활"""
        # 골드가 충분한 경우 부활
        if self.gold >= self.revive_cost:
            # 골드 차감
            self.gold -= self.revive_cost
            
            # 플레이어 부활 처리
            self.is_dead = False
            self.death_timer = 0
            
            # 원래 체력 복구
            if hasattr(self, 'original_max_hp'):
                self.player_max_hp = self.original_max_hp
                self.player_max_mp = self.original_max_mp
                self.player_attack = self.original_attack
            
            # 체력 복구
            self.player_hp = self.player_max_hp
            self.player_mp = self.player_max_mp
            
            # 부활 비용 5000 증가
            self.revive_cost += 5000
            
            # 부활 횟수 증가
            self.achievement_progress['revive_count'] = self.achievement_progress.get('revive_count', 0) + 1
            
            # 부활 버튼 숨김
            self.revive_button.hide()
            
            # 체력 계산 (총 능력치 반영)
            self.calculate_total_stats()
            
            # 업적 확인
            self.check_achievements()
            
            # UI 업데이트
            self.update_top_info()
        # 무료 부활 시간이 경과한 경우 자동으로 부활
        elif self.death_timer >= self.free_revive_time:
            # 플레이어 부활 처리
            self.is_dead = False
            self.death_timer = 0
            
            # 원래 체력 복구
            if hasattr(self, 'original_max_hp'):
                self.player_max_hp = self.original_max_hp
                self.player_max_mp = self.original_max_mp
                self.player_attack = self.original_attack
            
            # 체력 복구
            self.player_hp = self.player_max_hp
            self.player_mp = self.player_max_mp
            
            # 부활 버튼 숨김
            self.revive_button.hide()
            
            # 체력 계산 (총 능력치 반영)
            self.calculate_total_stats()
            
            # UI 업데이트
            self.update_top_info()
            
            # 자동 부활 알림
            self.add_notification("무료 부활!", 3.0, (150, 255, 150))
        else:
            # 무료 부활 시간 표시
            remaining_time = self.free_revive_time - self.death_timer
            minutes = int(remaining_time // 60)
            seconds = int(remaining_time % 60)
            print(f"무료 부활까지 남았습니다. {minutes}분 {seconds}초 후 부활 가능")
    
    def assign_scarecrow_element(self):
        """허수아비 요소 할당 (200초마다 갱신)"""
        self.scarecrow_system.assign_scarecrow_element()
    
    def get_player_weapon_element(self):
        """플레이어 무기 요소 확인"""
        return self.scarecrow_system.get_player_weapon_element()
    
    def calculate_element_damage_multiplier(self):
        """요소 피해 배율 계산"""
        return self.scarecrow_system.calculate_element_damage_multiplier()
    
    def create_special_scarecrow(self):
        """특수 허수아비 생성 (10초마다 한 번 생성 확인)"""
        self.scarecrow_system.create_special_scarecrow()
    
    def evolve_to_special_scarecrow(self):
        """특수 허수아비 진화 (조건 충족 시)"""
        self.scarecrow_system.evolve_to_special_scarecrow()
    
    def add_notification(self, text, duration=3.0, color=(255, 255, 255)):
        """알림 추가"""
        # 텍스트 그대로 사용 (한글, 영문, 숫자, 특수문자 모두 표시)
        self.notifications.append((text, duration, color))
    
    def activate_lucky_guy(self):
        """럭키 가이 활성화"""
        self.lucky_guy_active = True
        self.lucky_guy_timer = 30.0  # 30초 동안 지속
        self.lucky_guy_discount = random.randint(5, 20)  # 5~20% 할인
        
        # 알림 표시
        self.add_notification(
            f"럭키 가이 등장! 골드상자 {self.lucky_guy_discount}% 할인! (30초)",
            5.0,
            (50, 255, 50)
        )
        self.add_system_log(f"럭키 가이 등장! 골드상자 {self.lucky_guy_discount}% 할인! (30초)")
    
    def deactivate_lucky_guy(self):
        """럭키 가이 비활성화"""
        self.lucky_guy_active = False
        self.lucky_guy_discount = 0
        self.add_notification("럭키 가이가 떠났습니다.", 3.0, (200, 200, 200))
        print("럭키 가이 비활성화")
    
    def activate_black_merchant(self):
        """암상인 활성화"""
        self.black_merchant_active = True
        self.black_merchant_timer = 60.0  # 60초 동안 지속
        
        # DB에서 상품 목록 불러오기
        self.black_merchant_items = self.db.get_black_market_items()
        
        # 알림 표시
        self.add_notification(
            "암상인 등장! 특가 상품 판매 중! (60초)",
            5.0,
            (150, 50, 200)
        )
        print(f"암상인 등장! (60초) - {len(self.black_merchant_items)}개 상품 판매 중")
    
    def deactivate_black_merchant(self):
        """암상인 비활성화"""
        self.black_merchant_active = False
        self.black_merchant_items = []
        self.add_notification("암상인이 떠났습니다.", 3.0, (200, 200, 200))
        print("암상인 비활성화")
    
    def restore_special_scarecrow_debuff(self):
        """특수 허수아비 디버프 복원"""
        self.scarecrow_system.restore_special_scarecrow_debuff()
    
    def get_set_name_from_item(self, item_name):
        """세트 이름에서 세트명 추출 (예: '전사세트 갑옷' -> '전사세트')"""
        if '세트 ' in item_name:
            return item_name.split('세트 ')[0] + '세트'
        return None
    
    def get_set_bonus_stats(self, set_name, tier):
        """세트별 보너스 통계 계산 (DB 조회)"""
        # 세트 이름을 DB 키로 매핑
        set_name_to_key = {
            '전사세트': 'warrior',      # 전사 세트
            '탱커세트': 'tank',           # 탱커 세트
            '도적세트': 'rogue',          # 도적 세트
            '마법사세트': 'mage',           # 마법사 세트
            '전사세트 (희귀)': 'warrior',        # 전사 세트 (희귀)
            '탐욕세트': 'greed',        # 탐욕 세트
            '전사세트 (영웅)': 'warrior',
            '마법사세트 (영웅)': 'mage',
            '도적세트 (영웅)': 'rogue',
            '탱커세트 (영웅)': 'tank',
            '탐욕세트 (영웅)': 'greed'
        }
        
        # DB 키로 변환
        set_key = set_name_to_key.get(set_name, 'warrior')
        
        # tier를 pieces_required로 변환 (3, 6, 9 을 2, 3, 4, 5)
        # 임시 방편으로 3, 6, 9를 사용하므로 주의
        pieces_map = {
            3: 2,  # 3개 착용 시 2개 효과
            6: 4,  # 6개 착용 시 4개 효과
            9: 5   # 9개 착용 시 5개 효과
        }
        
        pieces_required = pieces_map.get(tier, 2)
        
        # DB에서 세트 보너스 통계 조회
        return self.db.get_set_bonuses(set_key, pieces_required)
    
    def calculate_set_bonuses(self):
        """세트 보너스 계산"""
        self.set_bonuses = {}
        
        # 착용된 아이템별 세트 개수 계산
        set_counts = {}
        for slot, item in self.equipped_items.items():
            # 'name' 키와 'item_name' 키 중 하나를 사용
            item_name = item.get('name') or item.get('item_name')
            if not item_name:
                continue
            
            set_name = self.get_set_name_from_item(item_name)
            if set_name:
                set_counts[set_name] = set_counts.get(set_name, 0) + 1
        
        # 세트 보너스 적용
        for set_name, count in set_counts.items():
            if count >= 3:
                if set_name not in self.set_bonuses:
                    self.set_bonuses[set_name] = {'pieces': count, 'bonuses': []}
                
                # 3개 착용 시 효과
                bonus_3 = self.get_set_bonus_stats(set_name, 3)
                bonus_3['tier'] = 3
                self.set_bonuses[set_name]['bonuses'].append(bonus_3)
                
                # 6개 착용 시 효과
                if count >= 6:
                    bonus_6 = self.get_set_bonus_stats(set_name, 6)
                    bonus_6['tier'] = 6
                    self.set_bonuses[set_name]['bonuses'].append(bonus_6)
                
                # 9개 착용 시 효과
                if count >= 9:
                    bonus_9 = self.get_set_bonus_stats(set_name, 9)
                    bonus_9['tier'] = 9
                    self.set_bonuses[set_name]['bonuses'].append(bonus_9)
    
    def calculate_total_stats(self):
        """총 통계 계산 (StatsCalculator 사용 포함)"""
        # StatsCalculator를 사용하여 계산
        self.stats_calculator.calculate_total_stats()
        
        # 빌드 패시브 효과 추가
        self._apply_build_passives()
        
        # 버프 효과 추가 (번개 효과 등)
        self._apply_buff_effects()
        
        # 최종 계산 추가
        self._apply_final_calculations()
        
        self.update_top_info()
    
    def _apply_build_passives(self):
        """빌드 패시브 효과 적용 (빌드 패시브 통계 추가)"""
        if not self.build_selection:
            return
        
        # 1. 빌드 전체 통계 조회 (DB에서 읽음)
        build_stat_bonuses = self.game_data.get_build_stat_bonuses()
        
        # 2. 직업 패시브 통계 적용
        for build_key in self.build_selection:
            if build_key and build_key in build_stat_bonuses:
                stats = build_stat_bonuses[build_key]
                for stat_name, stat_value in stats.items():
                    if stat_name == 'strength':
                        self.strength += stat_value
                    elif stat_name == 'thievery':
                        self.thievery += stat_value
                    elif stat_name == 'experience':
                        self.experience += stat_value
                    elif stat_name == 'regeneration':
                        self.regeneration += stat_value
                    elif stat_name == 'luck':
                        self.luck += stat_value
                    elif stat_name == 'credit':
                        self.credit += stat_value
                    elif stat_name == 'critical':
                        self.critical += stat_value
                    elif stat_name == 'greed':
                        self.greed += stat_value
                    elif stat_name == 'penetration':
                        self.penetration += stat_value
        
        # 3. 직업 패시브 통계 적용
        job_passive_stats = {
            # 능력치 : experience 경험 / thievery 도벽 / regeneration 재생 / greed 인색 / luck 행운 / strength 근력 / penetration 불굴 / critical 치명
            # 직업 : 마녀, 현자, 궁사, 암살자, 마법사, 사냥꾼, 음유시인, 영혼술사, 흑마법사, 야만전사, 권력가, 흑막, 선동가, 부패자, 독재자
            # 빌드 : 재주, 매력, 지혜, 명중, 기교, 용기(불가), 신앙(불가), 정치, 주술(불가), 기적
            '마녀': {'critical': 3},  # 치명타 발동시 다음 공격 데미지 20% 증가 (동적 효과), 치명타 확률 3% 증가
            '현자': {'experience': 100, 'thievery': 100},
            '궁사': {'critical': 5},  # 치명타 확률 5% 증가, 치명타 배율 2배 증가 (배율은 동적 처리)
            '암살자': {},  # 3% 확률로 즉사 공격 (동적 효과, 최대 체력의 5%)
            '권력가': {},  # 상점 10% 할인, 폐기 골드 10% 추가, 골드 획득 20% 증가 (동적 효과)
            '마법사': {'regeneration': 50},  # 공격시 데미지의 2% 만큼 마나 회복 (동적 효과), 재생 50 증가
            '사냥꾼': {'strength': 50},  # 매 10타마다 다음 공격 2배 데미지 (동적 효과), 근력 50 증가
            '음유시인': {'regeneration': 100, 'greed': 100},
            '흑막': {},  # 골드 획득 15% 증가 + 모든 능력치 5% 증가 (동적 효과)
            '영혼술사': {'strength': 80, 'critical': 3},  # 허수아비 격파시 최대 체력과 마나 +1 추가 (동적 효과), 근력 80, 치명타 3% 증가
            '흑마법사': {'regeneration': 100, 'luck': 5},
            '선동가': {'experience': 15, 'thievery': 50},  # 공격시 5% 확률로 데미지 1.5배 (동적), 경험치 15% 증가, 도벽 50 증가
            '야만전사': {'penetration': 5, 'strength': 100},
            '부패자': {'critical': 5},  # 골드 획득 15% 증가 (동적), 치명타 5% 증가
            '독재자': {}  # 공격시 5% 확률로 데미지 1.5배 (동적), 공격력 10% 증가 (동적)
        }
        
        if self.character_job in job_passive_stats:
            stats = job_passive_stats[self.character_job]
            for stat_name, stat_value in stats.items():
                if stat_name == 'strength':
                    self.strength += stat_value
                elif stat_name == 'thievery':
                    self.thievery += stat_value
                elif stat_name == 'experience':
                    self.experience += stat_value
                elif stat_name == 'regeneration':
                    self.regeneration += stat_value
                elif stat_name == 'luck':
                    self.luck += stat_value
                elif stat_name == 'greed':
                    self.greed += stat_value
                elif stat_name == 'penetration':
                    self.penetration += stat_value
    
    def _apply_buff_effects(self):
        """근력 버프"""
        base_strength_for_buff = self.strength  #   근력 버프 계산용 기본 근력
        for buff_id, buff_name, icon, expire_timestamp in self.buff_slots:
            if buff_id.startswith('artifact_'):
                # buff_name에서 buff_data 분리 (stat:percent 형태)
                if '|' in buff_name:
                    display_name, buff_data = buff_name.split('|', 1)
                    if ':' in buff_data:
                        stat_name, percent_str = buff_data.split(':', 1)
                        percent = int(percent_str)
                        
                        if stat_name == 'strength':
                            # 근력 버프: 기본 근력의 %만큼 추가
                            buff_amount = int(base_strength_for_buff * percent / 100)
                            self.strength += buff_amount
    
    def _apply_final_calculations(self):
        """최종 계산 적용"""
        # 치명/인색 최대 50%로 제한
        self.critical = min(self.critical, 50)
        self.greed = min(self.greed, 50)
        
        # total_ 능력치 계산 (환산)
        self.total_strength = self.strength
        self.total_thievery = self.thievery
        self.total_experience = self.experience
        self.total_regeneration = self.regeneration
        self.total_luck = self.luck
        self.total_credit = self.credit
        self.total_critical = self.critical
        self.total_greed = self.greed
        self.total_penetration = self.penetration
        self.total_resistance = getattr(self, 'resistance', 0)
        
        # [직업] 흑막 패시브: 모든 능력치 5% 증가
        if self.character_job == '흑막':
            self.total_strength = int(self.total_strength * 1.05)
            self.total_thievery = int(self.total_thievery * 1.05)
            self.total_experience = int(self.total_experience * 1.05)
            self.total_regeneration = int(self.total_regeneration * 1.05)
            self.total_luck = int(self.total_luck * 1.05)
            self.total_credit = int(self.total_credit * 1.05)
            self.total_critical = int(self.total_critical * 1.05)
            self.total_greed = int(self.total_greed * 1.05)
            self.total_penetration = int(self.total_penetration * 1.05)
            self.total_resistance = int(self.total_resistance * 1.05)
        
        # [직업] 독재자 패시브: 공격력 10% 증가
        if self.character_job == '독재자':
            self.player_attack = int(self.player_attack * 1.1)
        
        # 플레이어 사망 여부에 따른 공격력 최종 계산
        if not self.is_dead:
            # 플레이어 디버프 적용
            if self.player_debuffs['attack_reduction'] > 0:
                self.player_attack = max(1, int(self.player_attack * (1 - self.player_debuffs['attack_reduction'] / 100)))
        else:
            # 플레이어 사망 시 공격력 10%로 감소
            self.player_attack = max(1, int(self.player_attack * 0.1))
        
        self.update_top_info()
    
    def generate_equipment_name(self, rarity_key, slot_key):
        """DB에서 장비 이름 생성 (접두사 + 접미사)"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            
            # 접두사 목록 조회 (해당 등급 또는 전체)
            cursor.execute("""
                SELECT affix_text, weight 
                FROM equipment_name_affixes 
                WHERE affix_type = 'prefix' 
                  AND (rarity_key = %s OR rarity_key IS NULL)
                ORDER BY weight DESC
            """, (rarity_key,))
            prefixes = cursor.fetchall()
            
            # 접미사 조회 (슬롯에 해당하는 접미사)
            cursor.execute("""
                SELECT affix_text 
                FROM equipment_name_affixes 
                WHERE affix_type = 'suffix' 
                  AND slot_name = %s
                LIMIT 1
            """, (slot_key,))
            suffix_row = cursor.fetchone()
            
            cursor.close()
            
            # 접두사 선택 (가중치 기반)
            if prefixes:
                total_weight = sum(p['weight'] for p in prefixes)
                rand = random.random() * total_weight
                cumulative = 0
                prefix = prefixes[0]['affix_text']
                for p in prefixes:
                    cumulative += p['weight']
                    if rand <= cumulative:
                        prefix = p['affix_text']
                        break
            else:
                prefix = '기본'
            
            # 접미사 (슬롯명)
            suffix = suffix_row['affix_text'] if suffix_row else self.equipment_slots.get(slot_key, '기본')
            
            return f"{prefix} {suffix}"
            
        except Exception as e:
            print(f"장비 이름 생성 오류: {e}")
            # 기본값: 슬롯명 반환
            return self.equipment_slots.get(slot_key, '기본')
    
    def _load_equipment_slots(self):
        """DB에서 장비 슬롯 정보 로드"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("SELECT slot_name, display_name FROM equipment_slots ORDER BY id")
            slots = cursor.fetchall()
            cursor.close()
            return {slot['slot_name']: slot['display_name'] for slot in slots}
        except Exception as e:
            print(f"장비 슬롯 정보 로드 오류: {e}")
            # 기본값 반환
            return {
                'helmet': '투구', 'shoulder': '어깨갑옷', 'chest': '갑옷',
                'belt': '허리갑옷', 'pants': '바지갑옷', 'gloves': '팔갑옷',
                'boots': '장화', 'ring1': '반지1', 'ring2': '반지2',
                'accessory1': '장신구1', 'accessory2': '장신구2',
                'main_weapon': '주무기', 'sub_weapon': '보조무기'
            }
    
    def generate_equipment_rarity(self, box_level=1):
        """장비 등급 생성 (DB에서 확인, 희귀도/드롭확률/최소-최대 스탯 배율 등)"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT rarity_key, rarity_name, color_r, color_g, color_b, 
                       drop_weight, min_stat_multiplier, max_stat_multiplier
                FROM equipment_rarities 
                ORDER BY display_order
            """)
            rarities = cursor.fetchall()
            cursor.close()
            
            if not rarities:
                # DB에서 데이터가 없을 경우 기본값
                return 'uncommon', (150, 150, 150), 1.0
            
            # 골드 상자 레벨에 따른 하위 등급 제외
            excluded_rarities = []
            if box_level >= 2:
                excluded_rarities.append('common')  # Lv2: 커먼 제외
            if box_level >= 3:
                excluded_rarities.append('uncommon')  # Lv3: 언커먼 제외
            if box_level >= 4:
                excluded_rarities.append('rare')  # Lv4: 레어 제외
            if box_level >= 5:
                excluded_rarities.append('epic')  # Lv5: 에픽 제외
            
            # 제외된 등급 필터링
            filtered_rarities = [r for r in rarities if r['rarity_key'] not in excluded_rarities]
            
            if not filtered_rarities:
                filtered_rarities = rarities  # 모두 제외되면 전체 사용
            
            # 골드 상자 레벨에 따른 상위 등급 확률 보정 (레벨당 0.25%)
            bonus_chance = (box_level - 1) * 0.0025  # Lv1: 0%, Lv2: 0.25%, Lv3: 0.5%, Lv4: 0.75%, Lv5: 1%
            
            # 확률 기반 등급 선택 (희귀도/드롭확률/최소-최대 스탯 배율 등)
            # 상위 등급(레어 이상)에 보너스 확률 추가
            adjusted_rarities = []
            for rarity in filtered_rarities:
                weight = float(rarity['drop_weight'])
                # 레어(rare) 이상 등급에 보너스 적용
                if rarity['rarity_key'] in ['rare', 'epic', 'legendary', 'artifact', 'mythic']:
                    weight += bonus_chance
                adjusted_rarities.append((rarity, weight))
            
            total_weight = sum(w for _, w in adjusted_rarities)
            rand = random.random() * total_weight
            cumulative = 0
            
            for rarity, weight in adjusted_rarities:
                cumulative += weight
                if rand <= cumulative:
                    color = (rarity['color_r'], rarity['color_g'], rarity['color_b'])
                    multiplier = random.uniform(
                        float(rarity['min_stat_multiplier']), 
                        float(rarity['max_stat_multiplier'])
                    )
                    return rarity['rarity_key'], color, multiplier
            
            # 기본값
            first = filtered_rarities[0]
            return first['rarity_key'], (first['color_r'], first['color_g'], first['color_b']), float(first['min_stat_multiplier'])
            
        except Exception as e:
            print(f"장비 등급 생성 오류: {e}")
            return 'uncommon', (150, 150, 150), 1.0
    
    def generate_random_stats(self, multiplier):
        """장비 스탯 생성 (스탯별 최소-최대 범위 내에서 랜덤 생성)"""
        stats = {}
        
        # 기본 스탯 범위 설정
        if multiplier >= 4.0:  # 미스틱 (4.0 이상)
            strength_range = (30, 50)
            thievery_range = (10, 15)
            experience_range = (20, 30)
            additional_count = 5  # 추가 스탯 5개 확인
        elif multiplier >= 3.0:  # 아티펙트 (3.0 이상)
            strength_range = (25, 40)
            thievery_range = (8, 12)
            experience_range = (15, 25)
            additional_count = 4  # 추가 스탯 4개 확인
        elif multiplier >= 2.5:  # 레전드 (2.5 이상)
            strength_range = (20, 35)
            thievery_range = (6, 10)
            experience_range = (12, 20)
            additional_count = 3  # 추가 스탯 3개 확인
        elif multiplier >= 2.0:  # 에픽 (2.0 이상)
            strength_range = (15, 28)
            thievery_range = (5, 8)
            experience_range = (10, 16)
            additional_count = 2  # 추가 스탯 2개 확인
        elif multiplier >= 1.6:  # 레어 (1.6 이상)
            strength_range = (10, 22)
            thievery_range = (3, 6)
            experience_range = (6, 12)
            additional_count = 1  # 추가 스탯 1개
        elif multiplier >= 1.3:  # 언커먼 (1.3 이상)
            strength_range = (5, 15)
            thievery_range = (2, 4)
            experience_range = (3, 8)
            additional_count = random.randint(0, 1)  # 0~1개
        else:  # 커먼 (1.0 이상)
            strength_range = (1, 10)
            thievery_range = (1, 3)
            experience_range = (1, 5)
            additional_count = 0  # 추가 스탯 없음
        
        # 기본 스탯 (최소-최대 범위)
        stats['strength'] = random.randint(*strength_range)
        stats['thievery'] = random.randint(*thievery_range)
        stats['experience'] = random.randint(*experience_range)
        
        # 추가 스탯 선택
        additional_stats = [
            ('regeneration', lambda: random.randint(1, int(5 * multiplier))),
            ('luck', lambda: round(random.uniform(0.05 * multiplier, 1.0 * multiplier), 2)),  # 추가 스탯
            ('credit', lambda: random.randint(1, int(10 * multiplier))),
            ('critical', lambda: random.randint(1, int(7.5 * multiplier))),  # 추가 스탯 (15 -> 7.5)
            ('greed', lambda: random.randint(1, int(10 * multiplier))),
            ('penetration', lambda: round(random.uniform(0.1 * multiplier, 1.5 * multiplier), 2))
        ]
        
        # 랜덤 섞은 추가 스탯 선택
        random.shuffle(additional_stats)
        for i in range(min(additional_count, len(additional_stats))):
            stat_name, stat_generator = additional_stats[i]
            stats[stat_name] = stat_generator()
        
        return stats
    
    def trigger_alignment_event(self):
        """정렬 이벤트 발생"""
        self.alignment_system.trigger_alignment_event()
        self.last_alignment_event_level = self.scarecrow_level
    
    def choose_alignment_option(self, choice):
        """정렬 이벤트 선택 완료"""
        self.alignment_system.choose_alignment_option(choice)
    
    def open_artifact_box(self):
        """유물 상자 열기"""
        # 이미 열기 대기 중인 장비나 유물이 있는지 확인
        if self.pending_equipment or self.pending_artifact:
            print("이미 열기 대기 중인 장비나 유물이 있습니다!")
            return
        
        if self.diamond >= self.next_artifact_box_price:
            self.diamond -= self.next_artifact_box_price
            self.artifact_box_open_count += 1
            
            # 유물 상태
            artifact = self.generate_artifact()
            
            # 유물 열기 대기 상태 설정 (충격파 대기)
            self.pending_artifact = artifact
            
            # 다음 유물 상자 가격 계산
            self.next_artifact_box_price = self.calculate_artifact_box_price(self.artifact_box_open_count)
            
            # DB에 저장 (골드, 다이아몬드)
            # artifact_box_open_count는 별도 컬럼이 없으므로 저장하지 않음
            self.db.update_gold(self.user['id'], self.gold, self.diamond)
            
            # UI 업데이트
            self.update_top_info()
            
            print(f"{artifact['name']} 획득! ({artifact['duration']}초 동안 지속)")
        else:
            # 다이아몬드 부족 메시지 출력
            print(f"다이아몬드가 부족합니다! (현재: {int(self.diamond)}, 필요: {self.next_artifact_box_price})")
            return
    
    def generate_artifact(self):
        """유물 생성 함수 (랜덤 스탯 포함)"""
        import uuid
        
        # 현재 플레이어의 총 스탯 값 가져오기
        current_strength = getattr(self, 'total_strength', 0)
        current_luck = getattr(self, 'total_luck', 0)
        current_experience = getattr(self, 'total_experience', 0)
        current_regeneration = getattr(self, 'total_regeneration', 0)
        current_greed = getattr(self, 'total_greed', 0)
        current_critical = getattr(self, 'total_critical', 0)
        current_credit = getattr(self, 'total_credit', 0)
        
        # 유물 종류 (이름, 지속시간, 적용 스탯, 증가 퍼센트, 현재 값)
        artifact_types = [
            {
                'name': '힘의 유물',
                'duration': 5,
                'stat': 'strength',
                'percent': 10,
                'current_value': current_strength
            },
            {
                'name': '행운의 유물',
                'duration': 5,
                'stat': 'luck',
                'percent': 5,
                'current_value': current_luck
            },
            {
                'name': '경험의 유물',
                'duration': 5,
                'stat': 'experience',
                'percent': 20,
                'current_value': current_experience
            },
            {
                'name': '재생의 유물',
                'duration': 5,
                'stat': 'regeneration',
                'percent': 50,
                'current_value': current_regeneration
            },
            {
                'name': '인색의 유물',
                'duration': 5,
                'stat': 'greed',
                'percent': 15,
                'current_value': current_greed
            },
            {
                'name': '치명의 유물',
                'duration': 5,
                'stat': 'critical',
                'percent': 10,
                'current_value': current_critical
            },
            {
                'name': '신용의 유물',
                'duration': 5,
                'stat': 'credit',
                'percent': 30,
                'current_value': current_credit
            }
        ]
        
        # 랜덤 유물 선택
        artifact_template = random.choice(artifact_types)
        
        # 유물 상태 계산 (현재 스탯 * 증가 퍼센트 / 100)
        base_value = artifact_template['current_value']
        percent = artifact_template['percent']
        actual_increase = int(base_value * percent / 100)
        
        # 최소 증가값 (스탯이 0일 경우 최소 증가값 보장)
        if actual_increase < 1:
            actual_increase = percent  # 최소 증가값 보장
        
        # 유물 아이콘 선택 (relics_01.jpg ~ relics_10.jpg)
        icon_num = random.randint(1, 10)
        icon_path = f'images/items/relics_{icon_num:02d}.jpg'
        
        return {
            'id': str(uuid.uuid4()),
            'name': artifact_template['name'],
            'duration': artifact_template['duration'],
            'effect': {
                'stat': artifact_template['stat'],
                'value': actual_increase,
                'percent': percent,
                'display': f"{artifact_template['stat']} +{percent}% (+{actual_increase})"
            },
            'icon': icon_path
        }
    
    def open_box(self):
        """골드 상자 열기"""
        # 대기 중인 장비가 있으면 열지 못함
        if self.pending_equipment:
            print("장비 상자 열기 완료 후에 열어주세요!")
            return
        
        if self.gold >= self.next_box_price:
            self.gold -= self.next_box_price
            self.current_box_price = self.next_box_price  # 현재 상자 가격 저장
            self.box_open_count += 1
            
            # 골드 상자에 사용한 총 골드 누적
            self.box_total_spent += self.next_box_price
            
            # 골드 상자 레벨 업데이트
            old_level = self.box_level
            self.box_level = self.calculate_box_level()
            
            # 레벨업 알림
            if self.box_level > old_level:
                self.add_notification(f"골드 상자 레벨업! Lv.{self.box_level}", 3.0, (255, 215, 0))
                self.floating_messages.append((f"골드 상자 Lv.{self.box_level}!", self.width // 2 - 100, 250, 2.5, (255, 215, 0)))
        else:
            # 골드 부족 메시지 출력
            print(f"골드가 부족합니다! (현재: {int(self.gold)}, 필요: {self.next_box_price})")
            return
        
        # 세트 장비 획득 확률 (미스틱과 동일: 약 0.00829%)
        if random.random() < 0.0000829:
            # DB에서 세트 아이템 랜덤으로 선택
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM equipment_set_items ORDER BY RAND() LIMIT 1")
            set_item = cursor.fetchone()
            cursor.close()
            
            if set_item:
                # 세트 이름 조회
                cursor = self.db.connection.cursor(dictionary=True)
                cursor.execute("SELECT set_name FROM equipment_sets WHERE set_key = %s", (set_item['set_key'],))
                set_info = cursor.fetchone()
                cursor.close()
                
                # 희귀도 목록 선택 (에픽~신화 등급)
                rare_rarities = ['epic', 'legendary', 'artifact', 'mythic']
                rarity_id = random.choice(rare_rarities)
                
                # 희귀도 정보 조회
                cursor = self.db.connection.cursor(dictionary=True)
                cursor.execute("SELECT * FROM equipment_rarities WHERE rarity_key = %s", (rarity_id,))
                rarity_info = cursor.fetchone()
                cursor.close()
                
                if rarity_info:
                    rarity_color = (rarity_info['color_r'], rarity_info['color_g'], rarity_info['color_b'])
                    multiplier = random.uniform(rarity_info['min_stat_multiplier'], rarity_info['max_stat_multiplier'])
                    
                    # base_stats JSON 파싱
                    import json
                    base_stats = json.loads(set_item['base_stats'])
                    
                    # 기본 스탯 계산
                    stats = {}
                    for stat_name, stat_value in base_stats.items():
                        stats[stat_name] = int(stat_value * multiplier)
                    
                    # 최종 스탯 계산 (소수점)
                    self.pending_equipment = {
                        'slot_key': set_item['slot_name'],
                        'slot_name': self.equipment_slots.get(set_item['slot_name'], set_item['slot_name']),
                        'item_name': f"{rarity_info['rarity_name']} {set_item['item_name']}",
                        'rarity_name': rarity_id,
                        'rarity_color': rarity_color,
                        'set_key': set_item['set_key'],  # 세트 키 저장
                        **stats
                    }
                    
                    # 다음 상자 가격 계산
                    self.next_box_price = self.calculate_box_price(self.box_open_count)
                    self.update_top_info()
                    
                    # 희귀도 알림
                    set_name = set_info['set_name'] if set_info else "세트"
                    self.add_notification(f"🎉 세트 장비 획득! [{set_name}] {set_item['item_name']}", 5.0, (255, 215, 0))
                    print(f"🎉🎉🎉 세트 장비 획득 완료! {set_item['item_name']} ({set_item['set_key']})")
                    return
        
        # 철광석 획득 확률 (5% 확인)
        if random.random() < 0.05:
            # 철광석 획득 (1개)
            drop_count = 1
            
            # ItemSystem에 아이템 추가
            success, message = self.item_system.add_item_to_inventory('material_iron_ore', drop_count)
            
            if success:
                # 알림 및 플로팅 메시지 출력
                self.add_notification(f"철광석 {drop_count}개 획득!", 3.0, (150, 200, 255))
                self.floating_messages.append((f"철광석 {drop_count}개!", self.width // 2 - 100, 300, 2.0, (100, 200, 255)))
            print(f"철광석 {drop_count}개 획득 (현재 {self.inventory['material_iron_ore']['count']}개)")
            
            # 다음 상자 가격 계산
            self.next_box_price = self.calculate_box_price(self.box_open_count)
            self.update_top_info()
            return
        
        # 장비 슬롯 무작위 선택
        slot_key = random.choice(list(self.equipment_slots.keys()))
        slot_name = self.equipment_slots[slot_key]
        
        # 장비 희귀도 생성 (골드 상자 레벨 적용)
        rarity_id, rarity_color, multiplier = self.generate_equipment_rarity(box_level=self.box_level)
        
        # 무작위 스탯 생성
        stats = self.generate_random_stats(multiplier)
        
        # 총 스탯 합계
        total_stats = sum(stats.values())
        
        # DB 아이템 이름 생성
        item_name = self.generate_equipment_name(rarity_id, slot_key)
        
        # 최종 스탯 계산 (소수점)
        self.pending_equipment = {
            'slot_key': slot_key,
            'slot_name': slot_name,
            'item_name': item_name,
            'rarity_name': rarity_id,  # 희귀도 ID 저장
            'rarity_color': rarity_color,
            **stats  # 무작위 스탯 추가
        }
        
        # 다음 상자 가격 계산
        self.next_box_price = self.calculate_box_price(self.box_open_count)
        
        # UI 업데이트
        self.update_top_info()
    
    def equip_pending_item(self):
        """장비 착용 처리"""
        if not self.pending_equipment:
            return
        
        # 기존 장비가 있다면 처리
        slot_key = self.pending_equipment['slot_key']
        if slot_key in self.equipped_items:
            old_item = self.equipped_items[slot_key]
            old_item_id = old_item['id']
            
            # 미스틱 등급 장비는 인벤토리에 보관
            if old_item.get('rarity_name') == 'mythic':
                # 미스틱 장비 아이템 ID 생성 (equipment_mythic_<id>)
                mythic_item_id = f"equipment_mythic_{old_item_id}"
                
                # 이미 인벤토리에 있는지 확인
                if mythic_item_id in self.inventory:
                    # 이미 있으면 개수 증가
                    self.inventory[mythic_item_id]['count'] += 1
                else:
                    # 새로 추가
                    self.inventory[mythic_item_id] = {
                        'name': old_item['item_name'],
                        'count': 1,
                        'auto_use': False,
                        'threshold': 0,
                        'heal_hp': 0,
                        'heal_mp': 0,
                        'type': 'equipment',
                        'equipment_data': old_item  # 장비 정보 저장
                    }
                
                self.add_notification(f"미스틱 장비 [{old_item['item_name']}]이(가) 인벤토리에 보관되었습니다.", 3.0, (186, 85, 211))
                self.save_inventory()
            else:
                # 미스틱이 아니면 기존대로 삭제
                self.db.delete_equipment(old_item_id)
        
        #  새 장비 DB에 추가
        stats = {k: v for k, v in self.pending_equipment.items() 
                if k in ['strength', 'thievery', 'experience', 'regeneration', 'luck', 'credit', 'critical', 'greed',
                        'rarity_name', 'rarity_color', 'set_key']}
        
        # 캐릭터 ID와 사용자 ID 결정
        character_id = self.character['id'] if self.character else self.user['id']
        user_id = self.user['id']
        
        equipment_id = self.db.add_equipment(
            character_id,
            user_id,
            self.pending_equipment['slot_key'],
            self.pending_equipment['item_name'],
            **stats
        )
        
        # 장비 착용 처리
        if equipment_id:
            self.db.equip_item(character_id, equipment_id, self.pending_equipment['slot_key'], use_character_id=True)
            
            # 변경된 장비 정보 저장 (장비 슬롯 기준)
            self.equipped_items[slot_key] = {
                'id': equipment_id,
                'slot_name': self.pending_equipment['slot_key'],
                'item_name': self.pending_equipment['item_name'],
                'rarity_name': self.pending_equipment.get('rarity_name', 'uncommon'),
                'rarity_color': self.pending_equipment.get('rarity_color', (255, 255, 255)),
                **stats
            }
            
            # 장비 UI 업데이트
            self.update_equipment_ui()
            
            # 총 통계 재계산
            self.calculate_total_stats()
        
        self.pending_equipment = None
    
    def swap_inventory_items(self, index1, index2):
        """인벤토리 아이템 위치 교환"""
        if index1 == index2:
            return
        
        # 인벤토리를 리스트로 변환
        items = list(self.inventory.items())
        
        if index1 >= len(items) or index2 >= len(items):
            return
        
        # 위치 교환
        items[index1], items[index2] = items[index2], items[index1]
        
        # 다시 딕셔너리로 변환
        self.inventory = dict(items)
        
        print(f"인벤토리 아이템 위치 교환: {index1} <-> {index2}")
    
    def discard_pending_item(self):
        """장비 버리기 처리"""
        if self.pending_equipment:
            # 인색 보너스 계산 및 적용
            total_greed = self.total_greed
            
            # [직업] 인색 보너스 적용
            greed_bonus = 1.0
            if self.character_job in ['재주', '매력', '지혜', '명중', '기교', '정치']:
                greed_bonus = 1.1
            
            # [권력가] 폐기 골드 10% 추가
            if self.character_job == '권력가':
                greed_bonus += 0.1
            
            if total_greed > 0 and hasattr(self, 'current_box_price'):
                # 인색 보너스 계산 및 적용
                refund = int(self.current_box_price * (total_greed / 100) * greed_bonus)
                self.gold += refund
                # 인색 보너스 메시지 추가
                message = f"인색 {total_greed}% 보너스! {refund} 골드 환급!"
                if greed_bonus > 1.0:
                    message += " (직업 보너스 +10%)"
                self.floating_messages.append((message, self.width // 2 - 100, 100, 3.0, (255, 215, 0)))
                print(message)
        
        self.pending_equipment = None
    
    def update_equipment_ui(self):
        """장비 UI 업데이트"""
        for slot_key, label in self.equipment_labels.items():
            if slot_key in self.equipped_items:
                item = self.equipped_items[slot_key]
                text = f"{self.equipment_slots[slot_key]}: {item['item_name']}"
            else:
                text = f"{self.equipment_slots[slot_key]}: 없음"
            label.set_text(text)
    

    
    def check_achievements(self):
        """업적 체크"""
        for achievement in self.achievements:
            achievement_id = achievement['id']
            
            # 이미 업적을 완료한 경우 건너뛰기
            if achievement_id in self.completed_achievements:
                continue
            
            goal_type = achievement['goal_type']
            goal = achievement['goal']
            current_value = 0
            
            # 목표 유형 확인
            if goal_type == 'scarecrows_defeated':
                current_value = self.scarecrows_defeated
            elif goal_type == 'scarecrow_level':
                current_value = self.scarecrow_level
            elif goal_type == 'gold':
                current_value = self.gold
            elif goal_type == 'total_equipment':
                current_value = len([item for item in self.equipped_items.values() if item])
            elif goal_type == 'legendary_equipment':
                current_value = len([item for item in self.equipped_items.values() if item and item.get('tier') == '전설'])
            elif goal_type == 'revive_count':
                current_value = self.achievement_progress.get('revive_count', 0)
            elif goal_type == 'special_scarecrows':
                current_value = self.achievement_progress.get('special_scarecrows', 0)
            elif goal_type == 'total_skills':
                current_value = len([skill for skill in self.skill_slots if skill])
            
            # 업적 진행 상황 업데이트
            self.achievement_progress[achievement_id] = current_value
            
            # 업적 완료 확인
            if current_value >= goal:
                self.complete_achievement(achievement)
    
    def complete_achievement(self, achievement):
        """업적 완료 처리"""
        achievement_id = achievement['id']
        self.completed_achievements.append(achievement_id)
        
        # DB에 저장
        save_id = self.character['id'] if self.character else self.user['id']
        use_character_id = self.character is not None
        self.db.save_achievement(save_id, achievement_id, achievement['goal'], True, use_character_id=use_character_id)
        
        # 유물 상태
        reward = achievement['reward']
        if 'gold' in reward:
            self.gold += reward['gold']
            self.floating_messages.append((f"골드 +{reward['gold']}", self.width // 2 - 100, 300, 2.0, (255, 215, 0)))
            # 퀘스트 진행: 골드 획득
            self.update_quest_progress('earn_gold', reward['gold'])
        if 'diamond' in reward:
            self.diamond += reward['diamond']
            self.floating_messages.append((f"다이아 +{reward['diamond']}", self.width // 2 - 100, 330, 2.0, (0, 200, 255)))
        
        # 칭호 획득
        if achievement['title']:
            title_id = achievement['title']
            if title_id not in self.unlocked_titles:
                self.unlocked_titles.append(title_id)
                self.db.unlock_title(self.user['id'], title_id)
                titles = self.get_titles_list()
                title_name = titles[title_id]['name']
                self.floating_messages.append((f"칭호 획득: {title_name}", self.width // 2 - 100, 360, 3.0, (255, 100, 255)))
        
        # 업적 완료 알림
        self.notifications.append((f"업적 완료: {achievement['name']}", 3.0, (255, 215, 0)))
        print(f"업적 완료: {achievement['name']}")
    
    def calculate_box_level(self):
        """골드 상자 레벨 계산 (클릭 횟수 기반)"""
        # Lv1: 0 ~ 99 클릭
        # Lv2: 100 ~ 399 클릭
        # Lv3: 400 ~ 699 클릭
        # Lv4: 700 ~ 999 클릭
        # Lv5: 1000+ 클릭
        
        if self.box_open_count < 100:
            return 1
        elif self.box_open_count < 400:
            return 2
        elif self.box_open_count < 700:
            return 3
        elif self.box_open_count < 1000:
            return 4
        else:
            return 5  # 최대 레벨
    
    def get_box_level_progress(self):
        """골드 상자 레벨 진행도 (0.0 ~ 1.0)"""
        level_thresholds = [0, 100, 400, 700, 1000]
        
        if self.box_level >= 5:
            return 1.0  # 최대 레벨
        
        current_threshold = level_thresholds[self.box_level - 1]
        next_threshold = level_thresholds[self.box_level]
        
        progress = (self.box_open_count - current_threshold) / (next_threshold - current_threshold)
        return max(0.0, min(1.0, progress))
    
    def update_gold_db(self, gold=None, diamond=None):
        """골드/다이아 업데이트 헬퍼 함수 - 캐릭터별 골드, 계정별 다이아"""
        if gold is None:
            gold = self.gold
        if diamond is None:
            diamond = self.diamond
        
        # 골드는 캐릭터별, 다이아는 계정별
        if self.character:
            # 골드만 캐릭터별로 업데이트
            self.db.update_gold(self.character['id'], gold, diamond=None, use_character_id=True)
            # 다이아는 계정별로 업데이트
            if diamond is not None:
                self.db.update_gold(self.user['id'], gold=None, diamond=diamond, use_character_id=False)
        else:
            # 기존 호환성: 캐릭터 없으면 user_id로 모두 저장
            self.db.update_gold(self.user['id'], gold, diamond)
    
    def save_all_data(self):
        """모든 데이터 저장"""
        # character_id가 있으면 사용, 없으면 user_id 사용 (기존 호환성)
        save_id = self.character['id'] if self.character else self.user['id']
        use_character_id = self.character is not None
        
        self.update_gold_db()
        self.db.update_clicks(save_id, self.total_clicks, use_character_id=use_character_id)
        self.db.update_box_price(save_id, self.box_open_count, self.next_box_price, use_character_id=use_character_id)
        self.db.update_scarecrow(save_id, self.scarecrow_level, self.scarecrow_hp,
                                  self.scarecrow_max_hp, self.scarecrows_defeated,
                                  self.is_special_scarecrow, self.scarecrow_prefix,
                                  self.special_ability or '', self.special_value,
                                  self.scarecrow_sp, self.scarecrow_max_sp, self.scarecrow_attack,
                                  self.scarecrow_critical, self.scarecrow_evasion, self.scarecrow_hit_counter, 
                                  use_character_id=use_character_id)
        # 플레이어 원래 능력치 저장 (죽었을 때만 저장)
        original_hp = getattr(self, 'original_max_hp', None) if self.is_dead else None
        original_mp = getattr(self, 'original_max_mp', None) if self.is_dead else None
        original_atk = getattr(self, 'original_attack', None) if self.is_dead else None
        
        self.db.update_player_stats(save_id, self.player_hp, self.player_max_hp,
                                      self.player_mp, self.player_max_mp, self.player_attack,
                                      int(self.is_dead), self.revive_cost,
                                      self.conqueror_hp, self.conqueror_mp, 
                                      self.conqueror_strength, self.conqueror_thievery, self.conqueror_experience,
                                      self.conqueror_regeneration, self.conqueror_luck, self.conqueror_credit,
                                      self.conqueror_critical, self.conqueror_greed, self.conqueror_penetration,
                                      self.conqueror_resistance, self.conqueror_defense, self.conqueror_evasion,
                                      self.available_conqueror_points, self.total_conqueror_points_earned,
                                      original_max_hp=original_hp, original_max_mp=original_mp, 
                                      original_attack=original_atk, use_character_id=use_character_id)
        # 스킬, 인벤토리, 용병 저장
        self.save_skills()
        self.save_inventory()
        self.save_mercenaries()
        
        # 직업별 숙련도 저장
        self.save_job_proficiency()
    
    def toggle_auto_hunt(self):
        """자동 사냥 토글 (ON/OFF) + 숨겨진 건물 해제"""
        # 레벨 1000 이하는 자동사냥 강제 ON (토글 불가)
        if self.player_level < 1000:
            self.floating_messages.append(('자동 사냥은 레벨 1000 이상부터 설정 가능', self.width // 2 - 200, 300, 2.0, (255, 100, 100)))
            self.auto_hunt_enabled = True
            return
        
        # 자동 사냥 ON/OFF 토글
        self.auto_hunt_enabled = not self.auto_hunt_enabled
        status = "ON" if self.auto_hunt_enabled else "OFF"
        self.floating_messages.append((f'자동 사냥 {status}', self.width // 2 - 80, 300, 2.0, (100, 255, 100)))
        
        # 숨겨진 빌드 해제 (100번 클릭)
        if not self.hidden_build_unlocked:
            self.auto_hunt_button_clicks += 1
            
            # 100번 클릭 시 숨겨진 빌드 해제
            if self.auto_hunt_button_clicks >= 100:
                self.hidden_build_unlocked = True
                self.unlock_hidden_build()
                self.floating_messages.append(('숨겨진 빌드! 정치 해금!', self.width // 2 - 150, 300, 3.0, (255, 215, 0)))
                # 사운드 재생
                if self.sfx_enabled:
                    try:
                        unlock_sound = pygame.mixer.Sound(get_resource_path('sounds/unlock.wav'))
                        unlock_sound.set_volume(self.sfx_volume)
                        unlock_sound.play()
                    except:
                        pass
    
    def unlock_hidden_build(self):
        """숨겨진 빌드 "정치" 해제"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            
            # 정치 빌드 잠금 해제
            cursor.execute("""
                UPDATE build_types SET is_locked = FALSE WHERE build_key = 'politics'
            """)
            self.db.connection.commit()
            
            # 정치 빌드 정보 가져오기 (available_jobs에 추가)
            cursor.execute("""
                SELECT * FROM build_types WHERE build_key = 'politics'
            """)
            politics_build = cursor.fetchone()
            
            if politics_build:
                # available_jobs 
                self.available_jobs.append(politics_build)
                
                # locked_jobs 에서 제거
                self.locked_jobs = [job for job in self.locked_jobs if job.get('build_key') != 'politics']
                
                print(f"숨겨진 빌드 '정치' 해제!")
            else:
                print(f"DB에서 정치 빌드 정보를 불러오지 못했습니다.")
            
            cursor.close()
            
        except Exception as e:
            print(f"숨겨진 빌드 해제 오류: {e}")
    
    def update(self, time_delta):
        """업데이트"""
        if self.manager:
            self.manager.update(time_delta)
        
        # 강제 로그아웃 체크 (5초마다)
        current_time = time.time()
        if current_time - self.last_force_logout_check >= self.force_logout_check_interval:
            self.last_force_logout_check = current_time
            self.check_force_logout()
        
        # 포션 구매 버튼 누름 (버튼을 누르고 있는 동안 자동 구매)
        if self.potion_button_pressed is not None:
            self.potion_button_hold_time += time_delta
            # 구매 간격 시간 경과
            if self.potion_button_hold_time >= self.potion_purchase_interval:
                self.potion_button_hold_time = 0
                self.buy_potion(self.potion_button_pressed)
        
        # 강화 사운드 재생 여부
        if self.enhancement_in_progress:
            elapsed = time.time() - self.enhancement_start_time
            # 강화 사운드가 없거나 (없으면 2-3초 후 처리), 또는 pygame.mixer가 재생 중이 아니거나, 경과 시간이 3초 이상인 경우
            if self.enhancement_sound is None or not pygame.mixer.get_busy() or elapsed >= 3.0:
                self.process_enhancement_result()
        
        # 패시브 스킬 애니메이션 업데이트
        self.passive_animation_angle = (self.passive_animation_angle + 180 * time_delta) % 360
        
        # 클릭 애니메이션 업데이트 (크기 및 회전)
        if self.click_scale < 1.0:
            self.click_scale = min(1.0, self.click_scale + time_delta * 8)
        if abs(self.click_rotation) > 0:
            self.click_rotation *= (1 - time_delta * 10)
            if abs(self.click_rotation) < 0.1:
                self.click_rotation = 0
        
        # 화면 흔들림 강도
        if self.screen_shake_intensity > 0:
            self.screen_shake_intensity = max(0, self.screen_shake_intensity - time_delta * 30)
        
        # 히트 애니메이션 업데이트
        updated_animations = []
        for anim in self.active_hit_animations:
            frames = anim[4]  # 프레임
            speed = anim[5]   # 속도
            
            anim[3] += time_delta  # 경과 시간
            # 프레임 전환 (속도에 따른)
            if anim[3] >= speed:
                anim[3] = 0.0
                anim[2] += 1  # 상태 인덱스
            
            # 애니메이션이 아직 진행 중인 경우에만 유지
            if anim[2] < len(frames):
                updated_animations.append(anim)
        self.active_hit_animations = updated_animations
        
        # 크리티컬 효과 업데이트 (시간 경과 + 최대 개수 제한)
        self.critical_effects = [[e[0], e[1], e[2] - time_delta, e[3]] for e in self.critical_effects if e[2] - time_delta > 0][-50:]
        
        # 캐릭터 사망 플래시 타이머 업데이트
        if self.is_dead:
            self.death_flash_timer += time_delta
        
        # 떠다니는 메시지 업데이트 (시간 경과)
        if len(self.floating_messages) > 0:
            updated = []
            for msg in self.floating_messages:
                new_timer = msg[3] - time_delta
                if new_timer > 0:
                    updated.append((msg[0], msg[1], msg[2], new_timer, msg[4]))
            self.floating_messages = updated[-self.max_floating_messages:] if len(updated) > self.max_floating_messages else updated
        
        # 알림 메시지 업데이트 (시간 경과 + 최대 개수 제한)
        if len(self.notifications) > 0:
            updated_notif = []
            for notif in self.notifications:
                new_timer = notif[1] - time_delta
                if new_timer > 0:
                    updated_notif.append((notif[0], new_timer, notif[2]))
            self.notifications = updated_notif[-10:]  # 최대 10개만 유지
        
        # 자동 클릭 차단 해제 여부
        if self.auto_click_blocked:
            elapsed = time.time() - self.block_start_time
            if elapsed >= self.block_duration:
                self.auto_click_blocked = False
                self.warning_count = 0
                self.suspicious_clicks = 0
                self.click_timestamps.clear()
                self.add_notification('자동 클릭 차단이 해제되었습니다.', 3.0, (100, 255, 100))
        
        # 행운의 사나이 활성 여부 확인 (10초마다 10% 확률)
        if not self.lucky_guy_active:
            self.lucky_guy_check_timer += time_delta
            if self.lucky_guy_check_timer >= self.lucky_guy_check_interval:
                self.lucky_guy_check_timer = 0
                if random.random() < 0.10:  # 5% -> 10% 확률
                    self.activate_lucky_guy()
        
        # 행운의 사나이 타이머 (30초 동안 지속)
        if self.lucky_guy_active:
            self.lucky_guy_timer -= time_delta
            if self.lucky_guy_timer <= 0:
                self.deactivate_lucky_guy()
        
        # 암상인 활성 여부 확인 (15초마다 15% 확률)
        if not self.black_merchant_active:
            if not hasattr(self, 'black_merchant_check_timer'):
                self.black_merchant_check_timer = 0
            self.black_merchant_check_timer += time_delta
            if self.black_merchant_check_timer >= 15.0:  # 15초마다 확인
                self.black_merchant_check_timer = 0
                if random.random() < 0.15:  # 15% 확률
                    self.activate_black_merchant()
        
        # 암상인 타이머 (60초 동안 지속)
        if self.black_merchant_active:
            self.black_merchant_timer -= time_delta
            if self.black_merchant_timer <= 0:
                self.deactivate_black_merchant()
        
        # 업데이트 확인 (10초마다)
        current_time = time.time()
        if current_time - self.last_update_check_time >= self.update_check_interval:
            self.last_update_check_time = current_time
            self.check_for_updates()
        
        # 스킬 엔진 업데이트 (자동 발동 및 버프 관리)
        if hasattr(self, 'skill_engine'):
            self.skill_engine.update(time_delta)
        
        # 스킬 애니메이션 업데이트
        updated_animations = []
        for anim in self.skill_animations:
            anim['elapsed'] += time_delta
            # 페이드 아웃
            progress = anim['elapsed'] / anim['duration']
            anim['alpha'] = int(255 * (1 - progress))
            
            if anim['elapsed'] < anim['duration']:
                updated_animations.append(anim)
        self.skill_animations = updated_animations
        
        # 투사체 업데이트
        import math
        updated_projectiles = []
        for proj in self.projectiles:
            proj['x'] += proj['vx'] * time_delta
            proj['y'] += proj['vy'] * time_delta
            
            # 목표 지점 도달 체크
            dx = proj['target_x'] - proj['x']
            dy = proj['target_y'] - proj['y']
            distance = math.sqrt(dx**2 + dy**2)
            
            if distance > 10:  # 아직 도달 안함
                updated_projectiles.append(proj)
        self.projectiles = updated_projectiles
        
        # 버프 제거 (만료된 버프 제거)
        self.remove_expired_buffs()
        
        # 자동 물약 사용 확인
        if not self.is_dead:
            self.check_auto_use_potions()
        
        # 디버프 업데이트
        if self.debuff_timer > 0:
            self.debuff_timer -= time_delta
            
            # 지속 피해 (중독)
            if self.player_debuffs['damage_over_time'] > 0 and not self.is_dead:
                self.player_hp = max(0, self.player_hp - int(self.player_debuffs['damage_over_time'] * time_delta))
                self.update_top_info()  # UI 업데이트
                if self.player_hp <= 0:
                    self.player_death()
            
            # 도발 (중독 효과)
            if self.player_debuffs['taunt'] > 0:
                self.taunt_flicker_timer += time_delta
                flicker_interval = self.player_debuffs['taunt']  # n초간
                if self.taunt_flicker_timer >= flicker_interval:
                    self.taunt_flicker_timer = 0
            
            # 도둑 (중독 효과)
            if self.player_debuffs['thief'] > 0:
                self.thief_steal_timer += time_delta
                if self.thief_steal_timer >= 2.0:  # 2초간
                    steal_amount = self.player_debuffs['thief']
                    if self.gold >= steal_amount:
                        self.gold -= steal_amount
                        self.add_notification(f"도둑이 {steal_amount} 골드를 훔쳐갔습니다!", 3.0, (255, 50, 50))
                        self.update_top_info()
                    self.thief_steal_timer = 0
            
            # 디버프 타이머 만료 처리
            if self.debuff_timer <= 0:
                self.player_debuffs['damage_over_time'] = 0
                self.add_notification("디버프가 제거되었습니다.", 2.0, (100, 255, 100))
                print("디버프가 제거되었습니다!")
        
        # 영구 디버프 업데이트 (시간 제한이 있는 디버프 처리)
        if self.permanent_debuffs:
            expired_debuffs = []
            for debuff_type, debuff_data in self.permanent_debuffs.items():
                if isinstance(debuff_data, dict) and debuff_data.get('timer', -1) > 0:
                    debuff_data['timer'] -= time_delta
                    if debuff_data['timer'] <= 0:
                        expired_debuffs.append(debuff_type)
                        self.player_debuffs[debuff_type] = 0
                        self.add_notification(f"{debuff_type} 디버프가 제거되었습니다.", 2.0, (100, 255, 100))
            
            for debuff_type in expired_debuffs:
                del self.permanent_debuffs[debuff_type]
            
            if expired_debuffs:
                self.calculate_total_stats()
        
        # 재생 시스템 (1분마다 재생 능력치만큼 HP 회복)
        if not self.is_dead:
            self.regeneration_timer += time_delta
            if self.regeneration_timer >= 60.0:  # 1분(60초)마다
                self.regeneration_timer = 0
                # 총 재생 능력치 계산 (장비 효과 포함)
                total_regeneration = int(self.total_regeneration)
                
                # HP 회복 (최대 HP 넘지 않도록)
                if total_regeneration > 0:
                    old_hp = self.player_hp
                    self.player_hp = min(self.player_max_hp, self.player_hp + total_regeneration)
                    healed = self.player_hp - old_hp
                    if healed > 0:
                        self.add_notification(f'회복: +{healed} HP', 2.0, (255, 100, 100))
                        self.update_top_info()
        
        # 시스템 로그 매니저 업데이트
        if hasattr(self, 'system_log_manager'):
            self.system_log_manager.update(time_delta)
        
        # 자동 사냥 업데이트 (레벨 1부터 작동, 중독/빙결 상태에 영향)
        if self.auto_hunt_enabled and not self.is_dead:
            self.auto_hunt_timer += time_delta
            # 기본 1.1초 + slow/freeze 디버프 영향
            slow_percent = self.player_debuffs.get('slow', 0) + self.player_debuffs.get('freeze', 0)
            auto_hunt_interval = 1.1 * (1 + slow_percent / 100)
            if self.auto_hunt_timer >= auto_hunt_interval:
                self.click_scarecrow()
                self.auto_hunt_timer = 0
                self.auto_hunt_count += 1
                # 10회마다 1분 저장 (자동 저장)
                if self.auto_hunt_count >= 10:
                    self.save_all_data()
                    self.auto_hunt_count = 0
        
        # 용병 업데이트 (각 용병의 공격 타이머 관리)
        if self.mercenaries and not self.is_dead:
            grades_data = self.get_mercenary_grades()
            for merc in self.mercenaries:
                # 각 용병에 attack_timer가 없으면 초기화
                if 'attack_timer' not in merc:
                    merc['attack_timer'] = 0.0
                
                merc['attack_timer'] += time_delta
                attack_cooldown = grades_data[merc['grade']]['attack_speed']
                if merc['attack_timer'] >= attack_cooldown:
                    self.mercenary_attack_single(merc)
                    merc['attack_timer'] = 0
        
        # 사망 상태 업데이트
        if self.is_dead:
            self.death_timer += time_delta
        
        # 클릭 애니메이션 타이머 업데이트
        if self.click_animation_timer > 0:
            self.click_animation_timer -= 1
        
        # 용병 공격 애니메이션 업데이트
        
        # 데미지 텍스트 업데이트 (메모리 누수 방지)
        for damage_text in self.damage_texts[:]:
            damage_text[3] -= 1  # 투명도 감소
            damage_text[2] -= 1  # Y 위치 이동 (위로 이동 효과)
            if damage_text[3] <= 0:
                self.damage_texts.remove(damage_text)
            # 투명도 0이 되면 is_critical=False 추가
            if len(damage_text) == 4:
                damage_text.append(False)
        
        # 데미지 텍스트 최대 개수 제한 (100개)
        if len(self.damage_texts) > 100:
            self.damage_texts = self.damage_texts[-100:]
        
        # 활동 시간 업데이트 (30초마다)
        if not hasattr(self, 'activity_update_timer'):
            self.activity_update_timer = 0
        self.activity_update_timer += time_delta
        if self.activity_update_timer >= 30.0:
            self.db.update_user_activity(self.user['id'])
            self.activity_update_timer = 0
        
        # 온라인 인원 수 감소 타이머 업데이트
        if hasattr(self, 'online_count_timer'):
            self.online_count_timer -= time_delta
        
        # 채팅 새로고침 타이머 (3초마다 DB에서 새 채팅 불러오기)
        if not hasattr(self, 'chat_refresh_timer'):
            self.chat_refresh_timer = 0
        self.chat_refresh_timer += time_delta
        if self.chat_refresh_timer >= 3.0:
            self.chat_system.refresh_chat_messages()
            self.chat_refresh_timer = 0
        
        # 자동 저장 타이머 (1분마다)
        self.auto_save_timer -= time_delta
        if self.auto_save_timer <= 0:
            self.save_all_data()
            self.auto_save_timer = 60.0  # 1분 간격
        
        # 메모리 정리 타이머 (10분마다)
        if not hasattr(self, 'memory_cleanup_timer'):
            self.memory_cleanup_timer = 600.0  # 10분
        self.memory_cleanup_timer -= time_delta
        if self.memory_cleanup_timer <= 0:
            # 리스트 크기만 제한 (완전 초기화는 하지 않음)
            if len(self.floating_messages) > 30:
                self.floating_messages = self.floating_messages[-30:]
            if len(self.damage_texts) > 50:
                self.damage_texts = self.damage_texts[-50:]
            if len(self.notifications) > 10:
                self.notifications = self.notifications[-10:]
            if len(self.critical_effects) > 30:
                self.critical_effects = self.critical_effects[-30:]
            if len(self.click_timestamps) > 30:
                self.click_timestamps = self.click_timestamps[-30:]
            
            self.memory_cleanup_timer = 600.0  # 10분마다
            print("메모리 정리 완료 (자동)")
            # 저장 메시지 추가
            self.floating_messages.append(('저장 완료!', self.width // 2 - 50, 115, 3.0, (100, 255, 100)))
            print("저장 완료되었습니다.")
        
        # 업데이트 확인 타이머 (5분마다)
        self.update_check_timer -= time_delta
        if self.update_check_timer <= 0:
            self.check_for_game_updates()
            self.update_check_timer = 300.0  # 5분 간격
        
        # 업데이트 타이머
        if self.force_update_required and self.new_update_detected:
            self.update_countdown -= time_delta
            if self.update_countdown <= 0:
                # 업데이트 종료
                print("업데이트가 필요하여 게임을 종료합니다.")
                pygame.quit()
                sys.exit()
        
        # 마지막 저장 메시지 타이머 업데이트
        if self.last_save_message_timer > 0:
            self.last_save_message_timer -= time_delta
        
        # 퀘스트 초기화 확인 (5분마다)
        if not hasattr(self, 'last_quest_reset_check'):
            self.last_quest_reset_check = 0
        self.last_quest_reset_check += time_delta
        if self.last_quest_reset_check >= 300.0:  # 5분
            self.db.reset_daily_quests()
            self.last_quest_reset_check = 0
        

    
    def draw(self, screen):
        """화면 그리기"""
        # Phase 2: UIRenderer 사용
        # 배경 그리기
        self.ui_renderer.draw_background(screen)
        
        # 상단 메뉴바 그리기
        if not self.in_dungeon:
            self.ui_renderer.draw_menu_bar(screen)
        
        # 유물 상태 및 던전 종료 버튼 그리기
        if self.in_dungeon:
            exit_button = pygame.Rect(self.width - 150, 10, 130, 40)
            pygame.draw.rect(screen, (180, 50, 50), exit_button, border_radius=8)
            pygame.draw.rect(screen, (255, 100, 100), exit_button, 2, border_radius=8)
            exit_text = self.korean_font_small.render('던전 종료', True, (255, 255, 255))
            exit_text_rect = exit_text.get_rect(center=exit_button.center)
            screen.blit(exit_text, exit_text_rect)
            self.dungeon_exit_button = exit_button
            
            # 던전 몬스터 정보 그리기
            if self.dungeon_monster_name:
                monster_info_rect = pygame.Rect(10, 10, 400, 50)
                pygame.draw.rect(screen, (40, 40, 60, 200), monster_info_rect, border_radius=8)
                pygame.draw.rect(screen, (100, 150, 200), monster_info_rect, 2, border_radius=8)
                
                monster_name_text = self.korean_font.render(f'{self.dungeon_monster_name} Lv.{self.dungeon_monster_level}', True, (255, 200, 50))
                screen.blit(monster_name_text, (20, 15))
                
                # HP 바 그리기
                hp_bar_width = 350
                hp_bar_height = 15
                hp_bar_x = 20
                hp_bar_y = 40
                hp_bar_bg = pygame.Rect(hp_bar_x, hp_bar_y, hp_bar_width, hp_bar_height)
                pygame.draw.rect(screen, (60, 20, 20), hp_bar_bg, border_radius=5)
                
                hp_pct = self.dungeon_monster_hp / self.dungeon_monster_max_hp if self.dungeon_monster_max_hp > 0 else 0
                hp_bar_fill = pygame.Rect(hp_bar_x, hp_bar_y, int(hp_bar_width * hp_pct), hp_bar_height)
                pygame.draw.rect(screen, (200, 50, 50), hp_bar_fill, border_radius=5)
                pygame.draw.rect(screen, (150, 150, 150), hp_bar_bg, 2, border_radius=5)
                
                hp_text = self.korean_font_tiny.render(f'{self.dungeon_monster_hp:,} / {self.dungeon_monster_max_hp:,}', True, (255, 255, 255))
                screen.blit(hp_text, (hp_bar_x + hp_bar_width // 2 - hp_text.get_width() // 2, hp_bar_y + 1))
        
        # Phase 2: UIRenderer 사용
        # 상단 정보 바 및 HP/MP 게이지 그리기
        self.ui_renderer.draw_top_info_bar(screen)
        self.ui_renderer.draw_hp_mp_gauges(screen)
        
        # 떠다니는 메시지
        self.ui_renderer.draw_floating_messages(screen)
        
        # 화면 흔들기 효과
        shake_offset_x = 0
        shake_offset_y = 0
        if self.screen_shake_intensity > 0:
            shake_offset_x = random.randint(-int(self.screen_shake_intensity), int(self.screen_shake_intensity))
            shake_offset_y = random.randint(-int(self.screen_shake_intensity), int(self.screen_shake_intensity))
        
        # 허수아비 그리기 (특수능력 3D 효과)
        color = (200, 100, 50) if self.click_animation_timer > 0 else (150, 100, 50)
        if self.is_special_scarecrow:
            color = (255, 215, 0) if self.click_animation_timer > 0 else (200, 170, 0)
        
        # 허수아비 깜빡임 (0.5초 켜짐, 0.5초 꺼짐)
        scarecrow_visible = True
        show_taunt = False
        if self.player_debuffs.get('taunt', 0) > 0:
            flicker_cycle = self.taunt_flicker_timer % (self.player_debuffs['taunt'] * 2)
            if flicker_cycle >= self.player_debuffs['taunt']:
                scarecrow_visible = False
            else:
                show_taunt = True
        
        # 허수아비/던전 몬스터 이미지 및 기본 효과
        if scarecrow_visible:
            # 이미지 선택
            current_image = None
            if self.in_dungeon and self.dungeon_monster_image:
                current_image = self.dungeon_monster_image
            elif self.is_special_scarecrow:
                # 특수 능력에 따른 special_ability에 맞는 이미지 선택
                if hasattr(self, 'special_ability') and self.special_ability and self.special_ability in self.special_scarecrow_images:
                    current_image = self.special_scarecrow_images[self.special_ability]
                    if current_image is None:
                        current_image = self.scarecrow_special_image
                elif hasattr(self, 'current_special_image') and self.current_special_image:
                    current_image = self.current_special_image
                else:
                    current_image = self.scarecrow_special_image
            elif self.scarecrow_image:
                current_image = self.scarecrow_image
            
            if current_image:
                # 허수아비 이미지 캐시 처리 (크기 조정 및 회전) - 성능 최적화
                # 크기/회전 변경이 있을 때만 이미지 재생성
                if (self.scarecrow_scaled_cache is None or 
                    abs(self.scarecrow_cache_scale - self.click_scale) > 0.001 or 
                    abs(self.scarecrow_cache_rotation - self.click_rotation) > 0.1):
                    scaled_width = int(current_image.get_width() * self.click_scale)
                    scaled_height = int(current_image.get_height() * self.click_scale)
                    scaled_image = pygame.transform.scale(current_image, (scaled_width, scaled_height))
                    
                    # 회전 각도
                    if self.click_rotation != 0:
                        scaled_image = pygame.transform.rotate(scaled_image, self.click_rotation)
                    
                    # 이미지 캐시 업데이트
                    self.scarecrow_scaled_cache = scaled_image
                    self.scarecrow_cache_scale = self.click_scale
                    self.scarecrow_cache_rotation = self.click_rotation
                else:
                    # 이미지 재사용
                    scaled_image = self.scarecrow_scaled_cache
                
                # 화면 흔들림 강도
                image_rect = scaled_image.get_rect(center=(self.scarecrow_rect.centerx + shake_offset_x, 
                                                           self.scarecrow_rect.centery + shake_offset_y))
                screen.blit(scaled_image, image_rect)
                
                # 허수아비 타격 애니메이션 그리기 (충격파 효과 중심 좌표 기준 1프레임)
                if len(self.active_hit_animations) > 0:
                    anim = self.active_hit_animations[0]
                    frame_index = int(anim[2])
                    frames = anim[4]  # 프레임 배열
                    if frame_index < len(frames):
                        frame = frames[frame_index]
                        # 좌표 타입에 따라 렌더링 방식 선택
                        coord_type = anim[6] if len(anim) > 6 else 'center'  # 기본값은 center (하위 호환성)
                        if coord_type == 'topleft':
                            # topleft 좌표 (스킬 이펙트)
                            screen.blit(frame, (int(anim[0]), int(anim[1])))
                        else:
                            # center 좌표 (일반 타격, 용병 스킬)
                            frame_rect = frame.get_rect(center=(int(anim[0]), int(anim[1])))
                            screen.blit(frame, frame_rect)
                
                # 허수아비 타격 효과 그리기 (DB 기반 타격 효과가 있을 경우)
                
                # 허수아비 빛 효과 그리기 (특수능력에 따른 효과)
                
                # 허수아비 클릭 애니메이션 그리기 (광원 효과)
                # elif self.click_animation_timer > 0:
        
        # 허수아비 조롱 메시지 그리기 (떠다니는 메시지)
        if show_taunt and self.current_taunt:
            taunt_font = self.korean_font_small  # 작은 글꼴 사용
            taunt_surface = taunt_font.render(self.current_taunt, True, (255, 100, 100))
            taunt_rect = taunt_surface.get_rect(center=(self.scarecrow_rect.centerx, self.scarecrow_rect.top - 30))
            # 말풍선 그리기
            bubble_rect = pygame.Rect(taunt_rect.x - 10, taunt_rect.y - 5, taunt_rect.width + 20, taunt_rect.height + 10)
            pygame.draw.rect(screen, (255, 255, 255), bubble_rect, border_radius=10)
            pygame.draw.rect(screen, (255, 100, 100), bubble_rect, 2, border_radius=10)
            screen.blit(taunt_surface, taunt_rect)
        
        # 자동 클릭 차단 메시지 그리기 (화면 중앙)
        if self.auto_click_blocked:
            elapsed = time.time() - self.block_start_time
            remaining = int(self.block_duration - elapsed)
            
            # 경고 박스
            warning_width = 500
            warning_height = 150
            warning_x = (self.width - warning_width) // 2
            warning_y = (self.height - warning_height) // 2 - 100
            warning_rect = pygame.Rect(warning_x, warning_y, warning_width, warning_height)
            
            # 그라데이션 (세로 방향)
            for i in range(warning_height):
                alpha = int(200 + 55 * (i / warning_height))
                color = (min(255, alpha), 40, 40)
                pygame.draw.line(screen, color, (warning_x, warning_y + i), (warning_x + warning_width, warning_y + i))
            
            pygame.draw.rect(screen, (255, 100, 100), warning_rect, 4, border_radius=15)
            
            # 아이콘 그리기 (화면 중앙)
            icon_font = self.korean_font_large
            icon_text = icon_font.render('', True, (255, 255, 255))
            icon_rect = icon_text.get_rect(center=(warning_x + warning_width // 2, warning_y + 40))
            screen.blit(icon_text, icon_rect)
            
            # 제목 및 메시지 그리기 (화면 중앙)
            title_font = self.korean_font_large
            msg_font = self.korean_font_small
            
            title = title_font.render('자동 클릭 차단', True, (255, 255, 255))
            title_rect = title.get_rect(center=(warning_x + warning_width // 2, warning_y + 85))
            screen.blit(title, title_rect)
            
            msg = msg_font.render(f'자동 클릭 차단 중 - {remaining}초 남음', True, (255, 255, 200))
            msg_rect = msg.get_rect(center=(warning_x + warning_width // 2, warning_y + 115))
            screen.blit(msg, msg_rect)
        
        # 허수아비 이름 그리기 (이미지 위) - 특수능력 아이콘 포함 (특수능력 활성화)
        font_large = self.korean_font_large
        font_medium = self.korean_font_medium
        font_small = self.korean_font_small
        
        # 정보 텍스트 시작 위치 (이미지 아래)
        info_y = self.scarecrow_rect.bottom + 15
        info_x = self.scarecrow_rect.centerx
        
        # 1. 허수아비 이름 (특수능력 허수아비인 경우 접두어 포함)
        if self.is_special_scarecrow and self.scarecrow_prefix:
            scarecrow_name = f'{self.scarecrow_prefix} 허수아비 Lv.{self.scarecrow_level}'
            name_color = (255, 100, 100)  # (특수능력)
        else:
            scarecrow_name = f'허수아비 Lv.{self.scarecrow_level}'
            name_color = (255, 255, 200)
        
        # 특수 능력 아이콘 추가 (레벨 200 이상 및 속성 존재 시)
        if self.scarecrow_level >= 200 and self.scarecrow_element:
            element_icons = {
                'fire': '화염',
                'ice': '냉기',
                'nature': '자연',
                'lightning': '번개',
                'dark': '암흑',
                'holy': '신성'
            }
            element_colors = {
                'fire': (255, 80, 50),      # 빨강/주황
                'ice': (100, 200, 255),     # 밝은 파랑
                'nature': (100, 255, 100),  # 초록
                'lightning': (255, 255, 100), # 노랑
                'dark': (150, 100, 200),    # 보라
                'holy': (255, 230, 150)     # 금색
            }
            element_icon = element_icons.get(self.scarecrow_element, '')
            element_color = element_colors.get(self.scarecrow_element, (255, 255, 200))
            scarecrow_name = f'{element_icon} {scarecrow_name}'
            name_color = element_color  # 속성 색상으로 변경
        
        level_text = font_large.render(scarecrow_name, True, name_color)
        level_shadow = font_large.render(scarecrow_name, True, (0, 0, 0))
        level_rect = level_text.get_rect(center=(info_x, info_y))
        screen.blit(level_shadow, (level_rect.x + 2, level_rect.y + 2))
        screen.blit(level_text, level_rect)
        info_y += 30
        
        # 2. 
        if self.is_special_scarecrow:
            ability_names = {
                'evasion': f'공격시 도벽 2배만큼 골드획득',
                'escape': f'도둑 {self.special_value}%',
                'reflect': f'반사 {self.special_value}%',
                'fear': f'공포 {self.special_value}%',
                'blind': f'빛 {self.special_value}%',
                'curse': f'처치시 -{self.special_value}% HP',
                'freeze': f'자동 사냥 쿨타임 +{self.special_value}% 증가',
                'poison': f'중독 -{self.special_value}% MP',
                'darkness': f'암흑 {self.special_value}%',
                'chaos': f'혼돈',
                'blackout': f'허수아비 체력바를 숨김'
            }
            ability_text = font_small.render(ability_names.get(self.special_ability, ''), True, (255, 215, 0))
            ability_shadow = font_small.render(ability_names.get(self.special_ability, ''), True, (0, 0, 0))
            ability_rect = ability_text.get_rect(center=(info_x, info_y))
            screen.blit(ability_shadow, (ability_rect.x + 1, ability_rect.y + 1))
            screen.blit(ability_text, ability_rect)
            info_y += 25
        
        # 3. HP 바 그리기
        hp_bar_width = 200
        hp_bar_height = 25
        hp_bar_x = info_x - hp_bar_width // 2
        hp_bar_y = info_y
        
        # 암전 상태 확인 (is_special_scarecrow와 special_ability 확인)
        is_blackout_active = (self.player_debuffs.get('blackout', 0) > 0 or 
                             (self.is_special_scarecrow and hasattr(self, 'special_ability') and self.special_ability == 'blackout'))
        
        if is_blackout_active:
            # 암전 상태일 때 경고 텍스트 표시
            blackout_rect = pygame.Rect(hp_bar_x - 10, hp_bar_y - 5, hp_bar_width + 20, hp_bar_height + 10)
            pygame.draw.rect(screen, (0, 0, 0), blackout_rect, border_radius=5)
            pygame.draw.rect(screen, (150, 50, 50), blackout_rect, 2, border_radius=5)
            
            # 암전 경고 텍스트
            warning_text = font_small.render('체력 숨겨짐', True, (255, 100, 100))
            warning_rect = warning_text.get_rect(center=(info_x, hp_bar_y + hp_bar_height // 2))
            screen.blit(warning_text, warning_rect)
        else:
            # HP 바 그리기
            hp_bg_rect = pygame.Rect(hp_bar_x, hp_bar_y, hp_bar_width, hp_bar_height)
            pygame.draw.rect(screen, (40, 40, 40), hp_bg_rect, border_radius=5)
            pygame.draw.rect(screen, (100, 100, 100), hp_bg_rect, 2, border_radius=5)
            
            # HP 비율 (현재 체력 / 최대 체력)
            hp_ratio = self.scarecrow_hp / self.scarecrow_max_hp
            hp_fill_width = int((hp_bar_width - 4) * hp_ratio)
            if hp_fill_width > 0:
                hp_fill_rect = pygame.Rect(hp_bar_x + 2, hp_bar_y + 2, hp_fill_width, hp_bar_height - 4)
                # HP 채우기 (비율에 따라 색상 변경)
                if hp_ratio > 0.6:
                    hp_color = (100, 255, 100)  # 녹색
                elif hp_ratio > 0.3:
                    hp_color = (255, 255, 100)  # 노란색
                else:
                    hp_color = (255, 100, 100)  # 빨간색
                pygame.draw.rect(screen, hp_color, hp_fill_rect, border_radius=3)
            
            # HP 텍스트 (K, M, B 단위)
            hp_current = self.format_number(self.scarecrow_hp)
            hp_max = self.format_number(self.scarecrow_max_hp)
            hp_text = font_small.render(f'HP: {hp_current}/{hp_max}', True, (255, 255, 255))
            hp_text_rect = hp_text.get_rect(center=(info_x, hp_bar_y + hp_bar_height // 2))
            hp_shadow = font_small.render(f'HP: {hp_current}/{hp_max}', True, (0, 0, 0))
            screen.blit(hp_shadow, (hp_text_rect.x + 1, hp_text_rect.y + 1))
            screen.blit(hp_text, hp_text_rect)
        
        # HP 바 아래 위치 조정 (위치 조정 필요)
        info_y += hp_bar_height + 10
        
        # 3-1. SP 바 그리기 (레벨 300 이상)
        if self.scarecrow_level >= 300:
            sp_bar_width = 200
            sp_bar_height = 20
            sp_bar_x = info_x - sp_bar_width // 2
            sp_bar_y = info_y
            
            # SP 바 배경
            sp_bg_rect = pygame.Rect(sp_bar_x, sp_bar_y, sp_bar_width, sp_bar_height)
            pygame.draw.rect(screen, (40, 40, 40), sp_bg_rect, border_radius=5)
            pygame.draw.rect(screen, (100, 100, 100), sp_bg_rect, 2, border_radius=5)
            
            # SP 비율
            sp_ratio = self.scarecrow_sp / self.scarecrow_max_sp if self.scarecrow_max_sp > 0 else 0
            sp_fill_width = int((sp_bar_width - 4) * sp_ratio)
            if sp_fill_width > 0:
                sp_fill_rect = pygame.Rect(sp_bar_x + 2, sp_bar_y + 2, sp_fill_width, sp_bar_height - 4)
                pygame.draw.rect(screen, (255, 200, 100), sp_fill_rect, border_radius=3)  # 주황색
            
            # SP 텍스트
            sp_text = font_small.render(f'SP: {int(self.scarecrow_sp)}/{int(self.scarecrow_max_sp)}', True, (255, 255, 255))
            sp_text_rect = sp_text.get_rect(center=(info_x, sp_bar_y + sp_bar_height // 2))
            sp_shadow = font_small.render(f'SP: {int(self.scarecrow_sp)}/{int(self.scarecrow_max_sp)}', True, (0, 0, 0))
            screen.blit(sp_shadow, (sp_text_rect.x + 1, sp_text_rect.y + 1))
            screen.blit(sp_text, sp_text_rect)
            
            info_y += sp_bar_height + 10
        
        # 4. 허수아비 능력치 표 (레벨 300+ 또는 방어력 있을 때)
        stats_to_show = []
        
        if self.scarecrow_defense > 0:
            stats_to_show.append(('방어력', self.scarecrow_defense, (150, 200, 255)))
        
        if self.scarecrow_level >= 300:
            if self.scarecrow_attack > 0:
                stats_to_show.append(('공격력', self.scarecrow_attack, (255, 150, 150)))
            if self.scarecrow_critical > 0:
                stats_to_show.append(('치명타', f'{self.scarecrow_critical:.1f}%', (255, 200, 100)))
            if self.scarecrow_evasion > 0:
                stats_to_show.append(('회피', f'{self.scarecrow_evasion:.1f}%', (150, 255, 150)))
        
        # 속성 저항 추가 (레벨 200 이상)
        if self.scarecrow_level >= 200 and self.scarecrow_element and self.scarecrow_element in self.scarecrow_resistances:
            resistance_value = self.scarecrow_resistances[self.scarecrow_element]
            if resistance_value > 0:
                element_colors = {
                    'fire': (255, 80, 50),
                    'ice': (100, 200, 255),
                    'nature': (100, 255, 100),
                    'lightning': (255, 255, 100),
                    'dark': (150, 100, 200),
                    'holy': (255, 230, 150)
                }
                element_icons = {
                    'fire': '화염',
                    'ice': '냉기',
                    'nature': '자연',
                    'lightning': '번개',
                    'dark': '암흑',
                    'holy': '신성'
                }
                resist_color = element_colors.get(self.scarecrow_element, (200, 200, 200))
                element_name = element_icons.get(self.scarecrow_element, '')
                stats_to_show.append((f'{element_name} 저항', f'{resistance_value}%', resist_color))
        
        if stats_to_show:
            # 표 배경
            table_width = 220
            row_height = 22
            table_height = len(stats_to_show) * row_height + 10
            table_x = info_x - table_width // 2
            table_y = info_y
            
            # 반투명 배경
            table_bg = pygame.Surface((table_width, table_height), pygame.SRCALPHA)
            table_bg.fill((30, 35, 45, 200))
            screen.blit(table_bg, (table_x, table_y))
            
            # 테두리
            pygame.draw.rect(screen, (80, 90, 110), pygame.Rect(table_x, table_y, table_width, table_height), 2, border_radius=5)
            
            # 각 능력치 행 그리기
            for idx, (stat_name, stat_value, stat_color) in enumerate(stats_to_show):
                row_y = table_y + 5 + (idx * row_height)
                
                # 이름 (왼쪽 정렬)
                name_text = font_small.render(stat_name, True, (200, 200, 200))
                name_shadow = font_small.render(stat_name, True, (0, 0, 0))
                screen.blit(name_shadow, (table_x + 11, row_y + 1))
                screen.blit(name_text, (table_x + 10, row_y))
                
                # 값 (오른쪽 정렬)
                value_text = font_small.render(str(stat_value), True, stat_color)
                value_shadow = font_small.render(str(stat_value), True, (0, 0, 0))
                value_x = table_x + table_width - value_text.get_width() - 10
                screen.blit(value_shadow, (value_x + 1, row_y + 1))
                screen.blit(value_text, (value_x, row_y))
            
            info_y += table_height + 10
        
        # 피해 텍스트 표시 - 데미지 효과
        damage_font = self.korean_font_large
        for damage_text in self.damage_texts:
            # 분할: 4개 또는 5개 요소 추출
            if len(damage_text) >= 5:
                damage_value, x, y, timer, is_critical = damage_text[:5]
            else:
                damage_value, x, y, timer = damage_text[:4]
                is_critical = False
            
            # 데미지 효과 (투명도 계산)
            alpha = int((timer / 60) * 255)
            
            # 치명타 여부에 따른 색상 설정
            if is_critical:
                damage_color = (255, 50, 50)  # 빨간색
                damage_display = f'CRITICAL! -{damage_value}'
            else:
                damage_color = (255, 255, 100)  # 노란색
                damage_display = f'-{damage_value}'
            
            # 그림자
            shadow_text = damage_font.render(damage_display, True, (0, 0, 0))
            shadow_surf = pygame.Surface(shadow_text.get_size(), pygame.SRCALPHA)
            shadow_surf.blit(shadow_text, (0, 0))
            shadow_surf.set_alpha(alpha)
            screen.blit(shadow_surf, (x + 2, y + 2))
            
            # 데미지 텍스트
            text = damage_font.render(damage_display, True, damage_color)
            text_surf = pygame.Surface(text.get_size(), pygame.SRCALPHA)
            text_surf.blit(text, (0, 0))
            text_surf.set_alpha(alpha)
            screen.blit(text_surf, (x, y))
        
        # UI 표시
        if self.manager:
            self.manager.draw_ui(screen)
        
        # 스킬 버프 패널 표시 (버프 아이콘 표시)
        self.draw_skill_buff_panel(screen)
        
        # 메뉴 표시 (키보드 입력으로 종료)
        menu_x = self.width - 500  # 메뉴 버튼 위치
        button_y = 300
        # 알림 텍스트 표시 위치 조정
        notification_y = 120  # 알림 텍스트 시작 위치 (100px + 20px 간격)
        
        for i, (text, timer, color) in enumerate(self.notifications):
            # 알림 효과 (투명도 계산)
            alpha = min(255, int(255 * (timer / 3.0)))
            
            # 알림 배경 (크기 계산)
            notif_width = len(text) * 12 + 40
            notif_height = 35
            notif_x = self.width // 2 - notif_width // 2
            notif_bg = pygame.Rect(notif_x, notification_y + i * 40, notif_width, notif_height)
            
            # 색상 변환 (값 검증)
            try:
                if isinstance(color, (list, tuple)) and len(color) >= 3:
                    color_rgb = (max(0, min(255, int(color[0]))), 
                                max(0, min(255, int(color[1]))), 
                                max(0, min(255, int(color[2]))))
                else:
                    color_rgb = (255, 255, 255)
            except (ValueError, TypeError):
                color_rgb = (255, 255, 255)
            
            # 알림 배경 그리기
            bg_surface = pygame.Surface((notif_width, notif_height), pygame.SRCALPHA)
            bg_color = (color_rgb[0], color_rgb[1], color_rgb[2], max(0, min(255, int(alpha * 0.3))))
            pygame.draw.rect(bg_surface, bg_color, bg_surface.get_rect(), border_radius=8)
            screen.blit(bg_surface, (notif_x, notification_y + i * 40))
            
            # 알림 테두리
            border_surface = pygame.Surface((notif_width, notif_height), pygame.SRCALPHA)
            border_color = (color_rgb[0], color_rgb[1], color_rgb[2], max(0, min(255, int(alpha))))
            pygame.draw.rect(border_surface, border_color, border_surface.get_rect(), width=2, border_radius=8)
            screen.blit(border_surface, (notif_x, notification_y + i * 40))
            
            # 알림 텍스트
            notif_text = self.korean_font_small.render(text, True, color_rgb)
            notif_text.set_alpha(max(0, min(255, int(alpha))))
            text_rect = notif_text.get_rect(center=(self.width // 2, notification_y + i * 40 + notif_height // 2))
            screen.blit(notif_text, text_rect)
        
        # 자동 클릭 차단 경고 표시
        if self.auto_click_blocked:
            current_time = time.time()
            elapsed = current_time - self.block_start_time
            remaining = int(self.block_duration - elapsed)
            
            # 경고창 크기 및 위치
            warning_width = 400
            warning_height = 100
            warning_x = self.width // 2 - warning_width // 2
            warning_y = self.height // 2 - 150
            
            warning_surface = pygame.Surface((warning_width, warning_height), pygame.SRCALPHA)
            pygame.draw.rect(warning_surface, (50, 0, 0, 200), warning_surface.get_rect(), border_radius=15)
            pygame.draw.rect(warning_surface, (255, 0, 0, 255), warning_surface.get_rect(), 3, border_radius=15)
            screen.blit(warning_surface, (warning_x, warning_y))
            
            # 경고 아이콘 및 텍스트
            title = self.korean_font_large.render('자동 클릭 차단', True, (255, 50, 50))
            title_rect = title.get_rect(center=(self.width // 2, warning_y + 25))
            screen.blit(title, title_rect)
            
            msg = self.korean_font_medium.render(f'남은 시간: {remaining // 60}분 {remaining % 60}초', True, (255, 150, 150))
            msg_rect = msg.get_rect(center=(self.width // 2, warning_y + 55))
            screen.blit(msg, msg_rect)
            
            info = self.korean_font_small.render('자동 클릭이 차단되었습니다', True, (255, 200, 200))
            info_rect = info.get_rect(center=(self.width // 2, warning_y + 80))
            screen.blit(info, info_rect)
        
        # 장비 창 표시 위치
        equipment_x = self.width - 280
        equipment_y = 90
        equipment_width = 270
        equipment_height = 560
        
        # 장비 창 영역 (배경 + 테두리)
        equip_rect = pygame.Rect(equipment_x, equipment_y, equipment_width, equipment_height)
        
        # 그림자
        shadow_rect = equip_rect.copy()
        shadow_rect.x += 3
        shadow_rect.y += 3
        pygame.draw.rect(screen, (20, 20, 30), shadow_rect, border_radius=10)
        
        # 장비 창 (배경 그라데이션)
        self.draw_gradient_rect(screen, equip_rect, (45, 50, 70), (30, 35, 55), border_radius=10)
        pygame.draw.rect(screen, (100, 150, 200), equip_rect, 2, border_radius=10)
        
        # 장비 창 제목 (배경 그라데이션) - 중앙 정렬 텍스트
        title_bg = pygame.Rect(equipment_x + 10, equipment_y + 8, equipment_width - 20, 30)
        self.draw_gradient_rect(screen, title_bg, (80, 120, 180), (60, 100, 160), border_radius=5)
        
        equip_title = self.korean_font_medium.render('장비창', True, (255, 255, 200))
        title_rect = equip_title.get_rect(center=(equipment_x + equipment_width // 2, equipment_y + 23))
        screen.blit(equip_title, title_rect)
        
        # 장비 슬롯 위치 계산 (마우스 위치 포함)
        y_offset = equipment_y + 45
        mouse_pos = pygame.mouse.get_pos()
        self.equipment_slot_rects = {}
        
        # equipment_slots 슬롯 이름 표시
        for slot_key in ['helmet', 'shoulder', 'chest', 'belt', 'pants', 'gloves', 'boots',
                         'ring1', 'ring2', 'accessory1', 'accessory2', 'main_weapon', 'sub_weapon']:
                slot_name = self.equipment_slots[slot_key]
                
                # 장비 슬롯 영역 (배경 + 테두리)
                slot_rect = pygame.Rect(equipment_x + 8, y_offset, equipment_width - 16, 35)
                self.equipment_slot_rects[slot_key] = slot_rect
                
                # 장비 상태에 따른 배경 색상 및 호버 효과
                is_equipped = slot_key in self.equipped_items
                is_hovered = slot_rect.collidepoint(mouse_pos) and is_equipped
                
                if is_hovered:
                    self.draw_gradient_rect(screen, slot_rect, (70, 90, 130), (50, 70, 110), border_radius=5)
                    self.hovered_equipment_slot = slot_key
                elif is_equipped:
                    self.draw_gradient_rect(screen, slot_rect, (50, 60, 85), (40, 50, 70), border_radius=5)
                else:
                    self.draw_gradient_rect(screen, slot_rect, (40, 45, 60), (35, 40, 55), border_radius=5)
                    if self.hovered_equipment_slot == slot_key:
                        self.hovered_equipment_slot = None
                
                # 테두리 색상
                border_color = (120, 160, 200) if is_equipped else (70, 80, 100)
                pygame.draw.rect(screen, border_color, slot_rect, 1, border_radius=5)
                
                # 슬롯 이름 표시
                name_text = self.korean_font_small.render(f'{slot_name}:', True, (180, 200, 220))
                screen.blit(name_text, (equipment_x + 12, y_offset + 8))
                
                # 장비 아이템 이름 표시 ("없음" 표시 포함)
                if is_equipped:
                    item_name = self.equipped_items[slot_key]['item_name']
                    enhancement_level = self.equipped_items[slot_key].get('enhancement_level', 0)
                    rarity_color = self.equipped_items[slot_key].get('rarity_color', (255, 255, 255))
                    
                    # item_name과 강화 레벨을 결합하여 표시할 이름 생성
                    if enhancement_level > 0:
                        display_name = f"{item_name} (+{enhancement_level})"
                    else:
                        display_name = item_name
                    
                    # 그림자 텍스트
                    shadow_text = self.korean_font_small.render(display_name, True, (0, 0, 0))
                    screen.blit(shadow_text, (equipment_x + 91, y_offset + 9))
                    
                    item_text = self.korean_font_small.render(display_name, True, rarity_color)
                    screen.blit(item_text, (equipment_x + 90, y_offset + 8))
                else:
                    empty_text = self.korean_font_small.render('없음', True, (100, 110, 130))
                    screen.blit(empty_text, (equipment_x + 90, y_offset + 8))
                
                y_offset += 38
        
        # 마우스가 어떤 슬롯 위에 있는지 확인
        mouse_in_any_slot = any(rect.collidepoint(mouse_pos) for rect in self.equipment_slot_rects.values())
        if not mouse_in_any_slot:
            self.hovered_equipment_slot = None
        
        # 인벤토리 슬롯 영역 확인 (마우스 위치 포함)
        self.hovered_inventory_slot = None
        if hasattr(self, 'inventory_slot_rects'):
            # 리스트 형태 (인벤토리 UI)
            if isinstance(self.inventory_slot_rects, list):
                for item_id, slot_rect in self.inventory_slot_rects:
                    if slot_rect.collidepoint(mouse_pos):
                        self.hovered_inventory_slot = item_id
                        break
            # 딕셔너리 형태 (인벤토리 UI - 슬롯 위치 매핑)
            elif isinstance(self.inventory_slot_rects, dict):
                for item_id, slot_rect in self.inventory_slot_rects.items():
                    if slot_rect.collidepoint(mouse_pos):
                        self.hovered_inventory_slot = item_id
                        break
        
        # 능력치 창 표시 위치
        stats_box_y = equipment_y + equipment_height + 10
        stats_box_height = 250  # 5줄 정도 표시 가능
        stats_box_rect = pygame.Rect(equipment_x, stats_box_y, equipment_width, stats_box_height)
        
        # 그림자
        shadow_rect = stats_box_rect.copy()
        shadow_rect.x += 3
        shadow_rect.y += 3
        pygame.draw.rect(screen, (20, 20, 30), shadow_rect, border_radius=10)
        
        # 창 (배경 그라데이션)
        self.draw_gradient_rect(screen, stats_box_rect, (45, 50, 70), (30, 35, 55), border_radius=10)
        pygame.draw.rect(screen, (100, 150, 200), stats_box_rect, 2, border_radius=10)
        
        # 능력치 창 제목 - 배경 그라데이션
        title_bg = pygame.Rect(equipment_x + 10, stats_box_y + 8, equipment_width - 20, 28)
        self.draw_gradient_rect(screen, title_bg, (80, 120, 180), (60, 100, 160), border_radius=5)
        
        # 능력치 창 제목
        stats_title = self.korean_font_medium.render('능력치 합계', True, (255, 240, 200))
        title_rect = stats_title.get_rect(center=(equipment_x + equipment_width // 2, stats_box_y + 22))
        screen.blit(stats_title, title_rect)
        
        # 능력치 합계 계산
        total_strength = int(self.total_strength)
        total_thievery = int(self.total_thievery)
        total_experience = int(self.total_experience)
        total_regeneration = int(self.total_regeneration)
        total_luck = float(self.total_luck)
        total_credit = int(self.total_credit)
        total_critical = int(self.total_critical)
        total_greed = int(self.total_greed)
        total_penetration = float(self.total_penetration)
        
        # 저항력 합계 (정복자 포인트 반영)
        total_resistance = float(getattr(self, 'resistance', 0))
        
        # 능력치 표시
        # 2열로 나누어 표시하기 위해 위치 계산
        stat_y = stats_box_y + 48
        col_width = (equipment_width - 30) // 2
        left_x = equipment_x + 15
        right_x = equipment_x + 18 + col_width
        row_height = 24
        cell_padding = 8
        
        # 정복자 방어/회피
        total_defense = int(self.conqueror_defense)
        total_evasion = int(self.conqueror_evasion)
        
        # 능력치 설명 텍스트
        stat_descriptions = {
            'strength': '공격력',
            'thievery': '클릭시 골드 증가량',
            'experience': '처치시 골드 증가량',
            'regeneration': '분당 체력 회복량',
            'luck': '상자 확률 증가',
            'credit': '상점 할인 증가',
            'critical': '치명타 및 극대화',
            'greed': '폐기시 골드 환불량',
            'penetration': '방어력 관통',
            'resistance': '반사/속성 데미지 저항',
            'defense': '방어력',
            'evasion': '회피'
        }
        
        # 스탯 설명
        stat_pairs = [
            (('S', f'근력: {total_strength}', (255, 200, 200), total_strength, 'strength'),
             ('T', f'도벽: {total_thievery}', (200, 255, 200), total_thievery, 'thievery')),
            (('E', f'경험: {total_experience}', (200, 200, 255), total_experience, 'experience'),
             ('R', f'재생: {total_regeneration}', (255, 200, 255), total_regeneration, 'regeneration')),
            (('L', f'행운: {total_luck:.2f}%', (255, 255, 150), total_luck, 'luck'),
             ('C', f'신용: {total_credit}%', (200, 255, 255), total_credit, 'credit')),
            (('C', f'치명: {total_critical}%', (255, 150, 150), total_critical, 'critical'),
             ('G', f'인색: {total_greed}%', (255, 215, 100), total_greed, 'greed')),
            (('P', f'불굴: {total_penetration:.2f}%', (180, 180, 255), total_penetration, 'penetration'),
             ('R', f'저항: {total_resistance:.2f}%', (200, 150, 255), total_resistance, 'resistance')),
            (('D', f'방어: {self.format_number(total_defense)}', (220, 220, 150), total_defense, 'defense'),
             ('E', f'회피: {self.format_number(total_evasion)}', (150, 220, 220), total_evasion, 'evasion'))
        ]
        
        # 스탯 표시
        if not hasattr(self, 'stat_summary_rects'):
            self.stat_summary_rects = {}
        self.stat_summary_rects.clear()
        
        for left_stat, right_stat in stat_pairs:
            # 왼쪽 셀 그리기 (배경)
            cell_rect_l = pygame.Rect(left_x - 5, stat_y - 2, col_width - 5, row_height)
            pygame.draw.rect(screen, (35, 40, 55), cell_rect_l, border_radius=5)
            pygame.draw.rect(screen, (60, 70, 90), cell_rect_l, 1, border_radius=5)
            
            # 왼쪽 텍스트
            emoji_l, text_l, color_l, value_l, stat_key_l = left_stat
            stat_text_l = self.korean_font_small.render(f'{emoji_l} {text_l}', True, color_l)
            screen.blit(stat_text_l, (left_x, stat_y + 3))
            
            # 스탯 설명 영역 저장
            self.stat_summary_rects[stat_key_l] = (cell_rect_l, stat_descriptions[stat_key_l])
            
            # 오른쪽 텍스트가 있는 경우 처리
            if right_stat:
                # 오른쪽 셀 그리기 (배경)
                cell_rect_r = pygame.Rect(right_x - 5, stat_y - 2, col_width - 5, row_height)
                pygame.draw.rect(screen, (35, 40, 55), cell_rect_r, border_radius=5)
                pygame.draw.rect(screen, (60, 70, 90), cell_rect_r, 1, border_radius=5)
                
                # 오른쪽 텍스트
                emoji_r, text_r, color_r, value_r, stat_key_r = right_stat
                stat_text_r = self.korean_font_small.render(f'{emoji_r} {text_r}', True, color_r)
                screen.blit(stat_text_r, (right_x, stat_y + 3))
                
                # 스탯 설명 영역 저장
                self.stat_summary_rects[stat_key_r] = (cell_rect_r, stat_descriptions[stat_key_r])
        
            stat_y += row_height + 4
        
        # 자동 사냥 버튼 (능력치 박스 바로 아래 위치)
        auto_hunt_y = stats_box_y + stats_box_height + 10
        auto_hunt_rect = pygame.Rect(equipment_x, auto_hunt_y, equipment_width, 50)
        self.auto_hunt_button_rect = auto_hunt_rect
        
        # 그림자
        shadow_auto = auto_hunt_rect.copy()
        shadow_auto.x += 3
        shadow_auto.y += 3
        pygame.draw.rect(screen, (20, 20, 30), shadow_auto, border_radius=8)
        
        # 레벨 1000 초과 체크
        can_auto_hunt = self.player_level >= 1000
        
        # 버튼 색상 (레벨에 따라 활성화/비활성화)
        if can_auto_hunt:
            button_color = (100, 200, 100)
            border_color = (150, 255, 150)
            status_text = "ON"
        else:
            button_color = (80, 80, 80)
            border_color = (120, 120, 120)
            status_text = "잠김"
        
        # 버튼 전체
        self.draw_gradient_rect(screen, auto_hunt_rect, button_color, 
                                (button_color[0] - 20, button_color[1] - 20, button_color[2] - 20), border_radius=8)
        pygame.draw.rect(screen, border_color, auto_hunt_rect, 2, border_radius=8)
        
        # 자동 사냥 간격 표시
        if can_auto_hunt:
            slow_percent = self.player_debuffs.get('slow', 0) + self.player_debuffs.get('freeze', 0)
            auto_hunt_interval = 1.1 * (1 + slow_percent / 100)
            time_remaining = max(0, auto_hunt_interval - self.auto_hunt_timer)
            auto_text = self.korean_font_medium.render(f'자동 사냥 [{status_text}] {time_remaining:.1f}초', True, (255, 255, 255))
            shadow_text = self.korean_font_medium.render(f'자동 사냥 [{status_text}] {time_remaining:.1f}초', True, (0, 0, 0))
        else:
            auto_text = self.korean_font_medium.render(f'자동 사냥 [Lv.1000+]', True, (150, 150, 150))
            shadow_text = self.korean_font_medium.render(f'자동 사냥 [Lv.1000+]', True, (0, 0, 0))
        
        auto_rect = auto_text.get_rect(center=(equipment_x + equipment_width // 2, auto_hunt_y + 25))
        
        # 텍스트 그림자
        screen.blit(shadow_text, (auto_rect.x + 1, auto_rect.y + 1))
        screen.blit(auto_text, auto_rect)
        
        # 첫 구매 팩 아이콘 표시 (구매하지 않은 경우)
        if not self.first_purchase_pack_purchased and self.first_purchase_pack_icon:
            pack_x = equipment_x - 100  # 첫 구매 팩 아이콘 X 위치
            pack_y = equipment_y  # 첫 구매 팩 아이콘 Y 위치
            pack_width = 80
            pack_height = 80
            pack_rect = pygame.Rect(pack_x, pack_y, pack_width, pack_height)
            
            # 첫 구매 팩 아이콘 표시 (PNG 이미지)
            screen.blit(self.first_purchase_pack_icon, (pack_x, pack_y))
            
            # 영역 저장
            self.first_purchase_pack_rect = pack_rect
        
        # 시스템 로그 (화면에 출력)
        # 시스템 로그 매니저 (화면에 출력 컨트롤)
        if hasattr(self, 'system_log_manager'):
            self.system_log_manager.draw(screen)
        
        # 채팅 (오른쪽 아래 위치)
        chat_x = equipment_x - equipment_width - 20  # 채팅창 오른쪽 옆으로 20px 떨어진 위치
        chat_y = stats_box_y  # 채팅창 오른쪽 아래 Y 위치
        chat_width = equipment_width  # 채팅창 오른쪽 아래 너비
        chat_height = 200  # 채팅창 오른쪽 아래 높이
        chat_rect = pygame.Rect(chat_x, chat_y, chat_width, chat_height)
        
        # 채팅 그림자
        shadow_chat = chat_rect.copy()
        shadow_chat.x += 3
        shadow_chat.y += 3
        pygame.draw.rect(screen, (20, 20, 30), shadow_chat, border_radius=10)
        
        # 채팅 배경 (그라데이션 배열)
        self.draw_gradient_rect(screen, chat_rect, (35, 40, 55), (25, 30, 45), border_radius=10)
        pygame.draw.rect(screen, (100, 150, 200), chat_rect, 2, border_radius=10)
        
        # 채팅 제목 배경
        chat_title_bg = pygame.Rect(chat_x + 8, chat_y + 8, chat_width - 16, 28)
        self.draw_gradient_rect(screen, chat_title_bg, (60, 100, 140), (50, 85, 120), border_radius=5)
        # 온라인 사용자 수 표시 추가 (5초 간격 갱신)
        if not hasattr(self, 'online_count_cache'):
            self.online_count_cache = 1
            self.online_count_timer = 0
        
        # 10초마다 사용자 수 갱신
        if not hasattr(self, 'online_count_timer'):
            self.online_count_timer = 0
        
        if self.online_count_timer <= 0:
            self.online_count_cache = self.db.get_online_users_count()
            self.online_count_timer = 10.0
        
        chat_title = self.korean_font_medium.render(f'온라인 사용자 - (접속자: {self.online_count_cache}명)', True, (255, 255, 200))
        title_rect = chat_title.get_rect(center=(chat_x + chat_width // 2, chat_y + 22))
        screen.blit(chat_title, title_rect)
        
        # 채팅 메시지 영역
        message_y = chat_y + 45
        message_height = chat_height - 55
        message_area = pygame.Rect(chat_x + 8, message_y, chat_width - 16, message_height)
        
        # 채팅 메시지 영역 클리핑 (메시지 영역을 벗어나지 않도록 처리)
        screen.set_clip(message_area)
        
        # 채팅 메시지 표시 (스크롤 처리)
        if self.chat_system.chat_messages:
            # 전체 메시지 개수 계산
            line_height = 20
            total_message_height = len(self.chat_system.chat_messages) * line_height
            max_scroll = max(0, total_message_height - message_height)
            
            # 스크롤 오프셋 계산 (0 ~ max_scroll 범위로 제한)
            self.chat_system.chat_scroll_offset = max(0, min(self.chat_system.chat_scroll_offset, max_scroll))
            
            # 메시지 영역 내에서 메시지 표시 시작 위치 계산
            y_pos = message_y + 5 - self.chat_system.chat_scroll_offset
            
            for username, message, timestamp, color in self.chat_system.chat_messages:
                # 화면 내에 표시되는 메시지 영역 확인
                if y_pos + line_height >= message_y and y_pos <= message_y + message_height:
                    # 전체 텍스트: 채팅 메시지 (유저명 포함 전체 문자열)
                    full_text = f'{username}: {message}'
                    # 텍스트 렌더링
                    chat_text = self.korean_font_small.render(full_text, True, color)
                    if chat_text.get_width() > chat_width - 24:
                        # 텍스트가 너무 길면 ... 추가
                        while len(full_text) > 0 and chat_text.get_width() > chat_width - 40:
                            full_text = full_text[:-1]
                            chat_text = self.korean_font_small.render(full_text + '...', True, color)
                    screen.blit(chat_text, (chat_x + 12, y_pos))
                y_pos += line_height
            
            # 스크롤바 표시 (메시지 영역 오른쪽)
            if total_message_height > message_height:
                scrollbar_x = chat_x + chat_width - 14
                scrollbar_height = message_height
                scrollbar_rect = pygame.Rect(scrollbar_x, message_y, 6, scrollbar_height)
                pygame.draw.rect(screen, (60, 60, 80), scrollbar_rect, border_radius=3)
                
                # 스크롤바 핸들
                handle_ratio = message_height / total_message_height
                handle_height = max(20, int(scrollbar_height * handle_ratio))
                handle_y = message_y + int((self.chat_system.chat_scroll_offset / max_scroll) * (scrollbar_height - handle_height))
                handle_rect = pygame.Rect(scrollbar_x, handle_y, 6, handle_height)
                self.chat_scrollbar_rect = handle_rect  # 마우스 이벤트용
                pygame.draw.rect(screen, (120, 150, 200), handle_rect, border_radius=3)
        else:
            # 채팅 메시지 없음
            no_msg_text = self.korean_font_small.render('채팅 메시지가 없습니다.', True, (120, 120, 130))
            screen.blit(no_msg_text, (chat_x + 15, message_y + 10))
        
        # 클리핑 해제
        screen.set_clip(None)
        
        # 채팅 메시지 영역 (마우스 이벤트용)
        self.chat_area_rect = message_area
        
        # 채팅 입력 창 (채팅창 아래 위치)
        input_height = 35
        input_y = chat_y + chat_height + 5  # 채팅창 아래 5px 간격
        input_rect = pygame.Rect(chat_x, input_y, chat_width - 52, input_height)
        
        # 입력 창 배경
        if self.chat_system.chat_input_active:
            pygame.draw.rect(screen, (50, 70, 100), input_rect, border_radius=5)
            pygame.draw.rect(screen, (100, 150, 255), input_rect, 2, border_radius=5)
        else:
            pygame.draw.rect(screen, (40, 50, 70), input_rect, border_radius=5)
            pygame.draw.rect(screen, (80, 100, 130), input_rect, 2, border_radius=5)
        
        # 입력 텍스트 및 플레이스홀더 표시
        if self.chat_system.chat_input:
            input_text = self.korean_font_small.render(self.chat_system.chat_input, True, (255, 255, 255))
        else:
            input_text = self.korean_font_small.render('채팅 메시지를 입력하세요...', True, (120, 120, 130))
        
        # 텍스트가 너무 길면 스크롤 처리
        if input_text.get_width() > input_rect.width - 10:
            text_offset = input_text.get_width() - (input_rect.width - 10)
            screen.set_clip(input_rect)
            screen.blit(input_text, (input_rect.x + 5 - text_offset, input_rect.y + 8))
            screen.set_clip(None)
        else:
            screen.blit(input_text, (input_rect.x + 5, input_rect.y + 8))
        
        # 커서 표시 (입력창 활성화 시 깜빡임)
        if self.chat_system.chat_input_active and int(time.time() * 2) % 2 == 0:
            cursor_x = input_rect.x + 5 + input_text.get_width()
            if cursor_x < input_rect.right - 5:
                pygame.draw.line(screen, (255, 255, 255), 
                               (cursor_x, input_rect.y + 8), 
                               (cursor_x, input_rect.y + input_height - 8), 2)
        
        # 전송 버튼
        send_button_rect = pygame.Rect(chat_x + chat_width - 47, input_y, 42, input_height)
        self.draw_gradient_rect(screen, send_button_rect, (60, 120, 180), (50, 100, 150), border_radius=5)
        pygame.draw.rect(screen, (100, 150, 200), send_button_rect, 2, border_radius=5)
        send_text = self.korean_font_small.render('전송', True, (255, 255, 255))
        send_rect = send_text.get_rect(center=send_button_rect.center)
        screen.blit(send_text, send_rect)
        
        # 입력 창 (마우스 이벤트용)
        self.chat_system.chat_input_rect = input_rect
        self.chat_send_button_rect = send_button_rect
        
        # 출석 체크 버튼 (채팅창 아래 위치)
        attendance_y = input_y + input_height + 8
        attendance_rect = pygame.Rect(chat_x, attendance_y, chat_width, 40)
        
        # 출석 체크 완료 여부에 따른 버튼 상태
        if self.attendance_checked_today:
            # 출석 완료 (비활성)
            self.draw_gradient_rect(screen, attendance_rect, (60, 60, 70), (50, 50, 60), border_radius=5)
            pygame.draw.rect(screen, (100, 100, 110), attendance_rect, 2, border_radius=5)
            btn_text = '출석 완료'
            text_color = (150, 150, 150)
        else:
            # 출석 체크 (활성화)
            import datetime
            today = datetime.datetime.now()
            is_weekend = today.weekday() >= 5  # 토요일(5), 일요일(6)
            
            if is_weekend:
                self.draw_gradient_rect(screen, attendance_rect, (100, 50, 150), (80, 40, 120), border_radius=5)
                pygame.draw.rect(screen, (150, 100, 200), attendance_rect, 3, border_radius=5)
                btn_text = '주말 출석 (보상 10 다이아)'
            else:
                self.draw_gradient_rect(screen, attendance_rect, (50, 120, 80), (40, 100, 70), border_radius=5)
                pygame.draw.rect(screen, (100, 180, 130), attendance_rect, 3, border_radius=5)
                btn_text = '일일 출석 (보상 5 다이아)'
            text_color = (255, 255, 255)
        
        attendance_text = self.korean_font_small.render(btn_text, True, text_color)
        attendance_text_rect = attendance_text.get_rect(center=attendance_rect.center)
        screen.blit(attendance_text, attendance_text_rect)
        
        # 버튼 영역 저장
        self.attendance_button_rect = attendance_rect
        
        # 장비 툴팁 표시
        if self.hovered_equipment_slot and self.hovered_equipment_slot in self.equipped_items:
            self.draw_equipment_tooltip(screen, mouse_pos)
        
        # 인벤토리 툴팁 표시
        if self.hovered_inventory_slot and self.hovered_inventory_slot in self.inventory:
            self.draw_inventory_tooltip(screen, mouse_pos)
        
        # 세트 보너스 툴팁 표시
        if hasattr(self, 'set_bonus_rects'):
            for set_name, set_rect in self.set_bonus_rects.items():
                if set_rect.collidepoint(mouse_pos):
                    self.draw_set_bonus_tooltip(screen, mouse_pos, set_name)
                    break
        
        # 특별 허수아비 툴팁 표시
        if self.is_special_scarecrow and self.scarecrow_rect.collidepoint(mouse_pos):
            self.draw_scarecrow_tooltip(screen, mouse_pos)
        
        # 능력치 요약 툴팁 표시 (항상 표시)
        self.draw_stat_summary_tooltip(screen, mouse_pos)
        
        # 상자 버튼 (이미지 영역)
        btn_rect = self.box_button_rect
        pygame.draw.rect(screen, (80, 80, 100), btn_rect, border_radius=10)
        # 암상인 이미지 표시 (출석 체크 버튼 옆)
        if self.black_merchant_active and self.black_merchant_image:
            artifact_btn_rect = self.artifact_box_button_rect
            merchant_x = artifact_btn_rect.x + (artifact_btn_rect.width - 80) // 2
            merchant_y = artifact_btn_rect.y - 100
            
            # 펄스 효과 (부드럽게 깜빡임)
            import math
            pulse = abs(math.sin(pygame.time.get_ticks() / 300)) * 20 + 10
            merchant_bg = pygame.Rect(merchant_x - 5, merchant_y - 5, 90, 90)
            glow_surface = pygame.Surface((90, 90), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (150, 50, 200, int(pulse)), (45, 45), 45)
            screen.blit(glow_surface, (merchant_x - 5, merchant_y - 5))
            
            # 암상인 이미지
            screen.blit(self.black_merchant_image, (merchant_x, merchant_y))
            
            # 남은 시간 표시
            time_left = int(self.black_merchant_timer)
            time_text = self.korean_font_small.render(f'{time_left}초', True, (150, 50, 200))
            time_rect = time_text.get_rect(center=(merchant_x + 40, merchant_y + 90))
            screen.blit(time_text, time_rect)
            
            # 버튼 영역 저장
            self.black_merchant_rect = pygame.Rect(merchant_x, merchant_y, 80, 80)
        
        # 상자 이미지 표시
        if self.box_image:
            # 이미지 크기 조정
            box_x = btn_rect.centerx - 60
            box_y = btn_rect.y - 10
            
            # 구매 가능 여부에 따른 이미지 표시
            can_afford = self.gold >= self.next_box_price
            if can_afford:
                screen.blit(self.box_image, (box_x, box_y))
            else:
                # 구매 불가 시 어두운 이미지
                dark_box = self.box_image.copy()
                dark_box.fill((100, 100, 100), special_flags=pygame.BLEND_RGB_MULT)
                screen.blit(dark_box, (box_x, box_y))
        # 상자 가격 표시 (텍스트 표시)
        
        # 가격 텍스트 위치
        cost_y = btn_rect.bottom + 5
        
        if self.lucky_guy_active:
            # 가격 표시 (럭키 가이 할인 적용)
            cost_text = self.korean_font_medium.render(f'{self.format_number(self.next_box_price)} 골드', True, (50, 255, 50))
            

        
        # 럭키 가이 이미지 표시 (최상단에 표시)
        if self.lucky_guy_active and self.lucky_guy_image:
            lucky_x = btn_rect.x + (btn_rect.width - 80) // 2
            lucky_y = btn_rect.y - 100
            
            # 펄스 효과 (부드럽게 깜빡임)
            import math
            pulse = abs(math.sin(pygame.time.get_ticks() / 300)) * 20 + 10
            lucky_bg = pygame.Rect(lucky_x - 5, lucky_y - 5, 90, 90)
            glow_surface = pygame.Surface((90, 90), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (50, 255, 50, int(pulse)), (45, 45), 45)
            screen.blit(glow_surface, (lucky_x - 5, lucky_y - 5))
            
            # 럭키 가이 이미지
            screen.blit(self.lucky_guy_image, (lucky_x, lucky_y))
            
            # 남은 시간 표시
            time_left = int(self.lucky_guy_timer)
            time_text = self.korean_font_small.render(f'{time_left}초', True, (50, 255, 50))
            time_rect = time_text.get_rect(center=(lucky_x + 40, lucky_y + 90))
            screen.blit(time_text, time_rect)
        
            discount_text = self.korean_font_small.render(f'할인-{self.lucky_guy_discount}%', True, (50, 255, 50))
            
            # 텍스트 위치
            cost_rect = cost_text.get_rect(center=(btn_rect.centerx, cost_y))
            discount_rect = discount_text.get_rect(center=(btn_rect.centerx, cost_y + 22))
            
            # 그림자
            shadow_cost = self.korean_font_medium.render(f'{self.format_number(self.next_box_price)} 골드', True, (0, 0, 0))
            shadow_discount = self.korean_font_small.render(f'할인-{self.lucky_guy_discount}%', True, (0, 0, 0))
            screen.blit(shadow_cost, (cost_rect.x + 1, cost_rect.y + 1))
            screen.blit(shadow_discount, (discount_rect.x + 1, discount_rect.y + 1))
            
            screen.blit(cost_text, cost_rect)
            screen.blit(discount_text, discount_rect)
        else:
            # 럭키 가이 할인 미적용
            can_afford = self.gold >= self.next_box_price
            color = (255, 255, 150) if can_afford else (150, 150, 150)
            cost_text = self.korean_font_medium.render(f'{self.format_number(self.next_box_price)} 골드', True, color)
            cost_rect = cost_text.get_rect(center=(btn_rect.centerx, cost_y))
            
            # 그림자
            shadow_cost = self.korean_font_medium.render(f'{self.format_number(self.next_box_price)} 골드', True, (0, 0, 0))
            screen.blit(shadow_cost, (cost_rect.x + 1, cost_rect.y + 1))
            screen.blit(cost_text, cost_rect)
        
        # ====== 유물 상자 표시 (오른쪽 버튼 위치) ======
        artifact_btn_rect = pygame.Rect(btn_rect.right + 50, btn_rect.y, btn_rect.width, btn_rect.height)
        
        # 유물 상태 이미지 표시
        if self.artifact_box_image:
            artifact_box_x = artifact_btn_rect.centerx - 60
            artifact_box_y = artifact_btn_rect.y - 10
            
            if self.artifact_box_sale_disabled:
                # 판매 중단 시 어두운 이미지
                dark_artifact_box = self.artifact_box_image.copy()
                dark_artifact_box.fill((80, 80, 80), special_flags=pygame.BLEND_RGB_MULT)
                screen.blit(dark_artifact_box, (artifact_box_x, artifact_box_y))
            else:
                # 구매 가능 여부에 따른 이미지 표시
                can_afford_artifact = self.diamond >= self.next_artifact_box_price
                if can_afford_artifact:
                    screen.blit(self.artifact_box_image, (artifact_box_x, artifact_box_y))
                else:
                    # 구매 불가 시 어두운 이미지
                    dark_artifact_box = self.artifact_box_image.copy()
                    dark_artifact_box.fill((100, 100, 100), special_flags=pygame.BLEND_RGB_MULT)
                    screen.blit(dark_artifact_box, (artifact_box_x, artifact_box_y))
        # 상자 가격 표시 (텍스트 표시)
        
        # 가격 텍스트 위치
        artifact_cost_y = artifact_btn_rect.bottom + 5
        
        if self.artifact_box_sale_disabled:
            # 판매 중단 메시지
            disabled_text = self.korean_font_medium.render('판매 중단', True, (255, 100, 100))
            disabled_rect = disabled_text.get_rect(center=(artifact_btn_rect.centerx, artifact_cost_y))
            shadow_disabled = self.korean_font_medium.render('판매 중단', True, (0, 0, 0))
            screen.blit(shadow_disabled, (disabled_rect.x + 1, disabled_rect.y + 1))
            screen.blit(disabled_text, disabled_rect)
        else:
            can_afford_artifact = self.diamond >= self.next_artifact_box_price
            color = (150, 200, 255) if can_afford_artifact else (150, 150, 150)
            
            artifact_cost_text = self.korean_font_medium.render(f'{self.format_number(self.next_artifact_box_price)} 다이아', True, color)
            artifact_cost_rect = artifact_cost_text.get_rect(center=(artifact_btn_rect.centerx, artifact_cost_y))
            
            # 그림자
            shadow_artifact_cost = self.korean_font_medium.render(f'{self.format_number(self.next_artifact_box_price)} 다이아', True, (0, 0, 0))
            screen.blit(shadow_artifact_cost, (artifact_cost_rect.x + 1, artifact_cost_rect.y + 1))
            screen.blit(artifact_cost_text, artifact_cost_rect)
        
        # 부활 버튼 표시 (죽었을 때만 표시)
        if self.is_dead:
            revive_rect = self.revive_button_rect
            
            # 버튼 그림자
            shadow_revive = revive_rect.copy()
            shadow_revive.x += 2
            shadow_revive.y += 2
            pygame.draw.rect(screen, (20, 20, 30), shadow_revive, border_radius=8)
            
            # 버튼 상태
            can_revive = self.gold >= self.revive_cost
            can_free_revive = self.death_timer >= self.free_revive_time
            
            if can_revive or can_free_revive:
                self.draw_gradient_rect(screen, revive_rect, (150, 80, 80), (120, 50, 50), border_radius=8)
                border_color = (200, 100, 100)
            else:
                self.draw_gradient_rect(screen, revive_rect, (80, 80, 80), (50, 50, 50), border_radius=8)
                border_color = (100, 100, 100)
            
            pygame.draw.rect(screen, border_color, revive_rect, 3, border_radius=8)
            
            # 버튼 텍스트
            if can_free_revive:
                revive_text1 = self.korean_font_medium.render('무료 부활', True, (150, 255, 150))
                revive_text2 = self.korean_font_small.render('(스페이스바)', True, (150, 255, 150))
                shadow_r1 = self.korean_font_medium.render('무료 부활', True, (0, 0, 0))
                shadow_r2 = self.korean_font_small.render('(스페이스바)', True, (0, 0, 0))
            elif can_revive:
                revive_text1 = self.korean_font_medium.render('골드 부활', True, (255, 255, 255))
                revive_text2 = self.korean_font_small.render(f'({self.revive_cost} 골드)', True, (255, 200, 200))
                shadow_r1 = self.korean_font_medium.render('골드 부활', True, (0, 0, 0))
                shadow_r2 = self.korean_font_small.render(f'({self.revive_cost} 골드)', True, (0, 0, 0))
            else:
                # 무료 시간 표시
                remaining_time = self.free_revive_time - self.death_timer
                minutes = int(remaining_time // 60)
                seconds = int(remaining_time % 60)
                revive_text1 = self.korean_font_medium.render(f'무료 부활까지 {minutes}:{seconds:02d}', True, (200, 200, 200))
                revive_text2 = self.korean_font_small.render(f'({self.revive_cost} 골드)', True, (255, 200, 100))
                shadow_r1 = self.korean_font_medium.render(f'무료 부활까지 {minutes}:{seconds:02d}', True, (0, 0, 0))
                shadow_r2 = self.korean_font_small.render(f'({self.revive_cost} 골드)', True, (0, 0, 0))
            
            screen.blit(shadow_r1, (revive_rect.centerx - revive_text1.get_width() // 2 + 1, 
                                   revive_rect.centery - 9))
            screen.blit(revive_text1, (revive_rect.centerx - revive_text1.get_width() // 2, 
                                      revive_rect.centery - 10))
            
            screen.blit(shadow_r2, (revive_rect.centerx - revive_text2.get_width() // 2 + 1, 
                                   revive_rect.centery + 11))
            screen.blit(revive_text2, (revive_rect.centerx - revive_text2.get_width() // 2, 
                                      revive_rect.centery + 10))
        
        # 유물/장비/스킬 팝업 표시 여부 확인
        
        # 팝업 표시
        if self.active_popup:
            self.draw_popup(screen)
        
        # 장비 팝업 표시
        if self.pending_equipment:
            self.draw_equipment_popup(screen)
        
        # 유물 팝업 표시
        if self.pending_artifact:
            self.draw_artifact_popup(screen)
        
        # 인벤토리 아이템 선택 팝업 표시
        if self.pending_inventory_item:
            self.draw_inventory_item_popup(screen)
        
        # 스킬 팝업 표시 (추후에 구현 예정)
        
        # 장비 옵션 팝업 (선택된 장비가 있을 때)
        if self.selected_equipment:
            self.draw_equipment_option_popup(screen)
        
        # 플레이어 사망 시 화면 테두리 깜빡임 효과
        if self.is_dead:
            # 0.5초 주기 깜빡임
            flash_cycle = self.death_flash_timer % 1.0
            if flash_cycle < 0.5:
                # 알파 값 계산 (0 ~ 200)
                alpha = int(200 * (flash_cycle / 0.5))
            else:
                alpha = int(200 * (1.0 - (flash_cycle - 0.5) / 0.5))
            
            # 화면 테두리 그리기 (두께 15px)
            border_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            border_color = (255, 0, 0, alpha)
            
            # 상, 하, 좌, 우 테두리
            pygame.draw.rect(border_surface, border_color, (0, 0, self.width, 15))  # 상
            pygame.draw.rect(border_surface, border_color, (0, self.height - 15, self.width, 15))  # 하
            pygame.draw.rect(border_surface, border_color, (0, 0, 15, self.height))  # 좌
            pygame.draw.rect(border_surface, border_color, (self.width - 15, 0, 15, self.height))  # 우
            
            screen.blit(border_surface, (0, 0))
        
        # 화면 밝기 조절 (0.5~1.5 범위)
        if hasattr(self, 'screen_brightness') and self.screen_brightness != 1.0:
            brightness_overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            if self.screen_brightness < 1.0:
                # 어둡게 (0.5~1.0)
                darkness = int((1.0 - self.screen_brightness) * 255)
                brightness_overlay.fill((0, 0, 0, darkness))
            else:
                # 밝게 (1.0~1.5)
                brightness = int((self.screen_brightness - 1.0) * 255)
                brightness_overlay.fill((255, 255, 255, brightness))
            screen.blit(brightness_overlay, (0, 0))
        
        # 버전 상태 표시 (좌측 하단)
        version_font = self.korean_font_tiny
        version_text = version_font.render(f'v{self.current_version}', True, (150, 150, 150))
        screen.blit(version_text, (10, self.height - 25))
        
        # HP/MP 표시
        if self.force_update_required and self.new_update_detected:
            countdown_font = self.korean_font_xxl
            countdown_text = countdown_font.render(f'업데이트 종료: {int(self.update_countdown)}초', True, (255, 50, 50))
            countdown_rect = countdown_text.get_rect(center=(self.width // 2, self.height // 2 - 100))
            
            # 배경
            bg_rect = countdown_rect.inflate(40, 20)
            bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
            bg_surface.fill((0, 0, 0, 200))
            screen.blit(bg_surface, bg_rect.topleft)
            
            screen.blit(countdown_text, countdown_rect)
            
            # 정보 텍스트
            info_font = self.korean_font_medium_20
            info_text = info_font.render('업데이트 중에는 플레이를 자제해주세요', True, (255, 200, 100))
            info_rect = info_text.get_rect(center=(self.width // 2, self.height // 2 - 40))
            screen.blit(info_text, info_rect)
        
        # 업데이트 알림 팝업 (추후 구현)
        if self.show_update_alert:
            self.draw_update_alert(screen)
        
        # 로그아웃 확인 창
        if self.show_logout_confirm:
            self.draw_logout_confirm(screen)
        
        # 첫 번째 팩 확인 팝업
        if hasattr(self, 'show_first_pack_confirm') and self.show_first_pack_confirm:
            self.draw_first_pack_confirm(screen)
        
        # 퀘스트 창
        if self.show_quest_window:
            self.draw_quest_window(screen)
    
    def draw_skill_buff_panel(self, screen):
        """스킬 및 버프 패널 표시 (화면 왼쪽 상단 위치)"""
        panel_x = 50  # 패널 가로
        panel_y = 85  # 패널 세로 (스킬창 아래 위치, 47 + 18 + 20 = 85)
        slot_size = 50  # 슬롯 크기
        slot_spacing = 10  # 슬롯 간격
        
        # 캐시된 폰트 사용 (성능 최적화)
        font_small = self.korean_font_small
        font_tiny = self.korean_font_tiny
        
        # 포션 위치 (HP/MP)
        potion_y = panel_y
        
        # HP 포션
        hp_potion = self.inventory.get('hp_potion_01', {})
        hp_count = hp_potion.get('count', 0)
        hp_auto = hp_potion.get('auto_use', False)
        
        hp_slot_rect = pygame.Rect(panel_x, potion_y, slot_size, slot_size)
        if hp_count > 0:
            # 포션 자동 사용 활성화 여부에 따른 색상 변경
            if hp_auto:
                pygame.draw.rect(screen, (50, 30, 30), hp_slot_rect, border_radius=8)
                pygame.draw.rect(screen, (255, 120, 120), hp_slot_rect, 2, border_radius=8)
            else:
                # 포션 비활성화 상태 표시 (어두운 색상)
                pygame.draw.rect(screen, (35, 25, 25), hp_slot_rect, border_radius=8)
                pygame.draw.rect(screen, (150, 80, 80), hp_slot_rect, 2, border_radius=8)
        else:
            pygame.draw.rect(screen, (30, 30, 30), hp_slot_rect, border_radius=8)
            pygame.draw.rect(screen, (80, 80, 80), hp_slot_rect, 2, border_radius=8)
        
        # HP 포션 이미지 캐시 여부에 따른 표시
        if self.hp_potion_img_cached:
            screen.blit(self.hp_potion_img_cached, (panel_x + 4, potion_y + 4))
        else:
            if hp_count > 0:
                hp_icon = font_small.render('HP', True, (255, 100, 100) if hp_auto else (180, 80, 80))
            else:
                hp_icon = font_small.render('HP', True, (100, 100, 100))
            hp_icon_rect = hp_icon.get_rect(center=hp_slot_rect.center)
            screen.blit(hp_icon, hp_icon_rect)
        
        # HP 포션 개수 표시 (작게 표시)
        if hp_count > 0:
            count_bg = pygame.Rect(panel_x + 2, potion_y + slot_size - 18, slot_size - 4, 16)
            pygame.draw.rect(screen, (0, 0, 0, 180), count_bg, border_radius=3)
            count_text = font_tiny.render(str(hp_count), True, (255, 255, 255) if hp_auto else (180, 180, 180))
            count_rect = count_text.get_rect(center=count_bg.center)
            screen.blit(count_text, count_rect)
        
        # 포션 자동 사용 활성화 표시 (작게 노란색)
        if hp_count > 0 and hp_auto:
            auto_icon = font_tiny.render('O', True, (255, 255, 100))
            screen.blit(auto_icon, (panel_x + slot_size - 18, potion_y + 2))
        
        # MP 포션
        mp_potion = self.inventory.get('mp_potion_01', {})
        mp_count = mp_potion.get('count', 0)
        mp_auto = mp_potion.get('auto_use', False)
        
        mp_slot_rect = pygame.Rect(panel_x + slot_size + slot_spacing, potion_y, slot_size, slot_size)
        if mp_count > 0:
            # 포션 자동 사용 활성화 여부에 따른 색상 변경
            if mp_auto:
                pygame.draw.rect(screen, (30, 30, 50), mp_slot_rect, border_radius=8)
                pygame.draw.rect(screen, (120, 120, 255), mp_slot_rect, 2, border_radius=8)
            else:
                # 포션 비활성화 상태 표시 (어두운 색상)
                pygame.draw.rect(screen, (25, 25, 40), mp_slot_rect, border_radius=8)
                pygame.draw.rect(screen, (80, 80, 150), mp_slot_rect, 2, border_radius=8)
        else:
            pygame.draw.rect(screen, (30, 30, 30), mp_slot_rect, border_radius=8)
            pygame.draw.rect(screen, (80, 80, 80), mp_slot_rect, 2, border_radius=8)
        
        # MP 포션 이미지 캐시 여부에 따른 표시
        if self.mp_potion_img_cached:
            screen.blit(self.mp_potion_img_cached, (panel_x + slot_size + slot_spacing + 4, potion_y + 4))
        else:
            if mp_count > 0:
                mp_icon = font_small.render('MP', True, (100, 100, 255) if mp_auto else (80, 80, 180))
            else:
                mp_icon = font_small.render('MP', True, (100, 100, 100))
            mp_icon_rect = mp_icon.get_rect(center=mp_slot_rect.center)
            screen.blit(mp_icon, mp_icon_rect)
        
        # MP 포션 개수 표시 (작게 표시)
        if mp_count > 0:
            count_bg = pygame.Rect(panel_x + slot_size + slot_spacing + 2, potion_y + slot_size - 18, slot_size - 4, 16)
            pygame.draw.rect(screen, (0, 0, 0, 180), count_bg, border_radius=3)
            count_text = font_tiny.render(str(mp_count), True, (255, 255, 255) if mp_auto else (180, 180, 180))
            count_rect = count_text.get_rect(center=count_bg.center)
            screen.blit(count_text, count_rect)
        
        # 포션 자동 사용 활성화 표시 (작게 노란색)
        if mp_count > 0 and mp_auto:
            auto_icon = font_tiny.render('O', True, (255, 255, 100))
            screen.blit(auto_icon, (panel_x + slot_size + slot_spacing + slot_size - 18, potion_y + 2))
        
        # 스킬 및 버프 표시 (8개) - 패널 아래 위치 (패널 30픽셀 아래)
        skill_y = potion_y + slot_size + 50
        equipped_count = sum(1 for skill in self.equipped_skills if skill)
        
        if equipped_count > 0:
            # 스킬 제목 표시
            title_text = font_small.render(f'장착된 스킬 ({equipped_count}/8)', True, (180, 220, 255))
            screen.blit(title_text, (panel_x, skill_y - 25))
        
        for i, skill in enumerate(self.equipped_skills):
            if skill:
                slot_rect = pygame.Rect(panel_x, skill_y, slot_size, slot_size)
                
                # 슬롯 배경
                pygame.draw.rect(screen, (30, 35, 45), slot_rect, border_radius=8)
                pygame.draw.rect(screen, (100, 120, 150), slot_rect, 2, border_radius=8)
                
                # 스킬 아이콘 표시 (아이콘 이미지 캐시, 텍스트 대체)
                icon_filename = skill.get('icon', '').replace('images/icon/', '') if skill.get('icon') else None
                skill_icon = self.load_skill_icon(skill['id'], icon_filename)
                if skill_icon:
                    icon = pygame.transform.scale(skill_icon, (slot_size - 8, slot_size - 8))
                    screen.blit(icon, (panel_x + 4, skill_y + 4))
                else:
                    # 스킬 아이콘이 없을 경우 텍스트로 대체
                    icon_text = font_small.render(skill['name'][0], True, (255, 215, 0))
                    icon_rect = icon_text.get_rect(center=slot_rect.center)
                    screen.blit(icon_text, icon_rect)
                
                # 쿨타임 표시
                cooldown_remaining = self.skill_engine.get_cooldown_remaining(skill['id'])
                if cooldown_remaining > 0:
                    # 반투명 검은색 오버레이
                    cooldown_surf = pygame.Surface((slot_size - 8, slot_size - 8))
                    cooldown_surf.set_alpha(180)
                    cooldown_surf.fill((0, 0, 0))
                    screen.blit(cooldown_surf, (panel_x + 4, skill_y + 4))
                    
                    # 쿨타임 텍스트 (중앙)
                    cooldown_text = font_small.render(f'{cooldown_remaining:.1f}', True, (255, 100, 100))
                    cooldown_rect = cooldown_text.get_rect(center=(panel_x + slot_size // 2, skill_y + slot_size // 2))
                    screen.blit(cooldown_text, cooldown_rect)
                    
                    # 쿨타임 진행 바 (상단)
                    skill_cooldown = skill.get('cooldown', 0)
                    if skill_cooldown > 0:
                        cooldown_progress = 1 - (cooldown_remaining / skill_cooldown)
                        bar_width = int((slot_size - 8) * cooldown_progress)
                        if bar_width > 0:
                            pygame.draw.rect(screen, (100, 255, 100), 
                                           (panel_x + 4, skill_y + 4, bar_width, 4))
                
                # F키 표시
                key_text = font_tiny.render(f'F{i + 1}', True, (255, 255, 100))
                screen.blit(key_text, (panel_x + 4, skill_y + 4))
                
                # 스킬 이름 (텍스트로 표시)
                name_text = font_small.render(skill['name'], True, (220, 220, 240))
                screen.blit(name_text, (panel_x + slot_size + 10, skill_y + 8))
                
                # 스킬 설명 (작게 표시)
                desc_text = font_tiny.render(skill['description'][:20] + '...' if len(skill['description']) > 20 else skill['description'], 
                                            True, (150, 160, 180))
                screen.blit(desc_text, (panel_x + slot_size + 10, skill_y + 26))
                
                skill_y += slot_size + slot_spacing
        
        # 버프 표시 (8개)
        buff_y = skill_y + 20  # 버프 위치 조정
        current_time = time.time()
        
        if self.buff_slots:
            # 버프 슬롯
            buff_title = font_small.render('활성 버프', True, (150, 200, 255))
            screen.blit(buff_title, (panel_x, buff_y - 20))
        
        for buff_id, buff_name, icon, expire_timestamp in self.buff_slots:
            remaining_seconds = max(0, int(expire_timestamp - current_time))
            
            if remaining_seconds > 0:
                slot_rect = pygame.Rect(panel_x, buff_y, slot_size, slot_size)
                
                # 슬롯 배경 (어두운 배경 - 파란색 테두리)
                pygame.draw.rect(screen, (40, 50, 70), slot_rect, border_radius=8)
                pygame.draw.rect(screen, (120, 180, 220), slot_rect, 2, border_radius=8)
                
                # 아이콘 (텍스트 또는 아이콘)
                if icon:
                    icon_text = font_small.render(icon, True, (255, 215, 0))
                else:
                    icon_text = font_small.render('O', True, (255, 215, 0))
                icon_rect = icon_text.get_rect(center=slot_rect.center)
                screen.blit(icon_text, icon_rect)
                
                # 남은 시간 표시
                hours = remaining_seconds // 3600
                minutes = (remaining_seconds % 3600) // 60
                seconds = remaining_seconds % 60
                
                if hours > 0:
                    time_str = f"{hours}:{minutes:02d}:{seconds:02d}"
                elif minutes > 0:
                    time_str = f"{minutes}:{seconds:02d}"
                else:
                    time_str = f"{seconds}s"
                
                time_text = font_tiny.render(time_str, True, (255, 255, 100))
                screen.blit(time_text, (panel_x + 4, buff_y + slot_size - 16))
                
                # 버프 이름 (텍스트로 표시)
                name_text = font_small.render(buff_name, True, (150, 220, 255))
                screen.blit(name_text, (panel_x + slot_size + 10, buff_y + 8))
                
                # 남은 시간 텍스트 (좀 더 자세히 표시)
                if hours > 0:
                    time_desc = f"{hours}시 {minutes}분"
                elif minutes > 0:
                    time_desc = f"{minutes}분 {seconds}초"
                else:
                    time_desc = f"{seconds}초"
                
                desc_text = font_tiny.render(f'남은 시간: {time_desc}', True, (180, 200, 220))
                screen.blit(desc_text, (panel_x + slot_size + 10, buff_y + 26))
                
                buff_y += slot_size + slot_spacing
        
        # 용병 표시 (8개)
        if self.mercenaries:
            merc_y = buff_y + 10  # 용병 위치 조정
            
            # 용병 제목 표시
            merc_title = font_small.render('용병', True, (255, 200, 100))
            screen.blit(merc_title, (panel_x, merc_y))
            merc_y += 25
            
            grades_data = self.get_mercenary_grades()
            
            for merc in self.mercenaries:
                # 용병 카드 배경 (높이 줄임: 70 -> 50)
                merc_card = pygame.Rect(panel_x, merc_y, 250, 50)
                grade_color = grades_data[merc['grade']]['color']
                
                # 카드 배경 그리기
                pygame.draw.rect(screen, (30, 30, 40), merc_card, border_radius=8)
                pygame.draw.rect(screen, grade_color, merc_card, 2, border_radius=8)
                
                # 첫 줄: [등급] 용병이름 (왼쪽) + 쿨타임 (오른쪽)
                grade_name_text = font_small.render(f"[{merc['grade']}] {merc['name']}", True, grade_color)
                screen.blit(grade_name_text, (panel_x + 8, merc_y + 8))
                
                # 공격 쿨타임 표시 (오른쪽 정렬)
                attack_cooldown = grades_data[merc['grade']]['attack_speed']
                remaining_cooldown = max(0, attack_cooldown - merc.get('attack_timer', 0))
                cooldown_text = font_tiny.render(
                    f"{remaining_cooldown:.1f}초",
                    True, (100, 255, 150) if remaining_cooldown < 1.0 else (180, 180, 180)
                )
                screen.blit(cooldown_text, (panel_x + 200, merc_y + 8))
                
                # 둘째 줄: 능력치 (공격력, 치명)
                stats_text = font_tiny.render(
                    f"공격력:{merc['stats']['strength']} 치명:{merc['stats']['critical']}%",
                    True, (180, 180, 180)
                )
                screen.blit(stats_text, (panel_x + 8, merc_y + 28))
                
                merc_y += 60  # 간격 조정 (80 -> 60)
    
    def draw_first_pack_confirm(self, screen):
        """첫 번째 팩 구매 확인 화면"""
        # 첫구매 팩
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        # 확인 창
        confirm_width = 450
        confirm_height = 280
        confirm_x = (self.width - confirm_width) // 2
        confirm_y = (self.height - confirm_height) // 2
        
        confirm_rect = pygame.Rect(confirm_x, confirm_y, confirm_width, confirm_height)
        pygame.draw.rect(screen, (40, 40, 55), confirm_rect, border_radius=15)
        pygame.draw.rect(screen, (255, 215, 0), confirm_rect, 3, border_radius=15)
        
        # 제목
        title_font = self.korean_font_large
        title_text = title_font.render('첫구매 팩', True, (255, 215, 0))
        title_rect = title_text.get_rect(center=(confirm_x + confirm_width // 2, confirm_y + 35))
        screen.blit(title_text, title_rect)
        
        # 내용 표시
        msg_font = self.korean_font
        content_y = confirm_y + 75
        
        content1 = msg_font.render('용병 A등급 1개', True, (150, 255, 150))
        content1_rect = content1.get_rect(center=(confirm_x + confirm_width // 2, content_y))
        screen.blit(content1, content1_rect)
        
        content2 = msg_font.render('레전드 무기 1개', True, (255, 165, 0))
        content2_rect = content2.get_rect(center=(confirm_x + confirm_width // 2, content_y + 30))
        screen.blit(content2, content2_rect)
        
        # 가격
        price_font = self.korean_font_medium_20
        price_text = price_font.render('다이아 500개', True, (100, 200, 255))
        price_rect = price_text.get_rect(center=(confirm_x + confirm_width // 2, content_y + 70))
        screen.blit(price_text, price_rect)
        
        # 질문
        question_text = msg_font.render('구매하시겠습니까?', True, (220, 220, 240))
        question_rect = question_text.get_rect(center=(confirm_x + confirm_width // 2, content_y + 110))
        screen.blit(question_text, question_rect)
        
        # 예 버튼
        yes_button_rect = pygame.Rect(confirm_x + 70, confirm_y + 210, 130, 50)
        pygame.draw.rect(screen, (80, 150, 80), yes_button_rect, border_radius=8)
        pygame.draw.rect(screen, (120, 200, 120), yes_button_rect, 3, border_radius=8)
        yes_text = price_font.render('예', True, (255, 255, 255))
        yes_text_rect = yes_text.get_rect(center=yes_button_rect.center)
        screen.blit(yes_text, yes_text_rect)
        self.first_pack_yes_button_rect = yes_button_rect
        
        # 아니오 버튼
        no_button_rect = pygame.Rect(confirm_x + 250, confirm_y + 210, 130, 50)
        pygame.draw.rect(screen, (150, 80, 80), no_button_rect, border_radius=8)
        pygame.draw.rect(screen, (200, 120, 120), no_button_rect, 3, border_radius=8)
        no_text = price_font.render('아니오', True, (255, 255, 255))
        no_text_rect = no_text.get_rect(center=no_button_rect.center)
        screen.blit(no_text, no_text_rect)
        self.first_pack_no_button_rect = no_button_rect
    
    def draw_logout_confirm(self, screen):
        """로그아웃 확인 화면"""
        # 효과
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        
        # 확인 창
        confirm_width = 400
        confirm_height = 200
        confirm_x = (self.width - confirm_width) // 2
        confirm_y = (self.height - confirm_height) // 2
        
        confirm_rect = pygame.Rect(confirm_x, confirm_y, confirm_width, confirm_height)
        pygame.draw.rect(screen, (40, 40, 50), confirm_rect, border_radius=15)
        pygame.draw.rect(screen, (150, 150, 180), confirm_rect, 3, border_radius=15)
        
        # 제목
        title_font = self.korean_font_large
        title_text = title_font.render('로그아웃', True, (255, 200, 100))
        title_rect = title_text.get_rect(center=(confirm_x + confirm_width // 2, confirm_y + 40))
        screen.blit(title_text, title_rect)
        
        # 질문
        msg_font = self.korean_font_medium
        msg_text = msg_font.render('로그아웃 하시겠습니까?', True, (200, 200, 220))
        msg_rect = msg_text.get_rect(center=(confirm_x + confirm_width // 2, confirm_y + 90))
        screen.blit(msg_text, msg_rect)
        
        # 예 버튼
        yes_button_rect = pygame.Rect(confirm_x + 50, confirm_y + 130, 120, 50)
        pygame.draw.rect(screen, (80, 150, 80), yes_button_rect, border_radius=8)
        pygame.draw.rect(screen, (120, 200, 120), yes_button_rect, 2, border_radius=8)
        yes_text = msg_font.render('예', True, (255, 255, 255))
        yes_text_rect = yes_text.get_rect(center=yes_button_rect.center)
        screen.blit(yes_text, yes_text_rect)
        self.logout_yes_button_rect = yes_button_rect
        
        # 아니오 버튼
        no_button_rect = pygame.Rect(confirm_x + 230, confirm_y + 130, 120, 50)
        pygame.draw.rect(screen, (150, 80, 80), no_button_rect, border_radius=8)
        pygame.draw.rect(screen, (200, 120, 120), no_button_rect, 2, border_radius=8)
        no_text = msg_font.render('아니오', True, (255, 255, 255))
        no_text_rect = no_text.get_rect(center=no_button_rect.center)
        screen.blit(no_text, no_text_rect)
        self.logout_no_button_rect = no_button_rect
    
    def draw_set_bonus_tooltip(self, screen, mouse_pos, set_name):
        """세트 보너스 툴팁 표시"""
        if set_name not in self.set_bonuses:
            return
        
        set_data = self.set_bonuses[set_name]
        pieces = set_data['pieces']
        bonuses = set_data['bonuses']
        
        # 툴팁 높이 계산
        base_height = 70
        for bonus in bonuses:
            base_height += 20  # 보너스 제목
            bonus_count = sum([1 for k in ['strength', 'thievery', 'experience', 'critical', 'regeneration'] if bonus.get(k)])
            base_height += bonus_count * 18  # 각 효과
            base_height += 5  # 여백
        
        # 툴팁 크기 계산
        tooltip_width = 300
        tooltip_height = base_height
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        # 화면 경계를 벗어나는지 확인
        if tooltip_x + tooltip_width > self.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        # 배경
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (100, 200, 255), tooltip_rect, 2)
        
        # 제목
        title_text = self.korean_font_medium.render(f'세트 {set_name} 보너스', True, (100, 200, 255))
        screen.blit(title_text, (tooltip_x + 10, tooltip_y + 10))
        
        pieces_text = self.korean_font_small.render(f'조각: {pieces}개', True, (200, 200, 200))
        screen.blit(pieces_text, (tooltip_x + 10, tooltip_y + 35))
        
        # 구분선
        pygame.draw.line(screen, (100, 100, 100), 
                        (tooltip_x + 10, tooltip_y + 60), 
                        (tooltip_x + tooltip_width - 10, tooltip_y + 60), 1)
        
        # 보너스 효과   
        y_offset = tooltip_y + 70
        for bonus in bonuses:
            tier = bonus['tier']
            tier_text = self.korean_font_small.render(f'{tier}단계 보너스:', True, (150, 255, 150))
            screen.blit(tier_text, (tooltip_x + 10, y_offset))
            y_offset += 20
            
            bonus_parts = []
            if bonus.get('strength'): bonus_parts.append(f"근력 +{bonus['strength']}")
            if bonus.get('thievery'): bonus_parts.append(f"도벽 +{bonus['thievery']}")
            if bonus.get('experience'): bonus_parts.append(f"경험 +{bonus['experience']}")
            if bonus.get('critical'): bonus_parts.append(f"치명 +{bonus['critical']}%")
            if bonus.get('regeneration'): bonus_parts.append(f"재생 +{bonus['regeneration']}")
            
            for part in bonus_parts:
                part_text = self.korean_font_small.render(f"{part}", True, (200, 200, 200))
                screen.blit(part_text, (tooltip_x + 10, y_offset))
                y_offset += 18
            
            y_offset += 5
    
    def draw_scarecrow_tooltip(self, screen, mouse_pos):
        """특수 허수아비 툴팁"""
        if not self.is_special_scarecrow:
            return
        
        # 디버프 설명
        debuff_info = {
            'fear': ('공포의 벽', f'공격력 {self.special_value}% 감소', '공포의 빠져 플레이어의 공격력이 감소합니다.'),
            'blind': ('빛의 분노', f'빛의 {self.special_value}% 증가', '빛의 빠져 플레이어의 명중률이 50% 감소합니다.'),
            'curse': ('저주 인형', f'저주에 의한 피해 {self.special_value}% 증가', '저주의 빠져 플레이어의 체력이 5% 감소합니다.'),
            'freeze': ('빙결', f'자동 사냥 쿨타임 {self.special_value}% 증가', '빙결에 걸리면 움직임이 100% 멈춥니다. (2초 지속)'),
            'poison': ('중독', f'독에 의한 피해 {self.special_value}% 증가', '독에 걸리면 체력이 10% 감소합니다.'),
            'darkness': ('암흑의 힘', f'암흑 {self.special_value}% 증가', '암흑에 걸리면 명중률이 20% 감소합니다.'),
            'chaos': ('혼돈', '운이 좋지 않음', '운이 좋지 않아 예측할 수 없습니다.'),
            'blackout': ('암전', '암전', '암전에 걸리면 시야가 완전히 가려집니다.'),
            'evasion': ('황금', f'공격시 골드 획득량 2배', '공격시 도벽 능력치의 2배만큼 골드를 획득합니다.'),
            'escape': ('도망', f'{self.special_value}% 확률 도망', '도망칠 확률이 증가합니다.'),
            'reflect': ('반사', f'{self.special_value}% 피해 반사', '받는 피해를 일정 비율 반사합니다.')
        }
        
        if self.special_ability not in debuff_info:
            return
        
        title, effect, description = debuff_info[self.special_ability]
        
        # 툴팁 크기 및 위치
        tooltip_width = 320
        tooltip_height = 110
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        # 화면 경계를 벗어나지 않도록 조정
        if tooltip_x + tooltip_width > self.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        # 툴팁 배경
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (50, 30, 30), tooltip_rect)
        pygame.draw.rect(screen, (255, 100, 100), tooltip_rect, 2)
        
        # 제목
        title_text = self.korean_font_medium.render(f'{title} (특수)', True, (255, 100, 100))
        screen.blit(title_text, (tooltip_x + 10, tooltip_y + 10))
        
        # 효과
        effect_text = self.korean_font_small.render(f'효과: {effect}', True, (255, 200, 100))
        screen.blit(effect_text, (tooltip_x + 10, tooltip_y + 40))
        
        # 구분선
        pygame.draw.line(screen, (100, 100, 100), 
                        (tooltip_x + 10, tooltip_y + 65), 
                        (tooltip_x + tooltip_width - 10, tooltip_y + 65), 1)
        
        # 설명
        desc_text = self.korean_font_small.render(description, True, (200, 200, 200))
        screen.blit(desc_text, (tooltip_x + 10, tooltip_y + 75))
    
    def draw_equipment_tooltip(self, screen, mouse_pos):
        """장비 툴팁 표시"""
        if not self.hovered_equipment_slot:
            return
        
        item = self.equipped_items.get(self.hovered_equipment_slot)
        if not item:
            return
        
        # 특성 개수 계산 (0인 특성은 제외)
        stat_count = sum(1 for key in ['strength', 'thievery', 'experience', 'regeneration', 'luck', 'credit', 'critical', 'greed'] 
                        if key in item and item[key] > 0)
        
        # 툴팁 크기 및 위치 (특성 개수에 따라 높이 조정)
        tooltip_width = 250
        tooltip_height = 90 + (stat_count * 22)  # 제목(45) + 희귀도(25) + 구분선(20) + 특성들
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        # 화면 경계를 벗어나지 않도록 조정
        if tooltip_x + tooltip_width > self.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        # 툴팁 배경
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (200, 200, 200), tooltip_rect, 2)
        
        # 아이템 이름 (희귀도 색상)
        rarity_color = item.get('rarity_color', (255, 215, 0))
        name_text = self.korean_font_medium.render(item['item_name'], True, rarity_color)
        screen.blit(name_text, (tooltip_x + 10, tooltip_y + 10))
        
        # 희귀도 표시
        rarity_name = item.get('rarity_name', 'uncommon')
        rarity_text_map = {
            'uncommon': '언커먼',
            'common': '커먼',
            'rare': '레어',
            'epic': '에픽',
            'legendary': '레전드',
            'artifact': '아티펙트',
            'mythic': '미스틱',
            'mystic': '이터널'
        }
        rarity_display = rarity_text_map.get(rarity_name, '알 수 없음')
        rarity_text = self.korean_font_small.render(f'희귀도: {rarity_display}', True, rarity_color)
        screen.blit(rarity_text, (tooltip_x + 10, tooltip_y + 35))
        
        # 구분선
        pygame.draw.line(screen, (100, 100, 100), 
                        (tooltip_x + 10, tooltip_y + 60), 
                        (tooltip_x + tooltip_width - 10, tooltip_y + 60), 1)
        
        # 특성 표시
        y_offset = tooltip_y + 70
        
        # 특성 정보
        stats_info = [
            ('strength', '근력', '공격력', '+', ''),
            ('thievery', '도벽', '공격시 골드량 증가', '+', ''),
            ('experience', '경험', '처치시 골드량 증가', '+', ''),
            ('regeneration', '재생', '분당 체력회복', '+', ''),
            ('luck', '행운', '상자 확률', '+', '%'),
            ('credit', '신용', '상점 할인', '+', '%'),
            ('critical', '치명', '치명타 및 극대화', '+', '%'),
            ('greed', '인색', '폐기시 골드 환불', '+', '%'),
            ('penetration', '불굴', '방어력 무시', '+', '%')
        ]
        
        for stat_key, stat_name, stat_desc, prefix, suffix in stats_info:
            if stat_key not in item:
                continue
            
            value = item[stat_key]
            
            if value <= 0:
                continue
            
            if suffix == '%':
                stat_text = self.korean_font_small.render(
                    f"{stat_name}: {prefix}{value}{suffix} ({stat_desc})", 
                    True, (200, 200, 200))
            else:
                stat_text = self.korean_font_small.render(
                    f"{stat_name}: {prefix}{value} ({stat_desc})", 
                    True, (200, 200, 200))
            screen.blit(stat_text, (tooltip_x + 10, y_offset))
            y_offset += 22
    
    def draw_inventory_tooltip(self, screen, mouse_pos):
        """포션 툴팁 화면에 표시"""
        if not self.hovered_inventory_slot or self.hovered_inventory_slot not in self.inventory:
            return
        
        potion = self.inventory[self.hovered_inventory_slot]
        
        # 툴팁 크기 및 위치
        tooltip_width = 280
        tooltip_height = 120
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        # 화면 경계를 벗어나지 않도록 조정
        if tooltip_x + tooltip_width > self.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        # 툴팁
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect)
        pygame.draw.rect(screen, (200, 200, 200), tooltip_rect, 2)
        
        # 포션 이름
        name_text = self.korean_font_medium.render(potion['name'], True, (255, 255, 100))
        screen.blit(name_text, (tooltip_x + 10, tooltip_y + 10))
        
        # 포션 갯수
        count_text = self.korean_font_small.render(f'갯수: {potion["count"]}개', True, (200, 200, 200))
        screen.blit(count_text, (tooltip_x + 10, tooltip_y + 35))
        
        # 효과
        effect_y = tooltip_y + 55
        if potion.get('heal_hp', 0) > 0:
            effect_text = self.korean_font_small.render(f'체력: 회복 +{potion["heal_hp"]}', True, (100, 255, 100))
            screen.blit(effect_text, (tooltip_x + 10, effect_y))
        elif potion.get('heal_mp', 0) > 0:
            effect_text = self.korean_font_small.render(f'마나: 회복 +{potion["heal_mp"]}', True, (100, 200, 255))
            screen.blit(effect_text, (tooltip_x + 10, effect_y))
        
        # 자동 사용 상태
        auto_status = "활성화" if potion['auto_use'] else "비활성화"
        auto_color = (100, 255, 100) if potion['auto_use'] else (150, 150, 150)
        auto_text = self.korean_font_small.render(f'자동 사용: {auto_status} (HP/MP {int(potion["threshold"]*100)}% 이하)', True, auto_color)
        screen.blit(auto_text, (tooltip_x + 10, tooltip_y + 75))
        
        # 사용법
        usage_text = self.korean_font_small.render('왼쪽 클릭: 사용 | 오른쪽 클릭: 자동 사용 설정 | 설정에서 자동 회복량 설정', True, (180, 180, 180))
        screen.blit(usage_text, (tooltip_x + 10, tooltip_y + 95))
    
    def draw_stat_summary_tooltip(self, screen, mouse_pos):
        """특성 툴팁 화면에 표시"""
        if not hasattr(self, 'stat_summary_rects'):
            return
        
        # 마우스 위치에 특성 감지
        hovered_stat = None
        for stat_key, (rect, description) in self.stat_summary_rects.items():
            if rect.collidepoint(mouse_pos):
                hovered_stat = (stat_key, description)
                break
        
        if not hovered_stat:
            return
        
        stat_key, description = hovered_stat
        
        # 스탯 이름
        stat_names = {
            'strength': '근력',
            'thievery': '도벽',
            'experience': '경험',
            'regeneration': '재생',
            'luck': '행운',
            'credit': '신용',
            'critical': '치명',
            'greed': '인색',
            'penetration': '불굴',
            'resistance': '저항'
        }
        
        stat_name = stat_names.get(stat_key, stat_key)
        
        # 설명 텍스트 줄바꿈 처리 (한 줄에 최대 글자 수)
        max_chars_per_line = 20
        desc_lines = []
        if len(description) > max_chars_per_line:
            words = description.split()
            current_line = ""
            for word in words:
                test_line = current_line + (" " if current_line else "") + word
                if len(test_line) <= max_chars_per_line:
                    current_line = test_line
                else:
                    if current_line:
                        desc_lines.append(current_line)
                    current_line = word
            if current_line:
                desc_lines.append(current_line)
        else:
            desc_lines = [description]
        
        # 툴팁 크기 및 위치 (마우스 위치 기준 약간 떨어뜨림)
        tooltip_width = 280
        tooltip_height = 55 + (len(desc_lines) * 20)
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        # 화면 경계를 벗어나지 않도록 위치 조정
        if tooltip_x + tooltip_width > self.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        # 툴팁 (배경)
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (30, 30, 50), tooltip_rect)
        pygame.draw.rect(screen, (150, 150, 200), tooltip_rect, 2)
        
        # 스탯 이름
        name_text = self.korean_font_medium.render(stat_name, True, (255, 255, 100))
        screen.blit(name_text, (tooltip_x + 10, tooltip_y + 10))
        
        # 구분선
        pygame.draw.line(screen, (100, 100, 150), 
                        (tooltip_x + 10, tooltip_y + 35), 
                        (tooltip_x + tooltip_width - 10, tooltip_y + 35), 1)
        
        # 설명 (줄바꿈 처리)
        desc_y = tooltip_y + 45
        for line in desc_lines:
            desc_text = self.korean_font_small.render(line, True, (220, 220, 220))
            screen.blit(desc_text, (tooltip_x + 10, desc_y))
            desc_y += 20
    
    def draw_artifact_popup(self, screen):
        """유물 팝업 화면에 표시"""
        popup_width = 450
        popup_height = 400
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        
        # 유물 오버레이
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        # 팝업 배경
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, (45, 45, 55), popup_rect, border_radius=15)
        pygame.draw.rect(screen, (100, 150, 255), popup_rect, 3, border_radius=15)
        
        # 폰트
        font_large = self.korean_font_xl
        font_medium = self.korean_font_medium_20
        font_small = self.korean_font
        
        y_offset = popup_y + 30
        
        # 제목
        title_text = font_large.render('유물 획득!', True, (255, 215, 0))
        title_rect = title_text.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(title_text, title_rect)
        y_offset += 60
        
        # 유물 상태 아이콘
        try:
            icon_path = get_resource_path(self.pending_artifact['icon'])
            icon_image = pygame.image.load(icon_path)
            icon_image = pygame.transform.scale(icon_image, (100, 100))
            icon_rect = icon_image.get_rect(center=(popup_x + popup_width // 2, y_offset + 50))
            screen.blit(icon_image, icon_rect)
        except:
            # 이미지 로드 실패 시 기본 아이콘
            icon_rect = pygame.Rect(popup_x + popup_width // 2 - 50, y_offset, 100, 100)
            pygame.draw.rect(screen, (80, 80, 100), icon_rect, border_radius=10)
            pygame.draw.rect(screen, (150, 150, 200), icon_rect, 2, border_radius=10)
            icon_text = font_large.render('O', True, (200, 200, 220))
            icon_text_rect = icon_text.get_rect(center=icon_rect.center)
            screen.blit(icon_text, icon_text_rect)
        
        y_offset += 120
        
        # 유물 이름
        name_text = font_medium.render(self.pending_artifact['name'], True, (150, 200, 255))
        name_rect = name_text.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(name_text, name_rect)
        y_offset += 35
        
        # 유물 효과
        effect_display = self.pending_artifact['effect'].get('display', '')
        effect_text = font_medium.render(effect_display, True, (200, 255, 200))
        effect_rect = effect_text.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(effect_text, effect_rect)
        y_offset += 35
        
        # 지속 시간
        duration_text = font_small.render(f'지속 시간: {self.pending_artifact["duration"]}초', True, (180, 180, 200))
        duration_rect = duration_text.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(duration_text, duration_rect)
        y_offset += 45
        
        # 사용 버튼
        use_button_rect = pygame.Rect(popup_x + 60, y_offset, 150, 50)
        pygame.draw.rect(screen, (60, 120, 200), use_button_rect, border_radius=8)
        pygame.draw.rect(screen, (100, 160, 255), use_button_rect, 2, border_radius=8)
        use_text = font_medium.render('사용', True, (255, 255, 255))
        use_text_rect = use_text.get_rect(center=use_button_rect.center)
        screen.blit(use_text, use_text_rect)
        self.artifact_use_button = use_button_rect
        
        # 폐기 버튼
        discard_button_rect = pygame.Rect(popup_x + 240, y_offset, 150, 50)
        pygame.draw.rect(screen, (150, 60, 60), discard_button_rect, border_radius=8)
        pygame.draw.rect(screen, (200, 100, 100), discard_button_rect, 2, border_radius=8)
        discard_text = font_medium.render('폐기', True, (255, 255, 255))
        discard_text_rect = discard_text.get_rect(center=discard_button_rect.center)
        screen.blit(discard_text, discard_text_rect)
        self.artifact_discard_button = discard_button_rect
    
    def draw_inventory_item_popup(self, screen):
        """인벤토리 아이템 선택 팝업 화면에 표시"""
        popup_width = 350
        popup_height = 250
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        
        # 오버레이
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        
        # 팝업 배경
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, (50, 50, 65), popup_rect, border_radius=12)
        pygame.draw.rect(screen, (120, 150, 200), popup_rect, 3, border_radius=12)
        
        # 폰트
        font_large = self.korean_font_large
        font_medium = self.korean_font
        
        y_offset = popup_y + 30
        
        # 아이템 정보 가져오기
        item_data = self.inventory.get(self.pending_inventory_item)
        if not item_data:
            return
        
        # 제목
        title_text = font_large.render(item_data['name'], True, (200, 220, 255))
        title_rect = title_text.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(title_text, title_rect)
        y_offset += 50
        
        # 개수 표시
        count_text = font_medium.render(f'개수: {item_data["count"]}개', True, (180, 180, 200))
        count_rect = count_text.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(count_text, count_rect)
        y_offset += 50
        
        # 사용 버튼
        use_button_rect = pygame.Rect(popup_x + 40, y_offset, 120, 45)
        pygame.draw.rect(screen, (60, 120, 200), use_button_rect, border_radius=8)
        pygame.draw.rect(screen, (100, 160, 255), use_button_rect, 2, border_radius=8)
        use_text = font_medium.render('사용', True, (255, 255, 255))
        use_text_rect = use_text.get_rect(center=use_button_rect.center)
        screen.blit(use_text, use_text_rect)
        self.inventory_use_button = use_button_rect
        
        # 폐기 버튼
        discard_button_rect = pygame.Rect(popup_x + 190, y_offset, 120, 45)
        pygame.draw.rect(screen, (150, 60, 60), discard_button_rect, border_radius=8)
        pygame.draw.rect(screen, (200, 100, 100), discard_button_rect, 2, border_radius=8)
        discard_text = font_medium.render('폐기', True, (255, 255, 255))
        discard_text_rect = discard_text.get_rect(center=discard_button_rect.center)
        screen.blit(discard_text, discard_text_rect)
        self.inventory_discard_button = discard_button_rect
    
    def draw_equipment_popup(self, screen):
        """장비 획득 팝업 화면에 표시"""
        popup_width = 420
        popup_height = 500  # 장비 오버레이
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        
        # 팝업 배경
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, (60, 60, 80), popup_rect)
        pygame.draw.rect(screen, (255, 255, 255), popup_rect, 3)
        
        # 폰트
        font_large = self.korean_font_large
        font_medium = self.korean_font
        font_small = self.korean_font_tiny
        
        y_offset = popup_y + 30
        
        # 희귀도 (한글 표시)
        rarity_name = self.pending_equipment.get('rarity_name', 'uncommon')
        rarity_text_map = {
            'uncommon': '언커먼',
            'common': '커먼',
            'rare': '레어',
            'epic': '에픽',
            'legendary': '레전드',
            'artifact': '아티펙트',
            'mythic': '미스틱',
            'mystic': '이터널'
        }
        rarity_display = rarity_text_map.get(rarity_name, '알 수 없음')
        title_text = f'{rarity_display} 장비 획득!'
        title = font_large.render(title_text, True, (255, 215, 0))
        screen.blit(title, (popup_x + (popup_width - title.get_width()) // 2, y_offset))
        y_offset += 50
        
        # 장비 슬롯 표시
        slot_name = self.pending_equipment.get('slot_name', '')
        slot_text = font_medium.render(f'[{slot_name}]', True, (200, 200, 255))
        screen.blit(slot_text, (popup_x + 30, y_offset))
        y_offset += 30
        
        # 장비 이름 (희귀도 색상)
        rarity_color = self.pending_equipment.get('rarity_color', (255, 255, 255))
        name_text = font_medium.render(self.pending_equipment['item_name'], True, rarity_color)
        screen.blit(name_text, (popup_x + 30, y_offset))
        y_offset += 40
        
        # 장비 상태 비교
        slot_key = self.pending_equipment['slot_key']
        old_item = self.equipped_items.get(slot_key)
        
        if old_item:
            # 이전 장비 표시
            compare_text = font_medium.render('이전 장비:', True, (150, 150, 150))
            screen.blit(compare_text, (popup_x + 30, y_offset))
            y_offset += 30
            
            old_name = font_medium.render(old_item['item_name'], True, (150, 150, 150))
            screen.blit(old_name, (popup_x + 30, y_offset))
            y_offset += 35
        
        # 능력치 정보 (한글 표시)
        stats_info = [
            ('strength', '근력', '공격력', '+', ''),
            ('thievery', '도벽', '공격시 골드량 증가', '+', ''),
            ('experience', '경험', '처치시 골드량 증가', '+', ''),
            ('regeneration', '재생', '분당 체력회복', '+', ''),
            ('luck', '행운', '상자 확률', '+', '%'),
            ('credit', '신용', '상점 할인', '+', '%'),
            ('critical', '치명', '치명타 및 극대화', '+', '%'),
            ('greed', '인색', '폐기시 골드 환불', '+', '%'),
            ('penetration', '불굴', '방어력 무시', '+', '%')
        ]
        
        for stat_data in stats_info:
            stat_key = stat_data[0]
            stat_name_kr = stat_data[1]
            stat_effect = stat_data[2]
            prefix = stat_data[3] if len(stat_data) > 3 else '+'
            suffix = stat_data[4] if len(stat_data) > 4 else ''
            
            # 새 장비에 있는 능력치인지 확인
            if stat_key not in self.pending_equipment:
                continue
            
            new_value = float(self.pending_equipment[stat_key])
            # 행운 확률은 소수점 2자리까지 표시
            if stat_key == 'luck':
                stat_line = f"{stat_name_kr}: {prefix}{new_value:.2f}{suffix}"
            else:
                stat_line = f"{stat_name_kr}: {prefix}{new_value}{suffix}"
            
            # 능력치 변화 표시
            if old_item and stat_key in old_item:
                old_value = float(old_item.get(stat_key, 0))
                diff = new_value - old_value
                if diff > 0:
                    # 행운 확률은 소수점 2자리까지 표시
                    if stat_key == 'luck':
                        stat_line += f" (증가{diff:.2f}{suffix})"
                    else:
                        stat_line += f" (증가{diff}{suffix})"
                    stat_color = (100, 255, 100)  # 증가 (초록)
                elif diff < 0:
                    # 행운 확률은 소수점 2자리까지 표시
                    if stat_key == 'luck':
                        stat_line += f" (감소{abs(diff):.2f}{suffix})"
                    else:
                        stat_line += f" (감소{abs(diff)}{suffix})"
                    stat_color = (255, 100, 100)  # 감소 (빨강)
                else:
                    stat_line += " (변화 없음)"
                    stat_color = (200, 200, 200)  # 보통
            else:
                stat_color = (200, 200, 200)
            
            stat_text = font_medium.render(stat_line, True, stat_color)
            stat_rect = stat_text.get_rect(topleft=(popup_x + 30, y_offset))
            
            # 능력치 툴팁 영역 (마우스 오버 감지용)
            self.popup_stat_rects[stat_key] = stat_rect.inflate(10, 5)  # 영역 약간 확장
            
            # 능력치 텍스트 출력
            screen.blit(stat_text, (popup_x + 30, y_offset))
            
            # 능력치 효과 (설명 텍스트)
            effect_text = font_small.render(f"({stat_effect})", True, (150, 150, 150))
            screen.blit(effect_text, (popup_x + 30 + stat_text.get_width() + 5, y_offset + 2))
            
            y_offset += 24
        
        # 마우스 위치 가져오기 (툴팁 표시용)
        mouse_pos = pygame.mouse.get_pos()
        self.hovered_popup_stat = None
        for stat_key, rect in self.popup_stat_rects.items():
            if rect.collidepoint(mouse_pos):
                self.hovered_popup_stat = stat_key
                break
        
        # 버튼 위치
        button_y = popup_y + popup_height - 60
        
        # 장착 버튼
        equip_button = pygame.Rect(popup_x + 50, button_y, 130, 40)
        self.equip_button_rect = equip_button
        
        slot_key = self.pending_equipment['slot_key']
        button_text = '장착' if slot_key in self.equipped_items else '장착'
        
        pygame.draw.rect(screen, (50, 150, 50), equip_button)
        pygame.draw.rect(screen, (255, 255, 255), equip_button, 2)
        equip_text = font_medium.render(button_text, True, (255, 255, 255))
        screen.blit(equip_text, (equip_button.centerx - equip_text.get_width() // 2,
                                  equip_button.centery - equip_text.get_height() // 2))
        
        # 폐기 버튼
        discard_button = pygame.Rect(popup_x + 220, button_y, 130, 40)
        self.discard_button_rect = discard_button
        pygame.draw.rect(screen, (150, 50, 50), discard_button)
        pygame.draw.rect(screen, (255, 255, 255), discard_button, 2)
        discard_text = font_medium.render('폐기', True, (255, 255, 255))
        screen.blit(discard_text, (discard_button.centerx - discard_text.get_width() // 2,
                                    discard_button.centery - discard_text.get_height() // 2))
        
        # 능력치 툴팁 표시
        if self.hovered_popup_stat:
            self.draw_stat_tooltip(screen, self.hovered_popup_stat, mouse_pos)
    
    def draw_skill_equip_popup(self, screen):
        """스킬 장착 팝업 그리기"""
        popup_width = 500
        popup_height = 450
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        
        # 팝업
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, (40, 40, 60), popup_rect, border_radius=10)
        pygame.draw.rect(screen, (255, 215, 0), popup_rect, 3, border_radius=10)
        
        font_large = self.korean_font_large
        font_medium = self.korean_font_medium
        font_small = self.korean_font_small
        
        title = font_large.render('스킬 장착 팝업', True, (255, 215, 0))
        screen.blit(title, (popup_x + (popup_width - title.get_width()) // 2, popup_y + 20))
        
        # 스킬 정보
        y_offset = popup_y + 70
        
        # 스킬 아이콘 표시
        skill_id = self.pending_skill['id']
        skill_icon = self.load_skill_icon(skill_id)
        if skill_icon:
            icon = pygame.transform.scale(skill_icon, (48, 48))
            screen.blit(icon, (popup_x + 30, y_offset))
            skill_name_x = popup_x + 85
        else:
            # 스킬 아이콘이 없을 때 텍스트 위치 조정
            skill_name_x = popup_x + 30
        
        skill_name = font_medium.render(f"{self.pending_skill.get('icon', 'O')} {self.pending_skill['name']}", True, (255, 255, 100))
        screen.blit(skill_name, (skill_name_x, y_offset + 12))
        y_offset += 55
        
        # 스킬 설명
        desc_lines = self.pending_skill['description'].split('\n')
        for line in desc_lines:
            desc_text = font_small.render(line, True, (200, 200, 200))
            screen.blit(desc_text, (popup_x + 30, y_offset))
            y_offset += 22
        
        y_offset += 20
        
        # 경고 메시지
        warning = font_small.render('스킬 장착을 신중히 선택하세요. 기존 스킬이 대체됩니다!', True, (255, 100, 100))
        screen.blit(warning, (popup_x + (popup_width - warning.get_width()) // 2, y_offset))
        y_offset += 40
        
        # 스킬 장착 버튼
        self.skill_equip_buttons = {}
        
        for i in range(4):
            slot_y = y_offset + (i // 2) * 70
            slot_x = popup_x + 50 + (i % 2) * 220
            
            button_rect = pygame.Rect(slot_x, slot_y, 200, 60)
            self.skill_equip_buttons[i] = button_rect
            
            # 스킬 슬롯
            if self.skill_slots[i]:
                # 기존 스킬이 있을 때
                pygame.draw.rect(screen, (80, 50, 50), button_rect, border_radius=8)
                pygame.draw.rect(screen, (200, 100, 100), button_rect, 2, border_radius=8)
                
                # 기존 스킬 정보
                existing_skill = self.skill_slots[i]
                slot_text = font_small.render(f"슬롯 {i+1}", True, (200, 100, 100))
                screen.blit(slot_text, (slot_x + 10, slot_y + 5))
                
                skill_info = font_small.render(f"{existing_skill['icon']} {existing_skill['name']}", True, (255, 200, 200))
                screen.blit(skill_info, (slot_x + 10, slot_y + 25))
                
                replace_text = font_small.render('(교체)', True, (150, 150, 150))
                screen.blit(replace_text, (slot_x + 10, slot_y + 42))
            else:
                # 빈 슬롯
                pygame.draw.rect(screen, (50, 80, 50), button_rect, border_radius=8)
                pygame.draw.rect(screen, (100, 200, 100), button_rect, 2, border_radius=8)
                
                slot_text = font_medium.render(f"슬롯 {i+1} (비어있음)", True, (150, 255, 150))
                screen.blit(slot_text, (slot_x + 20, slot_y + 20))
        
        # 취소 버튼
        cancel_button = pygame.Rect(popup_x + 150, popup_y + popup_height - 60, 200, 40)
        self.skill_cancel_button_rect = cancel_button
        pygame.draw.rect(screen, (100, 100, 120), cancel_button, border_radius=5)
        pygame.draw.rect(screen, (200, 200, 220), cancel_button, 2, border_radius=5)
        
        cancel_text = font_medium.render('취소 (확인)', True, (255, 255, 255))
        screen.blit(cancel_text, (cancel_button.centerx - cancel_text.get_width() // 2,
                                   cancel_button.centery - cancel_text.get_height() // 2))
    
    def draw_skill_tooltip(self, screen, skill, mouse_pos):
        """스킬 툴팁 표시"""
        tooltip_width = 250
        tooltip_height = 120
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        # 화면 경계를 벗어나지 않도록 조정
        if tooltip_x + tooltip_width > self.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        # 툴팁 배경
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect, border_radius=8)
        pygame.draw.rect(screen, (150, 100, 200), tooltip_rect, 2, border_radius=8)
        
        # 스킬 이름
        name_text = self.korean_font_medium.render(f"{skill['icon']} {skill['name']}", True, (255, 255, 100))
        screen.blit(name_text, (tooltip_x + 10, tooltip_y + 10))
        
        # 스킬 설명
        desc_lines = skill['description'].split('\n')
        y_offset = tooltip_y + 40
        for line in desc_lines:
            desc_text = self.korean_font_small.render(line, True, (200, 200, 200))
            screen.blit(desc_text, (tooltip_x + 10, y_offset))
            y_offset += 20
    
    def draw_buff_tooltip(self, screen, buff, mouse_pos):
        """버프 툴팁 표시"""
        buff_id, buff_name, icon, expire_timestamp = buff
        time_left = int(expire_timestamp - time.time())
        
        tooltip_width = 220
        tooltip_height = 100
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        # 화면 경계를 벗어나지 않도록 조정
        if tooltip_x + tooltip_width > self.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        # 툴팁 배경
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (40, 40, 60), tooltip_rect, border_radius=8)
        pygame.draw.rect(screen, (120, 180, 255), tooltip_rect, 2, border_radius=8)
        
        # 버프 이름
        name_text = self.korean_font_medium.render(f"{icon} {buff_name}", True, (100, 200, 255))
        screen.blit(name_text, (tooltip_x + 10, tooltip_y + 10))
        
        # 남은 시간 표시
        hours = time_left // 3600
        minutes = (time_left % 3600) // 60
        seconds = time_left % 60
        
        if hours > 0:
            time_str = f"남은 시간: {hours}시 {minutes}분 {seconds}초"
        elif minutes > 0:
            time_str = f"남은 시간: {minutes}분 {seconds}초"
        else:
            time_str = f"남은 시간: {seconds}초"
        
        time_text = self.korean_font_small.render(time_str, True, (255, 255, 100))
        screen.blit(time_text, (tooltip_x + 10, tooltip_y + 40))
        
        # 만료 시간 표시
        import datetime
        expire_dt = datetime.datetime.fromtimestamp(expire_timestamp)
        expire_str = f"만료: {expire_dt.strftime('%H:%M:%S')}"
        expire_text = self.korean_font_small.render(expire_str, True, (200, 200, 200))
        screen.blit(expire_text, (tooltip_x + 10, tooltip_y + 65))
    
    def draw_stat_tooltip(self, screen, stat_key, mouse_pos):
        """스탯 툴팁 표시"""
        # 스탯별 설명
        stat_descriptions = {
            'strength': ['근력 (Strength)', '캐릭터가 적을 더 강하게 공격할 수 있음', '공격력 증가 효과'],
            'thievery': ['도벽 (Thievery)', '허수아비 공격시 골드 획득량 증가', '공격시 골드 획득량 증가'],
            'experience': ['경험 (Experience)', '허수아비 처치시 골드 획득량 증가 ', '처치시 골드 획득량 증가'],
            'regeneration': ['재생 (Regeneration)', '분당 체력 회복량 증가', '분당 회복량 n% 증가'],
            'luck': ['행운 (Luck)', '장비 희귀도 확률 증가', '장비 희귀도 증가 (%)'],
            'credit': ['신용 (Credit)', '캐릭터가 상점에서 할인 혜택을 받음', '상점 할인 n% 효과']
        }
        
        if stat_key not in stat_descriptions:
            return
        
        desc = stat_descriptions[stat_key]
        
        # 툴팁 크기
        tooltip_width = 300
        tooltip_height = 90
        tooltip_x = mouse_pos[0] + 15
        tooltip_y = mouse_pos[1] + 15
        
        # 화면 경계 조정
        if tooltip_x + tooltip_width > self.width:
            tooltip_x = mouse_pos[0] - tooltip_width - 15
        if tooltip_y + tooltip_height > self.height:
            tooltip_y = mouse_pos[1] - tooltip_height - 15
        
        # 툴팁 그리기
        tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
        pygame.draw.rect(screen, (30, 30, 50), tooltip_rect)
        pygame.draw.rect(screen, (200, 200, 100), tooltip_rect, 2)
        
        title_text = self.korean_font_medium.render(desc[0], True, (255, 255, 100))
        screen.blit(title_text, (tooltip_x + 10, tooltip_y + 10))
        
        pygame.draw.line(screen, (100, 100, 100), 
                        (tooltip_x + 10, tooltip_y + 35), 
                        (tooltip_x + tooltip_width - 10, tooltip_y + 35), 1)
        
        desc1_text = self.korean_font_small.render(desc[1], True, (200, 200, 200))
        screen.blit(desc1_text, (tooltip_x + 10, tooltip_y + 45))
        
        desc2_text = self.korean_font_small.render(desc[2], True, (180, 180, 180))
        screen.blit(desc2_text, (tooltip_x + 10, tooltip_y + 65))
    
    def open_conqueror_popup(self):
        """정복자 팝업 열기"""
        self.active_popup = 'conqueror'
    
    def open_quest_popup(self):
        """퀘스트 창 열기"""
        self.show_quest_window = True
        self.load_quests()
    
    def load_quest_data(self):
        """퀘스트 데이터를 DB에서 불러오기"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            
            # 충격파 허수아비 퀘스트 불러오기 (진행 상태 확인)
            cursor.execute("""
                SELECT q.*, uq.status, uq.progress, uq.accepted_at, uq.completed_at
                FROM quests q
                LEFT JOIN user_quests uq ON q.id = uq.quest_id AND uq.user_id = %s
                WHERE (uq.status IN ('in_progress', 'accepted') OR uq.status IS NULL)
                  AND q.min_level <= %s
                ORDER BY q.min_level ASC
            """, (self.user['id'], self.scarecrow_level))
            
            self.quest_data = cursor.fetchall()
            cursor.close()
            
            # 자동으로 퀘스트 수락 (진행 상태 확인)
            self.auto_accept_quests()
            
            if not self.quest_data:
                self.quest_data = []
                print("퀘스트 데이터가 없습니다.")
            else:
                print(f"{len(self.quest_data)}개의 퀘스트 로드됨")
        except Exception as e:
            print(f"퀘스트 데이터 로드 오류: {e}")
            self.quest_data = []
    
    def auto_accept_quests(self):
        """자동으로 퀘스트 수락하는 함수"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            
            # 진행 상태 확인하고 자동으로 퀘스트 수락
            cursor.execute("""
                SELECT q.id
                FROM quests q
                LEFT JOIN user_quests uq ON q.id = uq.quest_id AND uq.user_id = %s
                WHERE q.min_level <= %s
                  AND (uq.status IS NULL OR uq.status = 'not_started')
            """, (self.user['id'], self.scarecrow_level))
            
            quests_to_accept = cursor.fetchall()
            
            for quest in quests_to_accept:
                # 퀘스트 수락
                cursor.execute("""
                    INSERT INTO user_quests (user_id, quest_id, status, progress, accepted_at)
                    VALUES (%s, %s, 'in_progress', 0, NOW())
                    ON DUPLICATE KEY UPDATE status = 'in_progress', accepted_at = NOW()
                """, (self.user['id'], quest['id']))
            
            if quests_to_accept:
                self.db.connection.commit()
                print(f"{len(quests_to_accept)}개의 퀘스트 자동 수락")
            
            cursor.close()
        except Exception as e:
            print(f"퀘스트 자동 수락 오류: {e}")
    
    def update_quest_progress(self, quest_type, amount=1):
        """퀘스트 진행 상황 업데이트"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            
            # 퀘스트 진행 상황 불러오기
            cursor.execute("""
                SELECT uq.quest_id, uq.progress, q.goal_count, q.reward_gold, q.reward_exp
                FROM user_quests uq
                JOIN quests q ON uq.quest_id = q.id
                WHERE uq.user_id = %s 
                  AND uq.status = 'in_progress'
                  AND q.quest_type = %s
            """, (self.user['id'], quest_type))
            
            quests = cursor.fetchall()
            
            for quest in quests:
                new_progress = quest['progress'] + amount
                
                # 퀘스트 완료 확인
                if new_progress >= quest['goal_count']:
                    # 퀘스트 완료
                    cursor.execute("""
                        UPDATE user_quests 
                        SET status = 'completed', progress = %s, completed_at = NOW()
                        WHERE user_id = %s AND quest_id = %s
                    """, (quest['goal_count'], self.user['id'], quest['quest_id']))
                    
                    # 보상 지급
                    self.gold += quest['reward_gold']
                    
                    self.floating_messages.append((
                        f"퀘스트 완료! 골드 +{quest['reward_gold']}",
                        self.width // 2 - 150, 200, 3.0, (255, 215, 0)
                    ))
                    print(f"퀘스트 완료: {quest['quest_id']}")
                else:
                    # 퀘스트 진행 상황 업데이트
                    cursor.execute("""
                        UPDATE user_quests 
                        SET progress = %s
                        WHERE user_id = %s AND quest_id = %s
                    """, (new_progress, self.user['id'], quest['quest_id']))
            
            self.db.connection.commit()
            cursor.close()
        except Exception as e:
            print(f"퀘스트 진행 상황 업데이트 오류: {e}")
    
    def draw_quest_popup_enhanced(self, screen):
        """퀘스트 팝업 열기 (향상된 버전)"""
        # 화면 어둡게 (배경 흐리게)
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        # 팝업 창
        popup_width = 900
        popup_height = 750
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        # 팝업 창 그리기 (배경 및 테두리)
        self.popup_rect = popup_rect
        pygame.draw.rect(screen, (30, 30, 45), popup_rect, border_radius=10)
        pygame.draw.rect(screen, (100, 255, 100), popup_rect, 3, border_radius=10)
        
        # 텍스트
        font_title = self.korean_font_xl
        font_text = self.korean_font_medium
        font_small = self.korean_font_small
        
        title = font_title.render('퀘스트', True, (255, 215, 0))
        screen.blit(title, (popup_x + 20, popup_y + 15))
        
        # 퀘스트 진행 상황
        total = len(self.quest_data) if hasattr(self, 'quest_data') and self.quest_data else 0
        in_progress = sum(1 for q in self.quest_data if q.get('status') == 'in_progress') if hasattr(self, 'quest_data') and self.quest_data else 0
        progress_text = font_text.render(f'{in_progress}/{total}', True, (150, 255, 150))
        progress_pct_text = font_small.render('(진행 중)', True, (180, 180, 180))
        screen.blit(progress_text, (popup_x + popup_width - 180, popup_y + 20))
        screen.blit(progress_pct_text, (popup_x + popup_width - 180, popup_y + 45))
        
        # 콘텐츠 영역 (스크롤 영역)
        content_area = pygame.Rect(popup_x + 20, popup_y + 90, popup_width - 40, popup_height - 110)
        content_surface = pygame.Surface((content_area.width, popup_height * 3))
        content_surface.fill((30, 30, 45))
        
        # 퀘스트 카드 그리기 (이후 작업)
        y_offset = 0
        
        if not hasattr(self, 'quest_data') or not self.quest_data:
            no_quest_text = font_text.render('진행 중인 퀘스트가 없습니다', True, (150, 150, 150))
            content_surface.blit(no_quest_text, (content_area.width // 2 - 150, 200))
        else:
            for quest in self.quest_data:
                # 퀘스트 카드
                card_height = 140
                card_rect = pygame.Rect(10, y_offset, content_area.width - 20, card_height)
                
                # 활성 퀘스트 (진행 중인 퀘스트 강조, 완료된 퀘스트 회색 처리)
                is_active = quest.get('status') == 'in_progress'
                if is_active:
                    pygame.draw.rect(content_surface, (40, 60, 45), card_rect, border_radius=8)
                    pygame.draw.rect(content_surface, (100, 255, 100), card_rect, 2, border_radius=8)
                else:
                    pygame.draw.rect(content_surface, (40, 40, 55), card_rect, border_radius=8)
                    pygame.draw.rect(content_surface, (80, 80, 100), card_rect, 2, border_radius=8)
                
                # 퀘스트 이름
                quest_name = f"[Lv.{quest.get('min_level', 1)}] {quest.get('name', quest.get('title', '퀘스트'))}"
                status_color = (150, 255, 150) if is_active else (150, 150, 150)
                name_surface = font_text.render(quest_name, True, status_color)
                content_surface.blit(name_surface, (card_rect.x + 15, card_rect.y + 10))
                
                # 퀘스트 설명
                desc_text = quest.get('description', '')[:80]
                if len(quest.get('description', '')) > 80:
                    desc_text += '...'
                desc_surface = font_small.render(desc_text, True, (200, 200, 200))
                content_surface.blit(desc_surface, (card_rect.x + 15, card_rect.y + 40))
                
                # 퀘스트 진행 상황 (진행 중인 퀘스트만)
                if is_active:
                    progress = quest.get('progress', 0)
                    goal = quest.get('goal_count', 1)
                    progress_pct = min(100, int(progress / goal * 100)) if goal > 0 else 0
                    
                    # 진행 상황 바 그리기
                    bar_width = card_rect.width - 30
                    bar_height = 20
                    bar_x = card_rect.x + 15
                    bar_y = card_rect.y + 70
                    bar_bg = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
                    pygame.draw.rect(content_surface, (20, 25, 30), bar_bg, border_radius=5)
                    
                    # 진행 상황 바 채우기 (녹색)
                    bar_fill_width = int(bar_width * progress_pct / 100)
                    if bar_fill_width > 0:
                        bar_fill = pygame.Rect(bar_x, bar_y, bar_fill_width, bar_height)
                        pygame.draw.rect(content_surface, (100, 200, 100), bar_fill, border_radius=5)
                    
                    # 진행 상황 텍스트
                    progress_text = font_small.render(f"{progress}/{goal} ({progress_pct}%)", True, (255, 255, 255))
                    text_rect = progress_text.get_rect(center=(bar_x + bar_width // 2, bar_y + bar_height // 2))
                    content_surface.blit(progress_text, text_rect)
                
                # 보상 정보
                reward_y = card_rect.y + 100 if is_active else card_rect.y + 70
                reward_text = f"골드 {quest.get('reward_gold', 0)} 개"
                reward_surface = font_small.render(reward_text, True, (255, 230, 100))
                content_surface.blit(reward_surface, (card_rect.x + 15, reward_y))
                
                y_offset += card_height + 15
        
        # 콘텐츠 영역 스크롤
        self.popup_max_scroll = max(0, y_offset - content_area.height)
        screen.blit(content_surface, (content_area.x, content_area.y), 
                   (0, self.popup_scroll_offset, content_area.width, content_area.height))
        
        # 스크롤바
        if self.popup_max_scroll > 0:
            sb_h = max(30, int(content_area.height * (content_area.height / y_offset)))
            sb_y = content_area.y + int((content_area.height - sb_h) * (self.popup_scroll_offset / self.popup_max_scroll))
            sb = pygame.Rect(popup_x + popup_width - 15, sb_y, 8, sb_h)
            pygame.draw.rect(screen, (150, 150, 180), sb, border_radius=4)
            pygame.draw.rect(screen, (100, 100, 140), sb, 1, border_radius=4)
    
    def open_dungeon_popup(self):
        """던전 팝업 열기"""
        self.dungeon_system.open_dungeon_popup()
    
    def open_raid_popup(self):
        """레이드 팝업 열기"""
        self.raid_system.open_raid_popup()
    
    def open_achievement_popup(self):
        """업적 팝업 열기"""
        self.load_achievements_data()  # 최신 업적 데이터를 로드
        self.active_popup = 'achievement'
    
    def open_inventory_popup(self):
        """인벤토리 팝업 열기"""
        self.active_popup = 'inventory'
    
    def enter_dungeon(self, dungeon_id):
        """던전 입장"""
        self.dungeon_system.enter_dungeon(dungeon_id)
    
    def exit_dungeon(self):
        """던전 퇴장"""
        self.dungeon_system.exit_dungeon()
    
    def spawn_dungeon_monster(self):
        """던전 몬스터 소환"""
        self.dungeon_system.spawn_dungeon_monster()
    
    def attack_dungeon_monster(self):
        """던전 몬스터 공격"""
        self.dungeon_system.attack_dungeon_monster()
    
    def on_dungeon_monster_killed(self):
        """던전 몬스터 처치 이벤트"""
        self.dungeon_system.on_dungeon_monster_killed()
    
    def open_title_popup(self):
        """칭호 팝업 열기"""
        self.active_popup = 'title'
    
    def open_shop_popup(self):
        """상점 팝업 열기"""
        self.active_popup = 'shop'
    
    def open_black_merchant_shop(self):
        """암상인 상점 열기"""
        self.active_popup = 'black_merchant_shop'
    
    def open_market_popup(self):
        """상점 팝업 열기"""
        self.active_popup = 'market'
    
    def open_hall_of_fame_popup(self):
        """명예의 전당 팝업 열기"""
        self.active_popup = 'hall_of_fame'
    
    def open_settings_popup(self):
        """설정 팝업 열기"""
        self.active_popup = 'settings'
    
    def open_build_popup(self):
        """빌드(스킬트리) 팝업 열기"""
        self.active_popup = 'build'
    
    def close_popup(self):
        """팝업 닫기"""
        # 설정 팝업인 경우 설정 저장
        if self.active_popup == 'settings':
            self.settings_manager.save_settings()
        self.active_popup = None
    
    def buy_skill(self, skill_id):
        """스킬 구매"""
        skills = self.get_skill_list()
        skill = next((s for s in skills if s['id'] == skill_id), None)
        
        if not skill:
            return
        
        # 스킬 중복 구매 여부 확인
        if self.has_skill(skill_id):
            self.add_notification(f"스킬 {skill['name']}을(를) 이미 보유하고 있습니다.", 2.0, (255, 200, 100))
            return
        
        # 가격 타입에 따라 자금 확인 및 차감
        price_type = skill.get('shop_price_type', 'diamond')
        gold_price = skill.get('shop_gold_price', 0)
        diamond_price = skill.get('shop_diamond_price', skill['price'])
        
        if price_type == 'gold':
            if self.gold < gold_price:
                self.add_notification(f"골드가 부족합니다. 필요: {gold_price:,}, 보유: {self.gold:,}", 2.0, (255, 100, 100))
                return
            self.gold -= gold_price
        elif price_type == 'diamond':
            if self.diamond < diamond_price:
                self.add_notification(f"다이아가 부족합니다. 필요: {diamond_price:,}, 보유: {self.diamond:,}", 2.0, (255, 100, 100))
                return
            self.diamond -= diamond_price
        elif price_type == 'both':
            if self.gold < gold_price or self.diamond < diamond_price:
                self.add_notification(f"자금이 부족합니다. 골드: {gold_price:,}, 다이아: {diamond_price:,}", 2.0, (255, 100, 100))
                return
            self.gold -= gold_price
            self.diamond -= diamond_price
        
        # DB 업데이트
        self.update_gold_db()
        
        # 소유한 스킬 목록에 추가 (중복 구매 방지)
        self.owned_skills.append(skill)
        self.save_skills()
        
        self.add_notification(f"스킬 구매 완료: {skill['name']}", 2.0, (100, 255, 100))
        # 팝업은 닫지 않고 계속 쇼핑 가능하도록 유지
    
    def equip_skill_to_slot(self, slot_idx):
        """스킬을 슬롯에 장착"""
        if self.dragging_skill:
            # 드래그 중인 스킬 장착
            old_skill = self.equipped_skills[slot_idx]
            self.equipped_skills[slot_idx] = self.dragging_skill
            
            # 드래그 중인 스킬 장착 시 이전 스킬 처리
            if self.dragging_from == 'equipped' and old_skill:
                # 유물 상태 유지 여부 확인
                pass
            
            self.dragging_skill = None
            self.dragging_from = None
            self.save_skills()
            print(f"스킬 장착 완료")
    
    def cancel_skill_purchase(self):
        """스킬 구매 취소 (환불)"""
        if self.pending_skill:
            # 다이아몬드 환불
            self.diamond += self.pending_skill['price']
            self.update_gold_db()
            self.pending_skill = None
    
    def calculate_potion_price(self, potion_id, base_price):
        """포션 가격 계산 (할인 적용)"""
        # 포션의 기본 가격 (기본 가격은 DB에서 가져옴)
        price = base_price
        
        # 총 신용 점수에 따른 할인 (신용 점수 1당 1% 할인)
        total_credit = self.total_credit
        
        # [직업] 암상인 여부 확인, 기본 할인 10% 추가 적용
        base_discount = 0
        if self.character_job in ['암상인', '상인', '도적', '기사', '마법사', '사제']:
            base_discount = 0.1
        
        if total_credit > 0:
            discount_rate = min(total_credit, 90) / 100  # 최대 90% 할인
            price = int(price * (1 - discount_rate - base_discount))
        elif base_discount > 0:
            price = int(price * (1 - base_discount))
        
        return max(1, price)  # 최소 1원
    
    def buy_potion(self, potion_id):
        """포션 구매 (DB에 인벤토리 저장)"""
        # DB에서 아이템 정보 가져오기
        potion_data = self.db.get_item_by_id(potion_id)
        if not potion_data:
            print(f"아이템 정보를 찾을 수 없습니다: {potion_id}")
            return
        
        # 현재 포션 가격 계산
        current_price = self.calculate_potion_price(potion_id, potion_data['base_price'])
        
        # 골드 부족 여부 확인
        if self.gold < current_price:
            print(f"골드가 부족합니다. 필요: {current_price}, 보유: {int(self.gold)}")
            return
        
        # 인벤토리에 이미 있는지 확인
        if potion_id in self.inventory:
            # 이미 있는 아이템 개수 (DB에서 max_stack 확인)
            max_stack = potion_data.get('max_stack', 99)
            if self.inventory[potion_id]['count'] >= max_stack:
                print(f"{potion_data['name']}을(를) 이미 {max_stack}개까지 보유하고 있습니다.")
                return
            self.inventory[potion_id]['count'] += 1
        else:
            # 새로운 아이템 추가
            self.inventory[potion_id] = {
                'name': potion_data['name'],
                'count': 1,
                'auto_use': False,
                'threshold': 0.5,  # HP/MP 50% 이하일 때 자동 사용
                'heal_hp': potion_data.get('heal_hp', 0),
                'heal_mp': potion_data.get('heal_mp', 0)
            }
        
        # [권력가] 상점 10% 할인
        if self.character_job == '권력가':
            current_price = int(current_price * 0.9)
        
        # 골드 차감
        self.gold -= current_price
        self.update_gold_db()
        
        # 인벤토리 DB 저장
        save_id = self.character['id'] if self.character else self.user['id']
        use_character_id = self.character is not None
        self.db.save_inventory_item(
            save_id,
            potion_id,
            self.inventory[potion_id]['count'],
            self.inventory[potion_id]['auto_use'],
            self.inventory[potion_id]['threshold'],
            use_character_id=use_character_id
        )
        
        print(f"{potion_data['name']} 구매 완료! (개수: {self.inventory[potion_id]['count']}개, 가격: {current_price}골드)")
    
    def buy_potion_bulk(self, potion_id, count):
        """포션 일괄 구매 (1개, 10개, 100개)"""
        # DB에서 아이템 정보 가져오기
        potion_data = self.db.get_item_by_id(potion_id)
        if not potion_data:
            print(f"아이템 정보를 찾을 수 없습니다: {potion_id}")
            return
        
        # 현재 포션 가격 계산 (단가)
        unit_price = self.calculate_potion_price(potion_id, potion_data['base_price'])
        
        # [권력가] 상점 10% 할인
        if self.character_job == '권력가':
            unit_price = int(unit_price * 0.9)
        
        # 총 가격 계산
        total_price = unit_price * count
        
        # 골드 부족 여부 확인
        if self.gold < total_price:
            self.add_notification(f"골드가 부족합니다! (필요: {self.format_number(total_price)})", 2.0, (255, 100, 100))
            print(f"골드가 부족합니다. 필요: {total_price}, 보유: {int(self.gold)}")
            return
        
        # 인벤토리 최대 수량 확인
        max_stack = potion_data.get('max_stack', 999)
        current_count = self.inventory.get(potion_id, {}).get('count', 0)
        
        # 구매 가능한 수량 계산
        available_space = max_stack - current_count
        if available_space <= 0:
            self.add_notification(f"{potion_data['name']}을(를) 더 이상 보유할 수 없습니다. (최대: {max_stack}개)", 2.0, (255, 100, 100))
            return
        
        # 실제 구매 수량 (공간이 부족하면 가능한 만큼만)
        actual_count = min(count, available_space)
        actual_total_price = unit_price * actual_count
        
        # 인벤토리 업데이트
        if potion_id in self.inventory:
            self.inventory[potion_id]['count'] += actual_count
        else:
            # 새로운 아이템 추가
            self.inventory[potion_id] = {
                'name': potion_data['name'],
                'count': actual_count,
                'auto_use': False,
                'threshold': 0.5,
                'heal_hp': potion_data.get('heal_hp', 0),
                'heal_mp': potion_data.get('heal_mp', 0)
            }
        
        # 골드 차감
        self.gold -= actual_total_price
        self.update_gold_db()
        
        # 인벤토리 DB 저장
        character_id = self.character['id'] if self.character else self.user['id']
        user_id = self.user['id']
        self.db.save_inventory_item(
            character_id,
            user_id,
            potion_id,
            self.inventory[potion_id]['count'],
            self.inventory[potion_id]['auto_use'],
            self.inventory[potion_id]['threshold']
        )
        
        # 알림 표시
        if actual_count < count:
            self.add_notification(f"{potion_data['name']} {actual_count}개 구매 (공간 부족)", 2.0, (255, 200, 100))
        else:
            self.add_notification(f"{potion_data['name']} {actual_count}개 구매 완료!", 2.0, (100, 255, 100))
        
        print(f"{potion_data['name']} {actual_count}개 구매 완료! (총 가격: {actual_total_price}골드)")
    
    def use_potion(self, potion_id):
        """포션 사용"""
        # 부활의 시약은 죽었을 때만 사용 가능
        if potion_id == 'reagent_potion_01':
            if not self.is_dead:
                self.add_notification("부활의 시약은 사망 시에만 사용할 수 있습니다.", 2.0, (255, 100, 100))
                return
            
            if potion_id not in self.inventory or self.inventory[potion_id]['count'] <= 0:
                return
            
            # 부활 처리
            self.is_dead = False
            self.player_hp = self.player_max_hp
            self.player_mp = self.player_max_mp
            self.death_timer = 0
            
            # 원래 능력치 복원
            if hasattr(self, 'original_max_hp'):
                delattr(self, 'original_max_hp')
            if hasattr(self, 'original_max_mp'):
                delattr(self, 'original_max_mp')
            if hasattr(self, 'original_attack'):
                delattr(self, 'original_attack')
            
            # 능력치 재계산
            self.calculate_total_stats()
            
            # 아이템 개수 감소
            character_id = self.character['id'] if self.character else self.user['id']
            user_id = self.user['id']
            self.inventory[potion_id]['count'] -= 1
            if self.inventory[potion_id]['count'] > 0:
                self.db.save_inventory_item(
                    character_id,
                    user_id,
                    potion_id,
                    self.inventory[potion_id]['count'],
                    self.inventory[potion_id]['auto_use'],
                    self.inventory[potion_id]['threshold']
                )
            else:
                self.db.save_inventory_item(character_id, user_id, potion_id, 0, False, 0.5)
                del self.inventory[potion_id]
            
            # DB 저장
            self.save_all_data()
            
            # 알림
            self.add_notification("부활의 시약으로 부활했습니다!", 3.0, (100, 255, 100))
            self.floating_messages.append(('부활!', self.width // 2 - 50, 200, 3.0, (255, 215, 0)))
            return
        
        # 플레이어가 죽었으면 일반 아이템 사용 불가
        if self.is_dead:
            self.add_notification("플레이어가 죽었으면 아이템을 사용할 수 없습니다.", 2.0, (255, 100, 100))
            return
        
        if potion_id not in self.inventory or self.inventory[potion_id]['count'] <= 0:
            return
        
        potion = self.inventory[potion_id]
        
        # 재료 아이템은 사용 불가 (예: 강화 재료, 재료 아이템 등)
        if potion_id.startswith('material_'):
            return
        
        # item_type 확인 (potion 여부 확인)
        is_potion = potion.get('item_type') == 'potion'
        item_used = False  # 아이템 사용 여부 플래그
        
        # 체력 회복
        if potion.get('heal_hp', 0) > 0:
            if self.player_hp >= self.player_max_hp:
                print("체력이 이미 최대입니다.")
                if not is_potion:  # potion 유형이 아닐 때만
                    return
            else:
                heal_amount = potion['heal_hp']
                
                # [연금술사] 금단의 혼합식: 체력 물약 회복량 +50 + 신앙 숙련도당 +10
                if self.character_job == '연금술사':
                    faith_data = self.job_proficiency.get('faith', {})
                    faith_level = faith_data.get('level', 0) if isinstance(faith_data, dict) else 0
                    bonus_heal = 50 + faith_level * 10
                    heal_amount += bonus_heal
                
                self.player_hp = min(self.player_hp + heal_amount, self.player_max_hp)
                print(f"체력 {heal_amount} 회복! (현재: {self.player_hp}/{self.player_max_hp})")
                item_used = True
        
        # 마나 회복
        if potion.get('heal_mp', 0) > 0:
            if self.player_mp >= self.player_max_mp:
                print("마나가 이미 최대입니다.")
                if not is_potion:  # potion 유형이 아닐 때만
                    return
            else:
                self.player_mp = min(self.player_mp + potion['heal_mp'], self.player_max_mp)
                print(f"마나 {potion['heal_mp']} 회복! (현재: {self.player_mp}/{self.player_max_mp})")
                item_used = True
        
        # item_type이 'potion'일 경우 처리 (최종 사용 처리)
        if is_potion:
            item_used = True
            # 이름/효과 출력 추가 (최종 사용 처리 시 출력)
            if potion.get('name'):
                print(f"{potion['name']} 사용!")
        
        # 아이템 사용 여부 확인
        if not item_used:
            return
        
        # 아이템 개수 감소
        self.inventory[potion_id]['count'] -= 1
        
        # DB 저장
        character_id = self.character['id'] if self.character else self.user['id']
        user_id = self.user['id']
        if self.inventory[potion_id]['count'] > 0:
            self.db.save_inventory_item(
                character_id,
                user_id,
                potion_id,
                self.inventory[potion_id]['count'],
                self.inventory[potion_id]['auto_use'],
                self.inventory[potion_id]['threshold']
            )
        else:
            # 0개일 때는 DB에서 삭제
            self.db.save_inventory_item(character_id, user_id, potion_id, 0, False, 0.5)
        
        # 0개일 때는 인벤토리에서 삭제
        if self.inventory[potion_id]['count'] <= 0:
            del self.inventory[potion_id]
    
    def toggle_potion_auto_use(self, potion_id):
        """포션 자동 사용 토글"""
        if potion_id in self.inventory:
            self.inventory[potion_id]['auto_use'] = not self.inventory[potion_id]['auto_use']
            status = "활성화" if self.inventory[potion_id]['auto_use'] else "비활성화"
            
            # 포션 자동 사용 활성화 시 임계값 설정
            if self.inventory[potion_id]['auto_use']:
                self.inventory[potion_id]['threshold'] = self.potion_auto_use_threshold
            
            # DB 저장
            character_id = self.character['id'] if self.character else self.user['id']
            user_id = self.user['id']
            self.db.save_inventory_item(
                character_id,
                user_id,
                potion_id,
                self.inventory[potion_id]['count'],
                self.inventory[potion_id]['auto_use'],
                self.inventory[potion_id]['threshold']
            )
            
            print(f"{self.inventory[potion_id]['name']} 포션 자동 사용 {status}")
    
    def check_auto_use_potions(self):
        """포션 자동 사용 여부 확인"""
        for potion_id, potion in list(self.inventory.items()):
            if not potion['auto_use'] or potion['count'] <= 0:
                continue
            
            # 체력 회복 처리
            if potion.get('heal_hp', 0) > 0:
                hp_percent = self.player_hp / self.player_max_hp if self.player_max_hp > 0 else 1
                if hp_percent <= potion['threshold']:
                    self.use_potion(potion_id)
            
            # 마나 회복 처리
            if potion.get('heal_mp', 0) > 0:
                mp_percent = self.player_mp / self.player_max_mp if self.player_max_mp > 0 else 1
                if mp_percent <= potion['threshold']:
                    self.use_potion(potion_id)
    
    def has_skill(self, skill_id):
        """특정 스킬을 보유하고 있는지 확인"""
        # 충격파와 같은 스킬 또는 소유한 스킬 확인
        return (any(skill and skill['id'] == skill_id for skill in self.equipped_skills) or
                any(skill['id'] == skill_id for skill in self.owned_skills))
    
    def apply_skill_effects_on_attack(self):
        """공격 시 스킬 효과 적용"""
        # 일격필살: 100회 공격 시 발동
        if self.has_skill('one_hit_teacher'):
            self.skill_hit_count += 1
            if self.skill_hit_count >= 100:
                self.skill_power_buff_remaining = 10
                self.skill_hit_count = 0
        
        # 콤보 마스터: 5회 공격 시마다 50% 확률
        if self.has_skill('combo_master'):
            if self.total_clicks % 5 == 0:
                # 콤보 효과 적용 (예: 추가 데미지)
                pass
    
    def save_skills(self):
        """스킬 정보를 DB에 저장"""
        # 충격파와 같은 스킬 저장
        for i, skill in enumerate(self.equipped_skills):
            skill_id = skill['id'] if skill else None
            self.db.save_player_skill(self.user['id'], i, skill_id)
        
        # 소유한 스킬 저장 (장착한 스킬과 합침)
        import json
        equipped_skill_ids = [skill['id'] for skill in self.equipped_skills if skill]
        owned_skill_ids = [skill['id'] for skill in self.owned_skills]
        
        # 중복 제거 후 저장
        all_owned_ids = list(set(owned_skill_ids + equipped_skill_ids))
        self.db.save_owned_skills(self.user['id'], json.dumps(all_owned_ids))
    
    def load_skills(self):
        """스킬 정보를 DB에서 로드"""
        player_skills = self.db.load_player_skills(self.user['id'])
        
        # 장착 스킬 초기화
        self.equipped_skills = [None] * 8
        
        # DB에서 로드한 플레이어 스킬 정보와 전체 스킬 목록을 가져옴
        all_skills = self.get_skill_list()
        
        # 직업 패시브 스킬 추가 (get_skill_list에서 제외되었을 수 있음)
        job_passive_skills_list = []
        for job_name, passive_info in self.job_passive_skills.items():
            job_passive_skills_list.append({
                'id': passive_info['effect'],
                'name': passive_info['name'],
                'description': passive_info['description'],
                'icon': 'icons/skills/' + passive_info['effect'] + '.png',
                'type': 'passive',
                'price': 0  # 직업 패시브 스킬은 가격 없음
            })
        
        # 전체 스킬 + 직업 패시브 스킬 목록 생성
        all_skills_with_passive = all_skills + job_passive_skills_list
        equipped_skill_ids = set()  # 충격파와 같은 스킬 ID 집합
        
        for skill_data in player_skills:
            slot_index = skill_data['slot_index']
            if 0 <= slot_index < 8:
                # 스킬 ID에 해당하는 스킬 객체 찾기
                skill = next((s for s in all_skills_with_passive if s['id'] == skill_data['skill_id']), None)
                if skill:
                    self.equipped_skills[slot_index] = skill
                    equipped_skill_ids.add(skill['id'])
        
        # 소유한 스킬 로드
        import json
        owned_data = self.db.load_owned_skills(self.user['id'])
        owned_skill_ids = set()
        
        if owned_data:
            try:
                owned_skill_ids = set(json.loads(owned_data))
            except:
                pass
        
        # 같은 스킬 또는 소유한 스킬 합침 (중복 제거)
        all_owned_ids = owned_skill_ids | equipped_skill_ids
        self.owned_skills = [s for s in all_skills_with_passive if s['id'] in all_owned_ids]
        
        self.add_system_log(f"장착: {len([s for s in self.equipped_skills if s])}개, 소유: {len(self.owned_skills)}개 스킬 로드")
    
    def load_inventory(self):
        """인벤토리 DB에서 로드 (캐릭터별)"""
        load_id = self.character['id'] if self.character else self.user['id']
        use_character_id = self.character is not None
        inventory_items = self.db.load_player_inventory(load_id, use_character_id=use_character_id)
        
        # 인벤토리 초기화
        self.inventory = {}
        
        # DB에서 로드한 플레이어 인벤토리 아이템 추가
        for item_data in inventory_items:
            self.inventory[item_data['item_id']] = {
                'name': item_data['name'],
                'count': item_data['count'],
                'auto_use': bool(item_data['auto_use']),
                'threshold': float(item_data['threshold']),
                'heal_hp': item_data.get('heal_hp', 0),
                'heal_mp': item_data.get('heal_mp', 0)
            }
        
        self.add_system_log(f"{len(self.inventory)}개 인벤토리 아이템 로드")
    
    def save_inventory(self):
        """인벤토리 DB에 저장 (캐릭터별)"""
        character_id = self.character['id'] if self.character else self.user['id']
        user_id = self.user['id']
        
        for item_id, item_data in self.inventory.items():
            self.db.save_inventory_item(
                character_id,
                user_id,
                item_id,
                item_data['count'],
                item_data['auto_use'],
                item_data['threshold']
            )
    
    def purchase_first_pack(self):
        """첫 번째 팩 구매"""
        # 다이아몬드 부족 확인
        if self.diamond < 500:
            self.add_notification("다이아몬드가 부족합니다! (필요: 500개)", 3.0, (255, 100, 100))
            self.floating_messages.append(("다이아몬드 부족!", self.width // 2 - 80, 300, 2.0, (255, 100, 100)))
            print(f"다이아몬드 부족 (현재: {self.diamond}, 필요: 500)")
            return
        
        # 다이아몬드 차감
        self.diamond -= 500
        
        # 1. A등급 용병 뽑기
        a_grade_merc = self.draw_mercenary_card('A')
        if len(self.mercenaries) < 3:
            self.mercenaries.append(a_grade_merc)
            self.add_notification(f"A등급 용병 [{a_grade_merc['name']}] 획득!", 3.0, (255, 215, 0))
        else:
            # 업데이트 (기존 용병 교체)
            old_merc = self.mercenaries[0]
            self.mercenaries[0] = a_grade_merc
            self.add_notification(f"A등급 용병 [{a_grade_merc['name']}] 획득! (기존 용병 교체)", 3.0, (255, 215, 0))
        
        # 2. 전설 등급 무기 하나 획득
        slot_key = 'main_weapon'  # 무기 슬롯
        slot_name = self.equipment_slots[slot_key]
        
        # 전설 등급 아이템 설정
        rarity_id = 'legendary'
        rarity_color = (255, 165, 0)
        multiplier = 2.5
        
        # 전설 등급 아이템 능력치 생성
        stats = self.generate_random_stats(multiplier)
        
        # 판타지 이름 생성 (ItemSystem 사용)
        fantasy_name = self.item_system.generate_fantasy_name()
        item_name = fantasy_name
        
        # 음악 재생 목록
        if slot_key in self.equipped_items:
            old_item_id = self.equipped_items[slot_key]['id']
            self.db.delete_equipment(old_item_id)
        
        # DB에 새 아이템 추가
        stats_with_rarity = {k: v for k, v in stats.items()}
        stats_with_rarity['rarity_name'] = rarity_id
        stats_with_rarity['rarity_color'] = rarity_color
        
        # 캐릭터 ID와 사용자 ID 결정
        character_id = self.character['id'] if self.character else self.user['id']
        user_id = self.user['id']
        
        new_item_id = self.db.add_equipment(
            character_id,
            user_id,
            slot_key,
            item_name,
            **stats_with_rarity
        )
        
        # 새 아이템 장착
        new_item = {
            'id': new_item_id,
            'slot_name': slot_key,
            'item_name': item_name,
            'rarity_name': rarity_id,
            'rarity_color': rarity_color,
            **stats
        }
        self.equipped_items[slot_key] = new_item
        self.calculate_total_stats()
        
        # 알림 및 플로팅 메시지
        self.add_notification(f"전설 등급 무기 [{item_name}] 획득!", 3.0, (255, 165, 0))
        self.floating_messages.append(("전설 등급 무기 획득!", self.width // 2 - 100, 300, 2.0, (255, 215, 0)))
        
        # 첫 번째 구매 완료 상태 저장
        self.first_purchase_pack_purchased = True
        
        # 첫 번째 구매 완료 상태 저장
        self.save_mercenaries()
        self.save_equipment()  # 장착 아이템 저장
        self.db.save_first_purchase_pack_status(self.user['id'], True)
        
        # 골드/다이아몬드 업데이트
        self.update_gold_db()
        
        print(f"첫 번째 팩 구매 완료 (A등급 용병 + 전설 등급 무기)")
    
    def save_mercenaries(self):
        """용병 데이터 저장 (캐릭터별)"""
        import json
        save_id = self.character['id'] if self.character else self.user['id']
        use_character_id = self.character is not None
        
        mercenary_data = json.dumps({
            'mercenaries': self.mercenaries,
            'draw_count': self.mercenary_draw_count
        })
        self.db.save_mercenary_data(save_id, mercenary_data, use_character_id=use_character_id)
    
    def load_mercenaries(self):
        """용병 데이터 로드 (캐릭터별)"""
        import json
        load_id = self.character['id'] if self.character else self.user['id']
        use_character_id = self.character is not None
        mercenary_data = self.db.get_mercenary_data(load_id, use_character_id=use_character_id)
        if mercenary_data:
            try:
                data = json.loads(mercenary_data)
                self.mercenaries = data.get('mercenaries', [])
                self.mercenary_draw_count = data.get('draw_count', 0)
                self.add_system_log(f"{len(self.mercenaries)}명의 용병을 불러왔습니다.")
            except:
                self.mercenaries = []
                self.mercenary_draw_count = 0
    
    def draw_popup(self, screen):
        """팝업 창 그리기 (화면+마우스 입력 차단)"""
        if not self.active_popup:
            return
        
        popup_width = 600
        popup_height = 500
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        
        # 배경 오버레이 (화면 어둡게)
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        
        # 팝업 창 배경
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        self.popup_rect = popup_rect
        
        # 배경 (둥근 모서리)
        pygame.draw.rect(screen, (30, 30, 45), popup_rect, border_radius=10)
        
        # 테두리 (밝은 녹색)
        pygame.draw.rect(screen, (100, 255, 100), popup_rect, 3, border_radius=10)
        
        font_title = self.korean_font_xl
        font_text = self.korean_font_medium
        font_small = self.korean_font_small
        
        # 닫기 버튼 표시 (ESC 키로 닫기)
        
        if self.active_popup == 'conqueror':
            # 정복자 팝업
            title = font_title.render('정복자', True, (255, 215, 100))
            screen.blit(title, (popup_x + popup_width//2 - title.get_width()//2, popup_y + 10))
            
            # 미사용 포인트 고정 표시 (상단 우측)
            points_text = font_text.render(f'미사용 포인트: {self.available_conqueror_points}', True, (200, 220, 255))
            screen.blit(points_text, (popup_x + popup_width - points_text.get_width() - 20, popup_y + 12))
            
            # 탭 시스템 초기화
            if not hasattr(self, 'conqueror_tab'):
                self.conqueror_tab = '기본'
            
            # 탭 버튼 그리기 (고정 위치, 팝업 내부)
            tab_width = (popup_width - 40) // 4
            tab_height = 35
            tab_y = popup_y + 50
            tabs = ['기본', '공격', '방어', '지원']
            
            mouse_pos = pygame.mouse.get_pos()
            for i, tab_name in enumerate(tabs):
                tab_x = popup_x + 20 + i * tab_width
                tab_rect = pygame.Rect(tab_x, tab_y, tab_width, tab_height)
                
                # 탭 배경
                if self.conqueror_tab == tab_name:
                    pygame.draw.rect(screen, (60, 70, 90), tab_rect)
                    pygame.draw.line(screen, (100, 140, 200), (tab_x, tab_y + tab_height - 2), 
                                   (tab_x + tab_width, tab_y + tab_height - 2), 3)
                else:
                    pygame.draw.rect(screen, (40, 50, 70), tab_rect)
                
                # 탭 텍스트
                tab_text = font_small.render(tab_name, True, (200, 200, 200) if self.conqueror_tab == tab_name else (150, 150, 150))
                text_x = tab_x + tab_width//2 - tab_text.get_width()//2
                text_y = tab_y + tab_height//2 - tab_text.get_height()//2
                screen.blit(tab_text, (text_x, text_y))
                
                # 탭 클릭 영역 저장
                setattr(self, f'conqueror_tab_{tab_name}_rect', tab_rect)
            
            # 내용 영역 (탭 아래부터 시작)
            content_y = tab_y + tab_height + 10
            content_area = pygame.Rect(popup_x + 20, content_y, popup_width - 40, popup_height - (content_y - popup_y) - 20)
            
            # 스크롤 오프셋 계산 및 적용
            content_surface = pygame.Surface((content_area.width, max(content_area.height, popup_height * 2)), pygame.SRCALPHA)
            content_surface.fill((255, 255, 255, 0))
            
            y_offset = 10
            TITLE_HEIGHT = content_y - popup_y + 10
            BUTTON_MARGIN = 20
            
            # 탭별 스탯 분류
            all_stats = {
                '기본': [
                    ('hp', '체력', self.conqueror_hp, 1000, 10, 'value', (255, 252, 252), (220, 200, 200)),
                    ('mp', '마력', self.conqueror_mp, 1000, 5, 'value', (252, 252, 255), (200, 200, 220)),
                    ('regeneration', '재생', self.conqueror_regeneration, 10, 66.1, 'value', (255, 250, 255), (220, 180, 220)),
                    ('luck', '행운', self.conqueror_luck, 10, 1, 'percent', (255, 252, 255), (220, 200, 220)),
                ],
                '공격': [
                    ('strength', '근력', self.conqueror_strength, 500, 10, 'value', (255, 250, 250), (220, 180, 180)),
                    ('critical', '치명', self.conqueror_critical, 10, 1, 'percent', (255, 245, 245), (220, 170, 170)),
                    ('penetration', '불굴', self.conqueror_penetration, 10, 1, 'percent', (245, 245, 255), (170, 170, 220)),
                ],
                '방어': [
                    ('resistance', '저항', self.conqueror_resistance, 100 if self.scarecrow_level > 500 else 10, 0.5, 'percent', (250, 245, 255), (200, 170, 220)),
                ] + ([('defense', '방어도', self.conqueror_defense, 100, 10, 'value', (240, 240, 255), (190, 190, 220))] if self.scarecrow_level > 1000 else []) + ([('evasion', '회피', self.conqueror_evasion, 40, 0.5, 'percent', (245, 250, 255), (185, 200, 225))] if self.scarecrow_level > 1500 else []),
                '지원': [
                    ('thievery', '도벽', self.conqueror_thievery, 100, 10, 'value', (250, 255, 250), (180, 220, 180)),
                    ('experience', '경험', self.conqueror_experience, 100, 10, 'value', (250, 250, 255), (180, 180, 220)),
                    ('credit', '신용', self.conqueror_credit, 10, 1, 'percent', (250, 255, 255), (180, 220, 220)),
                    ('greed', '인색', self.conqueror_greed, 10, 1, 'percent', (255, 255, 245), (220, 220, 170)),
                ]
            }
            
            stats = all_stats.get(self.conqueror_tab, [])
            
            # 이전 탭의 버튼 rect 모두 제거 (탭 변경 시 겹침 방지)
            all_stat_ids = ['hp', 'mp', 'strength', 'thievery', 'experience', 'regeneration', 
                           'luck', 'credit', 'critical', 'greed', 'penetration', 'resistance', 'defense', 'evasion']
            for stat_id in all_stat_ids:
                if hasattr(self, f'conqueror_{stat_id}_button_rect'):
                    delattr(self, f'conqueror_{stat_id}_button_rect')
            
            for stat_id, stat_name, stat_val, max_points, multiplier, display_format, bg, border in stats:
                # 사용 가능 여부 판단
                can_upgrade = self.available_conqueror_points > 0 and stat_val < max_points
                
                # 스킬 카드 - 사용 가능/불가능 상태에 따라 배경색 변경
                card = pygame.Rect(10, y_offset, content_area.width - 20, 55)
                if can_upgrade:
                    # 사용 가능 - 밝은 배경
                    pygame.draw.rect(content_surface, (40, 50, 65), card, border_radius=5)
                    pygame.draw.rect(content_surface, (100, 140, 200), card, 2, border_radius=5)
                else:
                    # 사용 불가 - 어두운 배경
                    pygame.draw.rect(content_surface, (25, 30, 40), card, border_radius=5)
                    pygame.draw.rect(content_surface, (60, 70, 85), card, 1, border_radius=5)
                
                # 아이콘 영역
                icon_size = 36
                icon_x = card.left + 10 + icon_size // 2  # 박스 왼쪽에서 10px 여백
                icon_y = y_offset + 27
                
                # 아이콘 파일명 매핑
                icon_files = {
                    'hp': 'PetBattle_Health.PNG',
                    'mp': 'Spell_Arcane_ManaTap.PNG',
                    'regeneration': 'Ability_Racial_Regeneratin.PNG',
                    'luck': 'INV_Misc_LuckyMoneyEnvelope.PNG',
                    'strength': 'Ability_Warrior_StrengthOfArms.PNG',
                    'critical': 'Ability_CriticalStrike.PNG',
                    'penetration': 'Spell_Holy_Power.PNG',
                    'resistance': 'Ability_TitanKeeper_ResidualCorruption.PNG',
                    'defense': 'Paladin_Protection.PNG',
                    'evasion': 'PetBattle_Speed.PNG',
                    'thievery': 'inv_misc_coinbag_special.PNG',
                    'experience': 'Achievement_GarrisonFollower_LevelUp.PNG',
                    'credit': 'INV_Misc_Coin_02.PNG',
                    'greed': 'Ability_Fixated_State_Green.PNG'
                }
                
                # 아이콘 이미지 로드 및 표시
                icon_loaded = False
                if stat_id in icon_files:
                    try:
                        icon_path = get_resource_path(f'images/icon/{icon_files[stat_id]}')
                        icon_img = pygame.image.load(icon_path).convert_alpha()
                        icon_img = pygame.transform.scale(icon_img, (icon_size, icon_size))
                        
                        # 사용 불가능할 때는 어둡게 처리
                        if not can_upgrade:
                            dark_surface = pygame.Surface((icon_size, icon_size), pygame.SRCALPHA)
                            dark_surface.fill((0, 0, 0, 150))
                            icon_img.blit(dark_surface, (0, 0))
                        
                        icon_rect = icon_img.get_rect(center=(icon_x, icon_y))
                        content_surface.blit(icon_img, icon_rect)
                        icon_loaded = True
                    except Exception as e:
                        print(f"아이콘 로드 실패 ({stat_id}): {e}")
                
                # 아이콘 로드 실패 시 기본 원형 배경
                if not icon_loaded:
                    icon_color = (80, 100, 140) if can_upgrade else (50, 60, 75)
                    border_color = (120, 160, 220) if can_upgrade else (80, 90, 110)
                    pygame.draw.circle(content_surface, icon_color, (icon_x, icon_y), 18)
                    pygame.draw.circle(content_surface, border_color, (icon_x, icon_y), 18, 2)
                
                # 스킬 이름
                text_x = icon_x + icon_size // 2 + 15  # 아이콘 우측 끝에서 15px 여백
                name_color = (230, 230, 250) if can_upgrade else (150, 160, 180)
                label = font_text.render(stat_name, True, name_color)
                content_surface.blit(label, (text_x, y_offset + 10))
                
                # 효과 표시 (k/m/b 형식 적용)
                effect_color = (180, 200, 230) if can_upgrade else (120, 130, 150)
                effect_value = stat_val * multiplier
                if display_format == 'percent':
                    effect = font_small.render(f'+{effect_value:.1f}%', True, effect_color)
                else:
                    # k/m/b 형식 적용
                    if effect_value >= 1_000_000_000:
                        effect_text = f'+{effect_value / 1_000_000_000:.1f}b'
                    elif effect_value >= 1_000_000:
                        effect_text = f'+{effect_value / 1_000_000:.1f}m'
                    elif effect_value >= 1_000:
                        effect_text = f'+{effect_value / 1_000:.1f}k'
                    else:
                        effect_text = f'+{effect_value:.1f}'
                    effect = font_small.render(effect_text, True, effect_color)
                content_surface.blit(effect, (text_x, y_offset + 32))
                
                # 레벨 표시 (오른쪽)
                level_color = (200, 220, 250) if can_upgrade else (140, 150, 170)
                level_text = font_small.render(f'{stat_val}/{max_points}', True, level_color)
                level_x = content_area.width - level_text.get_width() - 20
                content_surface.blit(level_text, (level_x, y_offset + 20))
                
                # 클릭 영역
                btn_rect = pygame.Rect(
                    popup_x + 10 + BUTTON_MARGIN,
                    popup_y + TITLE_HEIGHT + y_offset - self.popup_scroll_offset,
                    content_area.width - 20, 55
                )
                setattr(self, f'conqueror_{stat_id}_button_rect', btn_rect)
                y_offset += 65
            
            # 하단 정보 영역
            y_offset = max(y_offset, content_area.height - 100)
            
            # 총 포인트 표시
            total_points_used = (self.total_conqueror_points_earned - self.available_conqueror_points)
            total_info = pygame.Rect(10, y_offset, content_area.width - 20, 45)
            pygame.draw.rect(content_surface, (35, 40, 55), total_info, border_radius=8)
            pygame.draw.rect(content_surface, (100, 120, 150), total_info, 2, border_radius=8)
            
            total_text = font_text.render(f'총 {self.conqueror_tab} 포인트: {total_points_used}', True, (200, 210, 230))
            content_surface.blit(total_text, (20, y_offset + 13))
            y_offset += 55
            
            # 초기화 버튼
            reset_btn = pygame.Rect(10, y_offset, content_area.width - 20, 40)
            reset_btn_abs = pygame.Rect(
                popup_x + 10 + BUTTON_MARGIN,
                popup_y + TITLE_HEIGHT + y_offset - self.popup_scroll_offset,
                content_area.width - 20, 40
            )
            self.conqueror_reset_button_rect = reset_btn_abs
            reset_hovered = reset_btn_abs.collidepoint(mouse_pos)
            
            pygame.draw.rect(content_surface, (70, 40, 40) if reset_hovered else (50, 30, 30), reset_btn, border_radius=8)
            pygame.draw.rect(content_surface, (150, 80, 80), reset_btn, 2, border_radius=8)
            reset_text = font_text.render('초기화', True, (255, 200, 200))
            reset_text_rect = reset_text.get_rect(center=reset_btn.center)
            content_surface.blit(reset_text, reset_text_rect)
            y_offset += 50
            
            # 스크롤 영역
            self.popup_max_scroll = max(0, y_offset - content_area.height)
            screen.blit(content_surface, (content_area.x, content_area.y), 
                       (0, self.popup_scroll_offset, content_area.width, content_area.height))
            
            # 스크롤바
            if self.popup_max_scroll > 0:
                sb_h = max(30, int(content_area.height * (content_area.height / y_offset)))
                sb_y = content_area.y + int((content_area.height - sb_h) * (self.popup_scroll_offset / self.popup_max_scroll))
                sb = pygame.Rect(popup_x + popup_width - 15, sb_y, 8, sb_h)
                pygame.draw.rect(screen, (150, 150, 180), sb, border_radius=4)
                pygame.draw.rect(screen, (100, 100, 140), sb, 1, border_radius=4)
            
        elif self.active_popup == 'quest':
            self.draw_quest_popup_enhanced(screen)
        
        elif self.active_popup == 'build':
            self.draw_build_popup(screen)
        
        elif self.active_popup == 'lore':
            self.draw_lore_popup(screen)
        
        elif self.active_popup == 'dungeon':
            # 던전 팝업 확인
            popup_width = 900
            popup_height = 700
            popup_x = (self.width - popup_width) // 2
            popup_y = (self.height - popup_height) // 2
            
            popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
            self.popup_rect = popup_rect
            
            # 그라데이션 배경
            self.draw_gradient_rect(screen, popup_rect, (25, 30, 45), (15, 20, 35))
            pygame.draw.rect(screen, (100, 120, 180), popup_rect, 3, border_radius=12)
            
            # 던전 이름
            title = font_title.render('던전 팝업', True, (255, 255, 255))
            screen.blit(title, (popup_x + 20, popup_y + 15))
            
            # 던전 목록
            dungeons = [
                {
                    'id': 'sewer',
                    'name': '하수구',
                    'icon': 'Achievement_Dungeon_PlagueFall.PNG',
                    'level_req': 100,
                    'description': '하수구 던전입니다.',
                    'drops': ['철광석 (1~3개)', '녹슨 열쇠'],
                    'color': (50, 100, 180)
                },
                {
                    'id': 'forest',
                    'name': '숲속의 길',
                    'icon': 'Ability_Druid_Flourish.PNG',
                    'level_req': 250,
                    'description': '숲속의 길 던전입니다.',
                    'drops': ['철괴 (1~2개)', '나무 조각'],
                    'color': (40, 120, 60)
                },
                {
                    'id': 'cave',
                    'name': '동굴 깊숙한 곳',
                    'icon': 'ability_deathwing_cataclysm.PNG',
                    'level_req': 500,
                    'description': '동굴 깊숙한 곳 던전입니다.',
                    'drops': ['마정석 (5~10개)', '광물 조각'],
                    'color': (140, 100, 50)
                }
            ]
            
            # 던전 카드 크기 및 위치
            card_width = 850
            card_height = 150
            start_y = popup_y + 80
            padding = 20
            
            if not hasattr(self, 'dungeon_enter_buttons'):
                self.dungeon_enter_buttons = {}
            
            for i, dungeon in enumerate(dungeons):
                card_y = start_y + i * (card_height + padding)
                card_rect = pygame.Rect(popup_x + 25, card_y, card_width, card_height)
                
                # 던전 입장 가능 여부 확인
                can_enter = self.scarecrow_level >= dungeon['level_req']
                
                # 카드 배경
                if can_enter:
                    bg_color = (30, 35, 50)
                    border_color = dungeon['color']
                else:
                    bg_color = (20, 20, 25)
                    border_color = (60, 60, 60)
                
                pygame.draw.rect(screen, bg_color, card_rect, border_radius=10)
                pygame.draw.rect(screen, border_color, card_rect, 2, border_radius=10)
                
                # 던전 아이콘
                icon_text = font_title.render(dungeon['icon'], True, (255, 255, 255))
                screen.blit(icon_text, (card_rect.x + 20, card_rect.y + 50))
                
                # 던전 이름
                name_text = font_text.render(dungeon['name'], True, (255, 255, 255) if can_enter else (100, 100, 100))
                screen.blit(name_text, (card_rect.x + 100, card_rect.y + 20))
                
                # 던전 입장 조건
                if can_enter:
                    req_text = font_small.render(f"입장 조건: Lv {dungeon['level_req']} 이상", True, (100, 255, 100))
                else:
                    req_text = font_small.render(f"입장 조건: Lv {dungeon['level_req']} (현재: Lv {self.scarecrow_level})", True, (255, 100, 100))
                screen.blit(req_text, (card_rect.x + 100, card_rect.y + 50))
                
                # 던전 설명
                desc_text = font_small.render(dungeon['description'], True, (180, 180, 180))
                screen.blit(desc_text, (card_rect.x + 100, card_rect.y + 75))
                
                # 드롭 아이템
                drop_label = font_small.render('획득 아이템:', True, (255, 215, 100))
                screen.blit(drop_label, (card_rect.x + 100, card_rect.y + 100))
                
                drop_y = card_rect.y + 100
                for j, drop in enumerate(dungeon['drops']):
                    drop_text = font_small.render(f"{drop}", True, (200, 200, 200))
                    screen.blit(drop_text, (card_rect.x + 220 + j * 180, drop_y))
                
                # 던전 입장 버튼    
                if can_enter:
                    enter_btn = pygame.Rect(card_rect.x + card_width - 130, card_rect.y + 50, 110, 50)
                    pygame.draw.rect(screen, (50, 150, 50), enter_btn, border_radius=8)
                    pygame.draw.rect(screen, (100, 255, 100), enter_btn, 2, border_radius=8)
                    
                    btn_text = font_text.render('입장', True, (255, 255, 255))
                    btn_rect = btn_text.get_rect(center=enter_btn.center)
                    screen.blit(btn_text, btn_rect)
                    
                    # 버튼 저장
                    self.dungeon_enter_buttons[dungeon['id']] = enter_btn
                else:
                    # 잠금 표시
                    lock_btn = pygame.Rect(card_rect.x + card_width - 130, card_rect.y + 50, 110, 50)
                    pygame.draw.rect(screen, (50, 50, 50), lock_btn, border_radius=8)
                    pygame.draw.rect(screen, (80, 80, 80), lock_btn, 2, border_radius=8)
                    
                    lock_text = font_text.render('잠금', True, (150, 150, 150))
                    lock_rect = lock_text.get_rect(center=lock_btn.center)
                    screen.blit(lock_text, lock_rect)
        
        elif self.active_popup == 'dungeon_locked':
            title = font_title.render('던전 잠금', True, (255, 100, 100))
            screen.blit(title, (popup_x + 20, popup_y + 15))
            
            text1 = font_text.render('입장하려면 Lv 100 이상 필요', True, (200, 200, 200))
            screen.blit(text1, (popup_x + 50, popup_y + 100))
            
            text2 = font_text.render(f'현재 레벨: Lv {self.scarecrow_level}', True, (180, 180, 180))
            screen.blit(text2, (popup_x + 50, popup_y + 150))
        
        elif self.active_popup == 'raid':
            title = font_title.render('레이드 - 보스 전투', True, (255, 255, 255))
            screen.blit(title, (popup_x + 20, popup_y + 15))
            
            text1 = font_text.render('보스를 처치하면 보상을 얻습니다.', True, (200, 200, 200))
            screen.blit(text1, (popup_x + 50, popup_y + 100))
            
            text2 = font_small.render('(레이드 진행 중)', True, (150, 150, 150))
            screen.blit(text2, (popup_x + 50, popup_y + 150))
        
        elif self.active_popup == 'achievement':
            # 업적 창 크기 확인
            popup_width = 1200
            popup_height = 800
            popup_x = (self.width - popup_width) // 2
            popup_y = (self.height - popup_height) // 2
            
            # 팝업 (업적 창) 영역
            popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
            self.popup_rect = popup_rect
            
            # 배경 그라데이션
            self.draw_gradient_rect(screen, popup_rect, (18, 20, 28), (12, 14, 20))
            
            # 테두리 그리기
            pygame.draw.rect(screen, (120, 100, 50), popup_rect, 4, border_radius=10)
            pygame.draw.rect(screen, (180, 150, 80), popup_rect, 2, border_radius=10)
            
            # 헤더 영역 설정
            header_height = 65
            header_rect = pygame.Rect(popup_x, popup_y, popup_width, header_height)
            self.draw_gradient_rect(screen, header_rect, (35, 30, 22), (22, 18, 14))
            pygame.draw.line(screen, (180, 150, 80), (popup_x, popup_y + header_height), (popup_x + popup_width, popup_y + header_height), 2)
            
            # 제목
            title = font_title.render('업적', True, (255, 235, 180))
            title_shadow = font_title.render('업적', True, (60, 50, 30))
            screen.blit(title_shadow, (popup_x + 27, popup_y + 19))
            screen.blit(title, (popup_x + 25, popup_y + 17))
            
            # 업적 진행 (진행 바)
            total = len(self.achievements)
            completed = len(self.completed_achievements)
            complete_pct = int(completed/total*100) if total > 0 else 0
            
            # 업적 바 (진행도 표시)
            bar_width = 200
            bar_height = 22
            bar_x = popup_x + popup_width - bar_width - 30
            bar_y = popup_y + 22
            
            # 배경
            bar_bg = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
            pygame.draw.rect(screen, (20, 20, 25), bar_bg, border_radius=11)
            
            # 채우기
            if complete_pct > 0:
                fill_width = int(bar_width * complete_pct / 100)
                fill_rect = pygame.Rect(bar_x, bar_y, fill_width, bar_height)
                pygame.draw.rect(screen, (200, 160, 80), fill_rect, border_radius=11)
            
            # 테두리
            pygame.draw.rect(screen, (180, 150, 80), bar_bg, 2, border_radius=11)
            
            # 텍스트
            progress_text = font_small.render(f'{completed}/{total} ({complete_pct}%)', True, (255, 255, 255))
            text_rect = progress_text.get_rect(center=(bar_x + bar_width // 2, bar_y + bar_height // 2))
            screen.blit(progress_text, text_rect)
            
            # 업적 카테고리 패널
            left_panel_width = 220
            left_panel_x = popup_x + 15
            left_panel_y = popup_y + header_height + 15
            left_panel_height = popup_height - header_height - 30
            
            left_panel_rect = pygame.Rect(left_panel_x, left_panel_y, left_panel_width, left_panel_height)
            pygame.draw.rect(screen, (22, 24, 30), left_panel_rect, border_radius=8)
            pygame.draw.rect(screen, (80, 70, 50), left_panel_rect, 2, border_radius=8)
            
            # 업적 카테고리 목록
            categories = [
                ('all', '전체', '📋'),
                ('completed', '완료', '✔️'),
                ('incomplete', '미완료', '❌'),
            ]
            
            # 업적 카테고리 버튼
            if not hasattr(self, 'achievement_category_rects'):
                self.achievement_category_rects = {}
            
            cat_y = left_panel_y + 15
            cat_height = 45
            
            for cat_id, cat_name, cat_icon in categories:
                cat_rect = pygame.Rect(left_panel_x + 10, cat_y, left_panel_width - 20, cat_height)
                self.achievement_category_rects[cat_id] = cat_rect
                
                # 선택된 업적 카테고리 표시
                if self.achievement_category == cat_id:
                    pygame.draw.rect(screen, (80, 70, 40), cat_rect, border_radius=6)
                    pygame.draw.rect(screen, (180, 150, 80), cat_rect, 2, border_radius=6)
                    text_color = (255, 235, 180)
                else:
                    pygame.draw.rect(screen, (28, 30, 36), cat_rect, border_radius=6)
                    pygame.draw.rect(screen, (60, 55, 45), cat_rect, 1, border_radius=6)
                    text_color = (180, 180, 190)
                
                # 업적 아이콘 및 이름 텍스트
                icon_text = font_text.render(cat_icon, True, text_color)
                screen.blit(icon_text, (cat_rect.x + 15, cat_rect.y + 10))
                
                name_text = font_text.render(cat_name, True, text_color)
                screen.blit(name_text, (cat_rect.x + 50, cat_rect.y + 12))
                
                # 업적 개수 표시
                if cat_id == 'all':
                    count = total
                elif cat_id == 'completed':
                    count = completed
                else:  # incomplete
                    count = total - completed
                
                count_text = font_small.render(f'{count}', True, (150, 150, 160))
                count_rect = count_text.get_rect(right=cat_rect.right - 15, centery=cat_rect.centery)
                screen.blit(count_text, count_rect)
                
                cat_y += cat_height + 8
            
            # 업적 상세 내용 영역 (오른쪽 패널)
            content_area = pygame.Rect(left_panel_x + left_panel_width + 15, left_panel_y, 
                                      popup_width - left_panel_width - 45, left_panel_height)
            # 업적 상세 내용 배경
            pygame.draw.rect(screen, (22, 24, 30), content_area, border_radius=8)
            pygame.draw.rect(screen, (80, 70, 50), content_area, 2, border_radius=8)
            
            content_surface = pygame.Surface((content_area.width - 30, popup_height * 3))
            content_surface.fill((22, 24, 30))
            
            # 업적 필터링 (카테고리별)
            filtered_achievements = []
            for achievement in self.achievements:
                achievement_id = achievement['id']
                is_completed = achievement_id in self.completed_achievements
                
                if self.achievement_category == 'all':
                    filtered_achievements.append(achievement)
                elif self.achievement_category == 'completed' and is_completed:
                    filtered_achievements.append(achievement)
                elif self.achievement_category == 'incomplete' and not is_completed:
                    filtered_achievements.append(achievement)
            
            # 업적 상태 표시 (업적 진행도 - 오른쪽 패널)
            y_offset = 10
            achievement_height = 110
            
            # 업적 카드 목록 표시 (오른쪽 패널)
            for i, achievement in enumerate(filtered_achievements):
                
                achievement_id = achievement['id']
                is_completed = achievement_id in self.completed_achievements
                
                # 업적 카드
                card_rect = pygame.Rect(0, y_offset, content_surface.get_width(), achievement_height)
                if is_completed:
                    # 완료: 밝은 배경
                    pygame.draw.rect(content_surface, (40, 36, 28), card_rect, border_radius=8)
                    border_color = (150, 130, 80)
                else:
                    # 미완료: 어두운 배경
                    pygame.draw.rect(content_surface, (28, 30, 36), card_rect, border_radius=8)
                    border_color = (55, 60, 70)
                
                # 카드 테두리
                pygame.draw.rect(content_surface, border_color, card_rect, 2, border_radius=8)
                
                # 업적 아이콘 (오른쪽 패널)
                icon_size = 60
                icon_rect = pygame.Rect(15, y_offset + 25, icon_size, icon_size)
                
                # 업적 아이콘 배경
                if is_completed:
                    pygame.draw.circle(content_surface, (70, 60, 40), (icon_rect.centerx, icon_rect.centery), icon_size // 2)
                    pygame.draw.circle(content_surface, (180, 150, 80), (icon_rect.centerx, icon_rect.centery), icon_size // 2, 2)
                else:
                    pygame.draw.circle(content_surface, (35, 38, 45), (icon_rect.centerx, icon_rect.centery), icon_size // 2)
                    pygame.draw.circle(content_surface, (60, 65, 75), (icon_rect.centerx, icon_rect.centery), icon_size // 2, 2)
                
                # 업적 아이콘 텍스트
                if is_completed:
                    check_text = font_title.render('✔️', True, (255, 220, 120))
                    check_rect = check_text.get_rect(center=icon_rect.center)
                    content_surface.blit(check_text, check_rect)
                else:
                    lock_text = font_title.render('❌', True, (100, 110, 130))
                    lock_rect = lock_text.get_rect(center=icon_rect.center)
                    content_surface.blit(lock_text, lock_rect)
                
                # 업적 상세 내용 (오른쪽 패널)
                info_x = 95
                
                # 업적 이름
                if is_completed:
                    name_color = (240, 210, 140)
                else:
                    name_color = (190, 195, 210)
                
                name_text = font_text.render(achievement['name'], True, name_color)
                content_surface.blit(name_text, (info_x, y_offset + 12))
                
                # 업적 설명
                desc_color = (170, 175, 190) if is_completed else (130, 135, 150)
                desc_text = font_small.render(achievement['description'], True, desc_color)
                content_surface.blit(desc_text, (info_x, y_offset + 38))
                
                # 업적 진행도
                current = self.achievement_progress.get(achievement_id, 0)
                goal = achievement['goal']
                progress_pct = min(1.0, current / goal)
                
                bar_width = 360
                bar_height = 20
                bar_x = info_x
                bar_y = y_offset + 65
                
                # 업적 진행도 바 배경
                bar_bg_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
                pygame.draw.rect(content_surface, (18, 20, 26), bar_bg_rect, border_radius=10)
                
                # 업적 진행도 바 채우기
                if progress_pct > 0:
                    fill_width = int(bar_width * progress_pct)
                    fill_rect = pygame.Rect(bar_x, bar_y, fill_width, bar_height)
                    if is_completed:
                        # 완료: 밝은 배경
                        fill_color = (180, 150, 80)
                    else:
                        # 미완료: 어두운 배경
                        fill_color = (70, 100, 160)
                    
                    pygame.draw.rect(content_surface, fill_color, fill_rect, border_radius=10)
                
                # 업적 진행도 바 테두리
                border_color = (150, 130, 80) if is_completed else (70, 90, 130)
                pygame.draw.rect(content_surface, border_color, bar_bg_rect, 2, border_radius=10)
                
                # 업적 진행도 텍스트
                progress_str = f'{current:,} / {goal:,}'
                progress_text = font_small.render(progress_str, True, (220, 220, 230))
                progress_text_rect = progress_text.get_rect(center=(bar_x + bar_width // 2, bar_y + bar_height // 2))
                content_surface.blit(progress_text, progress_text_rect)
                
                # 보상 표시 (오른쪽 패널)
                reward_x = content_surface.get_width() - 270
                reward_y = y_offset + 20
                
                # 보상 라벨
                reward_label_color = (200, 190, 170)
                reward_label = font_small.render('보상', True, reward_label_color)
                content_surface.blit(reward_label, (reward_x, reward_y))
                
                # 업적 상태 (오른쪽 패널)
                reward_list_y = reward_y + 24
                reward_items = []
                
                # 골드 보상
                if 'gold' in achievement['reward'] and achievement['reward']['gold'] > 0:
                    reward_items.append(f"{achievement['reward']['gold']:,}")
                
                # 다이아몬드 보상
                if 'diamond' in achievement['reward'] and achievement['reward']['diamond'] > 0:
                    reward_items.append(f"{achievement['reward']['diamond']}")
                
                # 칭호 보상
                if achievement.get('title'):
                    titles = self.get_titles_list()
                    if titles and achievement['title'] in titles:
                        title_name = titles[achievement['title']]['name']
                        reward_items.append(f"🏅 {title_name}")
                
                # 보상 표시
                for idx, reward_item in enumerate(reward_items):
                    reward_color = (255, 215, 100) if is_completed else (160, 165, 180)
                    reward_text = font_small.render(reward_item, True, reward_color)
                    content_surface.blit(reward_text, (reward_x, reward_list_y + idx * 20))
                
                y_offset += achievement_height + 10
            
            # 스크롤 가능한 최대 스크롤 값 (컨텐츠 높이)
            self.popup_max_scroll = max(0, y_offset - (content_area.height - 20))
            
            # 스크롤 영역 표시 (컨텐츠 일부만 표시)
            visible_area = pygame.Rect(0, self.popup_scroll_offset, content_surface.get_width(), content_area.height - 20)
            screen.blit(content_surface, (content_area.x + 15, content_area.y + 10), visible_area)
            
            # 스크롤바 표시
            if self.popup_max_scroll > 0:
                scrollbar_width = 6
                scrollbar_height = max(30, int(content_area.height * (content_area.height / y_offset)))
                scrollbar_y = content_area.y + int((content_area.height - scrollbar_height) * (self.popup_scroll_offset / self.popup_max_scroll))
                scrollbar_rect = pygame.Rect(content_area.right - 18, scrollbar_y, scrollbar_width, scrollbar_height)
                pygame.draw.rect(screen, (120, 110, 80), scrollbar_rect, border_radius=3)
                pygame.draw.rect(screen, (80, 70, 50), scrollbar_rect, 1, border_radius=3)
        
        elif self.active_popup == 'inventory':
            # 인벤토리 팝업 - 아이템 목록
            font_tiny = self.korean_font_small
            
            popup_width = 1000
            popup_height = 750
            popup_x = (self.width - popup_width) // 2
            popup_y = (self.height - popup_height) // 2
            
            # 팝업 배경 (그라데이션 배경)
            popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
            self.popup_rect = popup_rect
            self.draw_gradient_rect(screen, popup_rect, (18, 20, 28), (12, 14, 20))
            
            # 팝업 테두리 표시
            pygame.draw.rect(screen, (120, 100, 50), popup_rect, 4, border_radius=10)
            pygame.draw.rect(screen, (180, 150, 80), popup_rect, 2, border_radius=10)
            
            # 헤더 영역
            header_height = 65
            header_rect = pygame.Rect(popup_x, popup_y, popup_width, header_height)
            self.draw_gradient_rect(screen, header_rect, (35, 30, 22), (22, 18, 14))
            pygame.draw.line(screen, (180, 150, 80), (popup_x, popup_y + header_height), (popup_x + popup_width, popup_y + header_height), 2)
            
            # 제목
            title = font_title.render('인벤토리', True, (255, 235, 180))
            title_shadow = font_title.render('인벤토리', True, (60, 50, 30))
            screen.blit(title_shadow, (popup_x + 27, popup_y + 19))
            screen.blit(title, (popup_x + 25, popup_y + 17))
            
            # 아이템 개수 표시
            item_count = len(self.inventory)
            count_text = font_small.render(f'{item_count}개', True, (200, 190, 170))
            screen.blit(count_text, (popup_x + popup_width - 150, popup_y + 22))
            
            gold_text = font_small.render(f'{int(self.gold):,}', True, (255, 215, 0))
            screen.blit(gold_text, (popup_x + popup_width - 150, popup_y + 42))
            
            # 상점 카테고리 영역
            left_panel_width = 180
            left_panel_x = popup_x + 15
            left_panel_y = popup_y + header_height + 15
            left_panel_height = popup_height - header_height - 30
            
            left_panel_rect = pygame.Rect(left_panel_x, left_panel_y, left_panel_width, left_panel_height)
            pygame.draw.rect(screen, (22, 24, 30), left_panel_rect, border_radius=8)
            pygame.draw.rect(screen, (80, 70, 50), left_panel_rect, 2, border_radius=8)
            
            # 인벤토리 카테고리 (아이콘과 이름)
            categories = [
                ('all', '전체', '📦'),
                ('potion', '포션', '🧪'),
                ('material', '재료', '🪵'),
            ]
            
            # 인벤토리 카테고리 선택 상태 (기본값 전체)
            if not hasattr(self, 'inventory_category'):
                self.inventory_category = 'all'
            
            if not hasattr(self, 'inventory_category_rects'):
                self.inventory_category_rects = {}
            
            cat_y = left_panel_y + 15
            cat_height = 45
            
            for cat_id, cat_name, cat_icon in categories:
                cat_rect = pygame.Rect(left_panel_x + 10, cat_y, left_panel_width - 20, cat_height)
                self.inventory_category_rects[cat_id] = cat_rect
                
                # 선택된 인벤토리 카테고리 강조
                if self.inventory_category == cat_id:
                    pygame.draw.rect(screen, (80, 70, 40), cat_rect, border_radius=6)
                    pygame.draw.rect(screen, (180, 150, 80), cat_rect, 2, border_radius=6)
                    text_color = (255, 235, 180)
                else:
                    pygame.draw.rect(screen, (28, 30, 36), cat_rect, border_radius=6)
                    pygame.draw.rect(screen, (60, 55, 45), cat_rect, 1, border_radius=6)
                    text_color = (180, 180, 190)
                
                # 인벤토리 카테고리 아이콘과 텍스트
                icon_text = font_text.render(cat_icon, True, text_color)
                screen.blit(icon_text, (cat_rect.x + 15, cat_rect.y + 10))
                
                name_text = font_text.render(cat_name, True, text_color)
                screen.blit(name_text, (cat_rect.x + 50, cat_rect.y + 12))
                
                # 인벤토리 카테고리 아이템 개수
                if cat_id == 'all':
                    cat_count = len(self.inventory)
                elif cat_id == 'potion':
                    cat_count = sum(1 for item_id in self.inventory if 'potion' in item_id.lower() or self.inventory[item_id].get('item_type') == 'potion')
                elif cat_id == 'material':
                    cat_count = sum(1 for item_id in self.inventory if item_id.startswith('material_'))
                else:
                    cat_count = 0
                
                count_text = font_small.render(f'{cat_count}', True, (150, 150, 160))
                count_rect = count_text.get_rect(right=cat_rect.right - 15, centery=cat_rect.centery)
                screen.blit(count_text, count_rect)
                
                cat_y += cat_height + 8
            
            # 아이템 목록 영역
            grid_x = left_panel_x + left_panel_width + 15
            grid_y = left_panel_y
            grid_width = popup_width - left_panel_width - 45
            grid_height = left_panel_height
            
            grid_rect = pygame.Rect(grid_x, grid_y, grid_width, grid_height)
            pygame.draw.rect(screen, (22, 24, 30), grid_rect, border_radius=8)
            pygame.draw.rect(screen, (80, 70, 50), grid_rect, 2, border_radius=8)
            
            # 슬롯 상태
            slot_size = 70
            slot_spacing = 8
            slots_per_row = 8
            max_rows = 7
            
            grid_start_x = grid_x + 15
            grid_start_y = grid_y + 15
            
            # 인벤토리 필터링된 아이템 목록
            filtered_items = []
            for item_id, item_data in self.inventory.items():
                if self.inventory_category == 'all':
                    filtered_items.append((item_id, item_data))
                elif self.inventory_category == 'potion':
                    if 'potion' in item_id.lower() or item_data.get('item_type') == 'potion':
                        filtered_items.append((item_id, item_data))
                elif self.inventory_category == 'material':
                    if item_id.startswith('material_'):
                        filtered_items.append((item_id, item_data))
            
            # 아이템 목록 표시
            item_index = 0
            self.inventory_slot_rects = []  # 슬롯 영역 저장 (item_id, slot_rect) 리스트
            
            for row in range(max_rows):
                for col in range(slots_per_row):
                    slot_x = grid_start_x + col * (slot_size + slot_spacing)
                    slot_y = grid_start_y + row * (slot_size + slot_spacing)
                    slot_rect = pygame.Rect(slot_x, slot_y, slot_size, slot_size)
                    
                    if item_index >= len(filtered_items):
                        # 빈 슬롯 표시
                        pygame.draw.rect(screen, (28, 30, 36), slot_rect, border_radius=6)
                        pygame.draw.rect(screen, (45, 48, 55), slot_rect, 1, border_radius=6)
                        # 빈 슬롯도 렉트에 추가 (None으로 표시)
                        self.inventory_slot_rects.append((None, slot_rect))
                        continue
                    
                    item_id, item_data = filtered_items[item_index]
                    item_index += 1
                    
                    slot_x = grid_start_x + col * (slot_size + slot_spacing)
                    slot_y = grid_start_y + row * (slot_size + slot_spacing)
                    slot_rect = pygame.Rect(slot_x, slot_y, slot_size, slot_size)
                    
                    # 슬롯 배경
                    pygame.draw.rect(screen, (38, 40, 48), slot_rect, border_radius=6)
                    
                    # 자동 사용 상태 표시 테두리
                    if item_data.get('auto_use', False):
                        pygame.draw.rect(screen, (80, 200, 80), slot_rect, 2, border_radius=6)
                    else:
                        pygame.draw.rect(screen, (70, 75, 85), slot_rect, 1, border_radius=6)
                    
                    # 슬롯 영역 저장 (item_id, slot_rect) 리스트
                    self.inventory_slot_rects.append((item_id, slot_rect))
                    
                    # 아이콘 표시
                    icon_size = 50
                    icon_x = slot_x + (slot_size - icon_size) // 2
                    icon_y = slot_y + (slot_size - icon_size) // 2 - 5
                    
                    self.item_system.render_item_icon(
                        screen, 
                        item_id, 
                        icon_x, 
                        icon_y, 
                        size=(icon_size, icon_size),
                        fallback_text='아이콘표시'
                    )
                    
                    # 아이템 개수 표시 (아이템이 2개 이상일 때)
                    count_text = font_tiny.render(f"{item_data['count']}", True, (255, 255, 255))
                    count_shadow = font_tiny.render(f"{item_data['count']}", True, (0, 0, 0))
                    count_x = slot_x + slot_size - count_text.get_width() - 5
                    count_y = slot_y + slot_size - count_text.get_height() - 3
                    screen.blit(count_shadow, (count_x + 1, count_y + 1))
                    screen.blit(count_text, (count_x, count_y))
                    
                    # 자동 사용 상태 표시 (자동 사용)
                    if item_data.get('auto_use', False):
                        auto_bg = pygame.Rect(slot_x + 2, slot_y + 2, 32, 14)
                        pygame.draw.rect(screen, (60, 180, 60, 200), auto_bg, border_radius=3)
                        auto_text = font_tiny.render("AUTO", True, (255, 255, 255))
                        screen.blit(auto_text, (slot_x + 4, slot_y + 3))
            
            # 정보 텍스트
            info_y = grid_rect.bottom + 15
            info_text = font_small.render('좌클릭: 사용  |  우클릭: 자동 사용', True, (150, 155, 170))
            screen.blit(info_text, (grid_x + 15, info_y))
        
        elif self.active_popup == 'title':
            # 타이틀 팝업 크기
            popup_width = 700
            popup_height = 600
            popup_x = (self.width - popup_width) // 2
            popup_y = (self.height - popup_height) // 2
            
            # 팝업 (타이틀 영역)
            popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
            self.popup_rect = popup_rect
            pygame.draw.rect(screen, (30, 30, 45), popup_rect)
            pygame.draw.rect(screen, (100, 255, 100), popup_rect, 3, border_radius=10)
            
            # 타이틀
            title = font_title.render('칭호', True, (100, 255, 100))
            screen.blit(title, (popup_x + 20, popup_y + 15))
            
            # 성향도 표시 (칭호 효과)
            if self.alignment > 0:
                alignment_text = f'성향: 선 (+{self.alignment})'
                alignment_color = (100, 200, 255)
            elif self.alignment < 0:
                alignment_text = f'성향: 악 ({self.alignment})'
                alignment_color = (255, 100, 100)
            else:
                alignment_text = '성향: 중립 (0)'
                alignment_color = (200, 200, 200)
            
            alignment_render = font_text.render(alignment_text, True, alignment_color)
            screen.blit(alignment_render, (popup_x + 200, popup_y + 25))
            
            # 칭호
            if self.active_title:
                titles = self.get_titles_list()
                active_title_info = titles[self.active_title]
                equipped_text = font_text.render(f'장착 칭호: {active_title_info["name"]}', True, (255, 200, 100))
                screen.blit(equipped_text, (popup_x + popup_width - 250, popup_y + 30))
            else:
                equipped_text = font_text.render('장착 칭호: 없음', True, (150, 150, 150))
                screen.blit(equipped_text, (popup_x + popup_width - 200, popup_y + 30))
            
            # 획득한 칭호 목록
            y_offset = popup_y + 80
            titles = self.get_titles_list()
            
            if not self.unlocked_titles:
                no_title_text = font_text.render('아직 획득한 칭호가 없습니다.', True, (150, 150, 150))
                screen.blit(no_title_text, (popup_x + 50, y_offset))
                hint_text = font_small.render('퀘스트를 완료해 칭호를 획득하세요!', True, (120, 120, 120))
                screen.blit(hint_text, (popup_x + 50, y_offset + 30))
            else:
                for title_id in self.unlocked_titles:
                    title_info = titles[title_id]
                    is_equipped = (title_id == self.active_title)
                    
                    # 칭호 배경
                    title_rect = pygame.Rect(popup_x + 20, y_offset, popup_width - 40, 80)
                    color = (80, 50, 80) if is_equipped else (40, 40, 60)
                    pygame.draw.rect(screen, color, title_rect, border_radius=10)
                    pygame.draw.rect(screen, (150, 100, 200), title_rect, 2, border_radius=10)
                    
                    # 칭호 이름
                    name_color = (255, 200, 100) if is_equipped else (200, 200, 200)
                    name_text = font_text.render(title_info['name'], True, name_color)
                    screen.blit(name_text, (popup_x + 35, y_offset + 10))
                    
                    # 칭호 설명 
                    desc_text = font_small.render(title_info['description'], True, (180, 180, 180))
                    screen.blit(desc_text, (popup_x + 35, y_offset + 35))
                    
                    # 효과
                    effect_text = font_small.render(f'효과: {title_info["effect"]}', True, (150, 255, 150))
                    screen.blit(effect_text, (popup_x + 35, y_offset + 55))
                    
                    # 장착/해제 버튼 (마우스 클릭)
                    button_rect = pygame.Rect(popup_x + popup_width - 130, y_offset + 20, 100, 40)
                    if not hasattr(self, 'title_button_rects'):
                        self.title_button_rects = {}
                    self.title_button_rects[title_id] = button_rect
                    
                    if is_equipped:
                        # 해제 버튼
                        pygame.draw.rect(screen, (80, 40, 40), button_rect, border_radius=5)
                        pygame.draw.rect(screen, (200, 100, 100), button_rect, 2, border_radius=5)
                        button_text = font_text.render('해제', True, (255, 150, 150))
                        screen.blit(button_text, (button_rect.centerx - button_text.get_width()//2, button_rect.centery - button_text.get_height()//2))
                    else:
                        # 장착 버튼
                        pygame.draw.rect(screen, (40, 60, 80), button_rect, border_radius=5)
                        pygame.draw.rect(screen, (100, 150, 200), button_rect, 2, border_radius=5)
                        button_text = font_text.render('장착', True, (150, 200, 255))
                        screen.blit(button_text, (button_rect.centerx - button_text.get_width()//2, button_rect.centery - button_text.get_height()//2))
                    
                    y_offset += 90
        
        elif self.active_popup == 'raid_locked':
            title = font_title.render('레이드 잠금', True, (255, 100, 100))
            screen.blit(title, (popup_x + 20, popup_y + 15))
            
            text1 = font_text.render('허수아비 Lv 1000 이상 필요', True, (200, 200, 200))
            screen.blit(text1, (popup_x + 50, popup_y + 100))
            
            text2 = font_text.render(f'현재 레벨: Lv {self.scarecrow_level}', True, (180, 180, 180))
            screen.blit(text2, (popup_x + 50, popup_y + 150))
        
        elif self.active_popup == 'skill_shop':
            # 스킬 상점 팝업 (창 중앙 화면)
            # 배경 처리
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (0, 0))
            
            popup_width = 1000
            popup_height = 750
            popup_x = (self.width - popup_width) // 2
            popup_y = (self.height - popup_height) // 2
            
            # 팝업 (중앙 화면)
            popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
            self.popup_rect = popup_rect
            pygame.draw.rect(screen, (30, 30, 45), popup_rect, border_radius=10)
            pygame.draw.rect(screen, (100, 255, 100), popup_rect, 3, border_radius=10)
            
            font_title_skill = self.korean_font_xl
            font_skill_text = self.korean_font
            font_skill_small = self.korean_font_small
            
            # 스킬
            title = font_title_skill.render('스킬 상점', True, (255, 215, 0))
            screen.blit(title, (popup_x + 20, popup_y + 15))
            
            # 패시브 스킬 표시 (왼쪽 상단)
            y_offset = popup_y + 60
            passive_skills = self.skill_system.get_passive_skills()
            passive_title = font_skill_text.render(f'패시브 스킬 ({len(passive_skills)}개) - 직접 효과', True, (150, 255, 150))
            screen.blit(passive_title, (popup_x + 30, y_offset))
            y_offset += 30
            
            # 패시브 스킬 목록 표시 (최대 6개)
            if passive_skills:
                passive_x = popup_x + 40
                for skill in passive_skills[:6]:  # 최대 6개까지 표시
                    skill_name_text = font_skill_small.render(f"{skill['name']}", True, (180, 220, 180))
                    screen.blit(skill_name_text, (passive_x, y_offset))
                    passive_x += 120
                    if passive_x > popup_x + popup_width - 150:
                        break
                y_offset += 25
            else:
                no_passive = font_skill_small.render('패시브 스킬이 없습니다', True, (120, 120, 140))
                screen.blit(no_passive, (popup_x + 40, y_offset))
                y_offset += 25
            
            y_offset += 10
            
            # 구분선
            pygame.draw.line(screen, (80, 90, 110), (popup_x + 20, y_offset), (popup_x + popup_width - 20, y_offset), 2)
            y_offset += 20
            
            # 장착된 스킬 표시 (8개)
            equipped_title = font_skill_text.render('장착된 스킬 (8개)', True, (180, 180, 220))
            screen.blit(equipped_title, (popup_x + 30, y_offset))
            y_offset += 35
            
            # 스킬 슬롯 표시 (4x2 위치)
            slot_size = 70
            slot_spacing = 15
            for row in range(2):
                for col in range(4):
                    i = row * 4 + col
                    slot_x = popup_x + 30 + col * (slot_size + slot_spacing)
                    slot_y = y_offset + row * (slot_size + slot_spacing + 25)
                    slot_rect = pygame.Rect(slot_x, slot_y, slot_size, slot_size)
                    
                    # 슬롯 영역 저장
                    if not hasattr(self, 'equipped_slot_rects'):
                        self.equipped_slot_rects = {}
                    self.equipped_slot_rects[i] = slot_rect
                    
                    # 장착된 스킬
                    if self.equipped_skills[i]:
                        pygame.draw.rect(screen, (50, 60, 80), slot_rect, border_radius=8)
                        pygame.draw.rect(screen, (150, 150, 200), slot_rect, 2, border_radius=8)
                        
                        # 스킬 아이콘
                        skill = self.equipped_skills[i]
                        icon_filename = skill.get('icon', '').replace('images/icon/', '') if skill.get('icon') else None
                        skill_icon = self.load_skill_icon(skill['id'], icon_filename)
                        if skill_icon:
                            icon = pygame.transform.scale(skill_icon, (slot_size - 8, slot_size - 8))
                            screen.blit(icon, (slot_x + 4, slot_y + 4))
                        else:
                            icon_text = font_skill_text.render(skill['name'][0], True, (255, 215, 0))
                            icon_rect = icon_text.get_rect(center=slot_rect.center)
                            screen.blit(icon_text, icon_rect)
                        
                        # 쿨타임 표시
                        cooldown_remaining = self.skill_engine.get_cooldown_remaining(skill['id'])
                        if cooldown_remaining > 0:
                            # 반투명 검은색 오버레이
                            cooldown_surf = pygame.Surface((slot_size - 8, slot_size - 8))
                            cooldown_surf.set_alpha(180)
                            cooldown_surf.fill((0, 0, 0))
                            screen.blit(cooldown_surf, (slot_x + 4, slot_y + 4))
                            
                            # 쿨타임 텍스트 (큰 폰트)
                            cooldown_text = font_skill_text.render(f'{cooldown_remaining:.1f}', True, (255, 100, 100))
                            cooldown_rect = cooldown_text.get_rect(center=(slot_x + slot_size // 2, slot_y + slot_size // 2))
                            screen.blit(cooldown_text, cooldown_rect)
                            
                            # 쿨타임 진행 바 (상단)
                            skill_cooldown = skill.get('cooldown', 0)
                            if skill_cooldown > 0:
                                cooldown_progress = 1 - (cooldown_remaining / skill_cooldown)
                                bar_width = int((slot_size - 8) * cooldown_progress)
                                if bar_width > 0:
                                    pygame.draw.rect(screen, (100, 255, 100), 
                                                   (slot_x + 4, slot_y + 4, bar_width, 4))
                        
                        # 스킬 유형 표시 (활성/수동)
                        skill_type = skill.get('type', 'passive')
                        type_color = (100, 200, 255) if skill_type == 'active' else (150, 255, 150)
                        type_text = font_skill_small.render('A' if skill_type == 'active' else 'P', True, type_color)
                        screen.blit(type_text, (slot_x + slot_size - 18, slot_y + 4))
                        
                        # 스킬 이름 (아래)
                        name_text = font_skill_small.render(skill['name'][:6], True, (220, 220, 240))
                        name_rect = name_text.get_rect(center=(slot_x + slot_size // 2, slot_y + slot_size + 12))
                        screen.blit(name_text, name_rect)
                    else:
                        pygame.draw.rect(screen, (30, 35, 45), slot_rect, border_radius=8)
                        pygame.draw.rect(screen, (80, 90, 110), slot_rect, 2, border_radius=8)
                        
                        empty_text = font_skill_small.render('빈 슬롯', True, (120, 120, 140))
                        empty_rect = empty_text.get_rect(center=slot_rect.center)
                        screen.blit(empty_text, empty_rect)
                    
                    # F키 표시
                    key_text = font_skill_small.render(f'F{i + 1}', True, (255, 255, 100))
                    screen.blit(key_text, (slot_x + 4, slot_y + 4))
            
            y_offset += 220
            
            # 구분선
            pygame.draw.line(screen, (80, 90, 110), (popup_x + 20, y_offset), (popup_x + popup_width - 20, y_offset), 2)
            y_offset += 20
            
            # 활성 스킬 표시 (오른쪽 - 유물)
            active_skills = self.skill_system.get_active_skills()
            owned_title = font_skill_text.render(f'활성 스킬 ({len(active_skills)}개)', True, (180, 180, 220))
            screen.blit(owned_title, (popup_x + 30, y_offset))
            info_text = font_skill_small.render('마우스로 활성 스킬을 장착하세요', True, (150, 160, 180))
            screen.blit(info_text, (popup_x + 280, y_offset + 4))
            y_offset += 35
            
            # 활성 스킬 슬롯 (4개, 유물 슬롯)
            owned_slot_size = 65
            owned_spacing = 12
            max_cols = 4
            
            # 스킬 ID 목록
            equipped_skill_ids = [skill['id'] for skill in self.equipped_skills if skill]
            
            # 활성 스킬 표시
            for idx, skill in enumerate(active_skills):
                row = idx // max_cols
                col = idx % max_cols
                
                # 위치 계산 (유물 슬롯 위치)
                skill_x = popup_x + 30 + col * (owned_slot_size + owned_spacing)
                skill_y = y_offset + row * (owned_slot_size + owned_spacing + 20)
                
                # 위치 계산 (유물 슬롯 위치)
                if skill_y + owned_slot_size > popup_y + popup_height - 80:
                    break
                
                skill_rect = pygame.Rect(skill_x, skill_y, owned_slot_size, owned_slot_size)
                
                # 장착 여부 확인
                is_equipped = skill['id'] in equipped_skill_ids
                
                # 슬롯 영역 저장 (장착되지 않은 경우)
                if not hasattr(self, 'owned_skill_rects'):
                    self.owned_skill_rects = {}
                if not is_equipped:
                    self.owned_skill_rects[idx] = (skill_rect, skill)
                
                # 슬롯 배경
                if is_equipped:
                    pygame.draw.rect(screen, (30, 30, 40), skill_rect, border_radius=8)
                    pygame.draw.rect(screen, (80, 80, 90), skill_rect, 2, border_radius=8)
                else:
                    pygame.draw.rect(screen, (40, 50, 65), skill_rect, border_radius=8)
                    pygame.draw.rect(screen, (120, 140, 170), skill_rect, 2, border_radius=8)
                
                # 스킬 아이콘 (아이콘 파일명 처리)
                icon_filename = skill.get('icon', '').replace('images/icon/', '') if skill.get('icon') else None
                skill_icon = self.load_skill_icon(skill['id'], icon_filename)
                if skill_icon:
                    icon = pygame.transform.scale(skill_icon, (owned_slot_size - 8, owned_slot_size - 8))
                    if is_equipped:
                        # 어두운 오버레이 추가
                        dark_overlay = pygame.Surface((owned_slot_size - 8, owned_slot_size - 8))
                        dark_overlay.set_alpha(128)
                        dark_overlay.fill((50, 50, 50))
                        screen.blit(icon, (skill_x + 4, skill_y + 4))
                        screen.blit(dark_overlay, (skill_x + 4, skill_y + 4))
                    else:
                        screen.blit(icon, (skill_x + 4, skill_y + 4))
                else:
                    icon_color = (150, 150, 150) if is_equipped else (255, 215, 0)
                    icon_text = font_skill_text.render(skill['name'][0], True, icon_color)
                    icon_rect = icon_text.get_rect(center=skill_rect.center)
                    screen.blit(icon_text, icon_rect)
                
                # 스킬 유형 표시 (활성/수동)
                skill_type = skill.get('type', 'passive')
                type_color = (100, 200, 255) if skill_type == 'active' else (150, 255, 150)
                type_text = font_skill_small.render('A', True, type_color)
                screen.blit(type_text, (skill_x + owned_slot_size - 15, skill_y + 2))
                
                # 스킬 아래
                name_color = (120, 120, 130) if is_equipped else (200, 210, 230)
                name_text = font_skill_small.render(skill['name'][:5], True, name_color)
                name_rect = name_text.get_rect(center=(skill_x + owned_slot_size // 2, skill_y + owned_slot_size + 10))
                screen.blit(name_text, name_rect)
                
                # 장착 표시
                if is_equipped:
                    equipped_text = font_skill_small.render('장착됨', True, (255, 200, 100))
                    equipped_rect = equipped_text.get_rect(center=(skill_x + owned_slot_size // 2, skill_y + owned_slot_size // 2))
                    screen.blit(equipped_text, equipped_rect)
            
            # 드래그 중인 스킬 표시 (마우스 커서 따라다님)
            if self.dragging_skill:
                mouse_pos = pygame.mouse.get_pos()
                drag_size = 60
                drag_x = mouse_pos[0] - drag_size // 2
                drag_y = mouse_pos[1] - drag_size // 2
                
                # 드래그 중인 스킬 배경
                drag_surface = pygame.Surface((drag_size, drag_size), pygame.SRCALPHA)
                pygame.draw.rect(drag_surface, (80, 100, 120, 200), (0, 0, drag_size, drag_size), border_radius=8)
                pygame.draw.rect(drag_surface, (150, 180, 220, 255), (0, 0, drag_size, drag_size), 3, border_radius=8)
                screen.blit(drag_surface, (drag_x, drag_y))
                
                # 드래그 중인 스킬 아이콘
                skill_icon = self.load_skill_icon(self.dragging_skill['id'])
                if skill_icon:
                    icon = pygame.transform.scale(skill_icon, (drag_size - 10, drag_size - 10))
                    screen.blit(icon, (drag_x + 5, drag_y + 5))
                else:
                    icon_text = font_skill_text.render(self.dragging_skill['name'][0], True, (255, 215, 0))
                    icon_rect = icon_text.get_rect(center=(drag_x + drag_size // 2, drag_y + drag_size // 2))
                    screen.blit(icon_text, icon_rect)
        
        # 인벤토리 팝업에서 드래그 중인 아이템 표시 (마우스 커서 따라다님)
        if self.dragging_item is not None and self.dragging_item in self.inventory:
            mouse_pos = pygame.mouse.get_pos()
            drag_size = 70
            drag_x = mouse_pos[0] - drag_size // 2
            drag_y = mouse_pos[1] - drag_size // 2
            
            # 드래그 중인 아이템 배경
            drag_surface = pygame.Surface((drag_size, drag_size), pygame.SRCALPHA)
            pygame.draw.rect(drag_surface, (80, 100, 120, 200), (0, 0, drag_size, drag_size), border_radius=8)
            pygame.draw.rect(drag_surface, (150, 180, 220, 255), (0, 0, drag_size, drag_size), 3, border_radius=8)
            screen.blit(drag_surface, (drag_x, drag_y))
            
            # 드래그 중인 아이템 아이콘
            item_data = self.inventory[self.dragging_item]
            icon_size = drag_size - 10
            icon_text = self.korean_font_small.render('아이콘', True, (200, 200, 200))
            icon_rect = icon_text.get_rect(center=(drag_x + drag_size // 2, drag_y + drag_size // 2))
            screen.blit(icon_text, icon_rect)
            
            # 아이템 개수 표시
            font_count = self.korean_font_small
            count_text = font_count.render(f"{item_data['count']}", True, (255, 255, 255))
            count_shadow = font_count.render(f"{item_data['count']}", True, (0, 0, 0))
            count_x = drag_x + drag_size - count_text.get_width() - 5
            count_y = drag_y + drag_size - count_text.get_height() - 5
            screen.blit(count_shadow, (count_x + 1, count_y + 1))
            screen.blit(count_text, (count_x, count_y))
        
        elif self.active_popup == 'mercenary':
            # 용병 팝업
            popup_width = 600
            popup_height = 580
            popup_x = (self.width - popup_width) // 2
            popup_y = (self.height - popup_height) // 2
            
            popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
            self.popup_rect = popup_rect
            pygame.draw.rect(screen, (25, 30, 40), popup_rect, border_radius=12)
            pygame.draw.rect(screen, (255, 200, 100), popup_rect, 3, border_radius=12)
            
            # 폰트 설정
            font_small_12 = self.korean_font_tiny
            font_small_13 = self.korean_font_small
            
            # 제목
            title = font_title.render('용병 목록', True, (255, 200, 100))
            screen.blit(title, (popup_x + 25, popup_y + 20))
            
            y_offset = popup_y + 70
            
            # 용병 상태별 표시
            section_label = font_text.render('용병 목록 (최대 3명)', True, (100, 200, 255))
            screen.blit(section_label, (popup_x + 25, y_offset))
            y_offset += 28
            
            grades_data = self.get_mercenary_grades()
            
            if not self.mercenaries:
                no_merc_text = font_small.render('등록된 용병이 없습니다.', True, (150, 150, 150))
                screen.blit(no_merc_text, (popup_x + 40, y_offset))
                y_offset += 40
            else:
                for i, merc in enumerate(self.mercenaries):
                    # 용병 카드 (배경 포함)
                    card_rect = pygame.Rect(popup_x + 30, y_offset, popup_width - 60, 70)
                    grade_color = grades_data[merc['grade']]['color']
                    
                    pygame.draw.rect(screen, (35, 40, 50), card_rect, border_radius=8)
                    pygame.draw.rect(screen, grade_color, card_rect, 2, border_radius=8)
                    
                    # 용병 이름
                    name_text = font_small.render(f"{merc['name']} [{merc['grade']}급]", True, grade_color)
                    screen.blit(name_text, (popup_x + 40, y_offset + 8))
                    
                    # 능력치 (힘 도둑 경험 치명타 관통)
                    resilience = merc['stats'].get('resilience', 0)
                    stats_text = font_small_12.render(
                        f"근력:{merc['stats']['strength']} 도벽:{merc['stats']['thievery']} "
                        f"경험:{merc['stats']['experience']} 치명타:{merc['stats']['critical']}% "
                        f"불굴:{resilience}%",
                        True, (180, 180, 180)
                    )
                    screen.blit(stats_text, (popup_x + 40, y_offset + 32))
                    
                    # 폐기 버튼
                    discard_btn = pygame.Rect(popup_x + popup_width - 90, y_offset + 20, 55, 30)
                    if not hasattr(self, 'mercenary_discard_rects'):
                        self.mercenary_discard_rects = {}
                    self.mercenary_discard_rects[i] = discard_btn
                    
                    mouse_pos = pygame.mouse.get_pos()
                    if discard_btn.collidepoint(mouse_pos):
                        pygame.draw.rect(screen, (80, 40, 40), discard_btn, border_radius=5)
                    else:
                        pygame.draw.rect(screen, (60, 30, 30), discard_btn, border_radius=5)
                    pygame.draw.rect(screen, (200, 100, 100), discard_btn, 2, border_radius=5)
                    
                    discard_text = font_small_12.render('폐기', True, (255, 200, 200))
                    text_rect = discard_text.get_rect(center=discard_btn.center)
                    screen.blit(discard_text, text_rect)
                    
                    y_offset += 75
            
            y_offset += 15
            
            # 용병 뽑기 버튼
            section_label = font_text.render('용병 뽑기', True, (100, 200, 255))
            screen.blit(section_label, (popup_x + 25, y_offset))
            y_offset += 28
            
            # 비용 표시
            draw_cost = self.get_mercenary_draw_cost()
            cost_text = font_small_13.render(f'비용: {draw_cost:,} 골드 ({self.mercenary_draw_count + 1}회차)', True, (255, 215, 0))
            screen.blit(cost_text, (popup_x + 35, y_offset))
            y_offset += 25
            
            # 뽑기 버튼
            draw_button = pygame.Rect(popup_x + 30, y_offset, popup_width - 60, 50)
            self.mercenary_draw_button_rect = draw_button
            
            mouse_pos = pygame.mouse.get_pos()
            can_draw = self.gold >= draw_cost
            
            if can_draw:
                if draw_button.collidepoint(mouse_pos):
                    pygame.draw.rect(screen, (70, 90, 120), draw_button, border_radius=10)
                else:
                    pygame.draw.rect(screen, (50, 70, 100), draw_button, border_radius=10)
                pygame.draw.rect(screen, (100, 150, 255), draw_button, 3, border_radius=10)
                button_text_color = (255, 255, 255)
            else:
                pygame.draw.rect(screen, (40, 40, 50), draw_button, border_radius=10)
                pygame.draw.rect(screen, (80, 80, 90), draw_button, 2, border_radius=10)
                button_text_color = (120, 120, 120)
            
            button_text = font_text.render('용병 뽑기', True, button_text_color)
            text_rect = button_text.get_rect(center=draw_button.center)
            screen.blit(button_text, text_rect)
            
            y_offset += 60
            
            # 확률 확인 표시 (확률 안내창 표시)
            info_text = font_small.render('확률 확인', True, (100, 200, 255))
            screen.blit(info_text, (popup_x + 25, y_offset))
            y_offset += 25
            
            # 확인 안내창 표시
            prob_bg = pygame.Rect(popup_x + 25, y_offset, popup_width - 50, 70)
            pygame.draw.rect(screen, (30, 35, 45), prob_bg, border_radius=8)
            pygame.draw.rect(screen, (80, 100, 130), prob_bg, 2, border_radius=8)
            
            # 2줄 표시
            prob_y = y_offset + 8
            prob_x = popup_x + 35
            line_spacing = 32
            
            grades_line1 = ['F', 'D', 'C', 'B']
            grades_line2 = ['A', 'S', 'SS', 'SSS']
            
            for grade in grades_line1:
                grade_info = grades_data[grade]
                # 등급 박스
                grade_box = pygame.Rect(prob_x, prob_y, 60, 24)
                pygame.draw.rect(screen, (40, 45, 55), grade_box, border_radius=4)
                pygame.draw.rect(screen, grade_info['color'], grade_box, 1, border_radius=4)
                
                prob_text = font_small_12.render(f"{grade}", True, grade_info['color'])
                prob_text_rect = prob_text.get_rect(center=(prob_x + 18, prob_y + 12))
                screen.blit(prob_text, prob_text_rect)
                
                percent_text = font_small_12.render(f"{grade_info['probability']}%", True, (200, 200, 200))
                screen.blit(percent_text, (prob_x + 30, prob_y + 6))
                
                prob_x += 130
            
            prob_x = popup_x + 35
            prob_y += line_spacing
            
            for grade in grades_line2:
                grade_info = grades_data[grade]
                # 등급 박스
                grade_box = pygame.Rect(prob_x, prob_y, 60, 24)
                pygame.draw.rect(screen, (40, 45, 55), grade_box, border_radius=4)
                pygame.draw.rect(screen, grade_info['color'], grade_box, 1, border_radius=4)
                
                prob_text = font_small_12.render(f"{grade}", True, grade_info['color'])
                prob_text_rect = prob_text.get_rect(center=(prob_x + 18, prob_y + 12))
                screen.blit(prob_text, prob_text_rect)
                
                percent_text = font_small_12.render(f"{grade_info['probability']}%", True, (200, 200, 200))
                screen.blit(percent_text, (prob_x + 30, prob_y + 6))
                
                prob_x += 130
        
        elif self.active_popup == 'mercenary_result':
            # 용병 뽑기 결과 팝업
            if hasattr(self, 'pending_mercenary_result'):
                merc = self.pending_mercenary_result
                grades_data = self.get_mercenary_grades()
                grade_info = grades_data[merc['grade']]
                
                popup_width = 500
                popup_height = 400
                popup_x = (self.width - popup_width) // 2
                popup_y = (self.height - popup_height) // 2
                
                # 용병 결과 오버레이
                overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 180))
                screen.blit(overlay, (0, 0))
                
                popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
                self.popup_rect = popup_rect
                pygame.draw.rect(screen, (30, 35, 45), popup_rect, border_radius=15)
                pygame.draw.rect(screen, grade_info['color'], popup_rect, 4, border_radius=15)
                
                # 제목
                title = font_title.render('용병 뽑기 결과!', True, (255, 255, 255))
                title_rect = title.get_rect(center=(popup_x + popup_width // 2, popup_y + 40))
                screen.blit(title, title_rect)
                
                # 등급
                grade_text = self.korean_font_xxl.render(
                    f"{merc['grade']}급",
                    True, grade_info['color']
                )
                grade_rect = grade_text.get_rect(center=(popup_x + popup_width // 2, popup_y + 100))
                screen.blit(grade_text, grade_rect)
                
                # 이름
                name_text = font_title.render(merc['name'], True, grade_info['color'])
                name_rect = name_text.get_rect(center=(popup_x + popup_width // 2, popup_y + 160))
                screen.blit(name_text, name_rect)
                
                # 능력치
                y_offset = popup_y + 210
                stats = merc['stats']
                stat_names = {
                    'strength': '근력',
                    'thievery': '도벽',
                    'experience': '경험',
                    'critical': '치명',
                    'penetration': '불굴'
                }
                
                for stat_key, stat_name in stat_names.items():
                    stat_value = stats[stat_key]
                    if stat_key in ['critical', 'penetration']:
                        stat_text = font_text.render(f'{stat_name}: {stat_value}%', True, (200, 200, 200))
                    else:
                        stat_text = font_text.render(f'{stat_name}: {stat_value}', True, (200, 200, 200))
                    stat_rect = stat_text.get_rect(center=(popup_x + popup_width // 2, y_offset))
                    screen.blit(stat_text, stat_rect)
                    y_offset += 25
                
                confirm_button = pygame.Rect(popup_x + popup_width // 2 - 100, popup_y + popup_height - 70, 200, 50)
                self.mercenary_result_confirm_rect = confirm_button
                
                mouse_pos = pygame.mouse.get_pos()
                if confirm_button.collidepoint(mouse_pos):
                    pygame.draw.rect(screen, (70, 90, 120), confirm_button, border_radius=10)
                else:
                    pygame.draw.rect(screen, (50, 70, 100), confirm_button, border_radius=10)
                pygame.draw.rect(screen, (100, 150, 255), confirm_button, 3, border_radius=10)
                
                button_text = font_text.render('확인', True, (255, 255, 255))
                text_rect = button_text.get_rect(center=confirm_button.center)
                screen.blit(button_text, text_rect)
        
        elif self.active_popup == 'mercenary_replace':
            # 용병 교체 팝업
            if hasattr(self, 'pending_mercenary'):
                merc = self.pending_mercenary
                grades_data = self.get_mercenary_grades()
                grade_info = grades_data[merc['grade']]
                
                popup_width = 600
                popup_height = 620
                popup_x = (self.width - popup_width) // 2
                popup_y = (self.height - popup_height) // 2
                
                # 용병 교체 오버레이
                overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 180))
                screen.blit(overlay, (0, 0))
                
                popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
                self.popup_rect = popup_rect
                pygame.draw.rect(screen, (30, 35, 45), popup_rect, border_radius=15)
                pygame.draw.rect(screen, (255, 200, 100), popup_rect, 3, border_radius=15)
                
                # 제목
                title = font_title.render('용병 교체', True, (255, 200, 100))
                screen.blit(title, (popup_x + 25, popup_y + 20))
                
                # 새로 뽑은 용병 정보
                new_merc_box = pygame.Rect(popup_x + 30, popup_y + 70, popup_width - 60, 100)
                pygame.draw.rect(screen, (50, 60, 80), new_merc_box, border_radius=8)
                pygame.draw.rect(screen, grade_info['color'], new_merc_box, 3, border_radius=8)
                
                # 새 용병 정보
                new_label = font_small.render('새로 뽑은 용병:', True, (150, 150, 150))
                screen.blit(new_label, (popup_x + 45, popup_y + 78))
                
                new_name = font_text.render(f"{merc['name']} [{merc['grade']}급]", True, grade_info['color'])
                screen.blit(new_name, (popup_x + 45, popup_y + 100))
                
                new_stats = font_small.render(
                    f"근력:{merc['stats']['strength']} 치명:{merc['stats']['critical']}% "
                    f"불굴:{merc['stats']['penetration']}%",
                    True, (200, 200, 200)
                )
                screen.blit(new_stats, (popup_x + 45, popup_y + 130))
                
                # 안내 문구
                msg_text = font_text.render('교체할 용병을 선택해주세요:', True, (200, 200, 200))
                screen.blit(msg_text, (popup_x + 25, popup_y + 190))
                
                y_offset = popup_y + 230
                
                # 기존 용병 목록
                if not hasattr(self, 'mercenary_replace_rects'):
                    self.mercenary_replace_rects = {}
                self.mercenary_replace_rects.clear()
                
                for i, old_merc in enumerate(self.mercenaries):
                    card_rect = pygame.Rect(popup_x + 30, y_offset, popup_width - 60, 90)
                    self.mercenary_replace_rects[i] = card_rect
                    
                    old_grade_color = grades_data[old_merc['grade']]['color']
                    
                    mouse_pos = pygame.mouse.get_pos()
                    if card_rect.collidepoint(mouse_pos):
                        pygame.draw.rect(screen, (50, 60, 75), card_rect, border_radius=8)
                    else:
                        pygame.draw.rect(screen, (40, 45, 55), card_rect, border_radius=8)
                    pygame.draw.rect(screen, old_grade_color, card_rect, 2, border_radius=8)
                    
                    # 용병 이름
                    name_text = font_text.render(f"{old_merc['name']} [{old_merc['grade']}급]", True, old_grade_color)
                    screen.blit(name_text, (popup_x + 45, y_offset + 15))
                    
                    stats_text = font_small.render(
                        f"근력:{old_merc['stats']['strength']} 치명:{old_merc['stats']['critical']}% "
                        f"불굴:{old_merc['stats']['penetration']}%",
                        True, (180, 180, 180)
                    )
                    screen.blit(stats_text, (popup_x + 45, y_offset + 45))
                    
                    # 용병 교체 안내
                    arrow_text = font_text.render('교체할 용병을 선택해주세요', True, (100, 255, 150))
                    screen.blit(arrow_text, (popup_x + 45, y_offset + 65))
                    
                    y_offset += 100
                
                # 취소 버튼
                cancel_button = pygame.Rect(popup_x + popup_width // 2 - 60, popup_y + popup_height - 60, 120, 40)
                self.mercenary_replace_cancel_rect = cancel_button
                
                mouse_pos = pygame.mouse.get_pos()
                if cancel_button.collidepoint(mouse_pos):
                    pygame.draw.rect(screen, (80, 50, 50), cancel_button, border_radius=8)
                else:
                    pygame.draw.rect(screen, (60, 40, 40), cancel_button, border_radius=8)
                pygame.draw.rect(screen, (200, 100, 100), cancel_button, 2, border_radius=8)
                
                button_text = font_text.render('확인', True, (255, 255, 255))
                text_rect = button_text.get_rect(center=cancel_button.center)
                screen.blit(button_text, text_rect)
        
        elif self.active_popup == 'black_merchant_shop':
            # 암상인 상점 팝업 (임시로 구현한 부분)
            popup_width = 650
            popup_height = 550
            popup_x = (self.width - popup_width) // 2
            popup_y = (self.height - popup_height) // 2
            
            # 팝업 (임시로 구현한 부분)
            popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
            self.popup_rect = popup_rect
            pygame.draw.rect(screen, (20, 10, 30), popup_rect)
            pygame.draw.rect(screen, (150, 50, 200), popup_rect, 3, border_radius=10)
            
            font_title = self.korean_font_large
            font_text = self.korean_font
            font_small = self.korean_font_small
            
            # 제목
            title = font_title.render('암상인', True, (150, 50, 200))
            screen.blit(title, (popup_x + 20, popup_y + 15))
            
            # 남은 시간 표시
            time_left = int(self.black_merchant_timer)
            time_text = font_text.render(f'남은 시간: {time_left}초', True, (255, 100, 100))
            screen.blit(time_text, (popup_x + popup_width - 100, popup_y + 20))
            
            # 카테고리 설정
            if not hasattr(self, 'black_merchant_category'):
                self.black_merchant_category = 'all'
            
            tab_y = popup_y + 55
            categories = [
                ('all', '전체'),
                ('potion', '물약'),
                ('equipment', '장비'),
                ('material', '재료'),
                ('misc', '기타')
            ]
            
            tab_width = 110
            for i, (cat_id, cat_name) in enumerate(categories):
                tab_x = popup_x + 20 + i * (tab_width + 10)
                tab_rect = pygame.Rect(tab_x, tab_y, tab_width, 35)
                
                if self.black_merchant_category == cat_id:
                    pygame.draw.rect(screen, (80, 30, 100), tab_rect, border_radius=5)
                    pygame.draw.rect(screen, (150, 50, 200), tab_rect, 3, border_radius=5)
                else:
                    pygame.draw.rect(screen, (40, 20, 50), tab_rect, border_radius=5)
                    pygame.draw.rect(screen, (100, 50, 120), tab_rect, 2, border_radius=5)
                
                tab_text = font_small.render(cat_name, True, (255, 255, 255))
                text_rect = tab_text.get_rect(center=tab_rect.center)
                screen.blit(tab_text, text_rect)
                
                # 탭 영역 저장
                if not hasattr(self, 'black_merchant_tab_rects'):
                    self.black_merchant_tab_rects = {}
                self.black_merchant_tab_rects[cat_id] = tab_rect
            
            # 아이템 목록 (임시로 구현한 부분)
            item_y = tab_y + 50
            
            if not self.black_merchant_items:
                # 아이템이 없는 경우
                no_item_text = font_text.render('표시할 아이템이 없습니다.', True, (150, 150, 150))
                screen.blit(no_item_text, (popup_x + 20, item_y + 50))
            else:
                # 아이템 필터링
                if self.black_merchant_category == 'all':
                    filtered_items = self.black_merchant_items
                else:
                    filtered_items = [item for item in self.black_merchant_items if item.get('category') == self.black_merchant_category]
                
                # 최대 5개 아이템만 표시 (임시로 구현)
                display_items = filtered_items[:5]
                
                if not display_items:
                    no_item_text = font_text.render('표시할 아이템이 없습니다.', True, (150, 150, 150))
                    screen.blit(no_item_text, (popup_x + 20, item_y + 50))
                
                else:
                    for i, item in enumerate(display_items):
                        item_rect = pygame.Rect(popup_x + 30, item_y + i * 75, popup_width - 60, 65)
                    
                    # 아이템 등급별 색상
                    grade_colors = {
                        'common': (100, 100, 100),
                        'uncommon': (50, 150, 50),
                        'rare': (50, 100, 200),
                        'epic': (150, 50, 200),
                        'legendary': (255, 150, 0),
                        'mystic': (255, 50, 150)
                    }
                    border_color = grade_colors.get(item.get('item_grade', 'common'), (100, 50, 120))
                    
                    pygame.draw.rect(screen, (40, 20, 50), item_rect, border_radius=5)
                    pygame.draw.rect(screen, border_color, item_rect, 2, border_radius=5)
                    
                    # 아이콘 표시 (임시)
                    icon_filename = item.get('icon')
                    if icon_filename:
                        icon = self.load_skill_icon(item.get('item_id', item.get('id', 'unknown')), icon_filename)
                        if icon:
                            icon_img = pygame.transform.scale(icon, (48, 48))
                            screen.blit(icon_img, (item_rect.x + 10, item_rect.y + 8))
                    
                    # 아이템 이름 및 등급 표시 (임시)
                    item_name = item.get('item_name', '아이템명')
                    grade = item.get('item_grade') or ''
                    grade = grade.upper() if grade else ''
                    name_display = f"{item_name} [{grade}]" if grade else item_name
                    name_text = font_text.render(name_display, True, (255, 200, 255))
                    name_x = item_rect.x + 70 if icon_filename else item_rect.x + 15
                    screen.blit(name_text, (name_x, item_rect.y + 8))
                    
                    # 설명 (임시)
                    desc = item.get('description') or ''
                    desc = desc[:30] + '...' if len(desc) > 30 else desc
                    desc_small = self.korean_font_tiny
                    desc_text = desc_small.render(desc, True, (180, 180, 180))
                    screen.blit(desc_text, (name_x, item_rect.y + 28))
                    
                    # 가격 및 재고 표시
                    price = item.get('price', 0)
                    stock = item.get('stock', 0)
                    price_text = font_text.render(f'가격: {price} 골드 | 재고: {stock}', True, (255, 215, 0))
                    screen.blit(price_text, (name_x, item_rect.y + 45))
                    
                    # 구매 버튼
                    buy_btn = pygame.Rect(item_rect.right - 100, item_rect.y + 12, 80, 40)
                    
                    # 구매 버튼 활성화 여부
                    can_afford = self.gold >= price
                    btn_color = (60, 100, 60) if can_afford else (80, 80, 80)
                    btn_border = (100, 200, 100) if can_afford else (120, 120, 120)
                    
                    pygame.draw.rect(screen, btn_color, buy_btn, border_radius=5)
                    pygame.draw.rect(screen, btn_border, buy_btn, 2, border_radius=5)
                    
                    buy_text = font_text.render('구매', True, (255, 255, 255) if can_afford else (150, 150, 150))
                    text_rect = buy_text.get_rect(center=buy_btn.center)
                    screen.blit(buy_text, text_rect)
        
        elif self.active_popup == 'shop':
            # 상점 팝업 크기 확대 (그리드 레이아웃용)
            popup_width = 950
            popup_height = 700
            popup_x = (self.width - popup_width) // 2
            popup_y = (self.height - popup_height) // 2
            
            # 배경 - 그라데이션 효과
            popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
            self.popup_rect = popup_rect  # 클릭 이벤트 처리용
            pygame.draw.rect(screen, (25, 25, 40), popup_rect, border_radius=15)
            pygame.draw.rect(screen, (100, 255, 100), popup_rect, 3, border_radius=15)
            
            # 폰트 크기 정의
            font_title_small = self.korean_font_large
            font_text_small = self.korean_font_small
            font_tiny = self.korean_font_tiny
            
            title = font_title_small.render('상점', True, (100, 255, 100))
            screen.blit(title, (popup_x + 20, popup_y + 15))
            
            # 다이아몬드 표시
            diamond_text = font_text_small.render(f'소지 다이아: {self.format_number(self.diamond)}', True, (100, 200, 255))
            screen.blit(diamond_text, (popup_x + popup_width - 120, popup_y + 20))
            
            # 탭 영역
            tab_width = 120
            tab_height = 35
            tab_y = popup_y + 55
            
            categories = [
                ('skill', '스킬'),
                ('title', '칭호'),
                ('artifact', '유물'),
                ('potion', '물약')
            ]
            
            for i, (cat_id, cat_name) in enumerate(categories):
                tab_x = popup_x + 20 + i * (tab_width + 10)
                tab_rect = pygame.Rect(tab_x, tab_y, tab_width, tab_height)
                
                # 상점 카테고리
                if self.shop_category == cat_id:
                    pygame.draw.rect(screen, (60, 100, 60), tab_rect, border_radius=5)
                    pygame.draw.rect(screen, (100, 255, 100), tab_rect, 3, border_radius=5)
                    text_color = (255, 255, 255)
                else:
                    pygame.draw.rect(screen, (40, 40, 55), tab_rect, border_radius=5)
                    pygame.draw.rect(screen, (80, 80, 100), tab_rect, 2, border_radius=5)
                    text_color = (180, 180, 180)
                
                tab_text = font_text_small.render(cat_name, True, text_color)
                text_rect = tab_text.get_rect(center=tab_rect.center)
                screen.blit(tab_text, text_rect)
                
                # 탭 영역 저장
                if not hasattr(self, 'shop_tab_rects'):
                    self.shop_tab_rects = {}
                self.shop_tab_rects[cat_id] = tab_rect
            
            # 아이템 영역 시작 위치
            content_y = tab_y + tab_height + 20
            
            # 스크롤 영역 위치 및 크기
            scroll_area_y = content_y
            scroll_area_height = popup_height - (content_y - popup_y) - 20
            scroll_area_rect = pygame.Rect(popup_x + 20, scroll_area_y, popup_width - 40, scroll_area_height)
            
            # 스크롤 영역 클리핑 설정 (콘텐츠가 탭 영역을 가리지 않도록)
            screen.set_clip(scroll_area_rect)
            
            if self.shop_category == 'skill':
                # 스킬 목록 표시 (카드 그리드 형태)
                skills = self.get_skill_list()
                
                # 그리드 설정
                cards_per_row = 3
                card_width = 280
                card_height = 210
                card_spacing_x = 15
                card_spacing_y = 15
                start_x = popup_x + 30
                start_y = content_y + 10
                
                # 전체 콘텐츠 높이 계산
                rows = (len(skills) + cards_per_row - 1) // cards_per_row
                total_content_height = rows * (card_height + card_spacing_y)
                visible_height = scroll_area_height
                self.shop_max_scroll = max(0, total_content_height - visible_height)
                
                self.shop_skill_rects = {}  # 스킬 버튼 영역 저장
                
                for i, skill in enumerate(skills):
                    row = i // cards_per_row
                    col = i % cards_per_row
                    
                    card_x = start_x + col * (card_width + card_spacing_x)
                    card_y = start_y + row * (card_height + card_spacing_y) - self.shop_scroll_offset
                    
                    # 화면에 보이는지 확인
                    if card_y + card_height < scroll_area_y or card_y > scroll_area_y + scroll_area_height:
                        continue
                    
                    # 카드 배경 (그라디언트)
                    card_rect = pygame.Rect(card_x, card_y, card_width, card_height)
                    
                    # 등급별 색상 (에픽 = 보라색)
                    rarity_colors = {
                        'epic': (150, 50, 200),
                        'rare': (50, 150, 255),
                        'uncommon': (50, 255, 50),
                        'common': (180, 180, 180)
                    }
                    border_color = rarity_colors.get(skill.get('rarity', 'epic'), (150, 50, 200))
                    
                    # 카드 그라디언트 배경
                    self.draw_gradient_rect(screen, card_rect, (45, 35, 55), (30, 25, 40), border_radius=10)
                    pygame.draw.rect(screen, border_color, card_rect, 3, border_radius=10)
                    
                    # 스킬 아이콘 영역
                    icon_size = 80
                    icon_x = card_x + (card_width - icon_size) // 2
                    icon_y = card_y + 15
                    
                    skill_id = skill['id']
                    skill_icon = self.load_skill_icon(skill_id)
                    if skill_icon:
                        icon_img = pygame.transform.scale(skill_icon, (icon_size, icon_size))
                        screen.blit(icon_img, (icon_x, icon_y))
                    else:
                        # 아이콘 배경
                        icon_rect = pygame.Rect(icon_x, icon_y, icon_size, icon_size)
                        pygame.draw.rect(screen, (60, 50, 70), icon_rect, border_radius=8)
                        pygame.draw.rect(screen, border_color, icon_rect, 2, border_radius=8)
                    
                    # 스킬 타입 표시
                    skill_type = skill.get('type', 'passive')
                    type_prefix = '[패시브]' if skill_type == 'passive' else '[액티브]'
                    type_color = (150, 255, 150) if skill_type == 'passive' else (100, 200, 255)
                    
                    # 스킬 이름 (타입 포함)
                    name_with_type = f"{type_prefix} {skill['name']}"
                    name_text = font_text_small.render(name_with_type, True, (255, 255, 150))
                    name_rect = name_text.get_rect(center=(card_x + card_width // 2, card_y + 105))
                    screen.blit(name_text, name_rect)
                    
                    # 스킬 설명 (간략하게, 짧게)
                    desc_lines = skill['description'].split('\n')
                    desc_text = font_tiny.render(desc_lines[0][:30], True, (200, 200, 200))
                    desc_rect = desc_text.get_rect(center=(card_x + card_width // 2, card_y + 125))
                    screen.blit(desc_text, desc_rect)
                    
                    # 가격 표시 (스킬 설명 아래) - 중앙 배치 (항상 골드+다이아 모두 표시)
                    price_y = card_y + 150
                    diamond_price = skill.get('shop_diamond_price', skill.get('price', 0))
                    gold_price = skill.get('shop_gold_price', 0)
                    
                    # 임시 Surface에 전체 가격 정보 렌더링
                    price_surface = pygame.Surface((card_width, 30), pygame.SRCALPHA)
                    
                    current_x = 0
                    
                    # 골드 표시
                    if self.gold_icon_img:
                        price_surface.blit(self.gold_icon_img, (current_x, 3))
                        gold_text = font_text_small.render(f'{gold_price}', True, (255, 215, 0))
                        price_surface.blit(gold_text, (current_x + 25, 5))
                        current_x += 25 + gold_text.get_width() + 15
                    else:
                        gold_text = font_text_small.render(f'{gold_price}G', True, (255, 215, 0))
                        price_surface.blit(gold_text, (current_x, 5))
                        current_x += gold_text.get_width() + 15
                    
                    # 다이아 표시
                    if self.diamond_icon_img:
                        price_surface.blit(self.diamond_icon_img, (current_x, 3))
                        diamond_text = font_text_small.render(f'{diamond_price}', True, (100, 200, 255))
                        price_surface.blit(diamond_text, (current_x + 25, 5))
                        total_width = current_x + 25 + diamond_text.get_width()
                    else:
                        diamond_icon = font_text_small.render('◆', True, (100, 200, 255))
                        price_surface.blit(diamond_icon, (current_x, 5))
                        diamond_text = font_text_small.render(f'{diamond_price}', True, (100, 200, 255))
                        price_surface.blit(diamond_text, (current_x + 18, 5))
                        total_width = current_x + 18 + diamond_text.get_width()
                    
                    # 중앙 배치
                    price_x = card_x + (card_width - total_width) // 2
                    screen.blit(price_surface, (price_x, price_y - 5), (0, 0, total_width, 30))
                    
                    # 구매 버튼
                    buy_button = pygame.Rect(card_x + 10, card_y + card_height - 35, card_width - 20, 28)
                    
                    # 이미 구매한 스킬인지 확인
                    already_owned = self.has_skill(skill_id)
                    
                    if already_owned:
                        # 이미 보유 중인 스킬
                        self.draw_gradient_rect(screen, buy_button, (80, 80, 120), (60, 60, 90), border_radius=5)
                        pygame.draw.rect(screen, (120, 120, 180), buy_button, 2, border_radius=5)
                        buy_text = font_text_small.render('구매완료', True, (200, 200, 255))
                        text_rect = buy_text.get_rect(center=buy_button.center)
                        screen.blit(buy_text, text_rect)
                        # 구매 완료된 스킬은 클릭 영역에 저장하지 않음
                    else:
                        # 가격 타입 확인
                        price_type = skill.get('shop_price_type', 'diamond')
                        can_afford = False
                        
                        if price_type == 'gold':
                            can_afford = self.gold >= gold_price
                        elif price_type == 'diamond':
                            can_afford = self.diamond >= diamond_price
                        elif price_type == 'both':
                            can_afford = self.gold >= gold_price and self.diamond >= diamond_price
                        
                        if can_afford:
                            self.draw_gradient_rect(screen, buy_button, (60, 120, 60), (40, 90, 40), border_radius=5)
                            pygame.draw.rect(screen, (100, 255, 100), buy_button, 2, border_radius=5)
                            buy_text = font_text_small.render('구매', True, (255, 255, 255))
                        else:
                            self.draw_gradient_rect(screen, buy_button, (60, 60, 60), (40, 40, 40), border_radius=5)
                            pygame.draw.rect(screen, (100, 100, 100), buy_button, 2, border_radius=5)
                            if price_type == 'gold':
                                buy_text = font_text_small.render('골드 부족', True, (150, 150, 150))
                            elif price_type == 'both':
                                buy_text = font_text_small.render('자금 부족', True, (150, 150, 150))
                            else:
                                buy_text = font_text_small.render('다이아 부족', True, (150, 150, 150))
                        
                        text_rect = buy_text.get_rect(center=buy_button.center)
                        screen.blit(buy_text, text_rect)
                        
                        # 구매 버튼 영역 저장 (구매 가능한 경우에만)
                        self.shop_skill_rects[skill['id']] = buy_button
            
            elif self.shop_category == 'title':
                # 칭호 상태 (DB에서 불러오기)
                info_text = font_text_small.render('칭호를 선택하면 상세 정보를 볼 수 있습니다', True, (180, 180, 180))
                screen.blit(info_text, (popup_x + 20, content_y + 50))
                
                preview_text = font_tiny.render('칭호를 착용하면 캐릭터 능력치가 상승합니다', True, (150, 150, 150))
                screen.blit(preview_text, (popup_x + 20, content_y + 80))
            
            elif self.shop_category == 'artifact':
                # 유물 상태 (DB에서 불러오기)
                info_text = font_text_small.render('유물을 선택하여 상세 정보를 볼 수 있습니다', True, (180, 180, 180))
                screen.blit(info_text, (popup_x + 20, content_y + 50))
                
                preview_text = font_tiny.render('유물을 착용하면 캐릭터 능력치가 상승합니다', True, (150, 150, 150))
                screen.blit(preview_text, (popup_x + 20, content_y + 80))
            
            elif self.shop_category == 'potion':
                # 안내 텍스트
                info_text = font_tiny.render('최대 보유 수는 999개 입니다, 단축키: 1번 / 단축키: 2번', True, (255, 200, 100))
                screen.blit(info_text, (popup_x + 20, content_y))
                
                # DB에서 포션 아이템 불러오기
                potions_data = self.db.get_items_by_type('potion')
                potions = []
                for p in potions_data:
                    effect_text = ''
                    if p.get('heal_hp', 0) > 0:
                        effect_text = f"HP +{p['heal_hp']}"
                    if p.get('heal_mp', 0) > 0:
                        effect_text = f"MP +{p['heal_mp']}" if not effect_text else f"{effect_text}, MP +{p['heal_mp']}"
                    
                    potions.append({
                        'id': p['id'],
                        'name': p['name'],
                        'base_price': p['base_price'],
                        'effect': effect_text,
                        'description': p.get('description', ''),
                        'rarity': p.get('rarity', 'common')
                    })
                
                # 그리드 설정 (스킬과 동일한 카드 형태)
                cards_per_row = 3
                card_width = 280
                card_height = 200
                card_spacing_x = 15
                card_spacing_y = 15
                start_x = popup_x + 30
                start_y = content_y + 25
                
                # 포션 총 내용 높이
                rows = (len(potions) + cards_per_row - 1) // cards_per_row
                total_content_height = rows * (card_height + card_spacing_y)
                visible_height = scroll_area_height - 30
                self.shop_max_scroll = max(0, total_content_height - visible_height)
                
                if not hasattr(self, 'shop_potion_rects'):
                    self.shop_potion_rects = {}
                
                for i, potion in enumerate(potions):
                    row = i // cards_per_row
                    col = i % cards_per_row
                    
                    card_x = start_x + col * (card_width + card_spacing_x)
                    card_y = start_y + row * (card_height + card_spacing_y) - self.shop_scroll_offset
                    
                    # 화면 밖에 있으면 그리지 않음
                    if card_y + card_height < scroll_area_y or card_y > scroll_area_y + scroll_area_height:
                        continue
                    
                    # 가격 및 수량 계산
                    current_price = self.calculate_potion_price(potion['id'], potion['base_price'])
                    current_count = self.inventory.get(potion['id'], {}).get('count', 0)
                    
                    # 등급별 색상
                    rarity_colors = {
                        'legendary': (255, 150, 50),
                        'rare': (100, 150, 255),
                        'uncommon': (100, 255, 100),
                        'common': (100, 200, 255)
                    }
                    border_color = rarity_colors.get(potion.get('rarity', 'common'), (100, 200, 255))
                    
                    # 카드 배경 (그라디언트)
                    card_rect = pygame.Rect(card_x, card_y, card_width, card_height)
                    self.draw_gradient_rect(screen, card_rect, (45, 40, 50), (30, 25, 35), border_radius=10)
                    pygame.draw.rect(screen, border_color, card_rect, 3, border_radius=10)
                    
                    # 보유 수량 표시 (우측 상단)
                    if current_count > 0:
                        count_bg = pygame.Rect(card_x + card_width - 60, card_y + 5, 50, 20)
                        pygame.draw.rect(screen, (50, 50, 70, 200), count_bg, border_radius=5)
                        count_text = font_tiny.render(f'{current_count}개', True, (255, 255, 100))
                        screen.blit(count_text, (card_x + card_width - 55, card_y + 8))
                    
                    # 물약 아이콘 영역 (중앙 상단, 스킬처럼)
                    icon_size = 80
                    icon_x = card_x + (card_width - icon_size) // 2
                    icon_y = card_y + 15
                    
                    # 포션 아이콘 로드
                    potion_icon = self.load_potion_icon(potion['id'])
                    if potion_icon:
                        icon_img = pygame.transform.scale(potion_icon, (icon_size, icon_size))
                        screen.blit(icon_img, (icon_x, icon_y))
                    else:
                        # 아이콘 배경
                        icon_rect = pygame.Rect(icon_x, icon_y, icon_size, icon_size)
                        pygame.draw.rect(screen, (60, 50, 70), icon_rect, border_radius=8)
                        pygame.draw.rect(screen, border_color, icon_rect, 2, border_radius=8)
                        
                        # 기본 포션 텍스트 표시
                        if 'hp' in potion['id'].lower():
                            potion_text = font_text_small.render('HP', True, (255, 100, 100))
                        else:
                            potion_text = font_text_small.render('MP', True, (100, 100, 255))
                        text_rect = potion_text.get_rect(center=(icon_x + icon_size // 2, icon_y + icon_size // 2))
                        screen.blit(potion_text, text_rect)
                    
                    # 아이템 이름 (중앙)
                    name_text = font_text_small.render(potion['name'], True, (255, 255, 255))
                    name_rect = name_text.get_rect(center=(card_x + card_width // 2, card_y + 105))
                    screen.blit(name_text, name_rect)
                    
                    # 효과 (중앙)
                    effect_text = font_tiny.render(potion['effect'], True, (100, 255, 100))
                    effect_rect = effect_text.get_rect(center=(card_x + card_width // 2, card_y + 125))
                    screen.blit(effect_text, effect_rect)
                    
                    # 구매 버튼 영역 (1개, 10개, 100개)
                    button_y = card_y + card_height - 55
                    button_width = (card_width - 35) // 3
                    button_height = 24
                    button_spacing = 5
                    
                    if not hasattr(self, 'shop_potion_rects'):
                        self.shop_potion_rects = {}
                    if potion['id'] not in self.shop_potion_rects:
                        self.shop_potion_rects[potion['id']] = {}
                    
                    buy_counts = [1, 10, 100]
                    for idx, count in enumerate(buy_counts):
                        btn_x = card_x + 10 + idx * (button_width + button_spacing)
                        buy_button = pygame.Rect(btn_x, button_y, button_width, button_height)
                        
                        total_price = current_price * count
                        can_afford = self.gold >= total_price
                        
                        # 버튼 배경
                        if can_afford:
                            self.draw_gradient_rect(screen, buy_button, (60, 100, 60), (40, 80, 40), border_radius=4)
                            pygame.draw.rect(screen, (100, 200, 100), buy_button, 2, border_radius=4)
                            text_color = (255, 255, 255)
                        else:
                            self.draw_gradient_rect(screen, buy_button, (50, 50, 50), (35, 35, 35), border_radius=4)
                            pygame.draw.rect(screen, (80, 80, 80), buy_button, 2, border_radius=4)
                            text_color = (120, 120, 120)
                        
                        # 구매 수량 텍스트
                        count_text = font_tiny.render(f'{count}개', True, text_color)
                        count_rect = count_text.get_rect(center=(buy_button.centerx, buy_button.centery - 5))
                        screen.blit(count_text, count_rect)
                        
                        # 구매 버튼 영역 저장
                        self.shop_potion_rects[potion['id']][count] = buy_button
                    
                    # 가격 표시 (버튼 아래)
                    price_y = button_y + button_height + 5
                    
                    for idx, count in enumerate(buy_counts):
                        btn_x = card_x + 10 + idx * (button_width + button_spacing)
                        total_price = current_price * count
                        price_display = self.format_number(total_price)
                        
                        # 가격 텍스트
                        price_font = self.korean_font_tiny
                        price_text = price_font.render(f'{price_display}G', True, (255, 215, 0))
                        price_rect = price_text.get_rect(center=(btn_x + button_width // 2, price_y + 8))
                        screen.blit(price_text, price_rect)
            
            # 스크롤 영역 클리핑 해제
            screen.set_clip(None)
            
            # 스크롤바 표시
            if hasattr(self, 'shop_max_scroll') and self.shop_max_scroll > 0:
                scrollbar_x = popup_x + popup_width - 15
                scrollbar_y = scroll_area_y
                scrollbar_height = scroll_area_height
                
                # 스크롤바 배경
                pygame.draw.rect(screen, (50, 50, 50), (scrollbar_x, scrollbar_y, 10, scrollbar_height), border_radius=5)
                
                # 스크롤바 핸들
                handle_height = max(30, int(scrollbar_height * (scrollbar_height / (scrollbar_height + self.shop_max_scroll))))
                handle_y = scrollbar_y + int((scrollbar_height - handle_height) * (self.shop_scroll_offset / self.shop_max_scroll))
                pygame.draw.rect(screen, (100, 255, 100), (scrollbar_x, handle_y, 10, handle_height), border_radius=5)
            
            # 닫기 버튼 영역 설정
            self.popup_close_rect = pygame.Rect(popup_x + popup_width - 40, popup_y + 10, 30, 30)
        
        elif self.active_popup == 'enhancement':
            # 강화 팝업
            self.draw_enhancement_popup(screen)
        
        elif self.active_popup == 'enchantment':
            # 마법부여 팝업
            self.enchantment_system.draw_enchantment_popup(screen)
        
        elif self.active_popup == 'mail':
            # 우편 팝업
            self.draw_mail_popup(screen)
        
        elif self.active_popup == 'hall_of_fame':
            title = font_title.render('명예의 전당', True, (255, 215, 0))
            screen.blit(title, (popup_x + 20, popup_y + 15))
            
            text1 = font_text.render('최고의 플레이어를 확인하세요', True, (200, 200, 200))
            screen.blit(text1, (popup_x + 50, popup_y + 100))
            
            text2 = font_small.render('(곧 업데이트 예정입니다)', True, (150, 150, 150))
            screen.blit(text2, (popup_x + 50, popup_y + 150))
        
        elif self.active_popup == 'settings':
            self.settings_manager.draw_settings_popup(screen)
    
    def draw_equipment_option_popup(self, screen):
        """장비 옵션 팝업 그리기"""
        if not self.selected_equipment or self.selected_equipment not in self.equipped_items:
            return
        
        item = self.equipped_items[self.selected_equipment]
        
        # 팝업 크기 및 위치
        popup_width = 400
        popup_height = 400
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        
        # 팝업 (배경 및 테두리)
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(screen, (30, 30, 45), popup_rect, border_radius=10)
        pygame.draw.rect(screen, (100, 255, 100), popup_rect, 3, border_radius=10)
        
        # 폰트
        font_large = self.korean_font_large
        font_medium = self.korean_font_medium
        font_small = self.korean_font_small
        
        # 아이템 이름 (희귀도 색상)
        y_offset = popup_y + 30
        rarity_color = item.get('rarity_color', (255, 255, 255))
        name_text = font_large.render(item['item_name'], True, rarity_color)
        name_rect = name_text.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(name_text, name_rect)
        y_offset += 40
        
        # 옵션 제목
        option_title = font_medium.render('장비 옵션', True, (200, 200, 255))
        option_rect = option_title.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(option_title, option_rect)
        y_offset += 40
        
        # 옵션 표시
        stats_info = [
            ('strength', '근력', '+'),
            ('thievery', '도벽', '+'),
            ('experience', '경험', '+'),
            ('regeneration', '재생', '+'),
            ('luck', '행운', '+', '%'),
            ('credit', '신용', '+', '%'),
            ('critical', '치명', '+', '%'),
            ('greed', '인색', '+', '%')
        ]
        
        for stat_data in stats_info:
            stat_key = stat_data[0]
            stat_name = stat_data[1]
            prefix = stat_data[2]
            suffix = stat_data[3] if len(stat_data) > 3 else ''
            
            if stat_key not in item or item[stat_key] <= 0:
                continue
            
            value = item[stat_key]
            stat_line = f"{stat_name}: {prefix}{value}{suffix}"
            stat_text = font_small.render(stat_line, True, (220, 220, 220))
            screen.blit(stat_text, (popup_x + 30, y_offset))
            y_offset += 22
        
        # 구분선
        y_offset += 10
        pygame.draw.line(screen, (100, 100, 120), 
                        (popup_x + 30, y_offset), 
                        (popup_x + popup_width - 30, y_offset), 2)
        y_offset += 20
        
        # 강화 버튼
        button_width = 320
        button_height = 50
        button_x = popup_x + (popup_width - button_width) // 2
        
        enhance_rect = pygame.Rect(button_x, y_offset, button_width, button_height)
        self.equipment_enhance_button_rect = enhance_rect
        
        # 버튼 배경 (그라데이션 효과)
        self.draw_gradient_rect(screen, enhance_rect, (80, 100, 150), (60, 80, 130), border_radius=8)
        pygame.draw.rect(screen, (120, 150, 200), enhance_rect, 2, border_radius=8)
        
        enhance_text = font_medium.render('강화', True, (255, 255, 255))
        enhance_text_rect = enhance_text.get_rect(center=enhance_rect.center)
        screen.blit(enhance_text, enhance_text_rect)
        y_offset += 60
        
        # 마법부여 버튼
        enchant_rect = pygame.Rect(button_x, y_offset, button_width, button_height)
        self.equipment_enchant_button_rect = enchant_rect
        
        # 버튼 배경 (보라색 그라데이션)
        self.draw_gradient_rect(screen, enchant_rect, (100, 80, 150), (80, 60, 130), border_radius=8)
        pygame.draw.rect(screen, (150, 120, 200), enchant_rect, 2, border_radius=8)
        
        enchant_text = font_medium.render('마법부여', True, (255, 255, 255))
        enchant_text_rect = enchant_text.get_rect(center=enchant_rect.center)
        screen.blit(enchant_text, enchant_text_rect)
        y_offset += 60
    
    def enhance_equipment(self):
        """장비 강화 팝업 활성화"""
        if not self.selected_equipment or self.selected_equipment not in self.equipped_items:
            return
        
        # 강화 팝업 활성화
        self.active_popup = 'enhancement'
        self.enhancement_target = self.selected_equipment
        self.selected_equipment = None
    
    def enchant_equipment(self):
        """장비 마법부여 팝업 활성화"""
        if not self.selected_equipment or self.selected_equipment not in self.equipped_items:
            return
        
        # 마법부여 팝업 활성화
        self.active_popup = 'enchantment'
        self.enchantment_system.enchant_target = self.selected_equipment
        self.enchantment_system.selected_stat = None
        self.selected_equipment = None
    
    def draw_enhancement_popup(self, screen):
        """장비 강화 팝업 그리기"""
        if not self.enhancement_target or self.enhancement_target not in self.equipped_items:
            self.active_popup = None
            return
        
        item = self.equipped_items[self.enhancement_target]
        current_level = item.get('enhancement_level', 0)
        
        # 팝업 크기 및 위치
        popup_width = 650
        popup_height = 600
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        
        # 팝업 (배경 및 테두리)
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        self.popup_rect = popup_rect
        
        # 오버레이 생성
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(220)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        
        # 팝업 배경 - 어두운 회색 배경 (반투명)
        pygame.draw.rect(screen, (20, 22, 28), popup_rect, border_radius=12)
        
        # 팝업 테두리
        pygame.draw.rect(screen, (150, 120, 60), popup_rect, 3, border_radius=12)
        
        # 폰트
        font_title = self.korean_font_large
        font_large = self.korean_font_medium
        font_medium = self.korean_font
        font_small = self.korean_font_small
        
        # 제목 (강화)
        y_offset = popup_y + 25
        title_text = '장비 강화'
        title = font_title.render(title_text, True, (200, 170, 100))
        title_rect = title.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(title, title_rect)
        
        # 닫기 버튼
        close_size = 28
        close_x = popup_x + popup_width - close_size - 15
        close_y = popup_y + 15
        close_rect = pygame.Rect(close_x, close_y, close_size, close_size)
        pygame.draw.rect(screen, (180, 50, 50), close_rect, border_radius=4)
        close_text = font_medium.render('X', True, (255, 255, 255))
        close_text_rect = close_text.get_rect(center=close_rect.center)
        screen.blit(close_text, close_text_rect)
        self.enhancement_close_button_rect = close_rect
        
        y_offset += 40
        
        # 장비 이름 표시 (강화 대상)
        item_name = item['item_name']
        rarity_color = item.get('rarity_color', (255, 255, 255))
        name_text = font_large.render(item_name, True, rarity_color)
        name_rect = name_text.get_rect(center=(popup_x + popup_width // 2, y_offset + 15))
        screen.blit(name_text, name_rect)
        
        # 강화 목표 레벨 표시
        upgrade_to_text = f'강화 레벨: Level {current_level + 1}'
        upgrade_text = font_small.render(upgrade_to_text, True, (180, 180, 180))
        upgrade_rect = upgrade_text.get_rect(center=(popup_x + popup_width // 2, y_offset + 40))
        screen.blit(upgrade_text, upgrade_rect)
        
        y_offset += 70
        
        # 강화 사운드
        import json
        rate_info = self.db.get_enhancement_rate(current_level)
        
        if not rate_info:
            error_text = font_large.render('유효한 강화 정보가 없습니다.', True, (255, 200, 100))
            error_rect = error_text.get_rect(center=(popup_x + popup_width // 2, y_offset + 50))
            screen.blit(error_text, error_rect)
            return
        
        # 능력치 표시
        stat_names_kr = {
            'strength': '근력', 'thievery': '도벽', 'experience': '경험', 
            'regeneration': '재생', 'luck': '운', 'credit': '신용',
            'critical': '치명', 'greed': '인색', 'penetration': '관통'
        }
        
        # Current과 Next Upgrade 박스 (팝업 위치)
        box_width = 240
        box_height = 220
        box_spacing = 20
        left_box_x = popup_x + (popup_width - box_width * 2 - box_spacing) // 2
        right_box_x = left_box_x + box_width + box_spacing
        boxes_y = y_offset
        
        # 능력치 계산
        active_stats = []
        for stat_key, stat_name_kr in stat_names_kr.items():
            if stat_key in item and item[stat_key] > 0:
                current_value = float(item[stat_key])
                next_value = round(current_value * 1.1, 2) if stat_key in ['luck', 'penetration'] else int(current_value * 1.1)
                increase = next_value - current_value
                active_stats.append((stat_name_kr, current_value, next_value, increase, stat_key))
        
        # 현재 능력치 박스 - Current
        left_box = pygame.Rect(left_box_x, boxes_y, box_width, box_height)
        pygame.draw.rect(screen, (25, 30, 40), left_box, border_radius=8)
        pygame.draw.rect(screen, (60, 70, 90), left_box, 2, border_radius=8)
        
        # Current 제목
        current_label = font_medium.render('현재 능력치:', True, (180, 180, 180))
        screen.blit(current_label, (left_box.x + 12, left_box.y + 12))
        
        # 장비 이름
        item_level_text = f'{item["item_name"]}'
        item_text = font_small.render(item_level_text, True, rarity_color)
        screen.blit(item_text, (left_box.x + 12, left_box.y + 38))
        
        # 장비 레벨
        level_text = font_small.render(f'장비 레벨 {item.get("item_level", 1)}', True, (150, 150, 150))
        screen.blit(level_text, (left_box.x + 12, left_box.y + 56))
        
        # 강화 레벨
        upgrade_level_text = font_small.render(f'강화 레벨: {current_level}/12', True, (150, 150, 150))
        screen.blit(upgrade_level_text, (left_box.x + 12, left_box.y + 74))
        
        # 능력치 표시
        stat_y = left_box.y + 100
        for stat_name, current_val, _, _, stat_key in active_stats[:5]:  # 최대 5개만 표시
            formatted_val = f'{current_val:.1f}' if stat_key in ['luck', 'penetration'] else f'{int(current_val)}'
            stat_line = font_small.render(f'{formatted_val} {stat_name}', True, (200, 200, 200))
            screen.blit(stat_line, (left_box.x + 12, stat_y))
            stat_y += 20
        
        # 다음 강화 박스 - Next Upgrade
        right_box = pygame.Rect(right_box_x, boxes_y, box_width, box_height)
        pygame.draw.rect(screen, (25, 30, 40), right_box, border_radius=8)
        pygame.draw.rect(screen, (60, 70, 90), right_box, 2, border_radius=8)
        
        # Next Upgrade 제목
        next_label = font_medium.render('다음 강화:', True, (180, 180, 180))
        screen.blit(next_label, (right_box.x + 12, right_box.y + 12))
        
        # 장비 이름
        next_item_text = font_small.render(item_level_text, True, rarity_color)
        screen.blit(next_item_text, (right_box.x + 12, right_box.y + 38))
        
        # 장비 레벨 (다음 강화)
        next_level_val = item.get("item_level", 1) + 3
        next_level_text = font_small.render(f'장비 레벨 {next_level_val}', True, (100, 200, 100))
        screen.blit(next_level_text, (right_box.x + 12, right_box.y + 56))
        increase_text = font_small.render(f' +3', True, (100, 255, 100))
        screen.blit(increase_text, (right_box.x + 130, right_box.y + 56))
        
        # 강화 레벨
        next_upgrade_text = font_small.render(f'강화 레벨: {current_level + 1}/12', True, (100, 200, 100))
        screen.blit(next_upgrade_text, (right_box.x + 12, right_box.y + 74))
        
        # 능력치 표시 (다음 강화)
        stat_y = right_box.y + 100
        for stat_name, current_val, next_val, increase, stat_key in active_stats[:5]:
            if stat_key in ['luck', 'penetration']:
                stat_line = font_small.render(f'{next_val:.1f} {stat_name}', True, (200, 200, 200))
                screen.blit(stat_line, (right_box.x + 12, stat_y))
                increase_line = font_small.render(f' (+{increase:.1f})', True, (100, 255, 100))
                screen.blit(increase_line, (right_box.x + 100, stat_y))
            else:
                stat_line = font_small.render(f'{int(next_val)} {stat_name}', True, (200, 200, 200))
                screen.blit(stat_line, (right_box.x + 12, stat_y))
                increase_line = font_small.render(f' (+{int(increase)})', True, (100, 255, 100))
                screen.blit(increase_line, (right_box.x + 90, stat_y))
            stat_y += 20
        
        y_offset += box_height + 15
        
        # 총 비용 박스
        materials_required = json.loads(rate_info['materials_required'])
        gold_cost = rate_info['gold_cost']
        success_rate = rate_info['success_rate']
        
        # 비용 박스 높이 계산 (재료 개수에 따라 다름)
        material_count = len(materials_required)
        cost_box_height = 40 + (material_count * 28) + 30  # 여백 + 재료 + 골드
        cost_box = pygame.Rect(popup_x + 40, y_offset, popup_width - 80, cost_box_height)
        pygame.draw.rect(screen, (25, 30, 40), cost_box, border_radius=6)
        pygame.draw.rect(screen, (60, 70, 90), cost_box, 1, border_radius=6)
        
        # 비용 제목
        cost_label = font_medium.render('비용:', True, (180, 180, 180))
        screen.blit(cost_label, (cost_box.x + 15, cost_box.y + 12))
        
        # 강화 가능 여부 표시
        can_enhance = True
        mat_y = cost_box.y + 38
        
        for material_id, amount in materials_required.items():
            owned = self.inventory.get(material_id, {}).get('count', 0)
            if owned < amount:
                can_enhance = False
            
            # 재료 정보 조회
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("SELECT name, icon FROM items WHERE id = %s", (material_id,))
            material_info = cursor.fetchone()
            cursor.close()
            
            if material_info:
                material_name = material_info['name']
                material_icon_path = material_info.get('icon', '')
            else:
                material_name = material_id
                material_icon_path = ''
            
            # 재료 아이콘 표시
            icon_x = cost_box.x + 15
            if material_icon_path:
                try:
                    # DB에서 가져온 images/icon/ 경로를 추가
                    if not material_icon_path.startswith('images/'):
                        material_icon_path = f'images/icon/{material_icon_path}'
                    icon_img = pygame.image.load(get_resource_path(material_icon_path)).convert_alpha()
                    icon_img = pygame.transform.scale(icon_img, (22, 22))
                    screen.blit(icon_img, (icon_x, mat_y))
                    icon_x += 28
                except Exception as e:
                    print(f"재료 아이콘 로드 실패: {material_icon_path} - {e}")
            
            # 재료 이름 표시
            name_text = font_small.render(material_name[:8], True, (200, 200, 200))
            screen.blit(name_text, (icon_x, mat_y + 3))
            
            # 재료 수량 표시 (보유량)
            has_enough = owned >= amount
            count_color = (200, 200, 200) if has_enough else (255, 120, 120)
            count_text = font_small.render(f'{owned}/{amount}', True, count_color)
            count_x = cost_box.right - 60
            screen.blit(count_text, (count_x, mat_y + 3))
            
            mat_y += 28
        
        # 구분선
        pygame.draw.line(screen, (60, 70, 90), 
                        (cost_box.x + 15, mat_y), 
                        (cost_box.right - 15, mat_y), 1)
        mat_y += 8
        
        # 골드 확인
        has_gold = self.gold >= gold_cost
        if not has_gold:
            can_enhance = False
        
        # 골드 아이콘 표시
        icon_x = cost_box.x + 15
        try:
            gold_icon_img = pygame.image.load(get_resource_path('images/icon/INV_Misc_Coin_01.PNG')).convert_alpha()
            gold_icon_img = pygame.transform.scale(gold_icon_img, (22, 22))
            screen.blit(gold_icon_img, (icon_x, mat_y))
            icon_x += 28
        except:
            # 아이콘 로드 실패 시 대체 표시
            gold_emoji = font_medium.render('골드', True, (255, 220, 120))
            screen.blit(gold_emoji, (icon_x, mat_y))
            icon_x += 25
        
        # 골드 텍스트
        gold_label = font_small.render('골드', True, (200, 200, 200))
        screen.blit(gold_label, (icon_x, mat_y + 3))
        
        # 골드 금액 (보유량)
        gold_text = font_small.render(f'{gold_cost:,}', True, (255, 220, 120) if has_gold else (255, 120, 120))
        screen.blit(gold_text, (cost_box.right - 80, mat_y + 3))
        
        y_offset += cost_box_height + 12
        
        # 강화 버튼 (클릭 가능 여부)
        button_width = popup_width - 80
        button_height = 48
        button_x = popup_x + 40
        
        enhance_button_rect = pygame.Rect(button_x, y_offset, button_width, button_height)
        self.enhancement_button_rect = enhance_button_rect
        
        if can_enhance:
            # 강화 버튼 (활성화 - 붉은 색 테두리)
            pygame.draw.rect(screen, (140, 40, 40), enhance_button_rect, border_radius=6)
            pygame.draw.rect(screen, (180, 60, 60), enhance_button_rect, 2, border_radius=6)
            button_text = '강화하기'
            text_color = (255, 255, 255)
        else:
            # 비활성화 버튼
            pygame.draw.rect(screen, (40, 40, 45), enhance_button_rect, border_radius=6)
            pygame.draw.rect(screen, (80, 80, 85), enhance_button_rect, 1, border_radius=6)
            button_text = '강화 불가'
            text_color = (120, 120, 120)
        
        # 버튼 텍스트
        button_text_render = font_large.render(button_text, True, text_color)
        button_text_rect = button_text_render.get_rect(center=enhance_button_rect.center)
        screen.blit(button_text_render, button_text_rect)
        
        # 성공 확률 표시 (버튼 아래)
        y_offset += button_height + 8
        success_text = font_small.render(f'성공률: {success_rate}%', True, (150, 150, 150))
        success_rect = success_text.get_rect(center=(popup_x + popup_width // 2, y_offset))
        screen.blit(success_text, success_rect)
    
    def attempt_enhancement(self):
        """강화 시도 (클릭 시 호출)"""
        if self.enhancement_in_progress:
            return
        
        if not self.enhancement_target or self.enhancement_target not in self.equipped_items:
            return
        
        item = self.equipped_items[self.enhancement_target]
        current_level = item.get('enhancement_level', 0)
        
        # 강화 사운드 재생
        import json
        rate_info = self.db.get_enhancement_rate(current_level)
        
        if not rate_info:
            self.floating_messages.append(('현재 강화 정보를 불러올 수 없습니다!', self.width // 2 - 100, 300, 2.0, (255, 100, 100)))
            return
        
        # 재료 확인
        materials_required = json.loads(rate_info['materials_required'])
        for material_id, amount in materials_required.items():
            owned = self.inventory.get(material_id, {}).get('count', 0)
            if owned < amount:
                self.floating_messages.append(('재료가 부족합니다!', self.width // 2 - 100, 300, 2.0, (255, 100, 100)))
                return
        
        # 골드 확인
        if self.gold < rate_info['gold_cost']:
            self.floating_messages.append(('골드가 부족합니다!', self.width // 2 - 100, 300, 2.0, (255, 100, 100)))
            return
        
        # 강화 사운드 재생
        if self.enhancement_sound and self.sfx_enabled:
            self.enhancement_sound.set_volume(self.sfx_volume)
            self.enhancement_sound.play()
        
        # 강화 진행 중 상태 설정
        self.enhancement_in_progress = True
        self.enhancement_start_time = time.time()
        
    
    def process_enhancement_result(self):
        """강화 결과 처리 (강화 진행 후 호출)"""
        if not self.enhancement_target or self.enhancement_target not in self.equipped_items:
            self.enhancement_in_progress = False
            return
        
        item = self.equipped_items[self.enhancement_target]
        current_level = item.get('enhancement_level', 0)
        
        # 강화 사운드 재생
        import json
        import random
        rate_info = self.db.get_enhancement_rate(current_level)
        
        if not rate_info:
            self.enhancement_in_progress = False
            return
        
        materials_required = json.loads(rate_info['materials_required'])
        
        # 재료 차감
        for material_id, amount in materials_required.items():
            if material_id in self.inventory:
                self.inventory[material_id]['count'] -= amount
                if self.inventory[material_id]['count'] <= 0:
                    del self.inventory[material_id]
        
        # 골드 차감
        self.gold -= rate_info['gold_cost']
        self.update_gold_db()
        
        # 성공 확률
        success_rate = float(rate_info['success_rate'])
        roll = random.uniform(0, 100)
        success = roll < success_rate  # 100% 확률은 100 보다 작아야 성공
        
        equipment_id = item['id']
        
        if success:
            # 강화 성공
            new_level = current_level + 1
            self.db.update_equipment_enhancement(equipment_id, new_level)
            item['enhancement_level'] = new_level
            
            # 아이템 이름 업데이트 (기존 +n 강화 레벨 제거 후 새로운 강화 레벨 추가)
            # 기본 아이템 이름이 없으면 기본 아이템 이름을 저장
            if 'base_item_name' not in item:
                # +n 부분이 있으면, 제거하고 기본 이름 저장
                if ' +' in item['item_name']:
                    item['base_item_name'] = item['item_name'].split(' +')[0]
                else:
                    item['base_item_name'] = item['item_name']
            
            # 새로운 아이템 이름 설정
            item['item_name'] = f"{item['base_item_name']} +{new_level}"
            
            self.floating_messages.append((f'강화 성공! +{new_level}', self.width // 2 - 100, 300, 2.5, (100, 255, 100)))
            self.db.log_enhancement_attempt(self.user['id'], equipment_id, current_level, True, False, materials_required)
            
            # 능력치 재계산
            self.calculate_total_stats()
            
        else:
            # 강화 실패
            self.floating_messages.append(('강화 실패!', self.width // 2 - 100, 300, 2.0, (255, 150, 150)))
            
            if rate_info['destroy_on_fail']:
                # 아이템 파괴
                self.db.delete_equipment(equipment_id)
                del self.equipped_items[self.enhancement_target]
                
                self.floating_messages.append((f'{item["item_name"]} 파괴!', self.width // 2 - 100, 300, 3.0, (255, 50, 50)))
                self.db.log_enhancement_attempt(self.user['id'], equipment_id, current_level, False, True, materials_required)
                
                self.enhancement_target = None
                self.active_popup = None
            else:
                # 아이템 유지
                self.db.log_enhancement_attempt(self.user['id'], equipment_id, current_level, False, False, materials_required)
        
        # 강화 진행 상태 해제
        self.enhancement_in_progress = False
    
    # ==================== 빌드(스킬트리) 팝업 ====================
    def draw_build_popup(self, screen):
        """빌드(스킬트리) 팝업 그리기"""
        # 화면 어둡게 (배경 흐리게)
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        # 팝업 배경
        popup_width = 800
        popup_height = 600
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        # 팝업 영역 (클릭 영역)
        self.popup_rect = popup_rect
        pygame.draw.rect(screen, (30, 30, 45), popup_rect, border_radius=10)
        pygame.draw.rect(screen, (100, 120, 180), popup_rect, 3, border_radius=10)
        
        # 제목
        title_font = self.korean_font_xl
        text_font = self.korean_font_medium
        button_font = self.korean_font
        
        title_surface = title_font.render('빌드 (스킬 트리)', True, (255, 215, 0))
        screen.blit(title_surface, (popup_x + 20, popup_y + 15))
        
        # 선택된 직업 조합 표시
        selected_text = "선택된 직업: "
        if self.build_selection[0] and self.build_selection[1]:
            job1_name = self.available_jobs[self.build_selection[0]]
            job2_name = self.available_jobs[self.build_selection[1]]
            # 직업 조합 확인
            combo_job = self.job_combinations.get((self.build_selection[0], self.build_selection[1]))
            if combo_job:
                selected_text += f"{job1_name} + {job2_name} = {combo_job}"
            else:
                selected_text += f"{job1_name} + {job2_name}"
        elif self.build_selection[0]:
            selected_text += f"{self.available_jobs[self.build_selection[0]]} (1개 빌드 선택)"
        else:
            selected_text += "없음 (2개 빌드 선택)"
        
        selected_surface = text_font.render(selected_text, True, (150, 255, 150))
        screen.blit(selected_surface, (popup_x + 20, popup_y + 60))
        
        # 패시브 스킬 정보 표시 (직업 조합이 있을 때)
        if self.build_selection[0] and self.build_selection[1]:
            combo_job = self.job_combinations.get((self.build_selection[0], self.build_selection[1]))
            if combo_job and combo_job in self.job_passive_skills:
                passive_info = self.job_passive_skills[combo_job]
                passive_rect = pygame.Rect(popup_x + 20, popup_y + 85, popup_width - 40, 60)
                pygame.draw.rect(screen, (60, 50, 70), passive_rect, border_radius=8)
                pygame.draw.rect(screen, (150, 120, 180), passive_rect, 2, border_radius=8)
                
                small_font = self.korean_font
                passive_name = small_font.render(f"패시브 스킬: {passive_info['name']}", True, (255, 215, 0))
                screen.blit(passive_name, (popup_x + 30, popup_y + 92))
                
                desc_font = self.korean_font_small
                passive_desc = desc_font.render(passive_info['description'], True, (200, 220, 255))
                screen.blit(passive_desc, (popup_x + 30, popup_y + 115))
        

        
        # 빌드 팝업 위치
        content_y = popup_y + 160 if (self.build_selection[0] and self.build_selection[1]) else popup_y + 120
        content_rect = pygame.Rect(popup_x + 40, content_y, popup_width - 80, popup_height - 220 if (self.build_selection[0] and self.build_selection[1]) else popup_height - 180)
        
        # 10개의 직업 카드 그리드 (5열 2행 배치 + 5열 2행 위치)
        rows = 2  # 2행으로 구성 (10개 직업)
        cols = 5
        total_jobs = len(self.available_jobs)
        
        # 이용 가능한 너비 계산 (여백 포함)
        available_width = content_rect.width
        available_height = content_rect.height
        spacing_x = 15
        spacing_y = 20  # 세로 간격
        
        card_width = (available_width - spacing_x * (cols - 1)) // cols
        card_height = min(180, (available_height - spacing_y * (rows - 1)) // rows)  # 최대 카드 높이
        
        # 전체 그리드 크기 계산
        total_grid_width = card_width * cols + spacing_x * (cols - 1)
        total_grid_height = card_height * rows + spacing_y * (rows - 1)
        
        # 그리드 오프셋 계산 (중앙 정렬)
        offset_x = (content_rect.width - total_grid_width) // 2
        offset_y = (content_rect.height - total_grid_height) // 2
        
        # 직업 아이콘
        job_icons = {
            'talent': '재주',
            'charm': '매력',
            'wisdom': '지혜',
            'accuracy': '명중',
            'dexterity': '기교',
            'courage': '용기',
            'faith': '신앙',
            'politics': '정치',
            'shamanism': '주술',
            'miracle': '기적'
        }
        
        # 빌드 확인을 위한 데이터 가져오기
        build_descriptions = self.game_data.get_build_descriptions()
        build_stat_bonuses = self.game_data.get_build_stat_bonuses()
        
        # 5x5 위치 (25개, 10개 직업)
        jobs_list = list(self.available_jobs.items())
        self.build_job_rects = {}
        
        for idx, (job_id, job_name) in enumerate(jobs_list):
            row = idx // cols
            col = idx % cols
            
            card_x = content_rect.x + offset_x + col * (card_width + spacing_x)
            card_y = content_rect.y + offset_y + row * (card_height + spacing_y)
            
            card_rect = pygame.Rect(card_x, card_y, card_width, card_height)
            self.build_job_rects[job_id] = card_rect
            
            # 직업 확인
            is_selected = job_id in self.build_selection
            is_locked = job_id in self.locked_jobs
            
            # 카드 그리기
            if is_locked:
                # 잠금 상태
                pygame.draw.rect(screen, (30, 30, 35), card_rect, border_radius=10)
                pygame.draw.rect(screen, (60, 60, 70), card_rect, 2, border_radius=10)
            elif is_selected:
                pygame.draw.rect(screen, (70, 90, 130), card_rect, border_radius=10)
                pygame.draw.rect(screen, (150, 200, 255), card_rect, 3, border_radius=10)
            else:
                pygame.draw.rect(screen, (45, 50, 70), card_rect, border_radius=10)
                pygame.draw.rect(screen, (100, 120, 150), card_rect, 2, border_radius=10)
            
            # 아이콘 배경
            icon_rect = pygame.Rect(card_x + 20, card_y + 20, 100, 80)
            if is_locked:
                pygame.draw.rect(screen, (40, 40, 45), icon_rect, border_radius=8)
            else:
                pygame.draw.rect(screen, (60, 65, 85), icon_rect, border_radius=8)
            
            # 아이콘 상태 표시 (이미지 로드, 기본 아이콘)
            icon_loaded = False
            icon_files = {
                'talent': 'Ability_Racial_Mastercraft.PNG',
                'charm': 'Achievement_Halloween_Smiley_01.PNG',
                'wisdom': 'Achievement_BG_masterofallBGs.PNG',
                'accuracy': 'Ability_Hisek_Aim.PNG',
                'dexterity': 'Ability_Hunter_AspectOfTheMonkey.PNG',
                'courage': 'Ability_Warrior_WarCry.PNG',
                'faith': 'Ability_PVP_DefenderoftheWeak.PNG',
                'politics': 'Ability_Paladin_HandofHindrance.PNG',
                'shamanism': 'Ability_Priest_ClarityofPower.PNG',
                'miracle': 'Ability_Priest_SoulWarding.PNG'
            }
            
            if job_id in icon_files:
                try:
                    icon_img = pygame.image.load(get_resource_path(f'images/icon/{icon_files[job_id]}'))
                    icon_img = pygame.transform.scale(icon_img, (70, 70))
                    icon_img_rect = icon_img.get_rect(center=icon_rect.center)
                    screen.blit(icon_img, icon_img_rect)
                    icon_loaded = True
                except:
                    pass
            
            if not icon_loaded:
                icon_emoji = job_icons.get(job_id, '아이콘표시')
                icon_text = button_font.render(icon_emoji, True, (255, 255, 255) if not is_locked else (100, 100, 100))
                icon_text_rect = icon_text.get_rect(center=icon_rect.center)
                screen.blit(icon_text, icon_text_rect)
            
            # 잠금 표시 (자물쇠)
            if is_locked:
                lock_text = button_font.render('잠김', True, (150, 150, 150))
                lock_rect = lock_text.get_rect(center=(card_x + card_width - 25, card_y + 25))
                screen.blit(lock_text, lock_rect)
            
            # 직업 이름
            name_text = button_font.render(job_name, True, (255, 255, 255) if not is_locked else (120, 120, 120))
            name_rect = name_text.get_rect(center=(card_x + card_width // 2, card_y + 115))
            screen.blit(name_text, name_rect)
            
            # 숙련도 표시 (직업 카드 상단)
            if job_id in self.job_proficiency and not is_locked:
                prof = self.job_proficiency[job_id]
                prof_font = self.korean_font_tiny
                prof_text = f"숙련도 Lv.{prof['level']} ({prof['exp']}/{self.calculate_proficiency_exp_required(prof['level'])})"
                prof_surface = prof_font.render(prof_text, True, (255, 215, 100))
                prof_rect = prof_surface.get_rect(center=(card_x + card_width // 2, card_y + 8))
                screen.blit(prof_surface, prof_rect)
            
            # 능력치 보너스 표시
            stat_font = self.korean_font_tiny
            stat_bonuses = build_stat_bonuses.get(job_id, {})
            
            if stat_bonuses and not is_locked:
                # 능력치 보너스 2줄로 표시
                stat_texts = []
                stat_names_kr = {
                    'strength': '근력', 'thievery': '도벽', 'experience': '경험',
                    'regeneration': '재생', 'luck': '행운', 'credit': '신용',
                    'critical': '치명', 'greed': '인색', 'penetration': '불굴'
                }
                
                for stat_key, value in stat_bonuses.items():
                    if stat_key in stat_names_kr:
                        stat_texts.append(f"{stat_names_kr[stat_key]}+{value}")
                
                # 능력치 
                if len(stat_texts) > 0:
                    line1 = ' '.join(stat_texts[:2])
                    stat1 = stat_font.render(line1, True, (150, 220, 150))
                    stat1_rect = stat1.get_rect(center=(card_x + card_width // 2, card_y + 138))
                    screen.blit(stat1, stat1_rect)
                    
                    if len(stat_texts) > 2:
                        line2 = ' '.join(stat_texts[2:])
                        stat2 = stat_font.render(line2, True, (150, 220, 150))
                        stat2_rect = stat2.get_rect(center=(card_x + card_width // 2, card_y + 152))
                        screen.blit(stat2, stat2_rect)
                
                # 숙련도 보너스 표시 (직업별 특화 보너스)
                if job_id in self.job_proficiency:
                    bonuses = self.get_job_proficiency_bonus(job_id)
                    prof_bonus_text = f"숙련+{bonuses['damage']:.1f}%"
                    prof_bonus_surface = stat_font.render(prof_bonus_text, True, (100, 200, 255))
                    prof_bonus_rect = prof_bonus_surface.get_rect(center=(card_x + card_width // 2, card_y + 165))
                    screen.blit(prof_bonus_surface, prof_bonus_rect)
            elif is_locked:
                desc_text = stat_font.render('(능력치 잠김)', True, (100, 100, 100))
                desc_rect = desc_text.get_rect(center=(card_x + card_width // 2, card_y + 145))
                screen.blit(desc_text, desc_rect)
        
        # 안내 문구
        info_font = self.korean_font_small
        info_text = info_font.render('2차 직업을 선택해주세요. 선택 후에는 변경할 수 없습니다.', True, (200, 200, 220))
        info_rect = info_text.get_rect(center=(popup_x + popup_width // 2, popup_y + popup_height - 40))
        screen.blit(info_text, info_rect)
    

    # ==================== 빌드 팝업 ====================
    def get_current_job_name(self):
        """현재 직업명 반환 (BuildSystem 연동 함수)"""
        return self.build_system.get_current_job_name()
    
    def update_character_job(self):
        """캐릭터 직업 정보 DB 저장 (BuildSystem 연동 함수)"""
        self.build_system.update_character_job()
    
    def select_build_job(self, job_id):
        """빌드 선택/변경 (BuildSystem 연동 함수)"""
        self.build_system.select_job(job_id)
    
    # ==================== 로어 팝업 ====================
    def open_lore_popup(self):
        """로어 팝업 열기"""
        self.load_lore_data()
        self.active_popup = 'lore'
    
    def load_lore_data(self):
        """로어 데이터 로드 (LoreSystem 연동 함수)"""
        self.lore_system.load_lore_data()
    
    def draw_mail_popup(self, screen):
        """우편 팝업 그리기"""
        # 오버레이
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))
        
        # 팝업 영역
        popup_width = 950
        popup_height = 680
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        self.popup_rect = popup_rect
        # 그라데이션 배경
        for i in range(popup_height):
            ratio = i / popup_height
            r = int(25 + (35 - 25) * ratio)
            g = int(30 + (40 - 30) * ratio)
            b = int(50 + (60 - 50) * ratio)
            pygame.draw.line(screen, (r, g, b), (popup_x, popup_y + i), (popup_x + popup_width, popup_y + i))
        
        pygame.draw.rect(screen, (80, 100, 130), popup_rect, 2, border_radius=10)
        
        # 폰트
        title_font = self.korean_font_xl
        text_font = self.korean_font
        small_font = self.korean_font_small
        
        # 상단 헤더 영역
        header_rect = pygame.Rect(popup_x, popup_y, popup_width, 60)
        pygame.draw.rect(screen, (35, 40, 55), header_rect)
        pygame.draw.line(screen, (80, 100, 130), (popup_x, popup_y + 60), (popup_x + popup_width, popup_y + 60), 2)
        
        # 제목
        title = title_font.render('우편함', True, (200, 220, 240))
        screen.blit(title, (popup_x + 25, popup_y + 15))
        
        # 우편 데이터 로드
        if not hasattr(self, 'mail_loaded'):
            self.mail_system.load_mails()
            self.mail_loaded = True
        
        mails = self.mail_system.mail_list
        
        # 탭 영역 (받은 우편 / 보낸 우편)
        tab_y = popup_y + 60
        tab_height = 45
        tab1_rect = pygame.Rect(popup_x + 20, tab_y + 10, 150, tab_height - 10)
        
        # 받은 우편 탭 (활성)
        pygame.draw.rect(screen, (50, 60, 80), tab1_rect, border_radius=5)
        tab1_text = text_font.render(f'받은 우편 ({len(mails)})', True, (220, 220, 240))
        tab1_text_rect = tab1_text.get_rect(center=tab1_rect.center)
        screen.blit(tab1_text, tab1_text_rect)
        
        # 목록: 우편 리스트
        list_x = popup_x + 20
        list_y = popup_y + 110
        list_width = 380
        list_height = popup_height - 130
        
        pygame.draw.rect(screen, (25, 30, 40), (list_x, list_y, list_width, list_height), border_radius=8)
        pygame.draw.rect(screen, (60, 70, 90), (list_x, list_y, list_width, list_height), 1, border_radius=8)
        
        # 우편 리스트 그리기
        mail_y = list_y + 10
        for idx, mail in enumerate(mails[:9]):  # 최대 9개 표시
            mail_rect = pygame.Rect(list_x + 10, mail_y, list_width - 20, 65)
            
            # 선택된 우편 강조
            is_selected = self.mail_system.selected_mail and self.mail_system.selected_mail['id'] == mail['id']
            
            if is_selected:
                pygame.draw.rect(screen, (60, 75, 100), mail_rect, border_radius=6)
                pygame.draw.rect(screen, (100, 140, 180), mail_rect, 2, border_radius=6)
            else:
                # 우편 읽음 상태
                if not mail.get('is_read'):
                    pygame.draw.rect(screen, (45, 55, 75), mail_rect, border_radius=6)
                else:
                    pygame.draw.rect(screen, (35, 40, 55), mail_rect, border_radius=6)
                pygame.draw.rect(screen, (60, 70, 90), mail_rect, 1, border_radius=6)
            
            # 상단: 발신자 + 시간
            sender = mail.get('sender_name', '시스템') if mail['sender_id'] != 0 else '시스템'
            if sender == 'wadmin':
                sender = '고객지원'
            sender_color = (255, 215, 100) if mail['sender_id'] == 0 or sender == '고객지원' else (150, 170, 190)
            sender_text = small_font.render(f'발신: {sender}', True, sender_color)
            screen.blit(sender_text, (mail_rect.x + 12, mail_rect.y + 8))
            
            # 중앙: 제목
            subject = mail['subject'][:30] + '...' if len(mail['subject']) > 30 else mail['subject']
            subject_text = text_font.render(subject, True, (220, 220, 240) if not mail.get('is_read') else (180, 180, 200))
            screen.blit(subject_text, (mail_rect.x + 12, mail_rect.y + 28))
            
            # 하단: 첨부물 표시
            attach_x = mail_rect.x + 12
            attach_y = mail_rect.y + 48
            max_x = mail_rect.right - 15  # 상자 밖으로 벗어나지 않도록 최대 x 좌표
            
            if not mail.get('received') and (mail.get('gold', 0) > 0 or mail.get('diamonds', 0) > 0 or mail.get('items')):
                # 골드
                if mail.get('gold', 0) > 0 and attach_x < max_x:
                    if self.mail_gold_icon:
                        screen.blit(self.mail_gold_icon, (attach_x, attach_y - 2))
                        gold_text = small_font.render(f'{mail["gold"]:,}', True, (255, 215, 0))
                        text_width = gold_text.get_width()
                        if attach_x + 24 + text_width < max_x:
                            screen.blit(gold_text, (attach_x + 24, attach_y))
                            attach_x += 24 + text_width + 10
                    else:
                        gold_text = small_font.render(f'💰 {mail["gold"]:,}', True, (255, 215, 0))
                        text_width = gold_text.get_width()
                        if attach_x + text_width < max_x:
                            screen.blit(gold_text, (attach_x, attach_y))
                            attach_x += text_width + 10
                
                # 다이아
                if mail.get('diamonds', 0) > 0 and attach_x < max_x:
                    if self.mail_diamond_icon:
                        screen.blit(self.mail_diamond_icon, (attach_x, attach_y - 2))
                        dia_text = small_font.render(f'{mail["diamonds"]:,}', True, (100, 200, 255))
                        text_width = dia_text.get_width()
                        if attach_x + 24 + text_width < max_x:
                            screen.blit(dia_text, (attach_x + 24, attach_y))
                            attach_x += 24 + text_width + 10
                    else:
                        dia_text = small_font.render(f'💎 {mail["diamonds"]:,}', True, (100, 200, 255))
                        text_width = dia_text.get_width()
                        if attach_x + text_width < max_x:
                            screen.blit(dia_text, (attach_x, attach_y))
                            attach_x += text_width + 10
                
                # 아이템
                if mail.get('items') and attach_x < max_x:
                    if self.mail_item_icon:
                        screen.blit(self.mail_item_icon, (attach_x, attach_y - 2))
                        item_text = small_font.render('아이템', True, (150, 220, 150))
                        if attach_x + 24 + item_text.get_width() < max_x:
                            screen.blit(item_text, (attach_x + 24, attach_y))
                    else:
                        item_text = small_font.render('📦 아이템', True, (150, 220, 150))
                        if attach_x + item_text.get_width() < max_x:
                            screen.blit(item_text, (attach_x, attach_y))
            elif mail.get('received'):
                received_text = small_font.render('✓ 수령 완료', True, (100, 200, 100))
                screen.blit(received_text, (mail_rect.x + 12, mail_rect.y + 48))
            
            # 우편 클릭 영역
            if not hasattr(self, 'mail_rects'):
                self.mail_rects = {}
            self.mail_rects[idx] = (mail_rect, mail)
            
            mail_y += 70
        
        # 상세: 우편 내용 (선택된 우편 표시 영역)
        detail_x = list_x + list_width + 20
        detail_y = popup_y + 110
        detail_width = popup_width - list_width - 60
        detail_height = popup_height - 130
        
        pygame.draw.rect(screen, (25, 30, 40), (detail_x, detail_y, detail_width, detail_height), border_radius=8)
        pygame.draw.rect(screen, (60, 70, 90), (detail_x, detail_y, detail_width, detail_height), 1, border_radius=8)
        
        if self.mail_system.selected_mail:
            mail = self.mail_system.selected_mail
            
            # 상단 헤더 영역
            header_rect = pygame.Rect(detail_x, detail_y, detail_width, 60)
            pygame.draw.rect(screen, (35, 45, 60), header_rect)
            
            # 제목
            subject_text = self.korean_font_medium.render(mail['subject'], True, (230, 230, 250))
            screen.blit(subject_text, (detail_x + 20, detail_y + 12))
            
            # 발신자
            sender = mail.get('sender_name', '시스템') if mail['sender_id'] != 0 else '시스템'
            if sender == 'wadmin':
                sender = '고객지원'
            sender_color = (255, 215, 100) if mail['sender_id'] == 0 or sender == '고객지원' else (160, 180, 200)
            sender_text = small_font.render(f'발신자: {sender}', True, sender_color)
            screen.blit(sender_text, (detail_x + 20, detail_y + 38))
            
            # 내용 영역
            content_y = detail_y + 75
            content = mail.get('content', '')
            for line in content.split('\n')[:12]: 
                line_text = small_font.render(line[:50], True, (200, 210, 230))
                screen.blit(line_text, (detail_x + 20, content_y))
                content_y += 22
            
            # 보상 영역 (하단)
            reward_y = detail_y + detail_height - 180
            
            # 보상 헤더
            if mail.get('gold', 0) > 0 or mail.get('diamonds', 0) > 0 or mail.get('items'):
                reward_header = text_font.render('🎁 보상 목록', True, (200, 220, 240))
                screen.blit(reward_header, (detail_x + 20, reward_y))
                
                reward_box_y = reward_y + 30
                reward_box_rect = pygame.Rect(detail_x + 20, reward_box_y, detail_width - 40, 90)
                pygame.draw.rect(screen, (40, 50, 70), reward_box_rect, border_radius=6)
                pygame.draw.rect(screen, (80, 100, 130), reward_box_rect, 1, border_radius=6)
                
                # 보상 내용
                reward_text_y = reward_box_y + 15
                reward_icon_x = detail_x + 35
                
                # 골드
                if mail.get('gold', 0) > 0:
                    if self.mail_gold_icon:
                        # 큰 아이콘 (24x24)
                        large_icon = pygame.transform.scale(self.mail_gold_icon, (24, 24))
                        screen.blit(large_icon, (reward_icon_x, reward_text_y - 2))
                        gold_text = text_font.render(f'골드: {mail["gold"]:,}', True, (255, 215, 0))
                        screen.blit(gold_text, (reward_icon_x + 30, reward_text_y))
                    else:
                        gold_text = text_font.render(f'💰 골드: {mail["gold"]:,}', True, (255, 215, 0))
                        screen.blit(gold_text, (reward_icon_x, reward_text_y))
                    reward_text_y += 25
                
                # 다이아
                if mail.get('diamonds', 0) > 0:
                    if self.mail_diamond_icon:
                        # 큰 아이콘 (24x24)
                        large_icon = pygame.transform.scale(self.mail_diamond_icon, (24, 24))
                        screen.blit(large_icon, (reward_icon_x, reward_text_y - 2))
                        dia_text = text_font.render(f'다이아: {mail["diamonds"]:,}', True, (100, 200, 255))
                        screen.blit(dia_text, (reward_icon_x + 30, reward_text_y))
                    else:
                        dia_text = text_font.render(f'💎 다이아: {mail["diamonds"]:,}', True, (100, 200, 255))
                        screen.blit(dia_text, (reward_icon_x, reward_text_y))
                    reward_text_y += 25
                
                # 아이템
                if mail.get('items'):
                    # 아이템 파싱
                    import json
                    try:
                        items = json.loads(mail['items']) if isinstance(mail['items'], str) else mail['items']
                        if items:
                            for item in items[:3]:  # 최대 3개까지
                                if self.mail_item_icon:
                                    large_icon = pygame.transform.scale(self.mail_item_icon, (24, 24))
                                    screen.blit(large_icon, (reward_icon_x, reward_text_y - 2))
                                    item_name = item.get('name', '아이템')
                                    item_qty = item.get('quantity', 1)
                                    item_text = text_font.render(f'{item_name} x{item_qty}', True, (150, 220, 150))
                                    screen.blit(item_text, (reward_icon_x + 30, reward_text_y))
                                else:
                                    item_name = item.get('name', '아이템')
                                    item_qty = item.get('quantity', 1)
                                    item_text = text_font.render(f'📦 {item_name} x{item_qty}', True, (150, 220, 150))
                                    screen.blit(item_text, (reward_icon_x, reward_text_y))
                                reward_text_y += 25
                    except:
                        if self.mail_item_icon:
                            large_icon = pygame.transform.scale(self.mail_item_icon, (24, 24))
                            screen.blit(large_icon, (reward_icon_x, reward_text_y - 2))
                            item_text = text_font.render('아이템 첨부', True, (150, 220, 150))
                            screen.blit(item_text, (reward_icon_x + 30, reward_text_y))
                        else:
                            item_text = text_font.render(f'📦 아이템 첨부', True, (150, 220, 150))
                            screen.blit(item_text, (reward_icon_x, reward_text_y))
            
            # 버튼 영역
            btn_y = detail_y + detail_height - 50
            
            if not mail.get('received') and (mail.get('gold', 0) > 0 or mail.get('diamonds', 0) > 0 or mail.get('items')):
                # 수령하기 버튼
                receive_btn_rect = pygame.Rect(detail_x + 20, btn_y, 130, 40)
                pygame.draw.rect(screen, (60, 140, 60), receive_btn_rect, border_radius=6)
                pygame.draw.rect(screen, (100, 200, 100), receive_btn_rect, 2, border_radius=6)
                btn_text = text_font.render('✔ 수령하기', True, (255, 255, 255))
                btn_text_rect = btn_text.get_rect(center=receive_btn_rect.center)
                screen.blit(btn_text, btn_text_rect)
                self.mail_receive_btn = receive_btn_rect
            elif mail.get('received'):
                received_text = text_font.render('✓ 수령 완료', True, (100, 200, 100))
                screen.blit(received_text, (detail_x + 20, btn_y + 10))
            
            # 삭제 버튼
            del_btn_rect = pygame.Rect(detail_x + detail_width - 150, btn_y, 130, 40)
            pygame.draw.rect(screen, (140, 50, 50), del_btn_rect, border_radius=6)
            pygame.draw.rect(screen, (200, 80, 80), del_btn_rect, 2, border_radius=6)
            del_btn_text = text_font.render('🗑️ 삭제', True, (255, 255, 255))
            del_btn_text_rect = del_btn_text.get_rect(center=del_btn_rect.center)
            screen.blit(del_btn_text, del_btn_text_rect)
            self.mail_delete_btn = del_btn_rect
        else:
            # 선택된 우편 없음
            no_select_icon = self.korean_font_xl.render('✉️', True, (80, 90, 110))
            no_select_text = text_font.render('우편을 선택하세요', True, (120, 130, 150))
            icon_rect = no_select_icon.get_rect(center=(detail_x + detail_width // 2, detail_y + detail_height // 2 - 30))
            text_rect = no_select_text.get_rect(center=(detail_x + detail_width // 2, detail_y + detail_height // 2 + 20))
            screen.blit(no_select_icon, icon_rect)
            screen.blit(no_select_text, text_rect)
        
        # 닫기 버튼
        self.popup_close_rect = pygame.Rect(popup_x + popup_width - 40, popup_y + 10, 30, 30)
    
    def draw_lore_popup(self, screen):
        """로어 팝업 화면 (반투명 배경)"""
        # 반투명 배경 (마우스 클릭 방지)
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        # 팝업 영역
        popup_width = 900
        popup_height = 750
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        # 팝업 영역 (마우스 클릭 방지)
        self.popup_rect = popup_rect
        pygame.draw.rect(screen, (30, 30, 45), popup_rect, border_radius=10)
        pygame.draw.rect(screen, (100, 120, 180), popup_rect, 3, border_radius=10)
        
        # 제목
        title_font = self.korean_font_xl
        title_surface = title_font.render('로어 팝업 (반투명 배경)', True, (255, 215, 0))
        screen.blit(title_surface, (popup_x + 20, popup_y + 15))
        
        # 탭 영역
        tab_font = self.korean_font_medium
        tab_y = popup_y + 80
        tabs = [('monsters', '몬스터'), ('npcs', 'NPC'), ('world', '세계'), ('sets', '세트'), ('equipment', '장비')]
        tab_rects = {}
        
        for idx, (cat_id, cat_name) in enumerate(tabs):
            tab_x = popup_x + 30 + idx * 120
            tab_rect = pygame.Rect(tab_x, tab_y, 110, 40)
            
            # 선택된 탭 강조
            if self.lore_system.current_category == cat_id:
                pygame.draw.rect(screen, (70, 90, 130), tab_rect, border_radius=5)
            else:
                pygame.draw.rect(screen, (40, 50, 70), tab_rect, border_radius=5)
            
            pygame.draw.rect(screen, (150, 170, 200), tab_rect, 2, border_radius=5)
            
            tab_text = tab_font.render(cat_name, True, (255, 255, 255))
            tab_text_rect = tab_text.get_rect(center=tab_rect.center)
            screen.blit(tab_text, tab_text_rect)
            
            tab_rects[cat_id] = tab_rect
        
        self.lore_tab_rects = tab_rects
        
        # 콘텐츠 영역
        content_rect = pygame.Rect(popup_x + 20, popup_y + 140, popup_width - 40, popup_height - 220)
        pygame.draw.rect(screen, (15, 20, 30), content_rect, border_radius=5)
        
        # 아이템 이름 표시
        item_font = self.korean_font
        desc_font = self.korean_font_small
        
        y_offset = content_rect.y + 20
        items = self.lore_system.get_current_data()
        
        for item in items:
            if y_offset > content_rect.bottom - 20:
                break
            
            # 이름/레벨
            if 'name' in item:
                name_text = f"[{item.get('level', '레벨')}] {item['name']}"
            else:
                name_text = item.get('title', '아이템명')
            
            name_surface = item_font.render(name_text, True, (255, 220, 100))
            screen.blit(name_surface, (content_rect.x + 20, y_offset))
            y_offset += 30
            
            # 설명
            desc_text = item.get('description', 'No description')
            desc_surface = desc_font.render(desc_text, True, (200, 200, 200))
            screen.blit(desc_surface, (content_rect.x + 40, y_offset))
            y_offset += 25
            
            # 위치 (NPC용)
            if 'location' in item:
                loc_text = f"위치: {item['location']}"
                loc_surface = desc_font.render(loc_text, True, (150, 200, 255))
                screen.blit(loc_surface, (content_rect.x + 40, y_offset))
                y_offset += 25
            
            y_offset += 15  # 다음 아이템
    
    def reload_settings(self):
        """설정 다시 로드 - 설정 화면에서 변경한 값들을 적용"""
        # DB에서 최신 설정 로드
        if self.character:
            stats = self.db.get_player_stats_by_character(self.character['id'])
        else:
            stats = self.db.get_player_stats(self.user['id'])
        
        if stats:
            # 오디오 설정
            self.bgm_enabled = stats.get('bgm_enabled') if stats.get('bgm_enabled') is not None else True
            self.sfx_enabled = stats.get('sfx_enabled') if stats.get('sfx_enabled') is not None else True
            self.bgm_volume = float(stats.get('bgm_volume') or 0.3)
            self.sfx_volume = float(stats.get('sfx_volume') or 0.5)
            
            # 배경음 볼륨 적용
            if self.bgm_enabled:
                pygame.mixer.music.set_volume(self.bgm_volume)
            else:
                pygame.mixer.music.set_volume(0)
            
            # 그래픽 설정
            self.graphics_quality = stats.get('graphics_quality') or 2
            self.fps_limit = stats.get('frame_rate') or 60
            self.enable_particles = stats.get('enable_particles') if stats.get('enable_particles') is not None else True
            self.enable_screen_shake = stats.get('enable_screen_shake') if stats.get('enable_screen_shake') is not None else True
            self.show_damage_numbers = stats.get('show_damage_text') if stats.get('show_damage_text') is not None else True
            self.show_floating_messages = stats.get('show_floating_messages') if stats.get('show_floating_messages') is not None else True
            self.enable_impact_waves = stats.get('enable_impact_waves') if stats.get('enable_impact_waves') is not None else True
            
            # 기타 설정
            self.show_notifications = stats.get('notifications_enabled') if stats.get('notifications_enabled') is not None else True
            self.ui_update_interval = stats.get('ui_update_interval') or 2
            
            print(f"설정이 적용되었습니다: FPS={self.fps_limit}, 그래픽={self.graphics_quality}")
    
    def save_and_cleanup(self):
        """저장 및 정리"""
        # 게임 데이터 저장
        print("현재 상태를 저장하는 중...")
        self.save_all_data()
        
        # 사용자 오프라인 처리 (서버에 알림)
        self.db.set_user_offline(self.user['id'])
        
        # 메모리 정리
        self.cleanup_memory()
        
        print("저장 완료!")
    
    def cleanup_memory(self):
        """메모리 정리 - 사용하지 않는 리소스 해제"""
        # 리스트 초기화
        self.floating_messages.clear()
        self.damage_texts.clear()
        self.notifications.clear()
        self.active_hit_animations.clear()
        self.critical_effects.clear()
        self.lightning_bolts.clear()
        self.impact_waves.clear()
        self.click_timestamps.clear()
        
        # 이미지 캐시 정리 (큰 이미지만)
        if hasattr(self, 'scarecrow_scaled_cache'):
            self.scarecrow_scaled_cache = None
        
        # 스킬 아이콘 캐시 정리
        if hasattr(self, 'skill_icons'):
            self.skill_icons.clear()
        
        print("메모리 정리 완료")
    
    def draw_quest_window(self, screen):
        """퀘스트 창 그리기 - 반투명 배경, 창 영역, 닫기 버튼, 탭, 퀘스트 목록"""
        # 반투명 배경
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        # 창 영역 (가로 세로 크기, 위치 계산)
        window_width = 900
        window_height = 650
        window_x = (self.width - window_width) // 2
        window_y = (self.height - window_height) // 2
        
        window_rect = pygame.Rect(window_x, window_y, window_width, window_height)
        pygame.draw.rect(screen, (25, 25, 35), window_rect)  # 창
        pygame.draw.rect(screen, (100, 120, 150), window_rect, 3)  # 테두리
        
        # 제목
        title_font = self.korean_font_xl
        title_text = title_font.render('퀘스트 창', True, (255, 230, 150))
        title_rect = title_text.get_rect(center=(window_x + window_width // 2, window_y + 30))
        screen.blit(title_text, title_rect)
        
        # 닫기 버튼
        close_button_rect = pygame.Rect(window_x + window_width - 50, window_y + 10, 40, 40)
        pygame.draw.rect(screen, (150, 50, 50), close_button_rect)
        pygame.draw.rect(screen, (200, 100, 100), close_button_rect, 2)
        close_text = title_font.render('X', True, (255, 255, 255))
        close_text_rect = close_text.get_rect(center=close_button_rect.center)
        screen.blit(close_text, close_text_rect)
        self.quest_close_button = close_button_rect
        
        # 탭 영역 (일일/주간/서브/메인)
        tab_y = window_y + 70
        tab_width = 200
        tab_height = 45
        tab_spacing = 10
        
        categories = [
            ('daily', '일일 퀘스트'),
            ('weekly', '주간 퀘스트'),
            ('sub', '서브 퀘스트'),
            ('main', '메인 퀘스트')
        ]
        
        tab_x = window_x + 20
        for cat_id, cat_name in categories:
            tab_rect = pygame.Rect(tab_x, tab_y, tab_width, tab_height)
            
            # 선택된 탭 표시
            if self.quest_category == cat_id:
                pygame.draw.rect(screen, (60, 80, 120), tab_rect)
                pygame.draw.rect(screen, (120, 160, 200), tab_rect, 3)
            else:
                pygame.draw.rect(screen, (40, 45, 60), tab_rect)
                pygame.draw.rect(screen, (80, 90, 110), tab_rect, 2)
            
            tab_font = self.korean_font
            tab_text = tab_font.render(cat_name, True, (255, 255, 255))
            tab_text_rect = tab_text.get_rect(center=tab_rect.center)
            screen.blit(tab_text, tab_text_rect)
            
            # 탭 버튼 저장
            if not hasattr(self, 'quest_tab_buttons'):
                self.quest_tab_buttons = {}
            self.quest_tab_buttons[cat_id] = tab_rect
            
            tab_x += tab_width + tab_spacing
        
        # 퀘스트 목록 영역
        list_y = tab_y + tab_height + 20
        list_height = window_height - 150 - tab_height
        list_rect = pygame.Rect(window_x + 20, list_y, window_width - 40, list_height)
        pygame.draw.rect(screen, (35, 40, 50), list_rect)
        pygame.draw.rect(screen, (70, 80, 100), list_rect, 2)
        
        # 퀘스트 목록 클리핑 (스크롤 영역)
        screen.set_clip(list_rect)
        
        quest_font = self.korean_font
        quest_desc_font = self.korean_font_small
        
        # 퀘스트 상태
        grid_cols = 2  # 2열
        grid_item_width = (list_rect.width - 40) // grid_cols - 10
        grid_item_height = 140
        grid_spacing = 15
        
        quests = self.available_quests
        
        if not hasattr(self, 'quest_item_rects'):
            self.quest_item_rects = []
        self.quest_item_rects = []
        
        y_offset = list_rect.y + 10 - self.quest_scroll_offset
        col = 0
        
        for idx, quest in enumerate(quests):
            x_pos = list_rect.x + 20 + (col * (grid_item_width + grid_spacing))
            
            quest_rect = pygame.Rect(x_pos, y_offset, grid_item_width, grid_item_height)
            
            # 화면에 보이는 영역인지 확인
            if y_offset + grid_item_height > list_rect.y and y_offset < list_rect.bottom:
                # 호버 확인
                is_hover = idx == self.quest_hover_index
                
                # 퀘스트 상태 표시
                status = quest.get('user_status', 'available')
                if status == 'completed':
                    bg_color = (50, 80, 50)
                    border_color = (100, 150, 100)
                elif status == 'in_progress':
                    bg_color = (80, 80, 50)
                    border_color = (150, 150, 100)
                else:
                    bg_color = (45, 50, 60)
                    border_color = (90, 100, 120)
                
                if is_hover:
                    bg_color = tuple(min(255, c + 20) for c in bg_color)
                
                pygame.draw.rect(screen, bg_color, quest_rect)
                pygame.draw.rect(screen, border_color, quest_rect, 2)
                
                # 퀘스트 이름
                name_text = quest_font.render(quest['quest_name'], True, (255, 230, 150))
                screen.blit(name_text, (quest_rect.x + 10, quest_rect.y + 10))
                
                # 설명
                desc_text = quest_desc_font.render(quest['description'][:40] + '...', True, (200, 200, 200))
                screen.blit(desc_text, (quest_rect.x + 10, quest_rect.y + 35))
                
                # 진행도
                progress = quest.get('progress', 0)
                objective = quest['objective_count']
                progress_text = quest_desc_font.render(f'진행도: {progress}/{objective}', True, (150, 200, 255))
                screen.blit(progress_text, (quest_rect.x + 10, quest_rect.y + 60))
                
                # 보상
                reward_text = f"보상: {quest.get('reward_gold', 0)} 골드"
                reward_surface = quest_desc_font.render(reward_text, True, (255, 215, 0))
                screen.blit(reward_surface, (quest_rect.x + 10, quest_rect.y + 85))
                
                # 버튼
                button_width = grid_item_width - 20
                button_height = 30
                
                if status == 'available':
                    button_rect = pygame.Rect(quest_rect.x + 10, quest_rect.y + grid_item_height - 40, button_width, button_height)
                    pygame.draw.rect(screen, (60, 120, 180), button_rect)
                    pygame.draw.rect(screen, (100, 160, 220), button_rect, 2)
                    button_text = quest_desc_font.render('수락', True, (255, 255, 255))
                    button_text_rect = button_text.get_rect(center=button_rect.center)
                    screen.blit(button_text, button_text_rect)
                    self.quest_item_rects.append((quest_rect, quest, 'accept', button_rect))
                elif status == 'in_progress':
                    if progress >= objective:
                        # 완료 버튼
                        button_rect = pygame.Rect(quest_rect.x + 10, quest_rect.y + grid_item_height - 40, button_width, button_height)
                        pygame.draw.rect(screen, (80, 180, 80), button_rect)
                        pygame.draw.rect(screen, (120, 220, 120), button_rect, 2)
                        button_text = quest_desc_font.render('완료', True, (255, 255, 255))
                        button_text_rect = button_text.get_rect(center=button_rect.center)
                        screen.blit(button_text, button_text_rect)
                        self.quest_item_rects.append((quest_rect, quest, 'complete', button_rect))
                    else:
                        # 포기 버튼
                        button_rect = pygame.Rect(quest_rect.x + 10, quest_rect.y + grid_item_height - 40, button_width, button_height)
                        pygame.draw.rect(screen, (180, 80, 80), button_rect)
                        pygame.draw.rect(screen, (220, 120, 120), button_rect, 2)
                        button_text = quest_desc_font.render('포기', True, (255, 255, 255))
                        button_text_rect = button_text.get_rect(center=button_rect.center)
                        screen.blit(button_text, button_text_rect)
                        self.quest_item_rects.append((quest_rect, quest, 'abandon', button_rect))
                else:
                    # 완료
                    self.quest_item_rects.append((quest_rect, quest, None, None))
            
            col += 1
            if col >= grid_cols:
                col = 0
                y_offset += grid_item_height + grid_spacing
        
        screen.set_clip(None)
        
        # 스크롤바
        if quests:
            total_rows = (len(quests) + grid_cols - 1) // grid_cols
            total_height = total_rows * (grid_item_height + grid_spacing)
            max_scroll = max(0, total_height - list_height + 20)
            
            if max_scroll > 0:
                scrollbar_height = max(30, (list_height / total_height) * list_height)
                scrollbar_y = list_rect.y + (self.quest_scroll_offset / max_scroll) * (list_height - scrollbar_height)
                scrollbar_rect = pygame.Rect(list_rect.right - 10, scrollbar_y, 8, scrollbar_height)
                pygame.draw.rect(screen, (100, 120, 150), scrollbar_rect)
    
    def load_quests(self):
        """퀘스트 데이터 로드"""
        self.available_quests = self.db.get_available_quests(self.user['id'], self.quest_category)
    
    def handle_quest_event(self, event):
        """퀘스트 이벤트 처리"""
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = pygame.mouse.get_pos()
            
            # 닫기 버튼
            if hasattr(self, 'quest_close_button') and self.quest_close_button.collidepoint(mouse_pos):
                self.show_quest_window = False
                return True
            
            # 탭 버튼
            if hasattr(self, 'quest_tab_buttons'):
                for cat_id, tab_rect in self.quest_tab_buttons.items():
                    if tab_rect.collidepoint(mouse_pos):
                        self.quest_category = cat_id
                        self.quest_scroll_offset = 0
                        self.load_quests()
                        return True
            
            # 퀘스트 아이템 버튼
            if hasattr(self, 'quest_item_rects'):
                for _, quest, action, button_rect in self.quest_item_rects:
                    if button_rect and button_rect.collidepoint(mouse_pos):
                        if action == 'accept':
                            success, message = self.db.accept_quest(self.user['id'], quest['id'])
                            self.floating_messages.append((message, mouse_pos[0], mouse_pos[1], 2.0,
                                                          (100, 255, 100) if success else (255, 100, 100)))
                            if success:
                                self.load_quests()
                        elif action == 'complete':
                            success, message = self.db.complete_quest(self.user['id'], quest['id'])
                            self.floating_messages.append((message, mouse_pos[0], mouse_pos[1], 2.0,
                                                          (100, 255, 100) if success else (255, 100, 100)))
                            if success:
                                self.load_quests()
                                self.load_player_data()  # 플레이어 데이터 로드
                        elif action == 'abandon':
                            success = self.db.abandon_quest(self.user['id'], quest['id'])
                            self.floating_messages.append(('퀘스트를 포기했습니다', mouse_pos[0], mouse_pos[1], 2.0, (255, 150, 100)))
                            if success:
                                self.load_quests()
                        return True
        
        elif event.type == pygame.MOUSEWHEEL:
            # 스크롤
            if hasattr(self, 'available_quests') and self.available_quests:
                grid_item_height = 140
                grid_spacing = 15
                grid_cols = 2
                total_rows = (len(self.available_quests) + grid_cols - 1) // grid_cols
                total_height = total_rows * (grid_item_height + grid_spacing)
                list_height = 650 - 150 - 45
                max_scroll = max(0, total_height - list_height + 20)
                
                self.quest_scroll_offset -= event.y * 30
                self.quest_scroll_offset = max(0, min(self.quest_scroll_offset, max_scroll))
        
        elif event.type == pygame.MOUSEMOTION:
            # MOUSEMOTION 이벤트 throttle (초당 60회로 제한)
            current_time = time.time()
            if not hasattr(self, '_last_mouse_motion_time'):
                self._last_mouse_motion_time = 0
            
            if current_time - self._last_mouse_motion_time < 0.016:  # 16ms (60 FPS)
                return False
            
            self._last_mouse_motion_time = current_time
            
            # 설정 팝업 드래그 처리
            if self.active_popup == 'settings' and event.buttons[0]:  # 마우스 왼쪽 버튼이 눌린 상태에서
                if self.settings_manager.handle_settings_drag(pygame.mouse.get_pos()):
                    return True
            
            # 퀘스트 호버
            mouse_pos = pygame.mouse.get_pos()
            self.quest_hover_index = -1
            
            if hasattr(self, 'quest_item_rects'):
                for idx, (rect, _, _, _) in enumerate(self.quest_item_rects):
                    if rect.collidepoint(mouse_pos):
                        self.quest_hover_index = idx
                        break
        
        return False
    
    def check_for_updates(self):
        """업데이트 확인"""
        try:
            import urllib.request
            import json
            
            # 버전 상태
            with open('version.json', 'r', encoding='utf-8') as f:
                current = json.load(f)
                current_version = current['version']
            
            # 버전 상태 확인
            url = 'http://scarecrow.pics/updates/version.json'
            with urllib.request.urlopen(url, timeout=5) as response:
                server_data = json.load(response)
                server_version = server_data['version']
            
            # 버전 비교
            if server_version != current_version:
                self.new_version_available = server_version
                self.show_update_alert = True
        except Exception as e:
            print(f"업데이트 확인 오류: {e}")
    
    def draw_update_alert(self, screen):
        """업데이트 알림 그리기"""
        if not self.show_update_alert:
            return
        
        # 반투명 배경
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        
        # 팝업 위치
        popup_width = 500
        popup_height = 300
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        
        # 팝업 배경
        pygame.draw.rect(screen, (40, 40, 60), popup_rect, border_radius=15)
        pygame.draw.rect(screen, (100, 150, 255), popup_rect, 3, border_radius=15)
        
        # 제목
        title_text = self.korean_font_large.render('새로운 업데이트', True, (255, 200, 50))
        title_rect = title_text.get_rect(centerx=popup_rect.centerx, y=popup_y + 30)
        screen.blit(title_text, title_rect)
        
        # 내용
        lines = [
            f'새로운 업데이트가 있습니다!',
            '',
            f'현재 버전: {self.current_version}',
            f'새 버전: {self.new_version_available}',
            '',
            '업데이트를 원하시면 버튼을 클릭하세요.'
        ]
        
        y_offset = popup_y + 80
        for line in lines:
            if line:
                text = self.korean_font_small.render(line, True, (220, 220, 220))
                text_rect = text.get_rect(centerx=popup_rect.centerx, y=y_offset)
                screen.blit(text, text_rect)
            y_offset += 28
        
        # 버튼
        button_width = 200
        button_height = 45
        button_x = (self.width - button_width) // 2
        button_y = popup_y + popup_height - 70
        
        button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
        
        # 마우스 위치 확인
        mouse_pos = pygame.mouse.get_pos()
        if button_rect.collidepoint(mouse_pos):
            pygame.draw.rect(screen, (80, 180, 255), button_rect, border_radius=10)
        else:
            pygame.draw.rect(screen, (60, 140, 220), button_rect, border_radius=10)
        
        pygame.draw.rect(screen, (100, 200, 255), button_rect, 2, border_radius=10)
    
    def check_force_logout(self):
        """강제 로그아웃 체크"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("SELECT force_logout FROM users WHERE id = %s", (self.user['id'],))
            result = cursor.fetchone()
            cursor.close()
            
            if result and result['force_logout'] == 1:
                # 강제 로그아웃 플래그 초기화
                cursor = self.db.connection.cursor()
                cursor.execute("UPDATE users SET force_logout = 0 WHERE id = %s", (self.user['id'],))
                self.db.connection.commit()
                cursor.close()
                
                # 게임 종료
                print("관리자에 의해 강제 로그아웃되었습니다.")
                pygame.quit()
                import sys
                sys.exit(0)
        except Exception as e:
            print(f"강제 로그아웃 체크 오류: {e}")


