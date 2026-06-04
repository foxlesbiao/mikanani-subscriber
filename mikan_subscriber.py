#!/usr/bin/env python3
"""
蜜柑计划 (Mikan Project) 自动订阅工具
支持按字幕组优先级、字幕格式自动订阅番剧
"""

import argparse
import json
import os
import re
import sys
from html import unescape
from pathlib import Path

import requests

DEFAULT_BASE = "https://mikanani.kas.pub"
CONFIG_DIR = Path.home() / ".config" / "mikan-subscriber"
CONFIG_FILE = CONFIG_DIR / "config.json"
SESSION_FILE = CONFIG_DIR / "session.json"


class MikanClient:
    def __init__(self, base_url=None):
        self.base = base_url or DEFAULT_BASE
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        })
        self._load_session()

    def _load_session(self):
        if SESSION_FILE.exists():
            try:
                cookies = json.loads(SESSION_FILE.read_text())
                self.session.cookies.update(cookies)
            except (json.JSONDecodeError, OSError):
                pass

    def _save_session(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        SESSION_FILE.write_text(json.dumps(dict(self.session.cookies)))

    def _get_token(self, html):
        m = re.search(
            r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', html
        )
        return m.group(1) if m else ""

    def login(self, username, password):
        """登录蜜柑计划"""
        resp = self.session.get(f"{self.base}/", timeout=15)
        token = self._get_token(resp.text)

        resp = self.session.post(
            f"{self.base}/Account/Login?ReturnUrl=%2F",
            data={
                "UserName": username,
                "Password": password,
                "RememberMe": "true",
                "__RequestVerificationToken": token,
            },
            timeout=15,
            allow_redirects=True,
        )

        # Verify login by checking subscription page
        check = self.session.get(f"{self.base}/Home/MyBangumi", timeout=15)
        if check.status_code == 200 and "登录" not in check.text[:500]:
            self._save_session()
            return True
        return False

    def search(self, keyword):
        """搜索番剧，返回 [(bangumiId, name), ...]"""
        resp = self.session.get(
            f"{self.base}/Home/Search",
            params={"searchstr": keyword},
            timeout=15,
        )
        results = []
        seen = set()
        for m in re.finditer(r'href="/Home/Bangumi/(\d+)"[^>]*>\s*([^<]+)', resp.text):
            bid, name = m.group(1), unescape(m.group(2).strip())
            if bid not in seen and name and len(name) > 1:
                seen.add(bid)
                results.append((bid, name))
        return results

    def get_subgroups(self, bangumi_id):
        """
        获取番剧的所有字幕组信息
        返回 [{
            "id": subgroupId,
            "name": groupName,
            "subscribed": bool,
            "has_tc": bool (繁中/繁简内封),
        }, ...]
        """
        resp = self.session.get(
            f"{self.base}/Home/Bangumi/{bangumi_id}", timeout=15
        )
        html = resp.text

        # Get ordered subgroup IDs from subscription buttons
        gids = []
        seen = set()
        for m in re.finditer(
            rf'data-bangumiid="{bangumi_id}"\s+data-subtitlegroupid="(\d+)"', html
        ):
            gid = m.group(1)
            if gid not in seen:
                gids.append(gid)
                seen.add(gid)

        # Get ordered group names from mobile headers
        headers = list(re.finditer(r'class="m-bangumi-header1 item"', html))
        names = []
        for h in headers:
            pos = h.start()
            nm = re.search(
                r'PublishGroup/\d+"[^>]*>\s*([^<]+)', html[pos : pos + 3000]
            )
            names.append(unescape(nm.group(1).strip()) if nm else "?")

        # Find subscribed groups
        subscribed = set(
            re.findall(
                rf'data-subtitlegroupid="(\d+)"[^>]*>\s*修改订阅', html
            )
        )

        groups = []
        for i, gid in enumerate(gids):
            name = names[i] if i < len(names) else "?"

            # Find section between this group and next
            pos = html.find(f'data-subtitlegroupid="{gid}"')
            if pos == -1:
                continue
            next_pos = len(html)
            for og in gids:
                op = html.find(f'data-subtitlegroupid="{og}"', pos + 100)
                if 0 < op < next_pos:
                    next_pos = op
            section = html[pos:next_pos]

            # Check for 繁中 or 繁简内封
            has_tc = bool(
                re.search(r"CHT|BIG5|繁[中簡]|繁简", section, re.IGNORECASE)
            )

            groups.append(
                {
                    "id": gid,
                    "name": name,
                    "subscribed": gid in subscribed,
                    "has_tc": has_tc,
                }
            )

        return groups

    def subscribe(self, bangumi_id, subgroup_id, language=2):
        """订阅字幕组 (language: 0=全部, 1=简中, 2=繁中)"""
        resp = self.session.post(
            f"{self.base}/Home/SubscribeBangumi",
            json={
                "bangumiId": int(bangumi_id),
                "subtitleGroupId": int(subgroup_id),
                "language": language,
            },
            timeout=15,
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        return resp.status_code == 200 and "true" in resp.text

    def unsubscribe(self, bangumi_id, subgroup_id):
        """取消订阅字幕组"""
        resp = self.session.post(
            f"{self.base}/Home/UnsubscribeBangumi",
            json={
                "bangumiId": int(bangumi_id),
                "subtitleGroupId": int(subgroup_id),
            },
            timeout=15,
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        return resp.status_code == 200

    def get_subscriptions(self):
        """获取当前所有订阅，返回 [(bangumiId, name), ...]"""
        resp = self.session.get(f"{self.base}/Home/MyBangumi", timeout=15)
        results = []
        seen = set()
        for m in re.finditer(
            r'href="/Home/Bangumi/(\d+)"[^>]*>\s*([^<]+)', resp.text
        ):
            bid, name = m.group(1), unescape(m.group(2).strip())
            if bid not in seen and name and len(name) > 1:
                seen.add(bid)
                results.append((bid, name))
        return results


def load_config():
    """加载配置文件"""
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text())
    return {}


def save_config(config):
    """保存配置文件"""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False))


