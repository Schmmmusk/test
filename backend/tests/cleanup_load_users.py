# -*- coding: utf-8 -*-
"""压测后置：清理全部压测账号及其关联数据（136 开头的手机号）。

用法（任意目录）：
    D:/软件工程作业/backend/.venv/Scripts/python.exe D:/软件工程作业/backend/tests/cleanup_load_users.py

仅删除 136 开头的账号，不影响真实业务数据。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "adplatform.settings")

import django
django.setup()

from users.models import Client as ClientModel

PREFIX = "136"

qryset = ClientModel.objects.filter(phone__startswith=PREFIX)
ids = list(qryset.values_list("client_id", flat=True))
count = len(ids)

if ids:
    # ORM 级联清理关联数据
    ClientModel.objects.filter(client_id__in=ids).delete()

print(f"[cleanup] 已清理压测账号 {count} 个及其全部关联数据")
