# Mikan Subscriber

蜜柑计划 (Mikan Project) 自动订阅工具。支持按字幕组优先级、字幕格式自动订阅番剧。

## 功能

- 🔍 搜索番剧
- 📋 查看当前订阅列表
- ⚙️ 按优先级自动选择字幕组订阅
- 🎯 支持繁中/繁简内封字幕格式筛选
- 🔐 账号密码本地存储，会话自动保持

## 安装

```bash
git clone https://github.com/foxlesbiao/mikanani-subscriber.git
cd mikanani-subscriber
pip install requests
```

## 快速开始

### 1. 配置

```bash
# 登录（自动保存账号到 ~/.config/mikan-subscriber/config.json）
python mikan_subscriber.py login -u <用户名> -p <密码>

# 设置字幕组优先级
python mikan_subscriber.py config --priority 桜都字幕 喵萌奶茶屋 LoliHouse
```

### 2. 搜索番剧

```bash
python mikan_subscriber.py search "葬送的芙莉莲"
```

### 3. 订阅番剧

```bash
# 交互式选择
python mikan_subscriber.py subscribe "葬送的芙莉莲 第二季"

# 自动选择第一个搜索结果
python mikan_subscriber.py subscribe "葬送的芙莉莲 第二季" --auto
```

订阅逻辑：
1. 按优先级查找字幕组（桜都字幕 → 喵萌奶茶屋 → LoliHouse）
2. 筛选有繁中/繁简内封资源的字幕组
3. 优先级内的组有资源 → 直接订阅
4. 三个都没有 → 列出可选字幕组，由用户决定

### 4. 查看订阅

```bash
python mikan_subscriber.py list
python mikan_subscriber.py list --detail
```

## 配置文件

配置存储在 `~/.config/mikan-subscriber/config.json`：

```json
{
  "username": "your_username",
  "password": "your_password",
  "base_url": "https://mikanani.kas.pub",
  "priority": ["桜都字幕", "喵萌奶茶屋", "LoliHouse"]
}
```

## 命令参考

```
mikan_subscriber.py [-h] [--base-url URL] {login,search,list,subscribe,config}

命令:
  login                 登录蜜柑计划
  search KEYWORD        搜索番剧
  list [--detail]       列出当前订阅
  subscribe KEYWORD     按优先级订阅番剧
  config [--show]       查看配置
  config --priority A B C  设置字幕组优先级
```

## 支持的站点

| 站点 | 地址 |
|------|------|
| 蜜柑计划镜像 | `https://mikanani.kas.pub` (默认) |
| 蜜柑计划主站 | `https://mikanani.me` |
| 蜜柑计划备用 | `https://mikanime.tv` |

## 与其他工具配合

### AutoBangumi

本工具管理「订阅哪些字幕组」，AutoBangumi 负责「自动下载已订阅番组的种子」。

### qBittorrent

可直接导入蜜柑 RSS 链接到 qBittorrent 的 RSS 订阅管理器中。

## License

MIT
