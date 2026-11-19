← 回 [README](../README.md)

# 消费者语言可行性验证（2026-11-04）

## 做了什么

- 免费部分：Google 自动补全 × 43 个消费者词根（564 条），Google Trends US 当日 RSS
- 免费部分 2：20 个「普通人生活里刚变了的东西」作词根（关税、REAL ID、Meta AI、iPhone 17、Windows 11 更新…），看会不会长出消费者问题
- 付费部分（$0.141）：对 19 条消费者问题查 US 月搜 / KD / 首页前十（与报告同一套 DataForSEO 接口）

## 结果一：语言

564 条自动补全候选里，**0 条**含开发者词汇（api/sdk/llm/checkpoint/prompt/agent…）。
报告今天 5 个名字，**5 条全是** HF checkpoint。

## 结果二：新月搜 = 0

16 条「刚发生变化」的消费者问题里，**14 条月搜为 0**：

| 查询 | 月搜 | KD |
|---|---|---|
| why is there tariffs on beef | 0 | — |
| why is there tariffs on coffee | 0 | — |
| can i disable meta ai on instagram | 0 | — |
| can i get rid of ai overview on google | 0 | — |
| why is windows 11 update stuck at 99 | 0 | — |
| can i get real id same day | 210 | 22 |
| windows 11 updates are underway stuck | 260 | 0 |

对照组（老需求，消费者语言）：

| 查询 | 月搜 | KD | 首页精确匹配标题 |
|---|---|---|---|
| can you freeze cream cheese | 22,200 | 0 | 2 |
| can i mix creatine with coffee | 1,300 | 0 | 0 |
| can i get rid of a uti on my own | 720 | 19 | 0 |

**老需求：量大、KD 低、首页已有精确匹配页面。新需求：量 0、KD 缺失、首页没有精确匹配页面。** 与报告闸门奖励的正好相反。

## 结果三：三道闸门依次杀掉这批词

1. `radar/usecases.py:527` `min_volume=50` → 19 条里删掉 14 条（含全部 0 量的新词）
2. 13/19 的 KD 为 None；`radar/competition.py` 的 `crowded` 定义含「或未知」→ 新词被判挤满 → 优先降为观察
3. 名字 3 天后复检（`usecases.py:492`），而 Ads 数据滞后约两个月 → 在数据不可能存在的时刻下结论

## 顺带发现的 bug（与本次方向无关，但影响现有报告）

DataForSEO 返回的部分 organic 结果，`url` 是 Google 的跳转包装
`https://google.com/goto?url=...`，`domain` 返回 `google.com`。
`radar/competition.py:page_one()` 照单全收 → 真实站点被记成 google.com。

REAL ID 那条 SERP：9 条 organic 里 5 条是这种包装，占据第 1/4/7/8/9 位。
后果：弱站计数、论坛识别、首页结构统计在出现 AI 概览时系统性失真。

## 局限（别把这当成测量）

- 自动补全证明「消费者语言存在且量足」，但它不证明「新」——需要历史快照做差分
- 触发词根是我手写的 20 个，不是流水线
- 19 条是演示，不是样本
- 月搜为 0 不等于没人搜，等于 Ads 还没收录（滞后约两个月）

## 结论

诊断成立：问题不在筛选阈值调得松紧，在于**闸门的方向**。
新需求在出现时必须表现为「月搜 0 / KD 缺失 / 首页无精确匹配」，而这三条恰好是现系统的淘汰条件。
