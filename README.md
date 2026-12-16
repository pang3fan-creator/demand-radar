# demand-radar

挖「最早、刚要起来」的新需求词。只做英文、只做普通人用的工具，不碰开发者工具。

2026-11-19 从 `new-term-radar/local/` 独立出来，**从此和那个项目没有关系**，各走各的。

## 一句话方法

**大厂的动作（原因）→ 补全（需求是否存在）→ 第一页（有没有人占位）。**

顺序不能反。用搜索量/趋势当入口是错的：等它们能看见，窗口已经关了。

## 实测的三条时间线（都指向同一件事）

| 词 | 域名注册 | 我们看见 | 差 |
|---|---|---|---|
| claude watermark remover | 2026-08-10 | 11-08 | 3 个月 |
| synthid remover | 2026-08-14 | 11-14 | 3 个月 |
| c2pa remover | 2026-06-18 | 11-14 | 5 个月 |

**搜索量是「结果」，域名注册和厂商公告是「判断」。**

## 每天怎么跑

```bash
python3 radar-probe/monitor.py        # $0，六层输入
```

每天 18:05 由 DSH 定时跑一次，漏一天不补。`judge.py` 仍然人叫了才跑——它花钱。

六层：

1. **大厂 changelog**（19 个源）——官方说了什么，只挑三类信号：限制 / 上线·下线 / 政策
2. **HN**（Show / Ask，最近 7 天）——「AI + 媒体」的新帖：有人在做什么、有人在要什么
3. **Google 补全**（观察名单 + 新名字）——问 `<名字> ` 和 `<名字> prompt`，找第三方要做的工具
4. **消费者动作**（20 个动作）——问 `ai <动作> `，看人们想让 AI 对照片/视频做什么。
   四个后缀都没人注册的标 **★**。这是模板（照片 → 视频）能直接接的形态，
   前三层都从厂商那边看，出来的词被同一批大站占着
5. **YouTube 新玩法 / 新模板**——最近 7 天、播放量最高的 AI 玩法视频（YouTube「本周」过滤），
   看标题里反复出现的名字。**免费**。这里原来是付费的趋势相关查询（$0.072/天），
   跑了 15 天没出一个能做的词——按「新词从源头找」，趋势是第二现场，砍了
6. **热点内容 × 壁纸/梗图**——当日热搜（免费）× 补全验证「有没有 wallpaper / meme 需求」。
   这是从 pippit.ai 的流量结构反推出来的打法：赢家靠的不是 AI 工具词，是热点内容的模板页。
   **不做 edit / capcut**——那要拿原片剪，版权在片方手里，CapCut 自己也发官方模板

输出到 `radar-probe/monitor/<日期>.md`，逐条标 Y/N。

完整说明（每层筛什么、judge 查什么、关掉了哪些方向、能调哪些旋钮）见
[`docs/跑词流程.md`](docs/跑词流程.md)。

出词了才动这几个（每个 $0.006–0.008）：

```bash
python3 radar-probe/judge.py "某个词"
```

## 脚本

| 脚本 | 干什么 | 成本 |
|---|---|---|
| `monitor.py` | 六层输入，出候选；denylist 里已否的词不再列出 | **$0** |
| `judge.py` | 判一个词：补全 + 第一页 + 域名。品牌+动作形的词加 `--raw` 原样查 | ~$0.008/词 |
| `supply.py` | 量一个词的供给侧：YouTube 上为它做过 edit/capcut 的视频有多少、最早多久前。monitor 的第五层也用它的搜索解析 | **$0** |
| `newdomains.py` | whois 找新注册域名（**已证伪，别再跑**） | $0.12/次 |
| `clip.py` | 拉源视频切段（上站时用） | ~$0.05 |
| `spend.py` | 每次跑完记真实花费 | $0 |

## 记账

`spend.py` 每次跑完读 AISA 日账 + 接口自报的 cost，写进 `radar-probe/spend.md`。

**不信脚本自报。** 2026-11-08 有一次 `markets.volumes()` 的 cost 被丢进 `_c`，
实际花了约 $4.9 却报 $0.048 —— 从那天起改成以 API 读数为准。

注意：AISA 的日账是**延迟结算**的，跑完立刻读可能是 0；接口自己报了 cost 的以接口为准。

## 判据（每条都是被具体案例打脸之后改的）

