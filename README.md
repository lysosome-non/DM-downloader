# 增强版网络内容爬取工具

一个功能强大的Python异步小说爬虫工具，支持多网站、多任务并行下载，具有实时进度显示和智能频率控制功能。

## 功能特性

### 核心功能
- **多网站支持**: 支持5个主流小说网站（CZBooks、微风小说、番茄小说、52书库、全本小说）
- **多任务并行**: 支持最多3个网站同时爬取，可配置并发数
- **智能频率控制**: 自适应频率限制，遵守robots协议
- **实时进度显示**: 美观的终端进度条，显示百分比、ETA、下载速度
- **内容净化**: 自动过滤广告和无关内容
- **章节合并**: 支持将章节合并为单个TXT文件

### 技术特点
- **异步架构**: 基于asyncio和aiohttp的高性能异步实现
- **自动重试**: 智能重试机制，指数退避策略
- **User-Agent轮换**: 自动轮换User-Agent避免被封
- **人工验证支持**: 检测到验证码时可弹出浏览器让用户完成验证
- **配置灵活**: 支持YAML配置文件和命令行参数

## 支持的网站

| 网站 | 域名 | 语言 | 验证需求 |
|------|------|------|----------|
| CZBooks | czbooks.net | 繁体中文 | 否 |
| 微风小说 | wfxs.tw | 繁体中文 | 否 |
| 番茄小说 | fanqienovel.com | 简体中文 | 可能 |
| 52书库 | 52shuku.net | 简体中文 | 否 |
| 全本小说 | quanben.io | 简体中文 | 否 |

## 安装

### 环境要求
- Python 3.8+
- Windows/Linux/macOS

### 安装依赖

```bash
pip install -r requirements.txt
```

### Playwright安装（用于人工验证）

```bash
playwright install
```

## 使用方法

### 基本用法

```bash
# 爬取单个网站
python main.py --url "https://czbooks.net/n/cp19dpn"

# 爬取多个网站
python main.py --urls "https://czbooks.net/n/cp19dpn" "https://m.wfxs.tw/xs-1476978/"

# 从文件加载URL列表
python main.py --url-file urls.txt
```

### 高级用法

```bash
# 指定输出目录
python main.py --url "..." --output "D:/Downloads/Novels"

# 设置并发数和延迟
python main.py --urls "..." "..." --max-concurrent 2 --delay 2.0

# 使用自定义配置文件
python main.py --config my_config.yaml --url "..."

# 显示详细输出
python main.py --url "..." --verbose

# 不合并章节
python main.py --url "..." --no-merge
```

### URL文件格式

创建 `urls.txt` 文件：

```
# 注释以#开头
https://czbooks.net/n/cp19dpn
https://m.wfxs.tw/xs-1476978/
https://fanqienovel.com/reader/7173216089122439711
```

## 配置文件

默认配置文件 `config.yaml`：

```yaml
# 爬虫核心配置
crawler:
  max_concurrent_sites: 3        # 最大并发网站数
  request_timeout: 30            # 请求超时（秒）
  retry_times: 3                 # 重试次数
  retry_delay: 2                 # 重试延迟（秒）
  user_agent_rotation: true      # 轮换User-Agent

# 频率限制配置
rate_limit:
  requests_per_second: 2         # 每秒最大请求数
  delay_between_chapters: 1.5    # 章节间延迟（秒）
  delay_variance: 0.5            # 延迟随机变化范围（秒）
  respect_robots_txt: true       # 遵守robots.txt

# 输出配置
output:
  base_dir: "~/Downloads/NovelCrawler"  # 输出基础目录
  format: "txt"                  # 默认格式
  merge_chapters: true           # 是否合并章节
  keep_individual: false         # 是否保留单章文件
  encoding: "utf-8"              # 文件编码

# 目录系统配置
catalog:
  enabled: true                  # 启用目录系统
  organize_by: "date"            # 组织方式: date, site
  create_index: true             # 创建索引文件
```

## 输出结构

下载的文件将按以下结构组织：

```
~/Downloads/NovelCrawler/
├── 2024-02/                    # 按日期组织
│   ├── czbooks_net/            # 按网站组织
│   │   └── 市井/
│   │       ├── 0001_第1章.txt
│   │       ├── 0002_第2章.txt
│   │       └── 市井_完整版.txt
│   └── wfxs_tw/
│       └── 精打细算/
│           ├── 0001_第1段.txt
│           └── 精打细算_完整版.txt
```

## 进度显示

工具提供美观的终端进度显示：

```
[████████████████████░░░░░░░░░░] 66.7% (2/3 网站)
├─ czbooks: [████████████████████] 100% (64/64 章节) ETA: 0s
├─ wfxs:    [████████████░░░░░░░░] 60%  (36/60 章节) ETA: 2m 15s
└─ fanqienovel: [████████░░░░░░░░░░░░] 40%  (20/50 章节) ETA: 3m 30s
```

## 命令行参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `--url` | 单个URL | `--url "https://..."` |
| `--urls` | 多个URL | `--urls "..." "..."` |
| `--url-file` | URL文件 | `--url-file urls.txt` |
| `--config` | 配置文件 | `--config config.yaml` |
| `--output` | 输出目录 | `--output "D:/Novels"` |
| `--max-concurrent` | 最大并发数 | `--max-concurrent 3` |
| `--delay` | 章节延迟 | `--delay 1.5` |
| `--verbose`, `-v` | 详细输出 | `--verbose` |
| `--no-merge` | 不合并章节 | `--no-merge` |
| `--version` | 显示版本 | `--version` |
| `--help`, `-h` | 帮助信息 | `--help` |

## 注意事项

1. **遵守法律法规**: 请确保您有权下载目标网站的内容
2. **尊重网站规则**: 合理设置请求频率，避免对目标网站造成负担
3. **版权问题**: 下载的内容仅供个人学习使用，请勿用于商业用途
4. **网络环境**: 某些网站可能需要特定网络环境才能访问

## 故障排除

### 无法解析网站
- 检查URL是否正确
- 确认网站是否被支持
- 查看详细错误信息：`--verbose`

### 下载速度慢
- 调整并发数：`--max-concurrent`
- 检查网络连接
- 某些网站可能有访问限制

### 验证码问题
- 工具会自动检测并提示人工验证
- 完成验证后会自动继续下载

## 开发计划

- [ ] 添加更多网站适配器
- [ ] 支持EPUB格式导出
- [ ] 添加GUI界面
- [ ] 支持断点续传
- [ ] 添加下载历史记录

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 联系方式

如有问题或建议，请通过GitHub Issues反馈。