def cmd_login(args, config):
    """登录"""
    client = MikanClient(config.get("base_url"))
    username = args.username or config.get("username")
    password = args.password or config.get("password")

    if not username or not password:
        print("错误: 需要用户名和密码")
        print("用法: mikan_subscriber.py login -u <用户名> -p <密码>")
        print("或在 config.json 中设置 username 和 password")
        return 1

    if client.login(username, password):
        print(f"✅ 登录成功: {username}")
        config["username"] = username
        config["password"] = password
        if args.base_url:
            config["base_url"] = args.base_url
        save_config(config)
        return 0
    else:
        print("❌ 登录失败")
        return 1


def cmd_search(args, config):
    """搜索番剧"""
    client = MikanClient(config.get("base_url"))
    results = client.search(args.keyword)

    if not results:
        print(f"未找到 '{args.keyword}' 相关番剧")
        return 1

    print(f"搜索 '{args.keyword}' 结果:\n")
    for bid, name in results:
        print(f"  [{bid}] {name}")
    return 0


def cmd_list(args, config):
    """列出当前订阅"""
    client = MikanClient(config.get("base_url"))
    subs = client.get_subscriptions()

    if not subs:
        print("当前无订阅")
        return 0

    print(f"当前订阅 {len(subs)} 部:\n")
    for bid, name in subs:
        print(f"  [{bid}] {name}")

    if args.detail:
        print("\n字幕组详情:")
        for bid, name in subs:
            groups = client.get_subgroups(bid)
            subscribed = [g for g in groups if g["subscribed"]]
            names = ", ".join(g["name"] for g in subscribed)
            print(f"  {name}: {names or '(无)'}")

    return 0


