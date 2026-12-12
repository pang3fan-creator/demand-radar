← 回 [README](../README.md)

# 建站模板：shrimpreel

位置：`/Volumes/workspace/1-MyProject/shrimpreel`（`4-Template` 里那份是别人的，只读）

一句话：一张照片 → 一段模板视频，按积分付费。上游 MIT，本来就是为「每个热词一个站」写的。

**它是视频模板。** 2026-12-12 起找词范围开放到图片形态（`X wallpaper` / `X meme`），
那类词这个模板接不了——要么另找图片模板，要么不做。别拿它硬套图片词。

**这里只记一件事：有这么个模板，词定了就用它上站。** 具体怎么用、怎么维护、还剩什么问题，全在模板自己的 `local/` 里。

找到词之后，最快的一张牌是：

```bash
cd /Volumes/workspace/1-MyProject/shrimpreel
node scripts/deploy-new-site.mjs --keyword "<词>" --domain <域名>
```

细节见模板 `local/02-上站.md`。

## 我们为什么用它

| 模板 | 形态 | 结论 |
|---|---|---|
| **shrimpreel** | 一张照片 → 模板视频 | 用这个；自带换词脚手架 `scripts/new-site.mjs` 和一条命令的 `deploy-new-site.mjs` |
| shipany-video-agent | 聊天式 agent 选工具 | 重，要 LLM，适合聚合站 |
| shipany-image-agent | 一句话改图 | 留给图片形的词（一句话改图那类） |
| tinyship-cf | 通用 SaaS，支付商最全（含 PayPal） | 工具站用它 |

## 和本项目的关系

- 本项目（demand-radar）负责**找词**：六层输入，`monitor.py` 每天跑，见 [`跑词流程.md`](跑词流程.md)
- 模板负责**接词**：词定下来，一条命令派生一个站
- 词、模板、模型、成本、定价这条链已经串起来了；缺的是支付商、域名、素材、文案

## 已知的关键数字

- kie `kling-2.6/motion-control` 720p：$0.055/秒，6 秒约 $0.33
- 实测一次 8.85 秒：扣 $0.49，排队 15 分钟
- 毛利 70–85%（详见 [`定价测算.md`](定价测算.md)）
