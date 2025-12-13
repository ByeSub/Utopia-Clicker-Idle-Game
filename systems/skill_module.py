"""
스킬 모듈 - 완전 독립형 스킬 시스템
DB 기반으로 모든 스킬 로직 처리
"""

class SkillModule:
    """
    스킬 시스템의 메인 모듈
    - 스킬 상점 관리
    - 스킬 구매/판매
    - 스킬 레벨업
    - 스킬 발동 처리
    """
    
    def __init__(self, db):
        self.db = db
        self.skill_shop = SkillShop(db)
        self.skill_inventory = SkillInventory(db)
        self.skill_executor = SkillExecutor(db)
    
    def get_shop_skills(self, user_id, filters=None):
        """
        상점에서 판매 중인 스킬 목록 조회
        
        Args:
            user_id: 유저 ID
            filters: 필터 옵션 {category: 'attack', price_type: 'gold'}
        
        Returns:
            List of skill dicts
        """
        return self.skill_shop.get_available_skills(user_id, filters)
    
    def purchase_skill(self, user_id, skill_id, payment_type='gold'):
        """
        스킬 구매
        
        Args:
            user_id: 유저 ID
            skill_id: 스킬 ID
            payment_type: 'gold' or 'diamond'
        
        Returns:
            (success: bool, message: str)
        """
        return self.skill_shop.purchase_skill(user_id, skill_id, payment_type)
    
    def get_owned_skills(self, user_id):
        """유저가 소유한 스킬 목록"""
        return self.skill_inventory.get_owned_skills(user_id)
    
    def upgrade_skill(self, user_id, skill_id):
        """스킬 레벨업"""
        return self.skill_inventory.upgrade_skill(user_id, skill_id)
    
    def trigger_skills(self, user_id, trigger_type, context=None):
        """스킬 발동"""
        return self.skill_executor.trigger_skills(user_id, trigger_type, context)
    
    def use_active_skill(self, user_id, skill_id):
        """액티브 스킬 수동 사용"""
        return self.skill_executor.use_active_skill(user_id, skill_id)


