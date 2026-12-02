# -*- coding: utf-8 -*-
"""压测前置：批量创建测试账号并标记管理员。

用法（任意目录）：
    D:/软件工程作业/backend/.venv/Scripts/python.exe D:/软件工程作业/backend/tests/prepare_load_users.py

账号规则：手机号 136 + 8 位序号（13600000000 ~ 13600000199），
密码统一 loadtest123；前 5 个标记为管理员。
"""
import os
import sys
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(BASE_DIR, "tests", "load_users_tokens.json")
sys.path.insert(0, BASE_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "adplatform.settings")

import django
django.setup()

from django.conf import settings
from django.test import Client
from users.models import Client as ClientModel

# test client 使用 testserver 主机名，临时放行（不改生产配置）
settings.ALLOWED_HOSTS = list(settings.ALLOWED_HOSTS) + ["testserver"]

PREFIX = "136"
POOL_SIZE = 200
PASSWORD = "loadtest123"

c = Client()
created = 0
skipped = 0

for i in range(POOL_SIZE):
    phone = f"{PREFIX}{str(i).zfill(8)}"
    if ClientModel.objects.filter(phone=phone).exists():
        skipped += 1
        continue
    r = c.post("/api/register", data=json.dumps({
        "phone": phone, "password": PASSWORD, "nickname": f"压测{i}"
    }), content_type="application/json")
    if r.status_code == 201:
        created += 1

# 前 5 个标记管理员
admin_phones = [f"{PREFIX}{str(i).zfill(8)}" for i in range(5)]
ClientModel.objects.filter(phone__in=admin_phones).update(is_admin=True)

# 预登录并保存 token 到文件：locustfile 启动时零网络 I/O，直接读取
tokens = []
for i in range(POOL_SIZE):
    phone = f"{PREFIX}{str(i).zfill(8)}"
    r = c.post("/api/login", data=json.dumps({
        "phone": phone, "password": PASSWORD
    }), content_type="application/json")
    if r.status_code == 200:
        tokens.append({"phone": phone, "password": PASSWORD, "token": r.json()["token"]})
with open(TOKEN_FILE, "w", encoding="utf-8") as f:
    json.dump(tokens, f, ensure_ascii=False)

print(f"[prepare] 创建 {created} 个，已存在跳过 {skipped} 个，管理员 {len(admin_phones)} 个，token 已存 {len(tokens)} 个")
