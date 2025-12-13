"""
빌드 시 version.json을 읽어 version_info.txt 생성
"""
import json
from datetime import datetime

# version.json 읽기
with open('version.json', 'r', encoding='utf-8') as f:
    version_data = json.load(f)
    version = version_data['version']
    release_date = version_data.get('release_date', datetime.now().strftime('%Y-%m-%d'))

# 버전을 숫자로 변환 (예: 1.1.68 -> 1, 1, 68, 0)
parts = version.split('.')
major = int(parts[0]) if len(parts) > 0 else 0
minor = int(parts[1]) if len(parts) > 1 else 0
patch = int(parts[2]) if len(parts) > 2 else 0

# 현재 연도
current_year = datetime.now().year

# 제품 정보
company_name = '허수아비 게임즈'
product_name = '허수아비 온라인'
file_description = '허수아비 온라인 - MMORPG 클리커 게임'
internal_name = '허수아비_온라인'
original_filename = '허수아비_온라인.exe'
copyright_text = f'Copyright (C) {current_year} 허수아비 게임즈. All rights reserved.'
comments = f'Released: {release_date}'

# version_info.txt 생성 (PyInstaller가 읽는 형식)
version_info_content = f"""# UTF-8
#
# 허수아비 온라인 버전 정보
# 자동 생성: create_version_info.py
#
VSVersionInfo(
  ffi=FixedFileInfo(
    # 파일 버전 (major.minor.patch.build)
    filevers=({major}, {minor}, {patch}, 0),
    # 제품 버전 (major.minor.patch.build)
    prodvers=({major}, {minor}, {patch}, 0),
    # 마스크 (0x3f = VS_FFI_FILEFLAGSMASK)
    mask=0x3f,
    # 플래그 (0x0 = 정식 릴리즈)
    flags=0x0,
    # 운영체제 (0x40004 = VOS_NT_WINDOWS32)
    OS=0x40004,
    # 파일 타입 (0x1 = VFT_APP)
    fileType=0x1,
    # 서브타입 (0x0 = not used for VFT_APP)
    subtype=0x0,
    # 날짜 (사용 안 함)
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
      StringTable(
        u'040904B0',  # 언어 코드: 영어(미국) + 유니코드
        [
        StringStruct(u'CompanyName', u'{company_name}'),
        StringStruct(u'FileDescription', u'{file_description}'),
        StringStruct(u'FileVersion', u'{version}'),
        StringStruct(u'InternalName', u'{internal_name}'),
        StringStruct(u'LegalCopyright', u'{copyright_text}'),
        StringStruct(u'OriginalFilename', u'{original_filename}'),
        StringStruct(u'ProductName', u'{product_name}'),
        StringStruct(u'ProductVersion', u'{version}'),
        StringStruct(u'Comments', u'{comments}')
        ])
      ]
    ),
    VarFileInfo([VarStruct(u'Translation', [1033, 1200])])
  ]
)
"""

with open('version_info.txt', 'w', encoding='utf-8') as f:
    f.write(version_info_content)

print(f"✅ version_info.txt 생성 완료")
print(f"   제품: {product_name}")
print(f"   버전: {version}")
print(f"   회사: {company_name}")
print(f"   설명: {file_description}")
print(f"   저작권: {copyright_text}")
