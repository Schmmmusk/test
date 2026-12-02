# -*- coding: utf-8 -*-
"""广告平台后端 API 压力测试脚本（Locust）。

模拟 10 万用户规模：用户数通过启动参数 -u 100000（或 --users 100000）设定，
Locust 按 -r/--spawn-rate 逐步加压（本机实际并发受硬件限制，
脚本定义的是"10 万虚拟用户规模"，而非要求本机真起 10 万并发连接）。

运行方式（需先安装 locust）：
    cd D:/软件工程作业/backend
    .venv\\Scripts\\python.exe -m locust -f tests/locustfile.py --host http://127.0.0.1:8000

无界面模式（10 万用户、每秒加压 100、持续 5 分钟）：
    .venv\\Scripts\\python.exe -m locust -f tests/locustfile.py \
        --headless --host http://127.0.0.1:8000 \
        -u 100000 -r 100 -t 5m --only-summary

压测前准备（必须按顺序执行，缺一不可）：
    1. 后端服务运行在 127.0.0.1:8000，MySQL 可连
    2. 运行 python tests/prepare_load_users.py —— 生成账号并预存 token 到
       tests/load_users_tokens.json。本脚本启动时直接读取该文件，零网络 I/O。
       若未执行，需 token 的接口会被跳过，仅对外接口可压测。
    3. 压测后运行 python tests/cleanup_load_users.py 清理数据，
       并删除 tests/load_users_tokens.json（含过期 token）
"""

import json
import os
import random
import threading
import urllib.request

from locust import HttpUser, between, task

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(BASE_DIR, "tests", "load_users_tokens.json")
HOST = os.environ.get("LOADTEST_HOST", "http://127.0.0.1:8000")
API_KEY = os.environ.get("PARTNER_API_KEY", "test-api-key-2026")
PHONE_PREFIX = os.environ.get("LOADTEST_PHONE_PREFIX", "136")
ACCOUNT_POOL_SIZE = int(os.environ.get("LOADTEST_POOL_SIZE", "200"))

_accounts = []  # [(phone, password, token), ...]
_admin_tokens = []
_ad_ids = []  # 真实存在的广告 ID 池，供 track 任务使用
_init_lock = threading.Lock()
_init_done = False
_init_warned = False


def _login_via_urllib(phone, password):
    """用标准库登录，不依赖 Locust runner 内部对象（2.x 无 runner.client）。"""
    url = HOST.rstrip("/") + "/api/login"
    data = json.dumps({"phone": phone, "password": password}).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8")).get("token")
    except Exception:
        return None


def _login(client, phone, password):
    """供 User 任务内调用：用 locust client 发请求以获得统计。"""
    resp = client.post(
        "/api/login",
        data=json.dumps({"phone": phone, "password": password}),
        headers={"Content-Type": "application/json"},
        name="POST /api/login",
    )
    if resp.status_code == 200:
        return resp.json().get("token")
    return None


def _ensure_accounts():
    """懒加载账号池：首个虚拟用户启动时调用一次（线程安全、幂等）。

    重要：模块导入阶段不得执行任何网络 I/O 或 raise——否则 locustfile
    无法加载，连 Web UI 都打不开。账号池为空时只警告不中断，
    无需 token 的对外接口仍可压测。
    """
    global _init_done, _init_warned
    if _init_done:
        return
    with _init_lock:
        if _init_done:
            return
        # 从 prepare 脚本预生成的 token 文件读取（零网络 I/O，启动极快）
        if os.path.exists(TOKEN_FILE):
            with open(TOKEN_FILE, "r", encoding="utf-8") as f:
                try:
                    records = json.load(f)
                except Exception:
                    records = []
            for rec in records:
                _accounts.append((rec["phone"], rec["password"], rec["token"]))
        _admin_tokens = [t for _, _, t in _accounts[:5]]
        # 读取真实广告 ID 池（track 回传需要存在的 ad_id）
        try:
            import pymysql
            conn = pymysql.connect(
                host="127.0.0.1", user="aduser", password="AdPlatform_2026",
                database="ad_platform", charset="utf8mb4",
            )
            with conn.cursor() as cur:
                cur.execute("SELECT ad_id FROM ad ORDER BY ad_id DESC LIMIT 1000")
                _ad_ids.extend(row[0] for row in cur.fetchall())
            conn.close()
        except Exception:
            pass
        _init_done = True
        if not _accounts and not _init_warned:
            _init_warned = True
            print(
                "[loadtest] 警告：账号池为空，需 token 的接口将被跳过。\n"
                "[loadtest] 请先运行 tests/prepare_load_users.py 生成账号，"
                "并确认后端服务已启动。"
            )
        elif _accounts:
            print(
                f"[loadtest] 已登录账号 {len(_accounts)} 个，"
                f"管理员 {len(_admin_tokens)} 个，广告 {len(_ad_ids)} 条"
            )