class SkillShop:
    """스킬 상점 관리"""
    
    def __init__(self, db):
        self.db = db
    
    def get_available_skills(self, user_id, filters=None):
        """
        구매 가능한 스킬 목록 조회
        - 상점 판매 중인 스킬만
        - 이미 소유한 스킬 제외
        - 필요 레벨/직업 체크
        """
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            
            # 기본 쿼리
            query = """
                SELECT s.*,
                    CASE 
                        WHEN pos.skill_id IS NOT NULL THEN 1
                        ELSE 0
                    END as is_owned,
                    COALESCE(pos.skill_level, 0) as current_level
                FROM skills s
                LEFT JOIN player_owned_skills pos ON s.id = pos.skill_id AND pos.user_id = %s
                WHERE s.is_shop_item = 1
            """
            params = [user_id]
            
            # 필터 적용
            if filters:
                if 'category' in filters:
                    query += " AND s.category = %s"
                    params.append(filters['category'])
                
                if 'price_type' in filters:
                    query += " AND s.shop_price_type = %s"
                    params.append(filters['price_type'])
            
            query += " ORDER BY s.required_level ASC, s.category, s.display_order"
            
            cursor.execute(query, params)
            skills = cursor.fetchall()
            cursor.close()
            
            # 구매 가능 여부 체크
            user_data = self._get_user_data(user_id)
            
            for skill in skills:
                skill['can_purchase'] = self._check_purchase_requirements(
                    skill, user_data, skill['is_owned']
                )
                skill['purchase_info'] = self._get_purchase_info(skill)
            
            return skills
            
        except Exception as e:
            print(f"스킬 상점 조회 실패: {e}")
            return []
    
    def purchase_skill(self, user_id, skill_id, payment_type='gold'):
        """스킬 구매"""
        try:
            # 스킬 정보 조회
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT * FROM skills WHERE id = %s AND is_shop_item = 1
            """, (skill_id,))
            skill = cursor.fetchone()
            
            if not skill:
                return False, "존재하지 않는 스킬입니다"
            
            # 이미 소유 체크
            cursor.execute("""
                SELECT * FROM player_owned_skills 
                WHERE user_id = %s AND skill_id = %s
            """, (user_id, skill_id))
            if cursor.fetchone():
                return False, "이미 소유한 스킬입니다"
            
            # 유저 데이터 조회
            user_data = self._get_user_data(user_id)
            
            # 구매 조건 체크
            if not self._check_purchase_requirements(skill, user_data, False):
                return False, "구매 조건을 충족하지 못했습니다"
            
            # 가격 체크
            price_field = f'shop_{payment_type}_price'
            price = skill.get(price_field, 0)
            
            if price <= 0:
                return False, f"이 스킬은 {payment_type}로 구매할 수 없습니다"
            
            # 잔액 체크
            current_balance = user_data.get(payment_type, 0)
            if current_balance < price:
                return False, f"{payment_type}가 부족합니다"
            
            # 구매 처리
            # 1. 화폐 차감
            cursor.execute(f"""
                UPDATE player_stats SET {payment_type} = {payment_type} - %s
                WHERE user_id = %s
            """, (price, user_id))
            
            # 2. 스킬 지급
            cursor.execute("""
                INSERT INTO player_owned_skills (user_id, skill_id, skill_level, purchased_at)
                VALUES (%s, %s, 1, NOW())
            """, (user_id, skill_id))
            
            self.db.connection.commit()
            cursor.close()
            
            return True, f"'{skill['name']}' 스킬을 구매했습니다!"
            
        except Exception as e:
            self.db.connection.rollback()
            print(f"스킬 구매 실패: {e}")
            return False, "구매 중 오류가 발생했습니다"
    
    def _get_user_data(self, user_id):
        """유저 데이터 조회"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT 
                    ps.gold, ps.diamond, ps.character_job,
                    (SELECT COUNT(*) FROM player_equipment WHERE user_id = ps.user_id) as total_level
                FROM player_stats ps
                WHERE ps.user_id = %s
            """, (user_id,))
            data = cursor.fetchone()
            cursor.close()
            return data or {}
        except:
            return {}
    
    def _check_purchase_requirements(self, skill, user_data, is_owned):
        """구매 조건 체크"""
        if is_owned:
            return False
        
        # 레벨 체크
        required_level = skill.get('required_level', 1)
        user_level = user_data.get('total_level', 0)
        if user_level < required_level:
            return False
        
        # 직업 체크
        required_job = skill.get('required_job')
        if required_job and required_job != user_data.get('character_job'):
            return False
        
        return True
    
    def _get_purchase_info(self, skill):
        """구매 정보 텍스트 생성"""
        price_type = skill.get('shop_price_type', 'gold')
        
        if price_type == 'gold':
            return f"💰 {skill['shop_gold_price']:,} 골드"
        elif price_type == 'diamond':
            return f"💎 {skill['shop_diamond_price']:,} 다이아"
        elif price_type == 'both':
            return f"💰 {skill['shop_gold_price']:,} 골드 또는 💎 {skill['shop_diamond_price']:,} 다이아"
        
        return "구매 불가"


class SkillInventory:
    """스킬 인벤토리 관리"""
    
    def __init__(self, db):
        self.db = db
    
    def get_owned_skills(self, user_id):
        """소유한 스킬 목록"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT s.*, pos.skill_level, pos.purchased_at
                FROM skills s
                JOIN player_owned_skills pos ON s.id = pos.skill_id
                WHERE pos.user_id = %s
                ORDER BY s.category, pos.purchased_at DESC
            """, (user_id,))
            skills = cursor.fetchall()
            cursor.close()
            
            # 레벨별 효과 계산
            for skill in skills:
                skill['current_effects'] = self._calculate_level_effects(
                    skill, skill['skill_level']
                )
                skill['can_upgrade'] = skill['skill_level'] < skill.get('max_level', 1)
            
            return skills
            
        except Exception as e:
            print(f"스킬 인벤토리 조회 실패: {e}")
            return []
    
    def upgrade_skill(self, user_id, skill_id):
        """스킬 레벨업"""
        try:
            cursor = self.db.connection.cursor(dictionary=True)
            
            # 현재 레벨 조회
            cursor.execute("""
                SELECT pos.skill_level, s.max_level, s.shop_gold_price
                FROM player_owned_skills pos
                JOIN skills s ON pos.skill_id = s.id
                WHERE pos.user_id = %s AND pos.skill_id = %s
            """, (user_id, skill_id))
            
            data = cursor.fetchone()
            if not data:
                return False, "소유하지 않은 스킬입니다"
            
            current_level = data['skill_level']
            max_level = data['max_level']
            
            if current_level >= max_level:
                return False, "이미 최대 레벨입니다"
            
            # 업그레이드 비용 (기본 가격 * 현재 레벨)
            upgrade_cost = data['shop_gold_price'] * current_level
            
            # 골드 체크
            cursor.execute("""
                SELECT gold FROM player_stats WHERE user_id = %s
            """, (user_id,))
            gold = cursor.fetchone()['gold']
            
            if gold < upgrade_cost:
                return False, f"골드가 부족합니다 (필요: {upgrade_cost:,})"
            
            # 업그레이드 처리
            cursor.execute("""
                UPDATE player_stats SET gold = gold - %s WHERE user_id = %s
            """, (upgrade_cost, user_id))
            
            cursor.execute("""
                UPDATE player_owned_skills 
                SET skill_level = skill_level + 1
                WHERE user_id = %s AND skill_id = %s
            """, (user_id, skill_id))
            
            self.db.connection.commit()
            cursor.close()
            
            return True, f"스킬이 레벨 {current_level + 1}로 업그레이드되었습니다!"
            
        except Exception as e:
            self.db.connection.rollback()
            print(f"스킬 업그레이드 실패: {e}")
            return False, "업그레이드 중 오류가 발생했습니다"
    
    def _calculate_level_effects(self, skill, level):
        """레벨에 따른 효과 계산"""
        import json
        
        base_effect = json.loads(skill['effect_value']) if skill.get('effect_value') else {}
        level_scaling = json.loads(skill['level_scaling']) if skill.get('level_scaling') else {}
        
        if not level_scaling or level <= 1:
            return base_effect
        
        # 레벨업 보너스 적용
        scaled_effect = base_effect.copy()
        for key, bonus in level_scaling.items():
            if key in scaled_effect:
                scaled_effect[key] += bonus * (level - 1)
        
        return scaled_effect


class SkillExecutor:
    """스킬 실행 엔진 (기존 SkillEngine 통합)"""
    
    def __init__(self, db):
        self.db = db
        # SkillEngine 로직 여기에 통합
    
    def trigger_skills(self, user_id, trigger_type, context=None):
        """스킬 자동 발동"""
        # 기존 SkillEngine.trigger_skills 로직
        pass
    
    def use_active_skill(self, user_id, skill_id):
        """액티브 스킬 사용"""
        # 기존 SkillEngine.use_skill_manually 로직
        pass