| 轮次 | 判据 | 被哪次推翻 |
|---|---|---|
| 1 | 精确页数 | `mogging` / `knight cat` |
| 2 | 词干相关页 | `rap dance` |
| 3 | 首页 AI 工具站数 | `wishlist maker`（`AI Gift Finder` 和 `AI Wishlist Maker` 是同一件事） |
| 4 | 只数 `.ai/.io/.app` + 媒体词 | `kling watermark remover`（大站把落地页挂主域名内页） |
| **5（现在）** | **数它能数的 + 把 SERP 十条原文摊开** | — |

**域名空着 ≠ 没人做。** 大站用主域名内页（`hitpaw.com/kling-4-0-video-upscaler.html`），
小站才抢 EMD。要两种都看。

## 否掉的方向（别再试）

| 方向 | 为什么否掉 |
|---|---|
| TikTok 搜索榜 / 曲名榜 | 舞蹈类第一页是 Spotify 和 YouTube，做不了 |
| 补全 delta（703 前缀） | 三天 0 产出 |
| whois 找新注册域名 | DataForSEO 库只收录已有流量的站，新注册的空站查不到 |
| 「模型名 + generator」 | 官方有免费入口的，第三方生成器需求会死（`nano banana pro generator` 只有 70/月、−60%） |
| 「模型名 + prompt generator」 | 2026-11-20 判了两个（kling / nano banana），首页各 5 个工具站，含官方站和两个专门站 |
| 去水印（视频/音频） | 免费额度用户不愿付费；音频感知水印做不了；大词被大站内页占满；`kling watermark remover` 首页 12 个域名里 6 个真在做 |
| 动作类（dance / hug / walk / mugshot） | 2026-11-20 / 21 判了四个，全满——pippit.ai / image2video.ai / vidnoz / sume.com 钉死了模板自己的品类 |

## 目录

```
radar/               5 个底层模块，项目自己的代码，可以改
  aisa.py              AIsa 客户端（X / Trends / whois）+ 判词用的 chat 口
  competition.py       第一页能不能挤进去
  goanyapi.py          第二数据源：Trends 相关查询
  page_age.py          第一页站点的年龄
  snap.py              每日状态快照
radar-probe/         脚本
  monitor.py           三层输入（$0），每天跑这个
  judge.py             判一个词（$0.008）
  newdomains.py        whois 找新域名（已证伪，别跑）
  clip.py              拉源视频切段
  spend.py             记账
  denylist.txt         验过并否掉的词
  watchlist.txt        每次必探的名字
  monitor/<日期>.md    每天的候选，逐条标 Y/N
  log.md               逐日记录和踩过的坑
  spend.md             花费账本
local/               本地资料，不进版本库（历史文档、已废脚本、老输出）
```

### 文档

全部在 [`docs/`](docs/)。根目录另有 [`AGENTS.md`](AGENTS.md)：给 agent 的约定（文档规则、别跑什么、记账）。

| 页 | 干什么 |
|---|---|
| [`跑词流程.md`](docs/跑词流程.md) | **现在怎么跑**：六层输入、产出、旋钮、账 |
| [`判词判据.md`](docs/判词判据.md) | **一个词能不能做**：必要条件、量不是闸门、三种 0、盘面三个数、模型词四道否决、噪声规则 |
| [`新词站头一周.md`](docs/新词站头一周.md) | 上线后第 0–6 天 |
| [`模板-shrimpreel.md`](docs/模板-shrimpreel.md) | 上站模板 |
| [`定价测算.md`](docs/定价测算.md) | 毛利和定价 |
| [`案例-72小时5480.md`](docs/关键词参考/案例-72小时5480.md) | 别人的复盘：72 小时 $5,480，从买域名到出单 |
| [`案例-5天1500刀.md`](docs/关键词参考/案例-5天1500刀.md) | 别人的复盘：5 天 1,500 刀 |
| [`案例-新词首单.md`](docs/关键词参考/案例-新词首单.md) | 别人的复盘：新词站第一单 |

`local/` 里留着被推翻的历史：`deprecated/` 那 15 个脚本、
`predictions.md` 那批发假设、`radar-audit/`、旧的 `trendroot/` 每日输出。
**别当现行依据。**

## 密钥

`.env`（已 ignore）。参考 `.env.example`。脚本自己读 `.env`，不用 export。
