# -*- coding: utf-8 -*-
import re

# database.py 파일 읽기
with open('database.py', 'r', encoding='utf-8') as f:
    content = f.read()

# cursor(dictionary=True) -> cursor(dictionary=True, buffered=True) 변경
content = re.sub(r'cursor\(dictionary=True\)(?!, buffered=True)', 
                 r'cursor(dictionary=True, buffered=True)', content)

# cursor() -> cursor(buffered=True) 변경 (주석이 아닌 경우만)
content = re.sub(r'(?<!#\s)cursor\(\)(?!\s*#)', 
                 r'cursor(buffered=True)', content)

# 파일 저장
with open('database.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("database.py 수정 완료")
