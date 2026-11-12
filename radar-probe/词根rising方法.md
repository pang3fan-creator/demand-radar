# 词根 rising（2026-11-08 定稿）

方法来源：哥飞 SEO Agent 两轮问答（共约 180 积分）。第二轮它主动纠正了第一轮的误导。

## 一句话

**每天跑 8 个「动作词根」的 Google Trends rising，过 8 条噪声规则，剩下的按「像不像产品名」排，然后走四道过滤器。**

## 为什么是这 8 个根

第一轮它给了 55 个根，我实跑 17 个，得到 139 条，**0 条可用**。原因被它点破了：

词根分两类，不是筛得严不严的问题：

| 类别 | 例子 | 会返回什么 |
|---|---|---|
| **动作词**（用户说「我要对内容做什么」） | generator / maker / remover / humanizer / downloader / converter / editor | **新需求** |
| **机构系统命名词**（公司给后台起名） | planner / scheduler / uploader / notifier / monitor / tracker / simulator | 永远是「机构缩写 + 系统名」 |

我那 139 条里全是 `bir uploader`（菲律宾税务局）、`ppsc planner`（巴基斯坦公务员考试）、`ffcs planner`（印度高校选课）——**这些词按定义不可能产出面向消费者的新词。**

实测产出密度：

```
8 个 AI + 动作词根 × 90 天  → 79 条，约 12 条像产品名
55 个词根 × 30 天           → 80 条，只剩 2 条
17 个词根 × 30 天           → 139 条，0 条
```

## 每日表

| 词根 | 窗口 |
|---|---|
| ai | 90 天 |
| ai video | 90 天 |
| ai photo | 90 天 |
| ai generator | 90 天 |
| ai detector | 90 天 |
| remover | 90 天 |
| humanizer | 90 天 |
| **maker** | **7 天** |

两个反直觉的点：

- **裸 `generator` 出不了东西，`ai generator` 才行**——动作词必须带限定词
- **`maker` 要用 7 天窗口**——动作词根用短窗口才抓得到快起快落的（社群笔记里的 `barrel roll maker` +700% 就是这么找到的）

## 噪吸规则（按顺序，命中即丢）

1. 带域名 / 网址 → 丢（赌博站刷量）
2. 非拉丁字符 → 丢
3. 含 meaning / definition / how to / what is → 丢（普通词义查询）
4. 一次性事件（nfl / nba / election / marathon / cyclone / stock）→ 丢
5. **机构缩写（ppsc / ffcs / bir / iec / bsek / nersi / tnpsc…）→ 丢**
6. 本地政策 / 补贴 / 考试（scheme / relief / merit list / egift）→ 丢
7. 已知品牌（chatgpt / claude / canva / figma / nvidia…）→ 丢，但要记下来
8. **词条里真的没有那个词根 → 丢**（最狠的一条：`best time to visit maldives` 是从 builder 的相关查询里来的，跟 builder 毫无关系）

## 四道过滤器（SEO Agent 给的，不要改）

1. **出现时间**：12 个月曲线，从左往右找第一个连续 2–3 周 ≥5 的点 = 出生周。单周尖峰不算。**出生周 ≤4 周才做。**
   区分「新词」和「老词暴涨」：基线真的是 0 才是新词；前面有一段 2–10 的小基线然后突然拉高，那是老词暴涨（吉卜力就是这种）。
2. **盘面**：`intitle:"候选词"` 数专门页面。前 10 里已经有两三个域名带这个词 → 放弃。
3. **域名**：EMD（精确匹配域名）全空是强信号。
4. **意图**：模型发布类只能做新闻聚合，不做；工具 / 玩梗 / 查询类才做。

## 时间纪律

第 0 天发现 → 当晚注册域名上线 → 第 1 天几百 UV → 第 2–3 天核心词进前三 → **第 4–5 天掉到五六名**。

## 脚本

