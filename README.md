# demand-radar

挖「最早、刚要起来」的新需求词。只做英文、只做普通人用的工具，不碰开发者工具。

从 `new-term-radar/local/` 独立出来（2026-11-19）。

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
python3 radar-probe/monitor.py        # $0，三层输入
```

三层：

1. **大厂 changelog**（7 个源）——官方说了什么，只挑三类信号：限制 / 上线·下线 / 政策
2. **HN**（5 个词）——懂技术的人在吵什么、在做什么。比搜索信号早几个月
3. **Google 补全**（观察名单 + 新名字）——普通人想用什么动作

输出到 `radar-probe/monitor/<日期>.md`，逐条标 Y/N。

出词了才动这几个（每个 $0.006–0.008）：

```bash
python3 radar-probe/judge.py "某个词"
```

## 脚本

| 脚本 | 干什么 | 成本 |
|---|---|---|
| `monitor.py` | 三层输入，出候选 | **$0** |
| `judge.py` | 判一个词：补全 + 第一页 + 域名 | ~$0.008/词 |
| `trendroot.py` | 8+7 个动作词根的 Trends rising（降级为确认工具） | $0.09/次 |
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
| 「模型名 + generator」 | 官方有免费入口的，第三方生成器需求会死（`nano banana pro generator` 只有 70/月） |
| 去水印（视频/音频） | 免费额度用户不愿付费；音频感知水印做不了；大词被大站内页占满 |

## 目录

```
radar/          vendored（从 new-term-radar 复制的 5 个模块，只读不改）
radar-probe/    脚本
关键词参考/     别人的案例复盘
卡诺-上站挑战笔记.md
```

`radar/` 是复制进来的，不要改。要同步上游就重新复制。

## 密钥

`.env`（已 ignore）。参考 `.env.example`。脚本自己读 `.env`，不用 export。
