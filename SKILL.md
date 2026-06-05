---
name: mikanani-subscriber
description: >
  蜜柑计划 (Mikan Project) CLI 自动订阅工具。按字幕组优先级自动订阅番剧，
  支持繁中/繁简内封字幕筛选，配合 AutoBangumi 实现全自动追番。
triggers:
  - "蜜柑订阅"
  - "mikan subscribe"
  - "订阅番剧"
  - "字幕组订阅"
  - "追番"
  - "anime subscribe"
---

# Mikan Subscriber — 蜜柑计划自动订阅工具

## When to Use

用户要订阅新番、管理蜜柑订阅、设置字幕组优先级，或说"帮我订 XX 番"时触发。

## Prerequisites

```bash
pip install requests
```

首次使用需登录（见下方），配置文件自动生成在 `~/.config/mikan-subscriber/config.json`。

## CLI 工具

脚本：`mikan_subscriber.py`（仓库根目录，与本 SKILL.md 同级）

### 登录

```bash
python3 mikan_subscriber.py login -u <用户名> -p <密码>
```

会保存凭据到 `~/.config/mikan-subscriber/config.json`，session cookies 自动保持。

### 搜索

```bash
python3 mikan_subscriber.py search "葬送的芙莉莲"
```

输出 bangumiId 和名称列表。

### 订阅（核心）

```bash
# 交互式 — 多个搜索结果时让用户选
python3 mikan_subscriber.py subscribe "葬送的芙莉莲 第二季"

# 自动 — 直接取第一个搜索结果
python3 mikan_subscriber.py subscribe "葬送的芙莉莲 第二季" --auto
```

**订阅逻辑：**
1. 按优先级遍历字幕组（默认：桜都字幕 → 喵萌奶茶屋 → LoliHouse）
2. 筛选有繁中/繁简内封（CHT/BIG5）资源的字幕组
3. 优先级内有 → 直接订阅（自动退订已有的其他组）
4. 三个都没有 → 列出可选字幕组，交互式让用户决定

### 查看订阅

```bash
python3 mikan_subscriber.py list           # 简要列表
python3 mikan_subscriber.py list --detail  # 含字幕组信息
```

### 配置

```bash
# 查看当前配置
python3 mikan_subscriber.py config --show

# 修改字幕组优先级
python3 mikan_subscriber.py config --priority 桜都字幕 喵萌奶茶屋 LoliHouse
```

## 配置文件

`~/.config/mikan-subscriber/config.json`：

```json
{
  "username": "your_username",
  "password": "***",
  "base_url": "https://mikanani.kas.pub",
  "priority": ["桜都字幕", "喵萌奶茶屋", "LoliHouse"]
}
```

| 字段 | 说明 |
|------|------|
| `username` | 蜜柑计划账号 |
| `password` | 密码 |
| `base_url` | 站点地址，默认 `https://mikanani.kas.pub`，可改为 `https://mikanani.me` |
| `priority` | 字幕组优先级数组，按顺序匹配 |

## 站点切换

| 站点 | 地址 | 说明 |
|------|------|------|
| 蜜柑计划镜像 | `https://mikanani.kas.pub` | 默认，社区镜像 |
| 蜜柑计划主站 | `https://mikanani.me` | 官方主站 |
| 蜜柑计划备用 | `https://mikanani.tv` | 国内备用 |

```bash
python3 mikan_subscriber.py --base-url https://mikanani.me login -u <user> -p <pass>
```

## 与其他工具配合

### AutoBangumi（NAS 自动下载）

本工具管「订阅哪些字幕组」，AutoBangumi 负责「自动下载已订阅番组的种子」。

1. 在 AutoBangumi 中添加蜜柑 RSS 总订阅
2. 用本工具管理具体字幕组订阅偏好
3. 新资源发布时 AutoBangumi 自动拉取并下载

### qBittorrent

可直接导入蜜柑 RSS 链接到 qBittorrent 的 RSS 订阅管理器。

## API 端点参考

本站使用 ASP.NET Core 身份验证。

### 登录

```
POST /Account/Login?ReturnUrl=%2F
Content-Type: application/x-www-form-urlencoded

UserName=xxx&Password=xxx&RememberMe=true&__RequestVerificationToken=xxx
```

需要先 GET `/` 提取 `__RequestVerificationToken`。

### 搜索

```
GET /Home/Search?searchstr={关键词}
```

### 订阅

```
POST /Home/SubscribeBangumi
Content-Type: application/json
X-Requested-With: XMLHttpRequest

{"bangumiId": 3905, "subtitleGroupId": 534, "language": 2}
```

**必须用 JSON body**，form-urlencoded 会返回 415。

`language`: `0` = 全部, `1` = 简中, `2` = 繁中

### 退订

```
POST /Home/UnsubscribeBangumi
Content-Type: application/json
X-Requested-With: XMLHttpRequest

{"bangumiId": 3905, "subtitleGroupId": 534}
```

### 已订阅列表

```
GET /Home/MyBangumi
```

页面 HTML，需解析 `/Home/Bangumi/{id}` 链接。

### 番剧详情

```
GET /Home/Bangumi/{bangumiId}
```

包含所有字幕组信息、订阅按钮、资源列表。

## 安装为 Hermes Agent Skill

```bash
# 克隆到 Hermes skills 目录
git clone https://github.com/foxlesbiao/mikanani-subscriber.git \
  ~/.hermes/skills/media/mikanani-subscriber
```

Hermes Agent 会自动识别 `SKILL.md`，之后说"蜜柑订阅"或"订阅番剧"即可触发。

## Pitfalls

1. **订阅 API 必须用 JSON body** — `SubscribeBangumi` 和 `UnsubscribeBangumi` 只接受 `Content-Type: application/json`，form-urlencoded 返回 415
2. **登录需要 Anti-Forgery Token** — 先 GET 首页提取 `__RequestVerificationToken`
3. **subgroupId 不固定** — 同一字幕组在不同番剧中 subgroupId 不同，必须从页面动态解析
4. **subgroupId 与字幕组名映射** — 两者在 HTML 中位置很远，需按出现顺序配对（`data-subtitlegroupid` 顺序 = `m-bangumi-header1` 中 `PublishGroup` 链接顺序）
5. **繁中判断** — 在字幕组资源区段内搜索 `CHT|BIG5|繁中|繁简` 标记
6. **已订阅检测** — 按钮文字"修改订阅"=已订阅，"订阅"=未订阅
7. **Session 过期** — cookies 保存在 `~/.config/mikan-subscriber/session.json`，长期不用需重新登录
8. **browser_navigate 不可用** — mikanani.kas.pub 对 headless 浏览器始终超时，必须用 requests/curl
9. **RSS 可能为空** — 新番开播前或已完结的番组 RSS 无 item
10. **AutoBangumi 路径** — downloader.path 必须用容器内路径（如 `/media/Anime`），不是宿主机路径
