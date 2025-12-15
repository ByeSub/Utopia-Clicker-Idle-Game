"""
던전 시스템 모듈

던전 입장, 몬스터 생성, 전투, 보상 시스템을 담당합니다.
"""
import random
import pygame
from utils import get_resource_path


class DungeonSystem:
    """던전 관리 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
        # 던전 데이터 정의
        self.dungeon_data = {
            'sewer': {
                'name': '하수구',
                'monsters': [
                    {'name': '썩은쥐', 'image': 'monster_mouse.png', 'special': 'poison'},
                    {'name': '머미', 'image': 'monster_mommy.png', 'special': 'curse'},
                    {'name': '플라워', 'image': 'monster_flower.png', 'special': 'heal'}
                ],
                'folder': 'dungeon01',
                'hp_base': 500000,
                'hp_increment': 50000,
                'defense': 50,
                'min_level': 100,
                'rewards': {
                    'material_iron_ore': (1, 3)  # 1~3개
                }
            },
            'forest': {
                'name': '어둠의 숲',
                'monsters': [
                    {'name': '다크울프', 'image': 'monster_mouse.png', 'special': 'speed'},
                    {'name': '트렌트', 'image': 'monster_mommy.png', 'special': 'defense'},
                    {'name': '밴시', 'image': 'monster_flower.png', 'special': 'curse'}
                ],
                'folder': 'dungeon01',
                'hp_base': 2000000,
                'hp_increment': 200000,
                'defense': 150,
                'min_level': 300,
                'rewards': {
                    'material_iron_ore': (2, 5)
                }
            },
            'cave': {
                'name': '고블린 동굴',
                'monsters': [
                    {'name': '고블린 전사', 'image': 'monster_mouse.png', 'special': 'counter'},
                    {'name': '고블린 주술사', 'image': 'monster_mommy.png', 'special': 'magic'},
                    {'name': '고블린 대장', 'image': 'monster_flower.png', 'special': 'rage'}
                ],
                'folder': 'dungeon01',
                'hp_base': 10000000,
                'hp_increment': 1000000,
                'defense': 300,
                'min_level': 500,
                'rewards': {
                    'material_iron_ore': (3, 8)
                }
            }
        }
    
    def open_dungeon_popup(self):
        """던전 팝업 열기"""
        self.game.active_popup = 'dungeon'
    
    def enter_dungeon(self, dungeon_id):
        """던전 입장"""
        g = self.game
        
        if dungeon_id not in self.dungeon_data:
            print(f"⚠️ 알 수 없는 던전 ID: {dungeon_id}")
            return
        
        g.in_dungeon = True
        g.current_dungeon = dungeon_id
        g.active_popup = None
        
        # 던전 초기화
        g.dungeon_monster_level = 1
        self.spawn_dungeon_monster()
        
        dungeon_name = self.dungeon_data[dungeon_id]['name']
        g.floating_messages.append((f'{dungeon_name}에 입장했습니다!', g.width // 2 - 100, 300, 2.0, (100, 200, 255)))
    
    def exit_dungeon(self):
        """던전 퇴장"""
        g = self.game
        g.in_dungeon = False
        g.current_dungeon = None
        g.dungeon_monster_image = None
        g.floating_messages.append(('던전에서 퇴장했습니다', g.width // 2 - 100, 300, 2.0, (100, 200, 255)))
    
    def spawn_dungeon_monster(self):
        """던전 몬스터 소환 - MonsterData 사용"""
        g = self.game
        
        if g.current_dungeon not in self.dungeon_data:
            return
        
        # MonsterData에서 던전 몬스터 가져오기
        monster_data = g.monster_data.get_dungeon_monster(g.dungeon_monster_level + 1)
        
        if monster_data:
            g.dungeon_monster_name = monster_data.get('name', '알 수 없는 몬스터')
            g.dungeon_monster_special = monster_data.get('special_ability')
            g.dungeon_monster_level += 1
            g.dungeon_monster_max_hp = monster_data.get('max_hp', 100000)
            g.dungeon_monster_hp = g.dungeon_monster_max_hp
            
            # 몬스터 이미지 로드 (280x280으로 크게)
            image_path = monster_data.get('image_path', 'images/monster_slime.png')
            try:
                monster_img = pygame.image.load(get_resource_path(image_path)).convert_alpha()
                g.dungeon_monster_image = pygame.transform.scale(monster_img, (280, 280))
                print(f"✅ 던전 몬스터 이미지 로드 성공: {g.dungeon_monster_name} (특성: {g.dungeon_monster_special})")
            except Exception as e:
                print(f"⚠️ 던전 몬스터 이미지 로드 실패: {image_path}, {e}")
                g.dungeon_monster_image = None
        else:
            # 폴백: 기존 방식
            data = self.dungeon_data[g.current_dungeon]
            selected_monster = random.choice(data['monsters'])
            
            g.dungeon_monster_name = selected_monster['name']
            g.dungeon_monster_special = selected_monster.get('special', None)
            g.dungeon_monster_level += 1
            g.dungeon_monster_max_hp = data['hp_base'] + (g.dungeon_monster_level - 1) * data['hp_increment']
            g.dungeon_monster_hp = g.dungeon_monster_max_hp
            
            try:
                monster_img = pygame.image.load(get_resource_path(f'images/monster/{data["folder"]}/{selected_monster["image"]}')).convert_alpha()
                g.dungeon_monster_image = pygame.transform.scale(monster_img, (280, 280))
            except Exception as e:
                print(f"⚠️ 던전 몬스터 이미지 로드 실패: {e}")
                g.dungeon_monster_image = None
    
    def attack_dungeon_monster(self):
        """던전 몬스터 공격"""
        g = self.game
        
        if not g.in_dungeon or g.dungeon_monster_hp <= 0:
            return
        
        # 데미지 계산
        damage = g.player_attack
        
        # 치명타 확률 계산 (총 능력치 사용)
        critical_chance = g.total_critical
        
        # 치명의 달인 스킬
        if g.has_skill('critical_boost'):
            critical_chance += 10
        
        # 치명타 적용
        is_critical = random.random() * 100 < critical_chance
        if is_critical:
            if g.has_skill('critical_boost'):
                damage = damage * 3  # 치명의 달인: 3배
            else:
                damage = damage * 2  # 기본: 2배
        
        # 던전 몬스터 방어력 적용
        if g.current_dungeon in self.dungeon_data:
            defense = self.dungeon_data[g.current_dungeon]['defense']
            
            # 특수 능력: defense (트렌트) - 방어력 2배
            if hasattr(g, 'dungeon_monster_special') and g.dungeon_monster_special == 'defense':
                defense *= 2
            
            damage = max(1, damage - defense)
        
        # 특수 능력: counter (고블린 전사) - 10% 확률 반격
        if hasattr(g, 'dungeon_monster_special') and g.dungeon_monster_special == 'counter':
            if random.random() < 0.1:
                reflect_damage = int(damage * 0.5)
                g.player_hp = max(0, g.player_hp - reflect_damage)
                g.update_top_info()
                g.floating_messages.append((f"반격! -{reflect_damage:,} HP", g.width // 2 - 80, 150, 1.5, (255, 50, 50)))
        
        # 특수 능력: rage (고블린 대장) - HP 30% 이하 시 데미지 감소
        if hasattr(g, 'dungeon_monster_special') and g.dungeon_monster_special == 'rage':
            hp_percent = g.dungeon_monster_hp / g.dungeon_monster_max_hp
            if hp_percent < 0.3:
                damage = int(damage * 0.5)
                if random.randint(0, 10) == 0:
                    g.floating_messages.append(("분노 상태!", g.width // 2 - 60, 180, 1.0, (255, 100, 0)))
        
        # 데미지 적용
        g.dungeon_monster_hp = max(0, g.dungeon_monster_hp - damage)
        
        # 플로팅 메시지
        if is_critical:
            g.floating_messages.append((f"치명타! {damage:,}", g.width // 2 - 50, 200, 1.0, (255, 100, 100)))
        else:
            g.floating_messages.append((f"-{damage:,}", g.width // 2 - 50, 200, 1.0, (255, 200, 100)))
        
        # 몬스터의 특수 능력 발동
        if hasattr(g, 'dungeon_monster_special'):
            special = g.dungeon_monster_special
            
            # poison (썩은쥐) - 40% 중독
            if special == 'poison' and random.random() < 0.4:
                g.player_debuffs['poison'] = 10
                g.floating_messages.append(("중독!", g.width // 2 - 40, 280, 1.5, (100, 200, 100)))
            
            # curse (머미, 밴시) - 30% 저주
            elif special == 'curse' and random.random() < 0.3:
                g.player_debuffs['curse_double_death'] = 10
                g.floating_messages.append(("저주!", g.width // 2 - 40, 280, 1.5, (150, 50, 200)))
            
            # heal (플라워) - 5% 힐
            elif special == 'heal' and random.random() < 0.05:
                heal_amount = int(g.dungeon_monster_max_hp * 0.1)
                g.dungeon_monster_hp = min(g.dungeon_monster_max_hp, g.dungeon_monster_hp + heal_amount)
                g.floating_messages.append((f"+{heal_amount:,} 회복!", g.width // 2 - 60, 250, 1.5, (100, 255, 100)))
            
            # magic (고블린 주술사) - 20% 마법 공격 (방어 무시)
            elif special == 'magic' and random.random() < 0.2:
                magic_damage = int(g.player_max_hp * 0.1)
                g.player_hp = max(0, g.player_hp - magic_damage)
                g.update_top_info()
                g.floating_messages.append((f"마법 공격! -{magic_damage:,} HP", g.width // 2 - 80, 150, 1.5, (150, 100, 255)))
        
        # 몬스터 처치
        if g.dungeon_monster_hp <= 0:
            self.on_dungeon_monster_killed()
    
    def on_dungeon_monster_killed(self):
        """던전 몬스터 처치 시"""
        g = self.game
        
        if g.current_dungeon not in self.dungeon_data:
            return
        
        data = self.dungeon_data[g.current_dungeon]
        
        # 보상 드랍
        for item_id, (min_count, max_count) in data['rewards'].items():
            drop_count = random.randint(min_count, max_count)
            
            # ItemSystem을 통해 아이템 추가
            success, message = g.item_system.add_item_to_inventory(item_id, drop_count)
            
            if success:
                # 플로팅 메시지
                g.floating_messages.append((f"철광석 {drop_count}개 획득!", g.width // 2 - 100, 300, 2.0, (100, 255, 100)))
                print(f"✅ 철광석 {drop_count}개 드랍 (총 {g.inventory['material_iron_ore']['count']}개)")
        
        # 경험치 획득
        exp_gain = 100 * g.dungeon_monster_level
        g.gain_exp(exp_gain)
        
        # 다음 몬스터 소환
        self.spawn_dungeon_monster()
    
    def can_enter_dungeon(self, dungeon_id):
        """던전 입장 가능 여부 확인"""
        if dungeon_id not in self.dungeon_data:
            return False
        
        min_level = self.dungeon_data[dungeon_id]['min_level']
        return self.game.scarecrow_level >= min_level
    
    def get_dungeon_info(self, dungeon_id):
        """던전 정보 반환"""
        return self.dungeon_data.get(dungeon_id)


class RaidSystem:
    """레이드 시스템 관리 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
        
        # 레이드 데이터 정의
        self.raid_data = {
            'dragon': {
                'name': '드래곤 레이드',
                'boss': '고대 드래곤',
                'hp': 1000000000,  # 10억
                'min_level': 1000,
                'rewards': {
                    'gold': 1000000,
                    'diamond': 100
                }
            },
            'demon': {
                'name': '마왕 레이드',
                'boss': '어둠의 마왕',
                'hp': 5000000000,  # 50억
                'min_level': 1500,
                'rewards': {
                    'gold': 5000000,
                    'diamond': 500
                }
            }
        }
    
    def open_raid_popup(self):
        """레이드 팝업 열기"""
        g = self.game
        
        if g.scarecrow_level < 1000:
            g.active_popup = 'raid_locked'
        else:
            g.active_popup = 'raid'
    
    def can_enter_raid(self, raid_id):
        """레이드 입장 가능 여부 확인"""
        if raid_id not in self.raid_data:
            return False
        
        min_level = self.raid_data[raid_id]['min_level']
        return self.game.scarecrow_level >= min_level
    
    def get_raid_info(self, raid_id):
        """레이드 정보 반환"""
        return self.raid_data.get(raid_id)
