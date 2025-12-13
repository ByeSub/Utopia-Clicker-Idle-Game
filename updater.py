"""
게임 자동 업데이트 시스템
- 서버에서 최신 버전 정보 확인
- 구버전일 경우 업데이트 다운로드 및 설치
- 업데이트 거부 시 게임 실행 차단
"""

import json
import os
import sys
import zipfile
import shutil
from pathlib import Path
import tempfile
import urllib.request
import urllib.error
import ssl


class GameUpdater:
    def __init__(self, current_version_file='version.json', update_server_url=None):
        """
        Args:
            current_version_file: 로컬 버전 정보 파일 경로
            update_server_url: 업데이트 서버 URL (None이면 version.json에서 읽음)
        """
        self.current_version_file = current_version_file
        self.current_version = self.load_local_version()
        self.update_server_url = update_server_url or self.current_version.get('update_url', 'http://scarecrow.pics/updates/')
        
    def load_local_version(self):
        """로컬 버전 정보 로드 (exe 폴더의 외부 version.json 우선)"""
        # exe 실행 파일과 같은 폴더의 version.json (외부 파일)
        if getattr(sys, 'frozen', False):
            # PyInstaller로 빌드된 경우
            exe_dir_version = Path(sys.executable).parent / 'version.json'
        else:
            # 개발 환경
            exe_dir_version = Path('version.json')
        
        try:
            if exe_dir_version.exists():
                with open(exe_dir_version, 'r', encoding='utf-8') as f:
                    version_data = json.load(f)
                    print(f"✅ 외부 version.json 로드: v{version_data.get('version', 'unknown')}")
                    return version_data
        except Exception as e:
            print(f"⚠️ 외부 version.json 읽기 실패: {e}")
        
        # 외부 파일이 없으면 기본값 반환
        print("⚠️ version.json을 찾을 수 없습니다. 기본값 사용.")
        return {'version': '0.0.0', 'update_url': 'http://scarecrow.pics/updates/'}
    
    def check_for_updates(self):
        """
        서버에서 최신 버전 확인
        
        Returns:
            dict: {
                'update_available': bool,
                'latest_version': str,
                'current_version': str,
                'changelog': list,
                'download_url': str
            }
        """
        try:
            # 서버에서 최신 버전 정보 가져오기
            # SSL 인증서 검증 비활성화
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            url = f"{self.update_server_url}version.json"
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, context=ctx, timeout=10) as response:
                data = response.read()
                latest_info = json.loads(data.decode('utf-8'))
            
            current_ver = self.parse_version(self.current_version['version'])
            latest_ver = self.parse_version(latest_info['version'])
            
            update_available = latest_ver > current_ver
            
            return {
                'update_available': update_available,
                'latest_version': latest_info['version'],
                'current_version': self.current_version['version'],
                'changelog': latest_info.get('changelog', []),
                'download_url': f"{self.update_server_url}game_update_{latest_info['version']}.zip",
                'force_update': latest_info.get('force_update', True)  # 기본값: 강제 업데이트
            }
            
        except (urllib.error.URLError, urllib.error.HTTPError, Exception) as e:
            error_msg = f"업데이트 확인 실패: {e}\n"
            error_msg += f"URL: {self.update_server_url}version.json\n"
            error_msg += f"시간: {__import__('datetime').datetime.now()}\n"
            print(error_msg)
            
            # error.txt 생성
            try:
                with open('error.txt', 'w', encoding='utf-8') as f:
                    f.write(error_msg)
                    f.write(f"\n상세 오류:\n{str(e)}\n")
                    import traceback
                    f.write(f"\n트레이스백:\n{traceback.format_exc()}")
            except:
                pass
            
            # 서버 연결 실패 시 업데이트 없음으로 처리 (오프라인 플레이 허용)
            return {
                'update_available': False,
                'latest_version': self.current_version['version'],
                'current_version': self.current_version['version'],
                'changelog': [],
                'download_url': '',
                'force_update': False,
                'error': str(e)
            }
    
    @staticmethod
    def parse_version(version_str):
        """버전 문자열을 비교 가능한 튜플로 변환 (예: '1.2.3' -> (1, 2, 3))"""
        try:
            return tuple(map(int, version_str.split('.')))
        except (ValueError, AttributeError):
            return (0, 0, 0)
    
    def download_update(self, download_url, progress_callback=None):
        """
        업데이트 파일 다운로드
        
        Args:
            download_url: 다운로드 URL
            progress_callback: 진행률 콜백 함수 (percent) -> None
            
        Returns:
            str: 다운로드된 파일 경로 (실패 시 None)
        """
        try:
            print(f"업데이트 다운로드 중: {download_url}")
            
            # SSL 인증서 검증 비활성화
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            req = urllib.request.Request(download_url)
            
            # 임시 파일에 다운로드
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.zip')
            
            with urllib.request.urlopen(req, context=ctx, timeout=30) as response:
                total_size = int(response.headers.get('Content-Length', 0))
                downloaded_size = 0
                chunk_size = 8192
                
                with open(temp_file.name, 'wb') as f:
                    while True:
                        chunk = response.read(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        downloaded_size += len(chunk)
                        
                        # 진행률 콜백 호출
                        if progress_callback and total_size > 0:
                            percent = int((downloaded_size / total_size) * 100)
                            progress_callback(percent)
            
            print(f"다운로드 완료: {temp_file.name}")
            return temp_file.name
            
        except (urllib.error.URLError, urllib.error.HTTPError, Exception) as e:
            error_msg = f"다운로드 실패: {e}\n"
            error_msg += f"URL: {download_url}\n"
            error_msg += f"시간: {__import__('datetime').datetime.now()}\n"
            print(error_msg)
            
            # error.txt 추가
            try:
                with open('error.txt', 'a', encoding='utf-8') as f:
                    f.write(f"\n\n=== 다운로드 오류 ===\n")
                    f.write(error_msg)
                    f.write(f"\n상세 오류:\n{str(e)}\n")
                    import traceback
                    f.write(f"\n트레이스백:\n{traceback.format_exc()}")
            except:
                pass
            
            return None
    
    def install_update(self, update_file_path):
        """
        업데이트 파일 설치
        
        Args:
            update_file_path: 다운로드된 업데이트 zip 파일 경로
            
        Returns:
            bool: 설치 성공 여부
        """
        try:
            print(f"업데이트 설치 중: {update_file_path}")
            
            # 현재 디렉토리 백업
            backup_dir = Path('backup_' + self.current_version['version'])
            if backup_dir.exists():
                shutil.rmtree(backup_dir)
            
            # 임시 디렉토리에 압축 해제
            temp_extract_dir = Path(tempfile.mkdtemp())
            
            with zipfile.ZipFile(update_file_path, 'r') as zip_ref:
                zip_ref.extractall(temp_extract_dir)
            
            # 중요 파일 백업 (설정, 데이터베이스 등)
            important_files = ['database.py', 'database.sql']
            backup_dir.mkdir(exist_ok=True)
            
            for file in important_files:
                if Path(file).exists():
                    shutil.copy2(file, backup_dir / file)
            
            # 업데이트 파일 복사
            version_json_found = False
            
            # exe 실행 파일이 있는 디렉토리 (업데이트 대상)
            if getattr(sys, 'frozen', False):
                # PyInstaller로 빌드된 exe
                target_base_dir = Path(sys.executable).parent
            else:
                # 개발 환경
                target_base_dir = Path.cwd()
            
            for item in temp_extract_dir.rglob('*'):
                if item.is_file():
                    # database.py, database.sql은 건너뛰기 (사용자 데이터 보호)
                    if item.name in ['database.py', 'database.sql']:
                        continue
                    
                    # version.json은 exe 폴더 루트에 복사
                    if item.name == 'version.json':
                        version_json_target = target_base_dir / 'version.json'
                        shutil.copy2(item, version_json_target)
                        version_json_found = True
                        print(f"version.json 업데이트됨: {version_json_target}")
                        continue
                    
                    # .exe 파일은 exe 폴더 루트에 복사
                    if item.suffix == '.exe':
                        exe_target = target_base_dir / item.name
                        
                        print(f"=== EXE 업데이트 ===")
                        print(f"exe_target: {exe_target}")
                        
                        # 실행 중인 프로세스인지 확인
                        is_running = False
                        if getattr(sys, 'frozen', False):
                            current_exe = Path(sys.executable).resolve()
                            target_exe = exe_target.resolve()
                            is_running = (current_exe == target_exe)
                        
                        if is_running:
                            # 실행 중이면 임시 파일로 저장하고 종료 시 교체
                            print("⚠️ 실행 중인 exe - 종료 후 자동 교체됩니다")
                            temp_new = target_base_dir / f"{item.name}.new"
                            shutil.copy2(item, temp_new)
                            print(f"✅ 새 버전 준비 완료: {temp_new}")
                            print(f"   게임 종료 시 자동으로 교체됩니다")
                        else:
                            # 실행 중이 아니면 바로 덮어쓰기
                            try:
                                if exe_target.exists():
                                    exe_target.unlink()
                                shutil.copy2(item, exe_target)
                                print(f"✅ exe 업데이트 완료: {exe_target}")
                            except Exception as e:
                                print(f"❌ exe 업데이트 실패: {e}")
                        
                        continue
                    
                    # 기타 파일은 상대 경로 유지하여 복사
                    relative_path = item.relative_to(temp_extract_dir)
                    target_path = target_base_dir / relative_path
                    
                    # 디렉토리 생성
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    # 파일 복사
                    shutil.copy2(item, target_path)
            
            # version.json이 업데이트되지 않은 경우 경고
            if not version_json_found:
                print("경고: version.json이 업데이트 파일에 없습니다.")
            
            # 임시 파일 정리
            shutil.rmtree(temp_extract_dir)
            os.remove(update_file_path)
            
            print("업데이트 설치 완료!")
            return True
            
        except Exception as e:
            print(f"업데이트 설치 실패: {e}")
            # 백업 복원 시도
            if backup_dir.exists():
                print("백업에서 복원 중...")
                for item in backup_dir.rglob('*'):
                    if item.is_file():
                        shutil.copy2(item, Path.cwd() / item.name)
            return False
    
    def perform_update(self, progress_callback=None):
        """
        전체 업데이트 프로세스 실행
        
        Args:
            progress_callback: 진행률 콜백 함수
            
        Returns:
            bool: 업데이트 성공 여부
        """
        update_info = self.check_for_updates()
        
        if not update_info['update_available']:
            print("최신 버전입니다.")
            return True
        
        print(f"업데이트 발견: {update_info['current_version']} -> {update_info['latest_version']}")
        print("변경 사항:")
        for change in update_info['changelog']:
            print(f"  - {change}")
        
        # 다운로드
        update_file = self.download_update(update_info['download_url'], progress_callback)
        if not update_file:
            return False
        
        # 설치
        success = self.install_update(update_file)
        
        return success


def test_updater():
    """업데이터 테스트 함수"""
    updater = GameUpdater()
    
    print(f"현재 버전: {updater.current_version['version']}")
    print("업데이트 확인 중...")
    
    update_info = updater.check_for_updates()
    
    if update_info.get('error'):
        print(f"업데이트 서버 연결 실패: {update_info['error']}")
        print("오프라인 모드로 게임을 실행합니다.")
        return True
    
    if update_info['update_available']:
        print(f"업데이트 발견: v{update_info['latest_version']}")
        print("\n변경 사항:")
        for change in update_info['changelog']:
            print(f"  - {change}")
        
        # 실제 게임에서는 UI로 물어봄
        # response = input("\n업데이트를 진행하시겠습니까? (y/n): ")
        # if response.lower() == 'y':
        #     updater.perform_update()
    else:
        print("최신 버전입니다!")


if __name__ == '__main__':
    test_updater()