class ClientUser(HttpUser):
    """普通客户：读多写少，覆盖前端侧接口。"""

    host = HOST
    wait_time = between(0.5, 2)
    weight = 9

    def on_start(self):
        _ensure_accounts()

    def _auth(self):
        if not _accounts:
            return None
        return random.choice(_accounts)[2]

    @task(5)
    def list_ads(self):
        token = self._auth()
        if not token:
            return
        self.client.get(
            "/api/client/ads",
            headers={"Authorization": f"Token {token}"},
            name="GET /api/client/ads",
        )

    @task(4)
    def report(self):
        token = self._auth()
        if not token:
            return
        self.client.get(
            "/api/report",
            headers={"Authorization": f"Token {token}"},
            name="GET /api/report",
        )

    @task(3)
    def notifications(self):
        token = self._auth()
        if not token:
            return
        self.client.get(
            "/api/notifications",
            headers={"Authorization": f"Token {token}"},
            name="GET /api/notifications",
        )

    @task(2)
    def recharge_history(self):
        token = self._auth()
        if not token:
            return
        self.client.get(
            "/api/recharges",
            headers={"Authorization": f"Token {token}"},
            name="GET /api/recharges",
        )

    @task(1)
    def create_ad(self):
        token = self._auth()
        if not token:
            return
        self.client.post(
            "/api/ads",
            data=json.dumps({
                "title": f"压测广告-{random.randint(1, 100000)}",
                "content": "压测文案",
                "image_url": "http://loadtest/image.png",
                "landing_url": "http://loadtest",
                "daily_budget": "100.00",
            }),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Token {token}",
            },
            name="POST /api/ads",
        )

    @task(1)
    def recharge(self):
        token = self._auth()
        if not token:
            return
        self.client.post(
            "/api/recharge",
            data=json.dumps({
                "amount": "10.00",
                "order_no": f"LT{random.randint(1, 10**9)}",
            }),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Token {token}",
            },
            name="POST /api/recharge",
        )

    @task(1)
    def login(self):
        if not _accounts:
            return
        phone, password, _ = random.choice(_accounts)
        _login(self.client, phone, password)


class AuditUser(HttpUser):
    """管理员：审核接口，低权重。"""

    host = HOST
    wait_time = between(2, 5)
    weight = 1

    def on_start(self):
        _ensure_accounts()

    def _auth(self):
        if not _admin_tokens:
            return None
        return random.choice(_admin_tokens)

    @task(3)
    def pending(self):
        token = self._auth()
        if not token:
            return
        self.client.get(
            "/api/audit/pending",
            headers={"Authorization": f"Token {token}"},
            name="GET /api/audit/pending",
        )


class PartnerUser(HttpUser):
    """合作网站：对外接口，Api-Key 鉴权。"""

    host = HOST
    wait_time = between(1, 3)
    weight = 2

    def on_start(self):
        _ensure_accounts()  # 仅为加载广告 ID 池；无账号时对外接口仍可压测

    @task(3)
    def pull_ads(self):
        self.client.get(
            "/api/ads",
            headers={"Api-Key": API_KEY},
            name="GET /api/ads (partner)",
        )

    @task(2)
    def track(self):
        if not _ad_ids:
            return
        self.client.post(
            "/api/track",
            data=json.dumps({
                "ad_id": random.choice(_ad_ids),
                "event_type": random.choice(["impression", "click"]),
                "source": "loadtest",
            }),
            headers={
                "Content-Type": "application/json",
                "Api-Key": API_KEY,
            },
            name="POST /api/track",
        )
