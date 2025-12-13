"""
빌드 시스템 모듈

직업 선택 및 조합을 담당합니다:
- 빌드(직업) 선택/해제
- 직업 조합 계산
- 직업 패시브 스킬 관리
- 빌드 초기화
"""

import json


class BuildSystem:
    """빌드 시스템을 담당하는 클래스"""
    
    def __init__(self, game_screen):
        """
        Args:
            game_screen: GameScreen 인스턴스
        """
        self.game = game_screen
    
    def select_job(self, job_id):
        """
        직업 선택/해제
        
        Args:
            job_id: 선택할 직업 ID
        """
        g = self.game
        
        # 잠긴 직업은 선택 불가
        if job_id in g.locked_jobs:
            g.floating_messages.append((
                f'{g.available_jobs[job_id]}은(는) 선택할 수 없습니다.',
                g.width // 2 - 150, 300, 2.0, (255, 100, 100)
            ))
            return
        
        if job_id in g.build_selection:
            # 이미 선택된 직업 클릭 → 해제
            g.build_selection[g.build_selection.index(job_id)] = None
            g.build_selection = [j for j in g.build_selection if j is not None] + [None, None]
            g.build_selection = g.build_selection[:2]
        else:
            # 새로운 직업 선택
            if g.build_selection[0] is None:
                g.build_selection[0] = job_id
            elif g.build_selection[1] is None:
                g.build_selection[1] = job_id
            else:
                # 이미 2개 선택됨 - 첫 번째 교체
                g.build_selection[0] = g.build_selection[1]
                g.build_selection[1] = job_id
        
        # 직업 업데이트
        self.update_character_job()
    
    def update_character_job(self):
        """캐릭터 직업 업데이트 및 DB 저장"""
        g = self.game
        old_job = g.character_job
        g.character_job = self.get_current_job_name()
        
        # 직업이 변경되었을 때
        if old_job != g.character_job:
            # 이전 직업의 패시브 스킬 제거
            if old_job != '초보자' and old_job in g.job_passive_skills:
                old_passive_id = g.job_passive_skills[old_job]['effect']
                # 보유 스킬에서 제거
                g.owned_skills = [s for s in g.owned_skills if s['id'] != old_passive_id]
                # 장착 스킬에서도 제거
                for i in range(len(g.equipped_skills)):
                    if g.equipped_skills[i] and g.equipped_skills[i]['id'] == old_passive_id:
                        g.equipped_skills[i] = None
            
            # 새 직업의 패시브 스킬 추가 (초보자가 아닐 때)
            if g.character_job != '초보자' and g.character_job in g.job_passive_skills:
                passive_info = g.job_passive_skills[g.character_job]
                # 패시브 스킬 객체 생성
                passive_skill = {
                    'id': passive_info['effect'],
                    'name': passive_info['name'],
                    'description': passive_info['description'],
                    'icon': '⚡',
                    'type': 'passive'
                }
                
                # 이미 보유 중인지 확인 (ID 기준)
                has_skill = any(skill['id'] == passive_skill['id'] for skill in g.owned_skills)
                if not has_skill:
                    g.owned_skills.append(passive_skill)
                    g.floating_messages.append((
                        f"직업 패시브 획득: {passive_skill['name']}",
                        g.width // 2 - 150, 250, 2.5, (255, 215, 0)
                    ))
            
            # 스킬 저장 후 다시 로드하여 동기화
            g.save_skills()
            # DB 저장 후 메모리 동기화를 위해 다시 로드
            g.load_skills()
        
        # DB에 저장
        build_json = json.dumps(g.build_selection)
        g.db.update_character_job(g.user['id'], g.character_job, build_json)
        
        # 능력치 재계산 (빌드 변경 시)
        g.calculate_total_stats()
    
    def get_current_job_name(self):
        """현재 빌드 선택에 따른 직업명 반환"""
        g = self.game
        
        if g.build_selection[0] and g.build_selection[1]:
            # 2개 선택됨 - 조합 직업
            combo_job = g.job_combinations.get((g.build_selection[0], g.build_selection[1]))
            if combo_job:
                return combo_job
            else:
                # 조합이 없으면 초보자
                return '초보자'
        else:
            # 1개 이하 선택 - 초보자
            return '초보자'
    
    def reset_build(self):
        """빌드 초기화"""
        g = self.game
        
        # 초기화 비용 계산
        reset_cost = (g.build_reset_count + 1) * 1000
        
        if g.gold < reset_cost:
            g.floating_messages.append((
                f'골드가 부족합니다! (필요: {reset_cost})',
                g.width // 2 - 150, 300, 2.0, (255, 100, 100)
            ))
            return
        
        # 골드 차감
        g.gold -= reset_cost
        g.build_reset_count += 1
        
        # 빌드 초기화
        old_job = g.character_job
        g.build_selection = [None, None]
        self.update_character_job()
        
        g.floating_messages.append((
            f'빌드 초기화 완료! (비용: {reset_cost} 골드)',
            g.width // 2 - 180, 300, 2.5, (100, 255, 100)
        ))
        
        # DB 저장
        g.save_all_data()
