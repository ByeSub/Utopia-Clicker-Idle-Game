# -*- coding: utf-8 -*-
"""
몬스터 데이터 관리 모듈
허수아비, 특수 허수아비, 던전 몬스터, 레이드 보스 데이터를 DB에서 로드하고 관리
"""
import random
from typing import Dict, List, Optional, Tuple

class MonsterData:
    def __init__(self, db):
        self.db = db
        self.scarecrow_level_configs = []
        self.special_scarecrow_types = {}
        self.dungeon_monster_types = {}
        self.raid_boss_types = {}
        self.load_all_data()
    
    def load_all_data(self):
        """모든 몬스터 데이터 로드"""
        self.load_scarecrow_level_configs()
        self.load_special_scarecrow_types()
        self.load_dungeon_monster_types()
        self.load_raid_boss_types()
    
    def load_scarecrow_level_configs(self):
        """허수아비 레벨 구간 설정 로드"""
        try:
            cursor = self.db.connection.cursor(dictionary=True, buffered=True)
            cursor.execute("SELECT * FROM scarecrow_level_configs ORDER BY level_min")
            results = cursor.fetchall()
            self.scarecrow_level_configs = results
            cursor.close()
            print(f"✅ {len(self.scarecrow_level_configs)}개 허수아비 레벨 구간 로드")
        except Exception as e:
            print(f"허수아비 레벨 구간 로드 실패: {e}")
            # 기본값 설정
            self.scarecrow_level_configs = [
                {'level_min': 1, 'level_max': 199, 'base_hp': 10, 'hp_growth_rate': 1.5, 
                 'defense_per_level': 0.5, 'has_element': False, 'has_sp': False, 
                 'sp_max': 0, 'attack_per_level': 0, 'critical_per_level': 0, 'evasion_per_level': 0},
                {'level_min': 200, 'level_max': 299, 'base_hp': 10, 'hp_growth_rate': 1.5, 
                 'defense_per_level': 0.5, 'has_element': True, 'has_sp': False, 
                 'sp_max': 0, 'attack_per_level': 0, 'critical_per_level': 0, 'evasion_per_level': 0},
                {'level_min': 300, 'level_max': 9999, 'base_hp': 10, 'hp_growth_rate': 1.5, 
                 'defense_per_level': 0.5, 'has_element': True, 'has_sp': True, 
                 'sp_max': 10, 'attack_per_level': 0.5, 'critical_per_level': 0.1, 'evasion_per_level': 0.05}
            ]
    
    def load_special_scarecrow_types(self):
        """특수 허수아비 타입 로드"""
        try:
            cursor = self.db.connection.cursor(dictionary=True, buffered=True)
            cursor.execute("SELECT * FROM special_scarecrow_types")
            results = cursor.fetchall()
            for row in results:
                self.special_scarecrow_types[row['id']] = row
            cursor.close()
            print(f"✅ {len(self.special_scarecrow_types)}개 특수 허수아비 타입 로드")
        except Exception as e:
            print(f"특수 허수아비 타입 로드 실패: {e}")
    
    def load_dungeon_monster_types(self):
        """던전 몬스터 타입 로드"""
        try:
            cursor = self.db.connection.cursor(dictionary=True, buffered=True)
            cursor.execute("SELECT * FROM dungeon_monster_types")
            results = cursor.fetchall()
            for row in results:
                self.dungeon_monster_types[row['id']] = row
            cursor.close()
            print(f"✅ {len(self.dungeon_monster_types)}개 던전 몬스터 타입 로드")
        except Exception as e:
            print(f"던전 몬스터 타입 로드 실패: {e}")
    
    def load_raid_boss_types(self):
        """레이드 보스 타입 로드"""
        try:
            cursor = self.db.connection.cursor(dictionary=True, buffered=True)
            cursor.execute("SELECT * FROM raid_boss_types")
            results = cursor.fetchall()
            for row in results:
                self.raid_boss_types[row['id']] = row
            cursor.close()
            print(f"✅ {len(self.raid_boss_types)}개 레이드 보스 타입 로드")
        except Exception as e:
            print(f"레이드 보스 타입 로드 실패: {e}")
    
    def get_scarecrow_config(self, level: int) -> Dict:
        """레벨에 맞는 허수아비 구간 설정 반환"""
        for config in self.scarecrow_level_configs:
            if config['level_min'] <= level <= config['level_max']:
                return config
        # 기본값
        return self.scarecrow_level_configs[-1] if self.scarecrow_level_configs else {}
    
    def get_scarecrow_stats(self, level: int) -> Dict:
        """레벨에 따른 허수아비 스탯 계산"""
        config = self.get_scarecrow_config(level)
        
        base_hp = config.get('base_hp', 10)
        hp_growth = config.get('hp_growth_rate', 1.5)
        defense_per_level = config.get('defense_per_level', 0.5)
        
        # HP 계산
        max_hp = int(base_hp * (hp_growth ** (level - 1)))
        
        # 방어력 계산
        defense = int((level - 1) * defense_per_level)
        
        # SP 시스템 (Lv300+)
        sp_max = config.get('sp_max', 0) if config.get('has_sp', False) else 0
        
        # 공격력, 치명타, 회피 (Lv300+)
        attack = 0
        critical = 0
        evasion = 0
        if config.get('has_sp', False):
            level_factor = level - 299
            attack = level_factor * config.get('attack_per_level', 0.5)
            critical = min(50, level_factor * config.get('critical_per_level', 0.1))
            evasion = min(30, level_factor * config.get('evasion_per_level', 0.05))
        
        # 이름 설정
        name = '일반 허수아비'
        if level >= 300:
            name = 'SP 허수아비'
        elif level >= 200:
            name = '속성 허수아비'
        
        return {
            'level': level,
            'max_hp': max_hp,
            'hp': max_hp,
            'defense': defense,
            'sp': 0,
            'sp_max': sp_max,
            'attack': attack,
            'critical': critical,
            'evasion': evasion,
            'has_element': config.get('has_element', False),
            'has_sp': config.get('has_sp', False),
            'name': name,
            'image_path': config.get('image_path', 'images/scarecrow.png')
        }
    
    def get_special_scarecrow(self, player_level: int) -> Optional[Dict]:
        """플레이어 레벨에 맞는 특수 허수아비 생성"""
        # 플레이어 레벨에 맞는 특수 허수아비만 필터링
        available_types = [
            t for t in self.special_scarecrow_types.values()
            if t.get('min_level', 1) <= player_level
        ]
        
        if not available_types:
            return None
        
        # 확률에 따라 선택
        for special_type in available_types:
            spawn_chance = special_type.get('spawn_chance', 0.1)
            if random.random() < spawn_chance:
                return {
                    'id': special_type['id'],
                    'name': special_type['name'],
                    'prefix': special_type['prefix'],
                    'ability_type': special_type['ability_type'],
                    'ability_value': special_type['ability_value'],
                    'description': special_type.get('description', ''),
                    'image_path': special_type.get('icon_path', 'images/scarecrow.png')
                }
        
        return None
    
    def get_dungeon_monster(self, dungeon_level: int) -> Dict:
        """던전 레벨에 맞는 몬스터 생성"""
        # 던전 레벨에 따라 몬스터 선택
        # 레벨이 높을수록 강한 몬스터 출현
        available_monsters = list(self.dungeon_monster_types.values())
        if not available_monsters:
            # 기본 몬스터 데이터
            return {
                'name': '슬라임',
                'hp': 100 * dungeon_level,
                'max_hp': 100 * dungeon_level,
                'attack': 10 * dungeon_level,
                'defense': 5 * dungeon_level,
                'special_ability': None,
                'ability_value': 0
            }
        
        # 던전 레벨에 비례하여 몬스터 선택
        monster_index = min(len(available_monsters) - 1, dungeon_level // 10)
        monster_type = available_monsters[monster_index]
        
        # 레벨에 따라 스탯 증가
        level_multiplier = 1 + (dungeon_level * 0.1)
        
        return {
            'type_id': monster_type['id'],
            'name': monster_type['name'],
            'description': monster_type.get('description', ''),
            'hp': int(monster_type['base_hp'] * level_multiplier),
            'max_hp': int(monster_type['base_hp'] * level_multiplier),
            'attack': int(monster_type['base_attack'] * level_multiplier),
            'defense': int(monster_type['base_defense'] * level_multiplier),
            'special_ability': monster_type.get('special_ability'),
            'image_path': monster_type.get('image_path', 'images/monster_slime.png'),
            'ability_value': monster_type.get('ability_value', 0),
            'gold_reward': random.randint(
                monster_type.get('gold_reward_min', 10),
                monster_type.get('gold_reward_max', 50)
            ) * dungeon_level,
            'exp_reward': monster_type.get('exp_reward', 10) * dungeon_level
        }
    
    def get_raid_boss(self, tier: int) -> Optional[Dict]:
        """티어에 맞는 레이드 보스 반환"""
        for boss_type in self.raid_boss_types.values():
            if boss_type.get('tier') == tier:
                import json
                special_abilities = boss_type.get('special_abilities')
                if isinstance(special_abilities, str):
                    try:
                        special_abilities = json.loads(special_abilities)
                    except:
                        special_abilities = []
                
                return {
                    'type_id': boss_type['id'],
                    'name': boss_type['name'],
                    'description': boss_type.get('description', ''),
                    'tier': tier,
                    'hp': boss_type['base_hp'],
                    'max_hp': boss_type['base_hp'],
                    'attack': boss_type['base_attack'],
                    'defense': boss_type['base_defense'],
                    'special_abilities': special_abilities,
                    'phase_count': boss_type.get('phase_count', 1),
                    'image_path': boss_type.get('image_path', 'images/boss_goblin_king.png'),
                    'current_phase': 1,
                    'gold_reward': boss_type.get('gold_reward', 10000),
                    'diamond_reward': boss_type.get('diamond_reward', 100),
                    'unique_drop': boss_type.get('unique_drop_item')
                }
        
        return None
    
    def get_all_raid_bosses(self) -> List[Dict]:
        """모든 레이드 보스 목록 반환"""
        bosses = []
        for boss_type in sorted(self.raid_boss_types.values(), key=lambda x: x.get('tier', 1)):
            import json
            special_abilities = boss_type.get('special_abilities')
            if isinstance(special_abilities, str):
                try:
                    special_abilities = json.loads(special_abilities)
                except:
                    special_abilities = []
            
            bosses.append({
                'type_id': boss_type['id'],
                'name': boss_type['name'],
                'description': boss_type.get('description', ''),
                'tier': boss_type.get('tier', 1),
                'base_hp': boss_type['base_hp'],
                'base_attack': boss_type['base_attack'],
                'base_defense': boss_type['base_defense'],
                'image_path': boss_type.get('image_path', 'images/boss_goblin_king.png'),
                'special_abilities': special_abilities,
                'phase_count': boss_type.get('phase_count', 1)
            })
        
        return bosses