```bash
python3 local/radar-probe/trendroot.py            # 8 个根，$0.048，约 3 分钟
python3 local/radar-probe/trendroot.py --all      # 55 个根（噪声大，不建议）
```

输出 `local/radar-probe/trendroot/<日期>.md`，分两组：

- **含动作词的** ← 可能是需求，重点看这些
- **纯名称** ← 可能是新产品，用来观察

## 2026-11-08 第一次跑的结果

44 条候选，**0 个可做**：

- 大部分是已有品牌在涨（`pangram ai detector`、`clever humanizer`、`higgsfield ai`）
- 一部分是实体商品（`vanish stain remover` 去污剂、`caraway coffee maker` 咖啡机）
- 唯一像梗的 `1980s ai photo`：**已经过了**——首页 5 个专门工具站（pixazo / media.io / imagegpt / photogptai / RetroPrompt），`1980saiphoto.com` 两个月前就被注册

符合它说的「一天 0~1 个才是常态」。

## 还没做的

- 四道过滤器里的**第一道（12 个月曲线读出生周）没自动化**，要逐个查 Trends（$0.006/词）
- `intitle:` 查询还没接进脚本
- 每天的候选还没接上「输出给人标注 → 按标注调词根权重」的回路


---

## 每天的固定流程（2026-11-08 定）

**这条线只做一件事：挖比另外两条线更新的词。不改方向、不换目标。**

| 时间 | 动作 | 成本 |
|---|---|---|
| **晚上（人叫了才跑）** | 跑 `trendroot.py` → 输出 `trendroot/<日期>.md` | $0.048 |
| 同时 | 跑 `timing.py dances` → 输出 `timing/<日期>.md` | $0.05 |
| 随时 | 人丢词过来 → `judge.py "<词>"` | $0.008 |

**人**：在 markdown 最后一列写 Y / N。
**我**：按标注调词根权重和过滤规则——N 的类别降权或砍掉，Y 的提同类优先级。

## 不会就问：SEO Agent

**先读 `/skill:seo-webcafe`**（`~/.pi/agent/skills/seo-webcafe/`）。里面写了入口、选择器、
计费口径、等待完成条件和失败处理——不要再凭记忆手搓。

要点：

| 项 | 值 |
|---|---|
| 入口 | `https://seo.web.cafe/chat/`，深链 `?q=<问题>` 自动填入 |
| 输入 | textarea `#q`，发送按钮 `#send`（或 Ctrl+Enter） |
| 等待完成 | `#send` 文本从「停止」变回「发送」，且 `#chatlog` 出现新的 `.msg.ai` |
| 提取 | `#chatlog` 最后一条 `.msg.ai` |
| 计费 | 基础 2 分 + 每工具查询 1 分 + 知识库按长度（每 1000 字符 1 分）。实测一条带 1 次查询约 10 分 |
| 额度显示 | 顶部同时有「今日剩 N」和「已用 X/500」，每天北京时间 8:00 重置 |

**2026-11-08 那次对话（问出词根方法的）**：
`https://seo.web.cafe/chat/c/48a3db4a087d41329a0a4da7e49b64dc`

这个会话里问过六轮：
1. 怎么发现「刚有搜索量、但还没人做站」的新词 → 四道过滤器 + 四个输入源 + 时间纪律
2. 55 个词根的产出率 → 它承认第一轮误导，改成 8 个动作词根
3. 出生周批量判断 + intitle 准确条数
4. 新站第 0–3 天怎么拿首批流量
5. 头周外链渠道 + 内页数量
6. 模型名能不能做站 → 四道否决 + 三个正向信号

结论已拆进三份文档：本文件、`模型词判断.md`、`新词站头一周.md`。

**它自己会错，必须让它给实证。** 第一轮说词根表「我每天在查」，第二轮承认是覆盖面不是在用；
第三轮说 `claude watermark remover`「窗口还开着」，第四轮查完盘面改成「不做」。
每次追问「说你自己实际在做的」，才拿得到真实数据。