def cmd_subscribe(args, config):
    """按优先级规则订阅"""
    client = MikanClient(config.get("base_url"))
    priority = config.get("priority", ["桜都字幕", "喵萌奶茶屋", "LoliHouse"])

    # Search for the anime
    results = client.search(args.keyword)
    if not results:
        print(f"未找到 '{args.keyword}'")
        return 1

    if len(results) > 1:
        print(f"找到 {len(results)} 个结果:\n")
        for i, (bid, name) in enumerate(results):
            print(f"  [{i+1}] [{bid}] {name}")

        if args.auto:
            bid, name = results[0]
            print(f"\n自动选择第一个: {name}")
        else:
            try:
                choice = int(input("\n选择序号: ")) - 1
                bid, name = results[choice]
            except (ValueError, IndexError):
                print("无效选择")
                return 1
    else:
        bid, name = results[0]

    print(f"\n处理: {name} (bangumiId={bid})")

    # Get subgroups
    groups = client.get_subgroups(bid)

    # Find best group by priority
    chosen = None
    for pattern in priority:
        for g in groups:
            if pattern.lower() in g["name"].lower() and g["has_tc"]:
                chosen = g
                break
        if chosen:
            break

    if chosen:
        # Unsubscribe current
        for g in groups:
            if g["subscribed"]:
                client.unsubscribe(bid, g["id"])

        # Subscribe chosen
        if client.subscribe(bid, chosen["id"]):
            print(f"✅ 已订阅 {chosen['name']} (繁中)")
        else:
            print(f"❌ 订阅失败: {chosen['name']}")
            return 1
    else:
        # No priority group found
        tc_groups = [g for g in groups if g["has_tc"]]
        if tc_groups:
            print(f"\n⚠️ 优先字幕组({', '.join(priority)})均无繁中资源")
            print(f"可选繁中字幕组:\n")
            for i, g in enumerate(tc_groups):
                print(f"  [{i+1}] {g['name']}")
            try:
                choice = int(input("\n选择序号 (0=跳过): ")) - 1
                if choice >= 0:
                    chosen = tc_groups[choice]
                    for g in groups:
                        if g["subscribed"]:
                            client.unsubscribe(bid, g["id"])
                    if client.subscribe(bid, chosen["id"]):
                        print(f"✅ 已订阅 {chosen['name']}")
                    else:
                        print(f"❌ 订阅失败")
                        return 1
            except (ValueError, IndexError):
                print("跳过")
        else:
            print(f"\n⚠️ 无繁中字幕组，所有可用字幕组:\n")
            for i, g in enumerate(groups):
                print(f"  [{i+1}] {g['name']}")
            try:
                choice = int(input("\n选择序号 (0=跳过): ")) - 1
                if choice >= 0:
                    chosen = groups[choice]
                    for g in groups:
                        if g["subscribed"]:
                            client.unsubscribe(bid, g["id"])
                    if client.subscribe(bid, chosen["id"]):
                        print(f"✅ 已订阅 {chosen['name']}")
                    else:
                        print(f"❌ 订阅失败")
                        return 1
            except (ValueError, IndexError):
                print("跳过")

    return 0


def cmd_config(args, config):
    """查看/修改配置"""
    if args.show:
        print(json.dumps(config, indent=2, ensure_ascii=False))
        return 0

    if args.priority:
        config["priority"] = args.priority
        save_config(config)
        print(f"✅ 优先级已设置: {' > '.join(args.priority)}")
        return 0

    print("当前配置:")
    print(json.dumps(config, indent=2, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="蜜柑计划 (Mikan Project) 自动订阅工具"
    )
    parser.add_argument(
        "--base-url", help="蜜柑计划站点地址 (默认: https://mikanani.kas.pub)"
    )

    sub = parser.add_subparsers(dest="command")

    # login
    p_login = sub.add_parser("login", help="登录")
    p_login.add_argument("-u", "--username", help="用户名")
    p_login.add_argument("-p", "--password", help="密码")

    # search
    p_search = sub.add_parser("search", help="搜索番剧")
    p_search.add_argument("keyword", help="关键词")

    # list
    p_list = sub.add_parser("list", help="列出当前订阅")
    p_list.add_argument("--detail", action="store_true", help="显示字幕组详情")

    # subscribe
    p_sub = sub.add_parser("subscribe", help="按优先级订阅番剧")
    p_sub.add_argument("keyword", help="番剧名")
    p_sub.add_argument("--auto", action="store_true", help="自动选择第一个结果")

    # config
    p_cfg = sub.add_parser("config", help="查看/修改配置")
    p_cfg.add_argument("--show", action="store_true", help="显示当前配置")
    p_cfg.add_argument("--priority", nargs="+", help="字幕组优先级 (按顺序)")

    args = parser.parse_args()
    config = load_config()

    if args.base_url:
        config["base_url"] = args.base_url

    commands = {
        "login": cmd_login,
        "search": cmd_search,
        "list": cmd_list,
        "subscribe": cmd_subscribe,
        "config": cmd_config,
    }

    if args.command in commands:
        return commands[args.command](args, config)
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
