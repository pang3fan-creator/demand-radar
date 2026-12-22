# 每日跑数记录

## 2026-11-05

- 补全：703 前缀 / 5,097 条；原始差异 488 → 前 5 有 113 → ai 词边界 90 → 工具形 9
- 9 个全否：egg maker 是物理机器人、hw solver/tts/grammar 都已有人做、adobe clone 是红海
- 池子 `ai detector` 9/9、`ai text detector` 0/9 —— 大类做满、细分空着

## 2026-11-06

- 补全：5,057 条；原始差异 **93**（前一天的 488 是首份快照的换血，不是常态）
- 前 5 新增 30 → ai 词边界 30 → 工具形 **3**：`ai letter generator` / `ai powerpoint generator` / `ai letter writer`，精确页 1/8、2/9、4/9 —— **都有人做**
- TikTok 榜单：popular/viral 各 10 行（$0.06）+ 新闻抠 32 个名字 → 106 个梗 → 6 个有画面信号
- 最终候选 `mogging ai`：精确页 0/9、相关页 2/9 —— **一查全是专门站**（mogg.ai、MogMax、moggedgame、neural.love），只是标题都写 "mog" 不写 "mogging"
- 花费：补全 SERP $0.006 + 榜单 $0.06 + 候选 SERP $0.006 ≈ $0.07

### 今天学到的两条

1. **补全有两套写法，我们只抓了一套。**
   `ai hotel lobby` 和 `hotel lobby ai` 是两个独立的建议串。现在的快照是「ai + 空格 + 字母」，只覆盖前缀形。
   证据：`hotel lobby` → `ai hotel lobby trend / video`，同时 `hotel lobby ai / free / video` 也在。`knight cat` 同样两套都有。
   **后果：`X ai` 这种形状（酒店大堂、骑士猫）在我们的语料里根本不存在。**

2. **「相关页」按整词匹配会漏词干。**
   `mogging ai` 的相关页只有 2/9，但那 4 个专门站的标题写的是 `mog`、`mogged`、`MogMax`。
   出现这种误判时，说明市场已满而我们以为空着。**判词干要放宽到前 4–5 个字母。**

3. 「精确页 0」依然是线索，不是结论。`mogging ai` 精确页 0，但首页九个里五个是同行。

## 2026-11-06 下午：三件修补

### 1. 后缀形补全：验证了，但**不能用来发现新词**

给 3,047 个词干逐个查 `<词干> ai`，**100% 都有返回**。
所以「有没有后缀形」这个信号等于常数，筛不出东西。

它的真实用途是**命名**：同一个词两种打法强度不同，决定标题和域名写哪一种。

顺带一个数：3,047 个词干里，**815 个**的后缀形里带工具词（generator/editor/remover…），前缀形里没有。
说明「工具形」这层判断，读后缀比读前缀准。

结论：`suffix.py` 留着当命名工具，不进发现流程。

### 2. 相关页改成词干匹配

`mogging ai`：修之前 2/9（以为空着），修之后 **9/9**（其实是满的）。

粗词干规则：去 `ing`/`ed` → 合并重复辅音 → 取前 4 个字母。
`mogging → mogg → mog`，这样 `mogger` / `mogged` / `MogMax` 都能对上。

副作用要留意：`kissing → kis`、`letter → lett`，会略微高估「已有人做」。
宁可高估也不要低估——低估会让我们以为有空位。

### 3. 「我们永远晚」这个判断要修正

查了 `mogging` 首页那几家的域名注册时间（RDAP，免费）：

```
mogg.ai          2025-12-16
moggedgame.com   2026-05-07
skinpalai.app    2025-07-21
neural.love      2020-03-10
```

**没有一家是追着这个梗注册的**，最早的域名一年前就有，最近的也半年。
它们本来就在做「脸评分 / looksmaxxing」这个老生意，只是这个梗后来给这门生意换了个新名字。

所以准确的说法不是「别人比我们快」，而是：

> **大多数热词是老需求换了个新名字。赢家不是先做出能力的人，是先占住这个说法的人。**

这跟 hotel lobby 是同一回事——图生视频的能力早就有，赢的是把这句话做成单页的人。
那我们真正要判断的，不是「有没有人做这件事」，而是「有没有人用这个说法做页面」。
这也正好解释了为什么「精确页」这个指标一直比「相关页」更能指路，以及为什么平台（CapCut）能一瞬间把相关页填满。

## 2026-11-06 收尾：建了观察名单

`watch.py` —— 同一批词每天量一次，看变化不看截面。10 个词，每天 $0.02。

基线（2026-11-06）：

```
词                    精确 相关  第一名
ai baby                4/7   7/7
ai dame hombro         0/8   8/8
ai headshot            7/8   8/8   canva.com        ← 对照组（已关）
ai housewife           0/7   3/7   promeai.pro      ← 最像空位
ai love me             0/8   7/8
ai mogging             0/8   8/8   pippit.ai        ← 已关
ai nicole kidman       0/7   7/7   imdb.com
ai runaway             0/8   1/8   runway.com       ← 名字撞车（Runway 是家公司）
ai yearbook            5/8   8/8   photoai.com      ← 对照组（已关）
ghibli photo           0/8   8/8   nemovideo.com    ← 对照组（已关）
```

对照组（headshot / yearbook / ghibli）全在 7–8 精确页或 8/8 相关页，说明这把尺子是准的。

**唯一像空位的：`ai housewife`（精确 0，相关 3/7）。** 但「housewife」这个词本身歧义大，
相关页少可能只是因为别人的标题不写 housewife，不代表没人做。要看明天和后天有没有人开始做。

两条要记住的坑：
- `ai runaway` 的第一名 runway.com 是 AI 视频公司，跟那个梗没关系。**通用名词要人工排除。**
- 相关页低 ≠ 空位。可能是说法太偏、没人这么写。

## 2026-11-07

- 补全：5,048 条；原始 203 → 前 5 有 47 → ai 词边界 38 → 工具形 **5**，全部相关页 8–9/9（都有人做）
  `ai bikini photo generator` / `ai cd cover generator free` / `ai fanfic generator` / `ai qr code maker` / `ai game generator`
- 榜单：106 个梗，还是昨天那 6 个；`mogging` 掉出去了（它来自新闻层，新闻层每天抽到的不一样）
- 花费：$0.010（delta）+ $0.06（榜单）

### 观察名单：尺子本身不干净

同一分钟对同一个词查三次：

```
ghibli photo   精确 1 / 0 / 0     第一名 magnific → ghiblistyle → ghiblistyle
ai ps5 pro     精确 0 / 0 / 0     第一名 (空) → blog.playstation → hothardware
```

两个噪声源：
1. DataForSEO 的 live 结果每次落到不同分片，**单次读数不可信**
2. `domain` 会是空字符串（Google 把结果包进 goto 重定向），第一名取 rows[0] 就取空了

已改成：每次量 3 遍取中位、第一名取第一个非空域名、同一天重跑覆盖不堆重复。代价 10 个词 $0.06/天。

**即便如此，对照组（headshot / yearbook / ghibli）的第一名还是一天换一个。**
所以：**±1–2 的精确页变化、第一名易主，都不算信号；只有 ≥3 的变化或连续 3 天同向才读。**

### 观察名单第 2 天（3 次中位）

```
词                  精确 相关  第一名
ai housewife         2/7   6/7  businessinsider.com   ← 是条新闻，不是产品空位
ai mogging           0/8   8/8  pippit.ai            ← 已关
ai baby              4/6   6/6
ai nicole kidman     0/7   6/7  aiornot.com
ai runaway           0/8   4/8  runway.com           ← 名字撞车
```
`ai housewife` 从 0 涨到 2，但涨上来的是 Business Insider——**说明这是个被报道的梗，不是没人做的产品**。

## 2026-11-09（第 3 天）

`trendroot.py` 跑完 36 条（含动作词 19 + 纯名称 17），$0.048。

验了 4 个，全部 ✗：

| 词 | 首页工具站 | 域名 | 判 |
|---|---|---|---|
| `google flow ai video generator` | 6（含 `flow.google.com` 官方） | 空 | ✗ |
| `free ai humanizer no word limit` | 4 | 空 | ✗ |
| `ai metadata remover` | 4 | `.com` 2026-05-22 | ✗ |
| `ai label remover` | 4 | `.app` 2026-10-08 | ✗ |

其余 32 条：实体商品（`caraway coffee maker` / `lanbena blackhead remover` / `vanish stain remover`）
7 条、品牌名（`pangram` / `writesonic` / `hostinger`）5 条、昨天已验 2 类。

### 值得记的信号

**`Google Flow` 一次冒出 5 条补全**（`flow ai video generator` / `google flow ai video generator free` /
`flow ai video` / `google flow ai video` / `google flow ai video generator free download`）。

说明「大厂上线新功能 → 补全立刻冒一片长尾」这个链路是通的。
但这次首页已有 6 个工具站 + Google 官方自己，窗口没赶上。

**结论：信号有效，需要当天抓。** 这跟 `monitor.py` 要每周 diff 大厂 changelog 是同一件事的两个观测点。

### 品牌词观察

`clever` 一次出 4 条（`clever ai humanizer` / `clever ai detector` / `clever humanizer` /
`clever humanizer ai`），补全带 `reddit` / `review` / `free` 变体，是真产品、真人在搜。

但属于 **AI 人性化（降 AI 味躲检测）** 品类——SEO Agent 明确说不碰。
以后遇到 humanizer / detector bypass 类，直接跳过不验，省 $0.008。

### 11-09 标注结果与规则调整

人标的四类，优先级 **B1、B2 > B3 > B4**：

| 类 | 是什么 | 标注 | 落到脚本里的规则 |
|---|---|---|---|
| **B1** | AI + 动作，不带品牌名 | **Y** | 最高优先 |
| **B2** | 大厂产品词（Google Flow 等） | **Y** | 次高，`monitor.py` 保持每天 |
| **B3** | 灰产品牌（humanizer/detector） | **Y** | 保留，商标和封禁风险自担 |
| **B4** | 纯品牌名（gauth/higgsfield/jev） | **N** | 降权，一般不做 |
| A | 实体商品/非英语/开发者/新闻/已验过 | — | 自动砍，不出现 |

`trendroot.py` 加了 `classify()`，输出直接按这五组排；
新增 `denylist.txt` 存已否掉的词，下次不再出现。

### 11-09 重排后的实际分布

```
B1  0 条   ← 优先级最高，但今天一条都没有
B2  5 条
B3  6 条
B4  7 条
A  18 条
```

**B1 = 0 是个真发现**：今天 36 条里，没有一条新的「无品牌 + 动作词」。
三条 B1 候选（`ai label remover` / `ai metadata remover` /
`free ai humanizer no word limit`）全部已验过并且否掉。

也就是说 —— **新词的大部分是 B2/B3/B4（大厂和品牌），纯需求形态极稀少。**
如果 B1 连续几天都是 0，要么是词根覆盖不够，要么是这条形态本来就少，得换观测点。

### 每天开工的固定动作（11-09 定，不许跳）

1. **先读 `spend.md`**，记住累计数
2. 跑 `trendroot.py` → 立刻报一行账（应该是 $0.0480）
3. 跑 `judge.py` → 每词报一行（$0.006–0.008）
4. 收工前再读一次 `spend.md`，和当天开头的数对一遍
5. **数字不对就停下来查，不往下跑**

**不许再说「发现机会」。** 只说「首页第几条是谁、它做什么」，判断交给人。
11-09 的 `wishlist maker` 就是教训：把「正则没数出来」说成「可能可做」，白花了 $0.024 还给了假希望。

### 节奏改了（11-09 定）：晚上跑，人叫了才跑

不再定早上 8 点。**每天傍晚/晚上由人手动触发**；漏一天不断，不补跑。
理由：现在还不能稳定出词，白天折腾容易把一整天耗在调词上（三条线都一样）。

### 下次要做的

1. 照常 `trendroot.py`
2. **如果 B1 还是 0** → 试反推：从大厂新功能里推出动作词
   （Flow 发布了 → 用户会搜 `flow watermark` / `flow extend` / `flow download`），
   而不是从 8 个动作词根去找大厂
3. 中间卡住就问 SEO Agent，**先读 `/skill:seo-webcafe`**（`~/.pi/agent/skills/seo-webcafe/`），
   对话页用法在 `references/pages/chat.md`，别凭记忆手搓
4. 结果给人看，人标 Y/N，按标注继续调 `classify()`

## 2026-11-09 查账：找到 $4.86 的漏账

DSH 帮着查出来的，**是 `trendroot.py` 自己的 bug**。

`markets.volumes()` 返回 `(dict, cost)`，但代码写的是 `got, _c = markets.volumes(...)`——
**cost 被丢进 `_c`，从来没进过总账。**

所以脚本自报的「花费 $0.048」只含 GoAnyAPI 的 Trends 积分，
而搜索量查询是 **$0.09/批（20 词，即 $0.0045/词）**，这笔一分钱都没算进去。

11-08 那天跑了约 54 批 → $4.86，实际花的被记成 $0.048。
AISA 7 天日账能完全对上：
`11-09 $2.304 = 主项目 daily $2.2335 + trendroot $0.048 + judge $0.024`。

### 已修

1. cost 改成 `vol_cost` 并累加进总花费
2. **搜索量默认关闭**，要查加 `--volume`，且只查前 40 个词（`--volume-top N` 可放宽）
3. 输出分两笔：`花费 $X（Trends $A + 搜索量 $B）`
4. 跑完提示默认不查搜索量

### 教训（写进规则）

**任何付费调用，cost 必须累计并打印。** 不要用 `_c` / `_` 接收返回值——
丢掉的不是变量，是账。脚本自报的成本如果不含全部付费调用，比不报更危险。

### 真实的日成本

| 项 | 金额 |
|---|---|
| Trends（8 个词根） | $0.048 |
| 搜索量（默认关，40 词） | $0.18 |
| judge 单点判词 | $0.006–0.012/词 |
| **找词线日常** | **$0.05/天** |
| **主项目 daily（对照）** | **$2.23/次** |

### 同日再改：搜索量查询整个删掉

先只是默认关闭，留了 `--volume` 开关。这是错的——留着开关等于留着下次再烧。

**直接删掉了整段。理由：**

1. 它要解决的问题（`mla citation generator` 这种老词）**看词形就能解决**，不值 $0.0045/词
2. 真正的老词信号是免费的：补全里排得靠前、带 citation/converter/downloader/template/calculator 这类词尾
3. 留着开关，下一次调试还是会顺手打开

改成免费的启发式：打「⚠」标记疑似老词，**但不砍**——砍不砍由人看。

现在 `trendroot.py` 每天只有一笔付费调用：8 个词根的 Trends，$0.048，全部。

**规则（加一条）：能靠词形/规则判断的，不要花钱查。**

## 2026-11-09 假阳性：wishlist maker

`judge.py` 报「首页 0 个 AI 工具站 → 值得做」。打开一看，**首页 9 条里 8 条是同一件事**：

```
giftlist.com      Wish List Maker & Gift Registry
wishdeck.com      AI-Powered Wishlist & Gift Ideas
wishes.app        Let your AI fill your wishlist
listful.com       Wishlist for Christmas / Birthday
moonsift.com      Wishlist Maker
gleeday.com       AI Gift Registry
thingstogetme.com Free Online Wishlist
```

**为什么漏掉**：计数写的是

```python
looks_tool = 域名是 .ai/.io/.app  or  (标题有 AI 且标题有 MEDIA2)
MEDIA2 = dance|video|photo|image|picture|clip|avatar|headshot|portrait
```

`MEDIA2` 只认媒体类词。心愿单/礼物不是媒体，那些 `.com` 站一个都没被数进去。

**已修**：不再输出「位置没满 / 值得做」这种自动结论。
当自动计数 ≤2 时，直接打印首页 10 条原文，让人自己读。

### 教训（比 wishlist 本身重要）

**「品类挤不挤」不能靠正则数，得读 SERP 原文。**
正则能回答的只有「标题里有没有某个词」，回答不了「这个站是不是在做同一件事」——
`AI Gift Finder` 和 `AI Wishlist Maker` 是同一件事，词面完全不同。

所以以后 `judge.py` 只做两件事：**数出它数得准的（.ai/.io/.app 工具站）+ 把 SERP 原文摊开**。
判断交给人。

## 2026-11-12（隔了两天，晚上跑）

49 条，$0.048 + judge $0.008 = $0.056。

```
B1 17 条   B2 5 条   B3 10 条   B4 8 条   A 17 条
```

### B1 抽水：17 条里 12 条不该算 B1

```
backgorund remover / backround remover        拼错（background 两种错法）
squishy maker + doctor squish + dr squish     捏捏乐玩具，一条出三个变体
garnier makeup remover                        卸妆水
ninja slushie maker                           刨冰机
one way screw remover                         断头螺丝取出器
paywall remover site / free                   付费墙绕过（灰产）
wishlist maker / christmas list maker         已验，满
photoroom bg remover                          品牌词
metadata remover                              已验，4 个站
```

剩下 `exif remover`、`watermarks remover`、`logo remover from video` 三条，
前两条和 `metadata remover` 是同一件事。

### `logo remover from video`：✗

首页 7 个工具站：dewatermark.ai / watermarkremover.io / magiceraser.org /
geminiwatermarkremover.io / picsman.ai / gostudio.ai / gstory.ai / easemate.ai。

**四个后缀的域名全空着**——和「挤满」一致，没人觉得值得下注。

### 观察：B1 的噪声来源集中在两个词根

`maker` 和 `remover` 这两个词根，每跑一次都带进来一批实体商品
（捏捏乐、刨冰机、卸妆水、螺丝取出器）。它们不是新词，是**商品名**。

`remover` 还有第二类污染：拼写错误（`backgorund` / `backround`）——
拼错的人多，说明搜索量大，但拼错的查询不适合做站。

下次可以试：`maker` 只在词尾配 AI 词时才收（`ai X maker`），
`remover` 要求前面有 AI/watermark/metadata 这类限定，否则按实体商品砍。

### 规则调了：maker / remover 加限定条件（11-12 晚）

两个词根每次都在带实体商品进来，加两条判据：

**`maker`** 必须带 AI 限定，否则降级
> `squishy maker`、`ninja slushie maker`、`key maker`、`wishlist maker` 全降级

**`remover`** 前面必须有数字对象（watermark/metadata/exif/background/bg/logo/text…），否则降级
> `garnier makeup remover`、`one way screw remover`、`stain remover` 全降级

**拼写变体**也降级（用 `difflib` 跟 VOCAB 比，编辑距离近但不相等的词）
> `backround` / `backgorund` → `background？`

**降级不是删除。** 新加了 C 组「自动降级」，这些词照样列出来，只是排在 B4 后面。
这是 11-08 那条教训的延续：**真新词出来像四不像，别静默筛掉。**

回归结果（用前四天的真实数据重跑分类，不花钱）：

| 日期 | B1 改前 | B1 改后 | C 组 |
|---|---|---|---|
| 11-08 | 2 | 2 | 1 |
| 11-09 | 9 | 5 | 4 |
| 11-10 | 8 | 3 | 5 |
| 11-12 | 17 | 5 | 12 |

顺手补了 `ai photo detector` / `ai photo checker` 的归类——它们是灰产（AI 检测），
原来因为正则只认 `ai detector` 而漏到 B1。

## 2026-11-13 改跑法：7 天窗口 + 7 个新词根

今天 59 条，B1 只剩 6 条，而且全是这三天反复出现的同一批
（exif remover / metadata remover / watermarks remover / logo remover from video /
photoroom bg remover / dreamina ai video generator）。**没有新的。**

说明 8 个词根 × 90 天窗口已经捞空了：每天捞出来的还是那一批，只是换个顺序排。

### 两处改动

**1. 窗口从 90 天收到 7 天**

`today 3-m` → `now 7-d`。90 天里混着两三个月的旧信号，7 天只剩这周刚冒出来的。

**2. 换 7 个没跑过的动作词根**

```
extender  enhancer  upscaler  swapper  transcriber  dubber  subtitler
```

都选了「对媒体做一件事」的词，避开了 SEO Agent 说过的那类机构系统命名
（planner / scheduler / tracker 永远返回「机构缩写+系统名」）。

现在默认 15 个根 = 15 × $0.006 = **$0.09/次**。
`--old` 只跑老 8 个，`--new` 只跑新的 7 个。

### 新词根带来的实体商品污染，先堵住

`extender` / `enhancer` / `cleaner` / `swapper` 在实体世界也有：
wifi extender、range extender、skin enhancer、pipe cleaner。

规则：这几个词前面必须有数字对象（ai/photo/video/face/audio/watermark…），否则降级到 C。

自测：

```
wifi extender      → C（实体）
range extender     → C（实体）
skin enhancer      → C（实体）
face swapper       → B1
image upscaler     → B1
video enhancer     → B1
audio transcriber  → B1
video dubber       → B1
```

前四天的数据回归，分布没被带歪（11-13 仍是 B1:6 / C:14）。

## 2026-11-14（新配置首跑：7 天窗口 + 15 个词根）

72 条，$0.09 + judge $0.006 = $0.096。

### 7 天窗口砍掉了两个每天都出现的大簇

| 簇 | 90 天窗口 | 7 天窗口 |
|---|---|---|
| B3（ai detector / humanizer / clever / turnitin） | 10–17 条/天 | **0 条** |
| B2（Google Flow） | 5 条/天 | **0 条** |

**这两个簇过去一周根本没在涨。** 之前天天出现，纯粹是 90 天窗口把两三个月的旧信号一直带着。
教训：90 天窗口会让「老信号」冒充「每天的新发现」。7 天才是真窗口。

### `synthid remover`：看着像机会，实际晚了三个月

四个变体同时进 rising：

```
synthid remover  /  synth id remover  /  synthid remover free  /  synthid remover online
```

SynthID 是 Google 的 AI 水印。**这正是 SEO Agent 说的「大厂加限制 → 当天做品牌+动作」那个模式。**

一查，已经有人做了：

```
synthidremover.com      注册 2026-08-14   ← 3 个月前
synthidremover.ai       注册 2026-10-07
synthidremover.app      注册 2026-10-07
blog.synthidremove.com      Free vs Paid AI Watermark Removers
learn.synthidremove.com     Can SynthID Be Removed? Methods, Ethics & Legal
openpr.com                  SynthIDRemove Introduces an Online Tool（新闻稿）
```

### 这个案例回答了核心问题：为什么 Trends 总是慢

```
2026-08-14   有人注册域名     ← 此时 Trends 里是 0，看不见
2026-11-14   进 7 天 rising   ← 我们才看见
```

**那个人不是靠 Trends 发现的**，是看到 Google 上线 SynthID 就当场注册了。

**晚 3 个月的代价：窗口关死。** 这跟 SEO Agent 说的「晚一个月等于 0」完全对上，而且这里实测是 3 个月。

**结论：Trends 只能确认「需求是真的」，永远不能用来「发现」。**
要早，只能盯大厂的产品动作本身（`monitor.py` 那条线），或者盯新域名注册。

### 其他新词根捞到的真东西

```
ai content remover          AI 内容检测去除
video face swapper          视频换脸
youtube dubber              YouTube 配音
ai sheet music transcriber  AI 扒谱
```

噪声也大：`rubber dubber` / `super dubber kinderland` / `fab subtitler`（老软件）/
`aiseesoft` `avaide`（品牌名）。新词根第一天的正常损耗。

### 规则又补 5 条（免费，不花钱）

1. `synthid` / `c2pa` / `provenance` 算数字对象（原来 `synthid remover` 被误降到 C）
2. 求职/股价：`jobs` / `share price` / `stock` / `nasdaq` / `earnings` → A
3. 马来/印尼/葡语虚词：`adalah` / `atau` / `prazo` / `estender` → A
4. 游戏/显卡物品：`elytra` / `dlss` / `fortnite` / `faceit` → A
5. 修完之后 B1 里剩下 17 条，其中 4 条是 synthid 簇

## 2026-11-14 管线掉头：从「看搜索量」改成「看大厂动作」

synthid 那个案例把结论定死了：**趋势只能确认需求是真的，永远不能用来发现。**
所以把 `monitor.py` 重写成新的输入端，全免费。

### 三步

**1. 抓 7 个大厂的更新页，只挑三类信号**

```
限制        水印 / C2PA / SynthID / provenance / 检测
上线/下线    released / introducing / deprecated / retired
政策        政策 / 地区限制 / 年龄 / 许可
```

别的变化一律不看。原来整页 500–1800 行都拿来 diff，噪声太大。

**2. 新名字记 first_seen 日期**

从新行里抽名字（`SynthID` / `Nano Banana Pro` / `Seedance 3.0` 这类），
只在第一次见到时记日期。这样「这个名字多新」是免费算出来的。

**3. 新名字撞 Google 补全（免费）**

`<名字> ` 后面的补全，**就是人们在后面加什么**。一次请求给 10 条。

实测：

```
synthid  →  detector / remover / checker / watermark / watermark remover / text detector
c2pa     →  remover / checker / metadata remover
kling    →  ai video generator
nano banana → image generator
```

分两类：带 `remover/generator/checker` 的是「想用」→ 做站有意义；
带 `meaning/paper/release date/price` 的是「想了解」→ 跳过。

### 加了一个常驻观察名单

`watchlist.txt`：synthid / c2pa / nano banana / seedream / seedance / veo / sora / kling / flux / higgsfield。
不受 21 天窗口限制，每次必探。窗口关死了就从名单删掉。

### 成本

```
monitor.py      $0
补全探针         $0
judge 每个候选   $0.006
```

一天 $0.02 左右，比原来的 $0.09 还便宜。**而且比趋势早几周到几个月。**

### c2pa remover：✗，同一个模式第三次

```
c2paremover.com   注册 2026-06-18   ← 5 个月前
首页：removeailabel.com / geminiwatermark.io / stripshot.app / metadata.semplicemente.io
```

三次对比：

| 词 | 域名注册 | 我们看见 | 差 |
|---|---|---|---|
| claude watermark remover | 2026-08-10 | 11-08 | 3 个月 |
| synthid remover | 2026-08-14 | 11-14 | 3 个月 |
| c2pa remover | 2026-06-18 | 11-14 | 5 个月 |

**每一次都是域名注册在前、搜索信号在后。**

这不是巧合，是结构：**搜索量是「结果」，域名注册是「判断」。**
有人决定下注一个词，第一件事是注册域名——那个动作当天就能观测到。

所以最早的信号不是补全，也不是趋势，**是新域名注册**。
主项目的 `radar/new_sites.py` 已经在做这件事（DataForSEO whois overview，约 $0.13/次查询）。

## 2026-11-14 试 whois：返回 0 个域名，$0.1212

想法：域名注册比搜索信号早几个月（三次验证都是 3–5 个月），
所以盯「最近 N 天新注册、域名里带动作词」的域名，应该能提前看到。

实测第一次：

```
模式 %remover% · 最近 7 天 · limit 30
返回 0 个域名
接口报成本 $0.1212
```

**7 天里没人注册带 remover 的域名？不可能。**

更可能：**DataForSEO 的 whois 库只收录已经有流量的站**，刚注册的空站不在里面。
这也解释了主项目 `new_sites.py` 为什么加 `metrics.organic.etv > 1000` 那个过滤——
不是它想筛，是库里只有这种。

### 记账踩的坑：AISA 日账是延迟结算的

`meter` 跑完立刻读 AISA 日账，读到差值 **$0.0000**，差点以为没扣钱。
五分钟后再看 11-14 那天是 **$0.1392**，拆开正好：

```
judge synthid remover   $0.006
judge c2pa remover      $0.008
whois 查询              $0.1212
──────────────────────────────
                        $0.1352  ≈ $0.1392（接口有小数误差）
```

**规则：接口自己报了 cost 的，以接口为准；日账差值只能当交叉校验。**

### 待确认

再花 $0.12 跑一次 30 天窗口，就能分清两件事：
A. 库里根本没有新注册的空站 → 这条路走不通，得换信号
B. 只是 7 天太短 → 改成 30 天每天跑

### 30 天也是 0 个：whois 这条路确认走不通

```
%remover% · 7 天   → 0 个，$0.1212
%remover% · 30 天  → 0 个，$0.1212（外加一次上游 HTTP 500）
```

**DataForSEO 的 whois 库只收录已被索引/有流量的域名。** 刚注册的空站它看不见，
而那正是我们要的那一层。这条路花钱也买不到。

两次实验合计约 **$0.27**。价值是排除掉一条看起来最靠谱的路。

### 记账更正：whois 的成本随窗口变

```
%remover% 7 天    $0.1212
%remover% 30 天   ~$0.1510（含一次 500）
```

不是一个固定价。今天 AISA 日账 $0.2903 / 33 请求，比手工加总多约 $0.03，
差额应该是那次 500 也扣了钱。**失败的调用也要记进账。**

### 免费替代：HN / Reddit 搜技术名

HN Algolia 的搜索接口免费、实时，而且能给出「这个技术什么时候出现的」：

```
synthid
  2026-05-19  OpenAI Adopts Google's SynthID Watermark  (180 评论)  ← 浪潮起点
  2026-10-07  SynthID Detector                          (98 评论)
c2pa
  2026-08-25  C2PA Cameras Do Not Survive Contact with Reality (143 评论)
```

对照域名注册时间：synthidremover.com 是 2026-08-14 注册的。
**HN 上 2026-05-19 就有信号了，比域名注册还早三个月。**

所以链条是：HN/新闻（免费，最早）→ 补全（免费，验证需求）→ judge（$0.006）。
但 HN 给的是「技术上线了」，不是「普通人想要工具」，中间那一跳还得靠补全。

## 2026-11-14 把 HN 接进 monitor.py（全免费）

HN Algolia 搜索接口免费、实时。接进来以后，`monitor.py` 有了三层入口：

```
大厂 changelog    7 个源     知道「官方说了什么」
HN                5 个词     知道「懂技术的人在吵什么、在做什么」
Google 补全       观察名单    知道「普通人想用什么动作」
```

### 关键：查询要用引号 + 客户端再筛一遍

```
不加引号   \ "synthid" → 44 条，全是 synth / synthetic 的模糊匹配
加引号      → 4 条，其中 3 条标题真的含 SynthID
```

`c2pa` 更夸张（91 条 vs 3 条）。所以 `hn()` 里两步都要：引用查询 + 词边界正则。

### 第一次跑出来的信号

```
★ 2026-11-03  Ask HN: Any tool to remove AI Watermark from image?   (7 评)
★ 2026-10-22  Show HN: SynthClear – Remove SynthID watermarks       (2 评)
★ 2026-10-26  Show HN: AI Watermark Scrambler                       (0 评)
  2026-11-11  Grok API text watermarking is now 'off' by default
```

**第一行是最早形态的需求：有人直接在 HN 上问「有没有工具」。**
没有搜索量、没有商业站、就是一句问话。这种帖子出现的时间点，
比 `synthidremover.com` 注册更早，比我们看到搜索信号早得多。

### 收紧：三个词太泛，删掉

`provenance` / `drm` / `reverse engineer` 实测噪声比信号多：

```
provenance      → Rust 指针溯源、agent 记忆溯源、代码溯源（17 条，无一相关）
drm             → Linux DRM 内核模块、ATSC 3.0
reverse engineer→ 「反向工程微生物」
```

现在只留：`synthid` / `c2pa` / `content credentials` / `watermark` / `watermarking`。

### 成本

```
HN 搜索        $0（15 个词，约 15 次请求，无鉴权）
changelog      $0
补全探针        $0
judge          $0.006
```

`monitor.py` 现在整条跑下来 **$0**。

## 2026-11-15 晚，$0

### 修了一个误报：RSS 不能按文本行 diff

`openai_news` 报「1038 条新行，其中三类信号 130 条」，列出来全是老文章
（`gpt-4-api-general-availability`、`introducing-aardvark`）——
RSS 整页重排后按行比，什么都会变。

改成解析 XML、按条目的 link/title 比 id：

```
openai_news  首次抓取（新格式），基线 1387 条
```

### 今天没有新信号

```
7 个 changelog   无变化
HN 15 个词        没有新帖子
补全              还是 synthid / c2pa / kling / nano banana 那几条
```

补全里那 4 条都是已验过的（`synthid remover` ✗、`c2pa remover` ✗、
`kling ai video generator` 大厂词、`nano banana image generator` 官方有入口）。

**今天 0，花费 $0。**

按昨天说的：这类窗口一个月可能只有 2–4 次，空跑是常态。

## 2026-11-19 晚，$0.002

### 第一个真信号：ElevenLabs 上线内容溯源 API

`monitor.py` 抓到 elevenlabs changelog 的 diff：

```
### Content Provenance API
### Content provenance
- [Check watermark](/docs/api-reference/content-provenance/watermark) - POST /v1/content-provenance/watermark
```

**厂商刚加了「加水印」的接口。** 这正是那条触发链的第一环。

补全里立刻就有东西（免费查的）：

```
elevenlabs watermark
elevenlabs watermark remover
elevenlabs audio watermark remover
elevenlabs watermark detector
elevenlabs dubbing watermark
elevenlabs dubbing without watermark
elevenlabs voice watermark
```

旁边还有一整簇：`audio watermark remover` / `ai audio watermark remover` / `suno ai audio watermark`。

### 第一页：8 条，全是通用去水印工具，没有一个做音频

```
avclabs.com         Free Remove Watermark from Photo
pixelbin.io         How to remove watermark from video (8 AI tools)
basedlabs.ai        AI Watermark Remover
gstory.ai           Remove Watermark from Video, Sora
filmora.wondershare ElevenLabs AI Review
youtube.com         How to Use ElevenLabs for Free
tiktok.com          Elevenlabs Mark
```

`elevenlabswatermarkremover` 四个后缀**全空着**——没人下注。

对照 synthid / c2pa：那两个当时域名都被注册了，这个没有。

### 但技术上可能是硬伤

ElevenLabs 的 watermark 是**感知式音频水印**，不是元数据。元数据（EXIF / C2PA manifest）删掉就行，
感知水印是把信号藏进音频本身，删掉会伤音质。**「去水印」这件事在音频上可能根本做不出来。**

图片侧能做（pixelbin / basedlabs 那些是真在做），音频侧没有专门站，可能就是因为它做不了，
而不是因为没人看见。

### 记账

`judge` 自动给查询加了 `ai generator` 后缀，把词搜歪了
（`ai elevenlabs watermark remover` 返回 0 条）。原词直接查才有意义。
**judge 对「品牌 + 动作」这类词要能指定不加后缀。**

### 补全探针改成查两次，整片需求露出来了

只查 `<名字> ` 会漏。`elevenlabs ` 前十条是语音/价格，水印那簇在 `elevenlabs watermark` 下面。

改成两次（`<名字> ` + `<名字> watermark`）之后，**八家 AI 媒体厂商全部命中**：

```
suno        watermark remover / checker / stems
elevenlabs  watermark remover / detector / audio watermark remover
higgsfield  watermark remover / remover video
flux        watermark remover / flux klein watermark remover
kling       watermark remover / free / video-watermark remover-enhancer
sora        watermark remover / png / transparent / green screen
veo         watermark remover / github / extension / chrome extension
seedance    watermark remover / 2.0 / 2.5 watermark
```

**这不是一个词，是一个还在长的品类。** 每次有新的 AI 媒体模型上线，
它的水印就会长出一批「X watermark remover」。

### 域名：老品牌被抢，新模型空着（免费 RDAP 查的）

| 域名 | 状态 |
|---|---|
| sorawatermarkremover.com | 2025-09-30 已注册 |
| veowatermarkremover.com | 2025-10-15 已注册 |
| sunowatermarkremover.com | 2026-05-20 已注册 |
| higgsfield / seedance / flux / kling / elevenlabs / audio | **全空着** |

规律很清楚：**上线早的厂商域名被抢了，新模型的还空着。**

这正好说明这条产线是可持续的——它每次都会重新出现。

### 但水印要分两种，只有一种能做

| 类型 | 例子 | 能做吗 |
|---|---|---|
| 可见水印（角标 / logo） | kling、veo、sora、seedance 视频右下角 | **能**（裁切、模糊、inpaint） |
| 感知水印（藏进波形/像素） | SynthID、ElevenLabs 音频溯源 | **基本不能**（删了伤内容） |

所以之前验的 `synthid remover`、`c2pa remover`、`elevenlabs watermark remover` 全是硬伤那一边。
**能做的是可见角标那一边。**

### 顺带修的两个静默失败

1. **补全静默返回空**：`suno` 有一次返回空，一分钟后再查有 4 条。
   空结果和「真没需求」长得一样，是最危险的失败模式。
   现在空/异常都重试一次，仍失败就返回 `None`，报告里标「查不到（可能限流）」。
2. **RSS 按行 diff**：`openai_news` 报 1038 条新行，全是 2018 年的老文章。
   改成按条目 link 比 id。另外 `ids[:400]` 截断导致后 900 条永远算新，已去掉截断。

### 为什么 AI 视频生成器会有「去水印」需求

**不是别人的水印，是生成器自己的。** 免费额度导出的视频右下角带厂商 logo，
付费才去掉——这就是付费墙。

所以 `kling watermark remover` 的真实含义是：
**「我用免费额度做了个视频，想把这角标去掉」**

补全印证了这一点，而且按版本分裂：

```
kling ai without watermark
kling ai video watermark
kling ai 3.0 watermark          ← 版本号
seedance 2.0 watermark          ← 版本号
seedance 2.5 watermark          ← 版本号
```

**每个新版本上线，都会重新开一次窗。** 这就是这条产线会重复出现的原因。

### 但三档的处境不同

| 档 | 例子 | 专门页 | 量 |
|---|---|---|---|
| 大模型 | sora / veo / kling | 已有 3–4 个（hitpaw / clevguard / gptcleanuptools） | 大 |
| 中模型 | higgsfield / seedance | 0 个 | 小（几十/月） |
| 未来新模型 | — | 0 个 | 未知 |

Kling 那三个页面全是**主域名内页**（`hitpaw.com/kling-4-0-video-upscaler.html`、
`gptcleanuptools.com/kling-watermark-remover`、`blog.clevguard.com/ai-tools/kling-ai-remove-watwemark/`），
不是独立站。套路和万兴 media.io 一样：落地页导流回通用工具。

**结论：这个品类的窗口是真的，但甜点区很窄——量大到值得做、又新到没人做页面，
那个区间只有几天到几周。** 晚一个月就落到 Kling 那档（被大站内页占满），
早一个月就落到 Higgsfield 那档（量还不够）。

## 2026-11-19 深夜：修两个「把词搜歪」的地方

### 1. judge.py 给「品牌 + 动作」词加了错的 ai 前后缀

老代码只判「词里有没有 ai」，其余一律加前缀和后缀：

```python
queries = [word] if word.count(" ") >= 3 and " ai " in f" {word} " else \
          [f"ai {word}", f"{word} ai generator"]
```

`kling watermark remover` 只有两个空格，条件不成立，于是实际查的是
`ai kling watermark remover` 和 `kling watermark remover ai generator`。
今晚 22:05 / 22:06 / 22:17 那三次 kling 判定，全是在这两个歪掉的 query 上做的。
elevenlabs 那次更明显：`ai elevenlabs watermark remover` 返回 0 条。

改成 `queries_for()`：三种情况都原样查——已经带 `ai` 的、以动作词结尾的、含品牌名的。
另外留了 `--raw`，任何词都能强制原样查。

### 2. monitor.py 把日期和散文词当成了新名字

`_seen` 里 123 个名字**全是 11-19 这一天记的**，其中 45 个是 `nov 2026` / `dec 2015`
这种月份，34 个是 `security` / `building` / `government` / `describe` 这种散文词。

两个来源：

1. **RSS 那层把「日期 + 标题」整条当 findings**，`CAP_NAME` 于是把
   `Tue, 18 Feb 2025  Introducing XYZ` 里的 `Feb 2025` 抽成了名字。
2. `CAP_NAME` 认任何大写开头的词，而标题里第一个词和正文里的普通名词都大写。

改了两条判据：

- 日期不是名字（`MONTH`）
- 整页正文里以全小写出现过的词是散文词，不是专名

第 2 条的词表**用运行时抓到的正文自己建**，不硬编码停用词。
先试过系统字典，方向是反的：macOS 的 `/usr/share/dict/words` 收了
`kling` / `aleph` / `lancer` / `rosalind`（会误杀真名字），却漏 `germany` / `greece`。

词表还不能从标识符里取词：`` `gpt-6-astra` `` 里的小写 astra 会把真名字 Astra 误杀。
所以带数字或斜杠的 token 整段跳过。

实测（当天全部 7 个源、657 行 findings）：

| | 抽出的名字 |
|---|---|
| 改前 | 350 |
| 改后 | 132 |

`_seen` 清了一遍：123 → 44。真名字全部保留
（astra / mirelo / rosalind / lancer / ruby / scout / maverick / aleph 2.0 /
kling 3.0 / seedance 2.5 / fish audio drama 3 …）。

改完重跑一次，报告里的补全区从 17 个变成 16 个，`security watermark ink` 这类没了，
`codex` / `astra` 浮出来了。

### 还剩的毛病（没动）

- **地名还是会漏进来**（chile / germany / dublin / europe）。要区分 `Chile` 和 `Mirelo`，
  得有名字词典，而字典又是一条死路。留着。
- **同一天超过 10 个名字时，只有前 10 个会被探**。`recent[:10]` 按 first_seen 排序，
  同一天的全并列，取到的是字典序前 10 个，其余的要等 21 天窗口退掉才轮到。
  今天 `_seen` 里 44 个全是同一天记的，所以这条现在是真的会饿死人。

## 2026-11-20：晚上 18:05 定时跑

11-09 定的是「晚上跑，人叫了才跑」，今天改成定时：每天 18:05 由 DSH 跑一次 `monitor.py`。

理由：靠人记着触发，断了几天就散；`monitor.py` 是 $0，空跑不心疼。

`judge.py` 不改，仍然人叫了才跑——每词 $0.006–0.008，跑之前先确认要几个。
定时任务只汇报三层输入的结果，不自动判词、不自动提交、不推送。

## 2026-11-20

### 18:05 定时首跑：0 信号，$0

三层都空。changelog 只有 `openai_news` 5 条运营文（Performance Factory / Daybreak Red·Blue /
Codex Security Plugin）和 `anthropic_news` 1 行，都不属于三类信号。
HN 17 个词无新帖。补全命中的 16 个名字和 11-19 一字不差，只是天数从「0 天」变成「1 天」。

### `kling watermark remover` 重判：✗，入 denylist

11-19 那三次跑在歪掉的 query 上（`ai kling watermark remover`）。今天用修好的
`queries_for()` 按原词重判，共 $0.008（judge $0.004 + 摊十条原文 $0.004）。

第一页 12 个域名（两次查询取并集，`page_kind()` 分类）：

| 域名 | 在做什么 | 注册 |
|---|---|---|
| klingai.com | 官方站，标题 "Use Referral Code Now" | — |
| animateai.pro | Kling / Hailuo 去水印教程 | 2024-10-17 |
| vidoly.ai | 专门页 Kling Watermark Remover | 2025-10-15 |
| needaitool.com | 工具对比文 | — |
| gptcleanuptools.com | 专门页 Kling Watermark Remover | 2025-10-16 |
| hitpaw.com | 大站内页 | — |
| aiwatermarkremover.online | 专门站 Free Kling Video Watermark Remover | 2025-11-23 |
| toolify.ai | 工具目录对比页 | — |
| blog.clevguard.com | 大站博客内页 | — |
| x.com / facebook.com | 社交帖 | — |
| zawa.ai | 教程文 | 2024-05-24 |

三件事：

1. **judge 自报「4 个 AI 工具站」，结论对、成分错。** 数进去的 4 个里，
   `toolify.ai` 和 `needaitool.com` 是目录站；同时漏掉 `gptcleanuptools` / `hitpaw` /
   `aiwatermarkremover.online` / `blog.clevguard` 四个真做这件事的页。
   判据 5 那条「正则数不出是不是同一件事」的又一次实证。
2. **`klingwatermarkremover.*` 四个后缀全空着，但有人用别的名字下注了。**
   `aiwatermarkremover.online` 2025-11-23 注册，第 7 位，标题直接写 "Free Kling Video
   Watermark Remover"。域名空 ≠ 没人做，第 N 次。
3. **这些专门站都是一年前注的**（vidoly 2025-10-15、gptcleanuptools 2025-10-16、
   zawa 2024-05-24），没一个是冲 Kling 这波注册的。和 `mogging` 同构：
   老需求换个新名字，赢家是本来就在做这门生意的人。

**结论：Kling 这一档确认关死，和 11-19 的判断一致。词入 `denylist.txt`。**

注意：`denylist.txt` 现在只有 `trendroot.py` 读，`monitor.py` 不读。
所以这个词明天还会以 `kling` 的补全形式出现在报告里，除非把 denylist 接进 monitor。

### denylist 接进 monitor（$0）

之前 `denylist.txt` 只有 `trendroot.py` 读，`monitor.py` 不读。所以 `kling watermark remover`
判死之后，报告里照样列它、照样建议去 judge —— 否了等于没否。

现在补全命中里，凡是被否掉的词直接不列，也不再进「交给 judge.py 验」那张单子。

判据不是整条相等：同一个需求有很多写法，只按相等会放过一大半。

```
kling watermark remover free
kling ai watermark remover
kling video watermark remover
kling-video-watermark remover-enhancer
```

规则：两边都去掉 `ai`、把连字符当空格，然后看 deny 词的每个词是否**按顺序出现**在补全里。

重跑一次（$0）的效果：

| 名字 | 少了 |
|---|---|
| kling | 6 条（remover 的全部写法） |
| sora | 5 条（`sora watermark remover` 11-08 就否过） |
| higgsfield | 1 条（`higgsfield sora watermark remover`） |
| c2pa | 1 条（`c2pa metadata remover`） |

**留着的**：`kling ai video generator`、`kling 3.0 watermark`、`kling without watermark`、
`sora watermark png` 这些不是被否的那个需求，照列。

### 这条规则的两个副作用，得知道

1. **按顺序匹配会跨过中间词。** `ai metadata remover` 11-09 被否，
   于是 `c2pa metadata remover` 也被挡掉了 —— 字面不同，但是同一个动作（剥元数据），
   按「已验过就不再验」的口径是对的。想看到它的话，deny 那条要写得更死。
2. **补全本身每次返回不完全一样。** 对照两次重跑，`astra` 那节一次 6 条、一次 3 条，
   差的不是过滤造成的，是接口抖动。报告里的条数不能当趋势读。

### 换靶子（第二次）：从「去水印」换到「第三方 prompt 工具」

第一遍换的是判词口径（kling 判死、denylist 接进 monitor），但**输入端还在找水印**：
补全的第二问固定是 `<名字> watermark`，changelog 的 `RESTRICT` 也是 watermark 一族。
README 的「否掉的方向」里明明写着去水印已否，管线却每天在找它。

改了三处：

1. 补全问法：`<名字> watermark` → `<名字> prompt`（`<名字> ` 保留）
2. 带 watermark 的补全整族不再进候选（`DEAD`）
3. 问法的回声不算候选 —— 任何名字 + generator 都会撞出 `<名字> generator`，那不是需求

问法怎么定的（六个名字实测）：

| 问法 | 十条里可用 | 结论 |
|---|---|---|
| `<名字> ` | 0–1 | 全是品牌 / 价格 / 官网 |
| `<名字> generator` | 8–10 | 但正好撞 README 否掉的「模型名 + generator」，官方有免费入口 |
| `<名字> free` | 0–2 | 也是厂商自己的地盘 |
| `<名字> editor` | 8–10 | 全是厂商自有编辑器（`veo editor login` 还是监控摄像头品牌） |
| `<名字> prompt` | 1–2 | 只有 prompt generator / enhancer —— 第三方地盘 |

### 然后判了两个样本：都 ✗

12 个名字口径一致地给出 `X prompt generator`。花 $0.008 判两个：

- `kling prompt generator`：首页 5 个工具站，含 `kling.ai` 官方、`apob.ai`、`crepal.ai`
- `nano banana prompt generator`：5 个，含 `nanobananaprompts.site`、`nanobananaprompt.com` 两个专门站

**教训（和上一遍同一个）：换问法没用。只要输入还是「厂商模型名」，
出来的词就被同一批大站占着——它们扫的是同一份补全。**
要出能做的词，得换输入端，不是换问法。

### 顺带

- `_seen` 从 44 清到 17：地名和散文词清掉。新的问法下 `chile` 会撞出
  `chile phone generator`、`astra` 会撞出 `astra generator korea`（韩国发电机品牌），
  这些会占探针名额。
- `watchlist.txt` 删掉 `synthid` / `c2pa`：纯水印名字，方向已否。

### 加第四层输入端：消费者动作

前三层都是从厂商那边看（新功能 → 新名字 → 补全）。今天判了四个词，全 ✗：

| 词 | 首页 |
|---|---|
| `kling prompt generator` | 5 个工具站，含 kling.ai 官方 |
| `nano banana prompt generator` | 5 个，含两个专门站 |
| `ai dance generator from photo` | 11 个工具站 |
| `ai dance video generator free` | 9 个 |
| `ai hug video generator free` | 12 个 |
| `ai walk generator` | 5 个（pippit.ai / a1.art / magicboat） |

规律很清楚：**只要输入是厂商模型名，出来的词就被同一批大站占着**（它们扫的是
同一份补全）。而动作类（dance / hug / walk）已经被 pippit.ai、image2video.ai、
vidnoz、sume.com 这几个钉死 —— 那正是模板自己的品类。

所以加了第四层，反过来问：`ai <动作> ` 的补全。20 个动作，$0。
命中后自动查四个后缀（RDAP 免费），全空着的标 ★，写进报告第四节。

第一批 ★：`ai hug video generator free` / `ai swim workout generator` / `ai walk generator`
—— 域名全空，但判下去首页都满。**域名空只是必要条件，不是机会。**

踩的两个坑：

- 候选按种子顺序取，前 6 个名额全被第一个动作（dance）的变体占掉。
  改成 `pick()` 每个动作轮流取一条。
- 用 `generator` 当问法会制造回声：任何名字 + generator 都必然撞出
  `<名字> generator`，那不是需求，是问法的影子。为此加了 `worthwhile()`。

**还缺的一层：新名字从哪来。** 动作类已经满了，能空出来的只有「老动作的新叫法」
（mogging / knight cat 那种）。这一层今晚没做。

### HN 那层换掉：5 个固定词 → Show/Ask 全周新帖

五個固定词（`synthid` / `c2pa` / `content credentials` / `watermark` / `watermarking`）
就是这层的天花板：只能捞到含这几个字符串的帖子，也就是水印那一族——而水印 11-20 判死了。

改成不设主题词，直接看最近 7 天的 `Show HN` 和 `Ask HN`，标题里同时有
「AI 词」（ai / gpt / llm / diffusion / model / agent）和「媒体词」
（image / video / photo / avatar / voice / audio / music / clip / render / 3d…）才留。

实测（2026-11-21）：

| | 一周条数 |
|---|---|
| Show HN 全部 | 1099 |
| 其中含 AI | ~40/200 抽样 × |
| 含 AI + 媒体 | **16** |
| 旧词法命中 | **0** |

这一层现在的产出是「有人在做什么」，不是「某个词有人搜」。
真要抓需求，得看 `Ask HN` 里「有没有工具做 X」那种帖子，但量很小（一周 219 条里 0 条 AI+媒体）。

### 按哥飞 Agent 的 SOP 加第五层：趋势相关查询

先把它评判的结论记下来，它**没有说这套对**，说的是顺序错了三处、阈值错了两处、一处必须砍：

| 我原来的 | 它的问题 | 改成 |
|---|---|---|
| 60 词根/天 | 上游一次最多 8 词根、每人每天最多 50 次 | 8 词根/天，8 天转完 |
| 6 个组合里出 ≥3 个 | 真新词凑不满、大词全中 | 硬判据换成「裸词进补全」+ 至少 1 个工具词组合 |
| 单独一步跑 12 个月 | 同一个接口能给，多花一轮 | 并进趋势层 |
| 月搜 100~1000 当闸门 | **最可能死在这里**——它拿 4 个真飙升词实测，闸门放过的恰好不是新词 | 降级为排序字段，不许淘汰 |
| 前十有没有专门站 | 0 个可能是需求不存在，1 个年轻低 DR 站反而是最强证据 | 换成三个可算量：最大单一域名席位、最弱占位者 DR、有没有商用页 |
| 24 小时自动上站 | 无人把关等于每天产垃圾站 | 进队列，人每天看 10 分钟 |

落地的是前三项（免费 + $0.07/天那部分）。第 5、6 项要改 judge.py，等这批队列验证过再接。

首跑就暴露噪声：`elevenlabs status`、`is elevenlabs down`、`zhipu ai stock`、
`umg sony distrokid suno lawsuit` 全混进队列。加了噪声过滤（服务状态 / 股价 / 官司 / 招聘 / 百科）。

还剩没挡住的：`pika pika fresh farm`、`wolfs fang runway` 这种——Pika / Runway 也是游戏和
服务器名，和模型名撞车。这个靠人扫一眼比加正则划算。

**成本变了**：monitor 不再是 $0，8 词根 $0.048 + 4 个 12 个月确认 $0.024 ≈ **$0.07/天**。

## 2026-12-11 晚：加第六层「热点内容 × 编辑模板」

起因：连跑 10 天、判了 24 个词、**0 个能过**。判断这不是样本问题，是三层发现都在按
「已有搜索量」排序——能进补全说明已经有人搜得够多，够多大站也看得见。dance / hug / walk /
weight loss 四个方向，首页都是同一批站（pippit.ai、vidnoz、image2video.ai）。

于是去查那个四次打败我们的站，看它到底靠什么活着。用 `sitekw`（10 积分，免费额度内）：

```
pippit.ai  排名词数 57k，估算月自然流量 60k
前几名：san valentine memes 18k / laughter meme 74k / scary dog meme 22k
        malachi barton wallpaper 12k / half screen 450k / ai photo generator 165k
落地页：/templates/memes-st-valentine、/templates/wallpaper-malachi-barton
        /templates/half-screen-filter-effect、/tools/ai-image-generator
```

**它的流量大头不是 `ai dance generator` 这类 AI 工具词，是一堆热点内容的模板页**
（梗图、明星壁纸、滤镜），一个热点一个页面。这是它每天都能抓住新梗的原因——
梗是新的，AI 工具词是旧的。

### 试过的两条路

| 想法 | 结果 |
|---|---|
| 用「模板类型」当趋势词根（meme / wallpaper / filter） | ✗ `filter` 出来的全是净水器滤芯、`meme` 只有 3 条 |
| 天天 diff 它的 sitemap 找新页面 | ✗ 英文就 386 个 index、每个 1 万条，按字母排不按时间 |

### 成的这一条

**谷歌趋势「当日热搜」RSS**：`https://trends.google.com/trending/rss?geo=US`
免费、无鉴权、分钟级更新，一次 10 条。

拿到热搜后，用补全验证它有没有长出模板需求（全免费）：

| 热搜 | 补全 | 判 |
|---|---|---|
| `avengers doomsday disney+ special` | `avengers doomsday edit` / `editor` / `edit instagram` | ✓ |
| `jonas brothers` | `jonas brothers edit` | ✓ |
| `byu cougars football` / `joni ernst` / `nasa imap` | 没有模板词 | ✗ |

**有区分度**，这就是要的信号：热点是新的（分钟级），模板需求是免费验证的。

### 调了四轮的过滤（都是被具体噪声逼出来的）

1. 单词热搜太歧义——`duke` 既是大学、也是摩托、也卖滤芯，一次出 30 条噪声 → 要求 ≥2 词
2. 热搜标题常是长描述（`avengers doomsday disney+ special`），整串查补全查不到
   → 取 2 词、3 词前缀各试一遍
3. `ticket template` / `presentation template` / `ppt` 是办公票务模板 → 加噪声表
4. 裸 `template` 后缀污染太重（`dp world template`）→ 只留 `edit` / `capcut` / `effect`

但别当它干净：`dp world effect` 这种地产项目名还是会漏。一天 2–3 条，人扫一眼比加正则划算。

### 还没验的事

这一层出的是「热点 + edit」，不是完整的工具词。下一步要看第一页有没有人做过
`avengers doomsday edit` 这种页——**如果大站反应也是小时级，这条路和之前一样堵**。
明天先判一个看看。

### 第六层的形状错了：edit → style / filter

第一版用 `edit` / `capcut template` / `effect` 当形状，当天就判死了：

**`avengers doomsday edit`** 第一页：TikTok、Pinterest、cinemablend（影评）、
**`capcut.com` 官方模板页**、templatecut.pro。judge 报「0 个 AI 工具站 → 值得做」，
因为它只认 `.ai/.io/.app` 和标题带 AI 词——CapCut 官方页它数不出来。`wishlist maker` 同款坑。

两条独立死因：

1. **CapCut 自己发官方模板**，和 `nano banana pro generator` 死在 Gemini 免费入口上一样
2. **版权**——`X edit` 这个需求本身是「拿 X 的原片剪成片」，版权在片方手里

而 pippit 做 `malachi barton wallpaper` 能做，是因为壁纸是**按风格生成新图**，不搬原片。

所以形状换成「照着这个感觉生成我自己的」：

| 形状 | 实测 | 判 |
|---|---|---|
| `style` | `tulsa king style` → `suit style` / `stallone style` | ✓ |
| `filter` | `tulsa king filter` → `yellow filter` | ✓ |
| `effect` | `avengers doomsday effect` → `visual effects`（VFX 讨论） | ✗ 污染 |
| `edit` / `capcut` | CapCut 官方 + 版权 | ✗ |

换完当天产出：`tulsa king style`、`jonas brothers style`。
`jonas brothers style of music` 这类信息查询还是会漏，但一天 2 条，人扫一眼就行。

### 12-12：第六层标题截断的 bug

首跑把 `los angeles dodgers` 截成 `los angeles`，撞出一堆无关的 `los angeles style`；
`car accident attorney` 还撞出 `car accident filter`（律师广告词）。

原因是 core_names() 直接取前 2/3 个词。改成**只剥尾部修饰**：
`episode 9` / `season N` / 纯数字 / `vs...` / `highlights` / `disney+ special` / `finale` / `trailer`。

```
tulsa king episode 9              → tulsa king
avengers doomsday disney+ special → avengers doomsday
los angeles dodgers               → 原样（不再误截）
```

另外把 attorney / lawyer / insurance 加进模板噪声表。

修完当天产出干净了，但**类型不对**：`alec baldwin style` / `liam neeson style` /
`bam adebayo style` 全是「明星穿搭风格」，不是照片→视频能接的形状。
pippit 真正吃量的是 `wallpaper` / `meme` / `filter` 那几类内容模板，`style` 还不够。

### 第六层形状定稿：wallpaper / meme

按主人定的「先找到词，别让模板限制判断」，四种形状实测后只留两个：

| 形状 | 实测 | 留不留 |
|---|---|---|
| `wallpaper` | bam adebayo / malachi barton / avengers doomsday / tulsa king 全出 | ✓ 强且稳定 |
| `meme` | avengers doomsday → `meme generator` / `meme maker`（工具形） | ✓ |
| `style` | john kennedy / alec baldwin 出的全是穿搭风格 | ✗ |
| `edit` / `capcut` | 版权 + CapCut 官方模板 | ✗ |

**判据改了**：不能只看「有返回」。查 `alec baldwin wallpaper` 时谷歌返回的是
`alec baldwin images`——跟 wallpaper 无关。所以要求返回的补全里真的含那个词。

改完当天验证：`malachi barton wallpaper` 出来了，那正是 pippit 的流量页之一，形状对上了。

### 顺手修了 judge 的一个前缀 bug

`bam adebayo wallpaper` 被查成 `ai bam adebayo wallpaper`——因为 queries_for 只认
品牌名和动作词尾。wallpaper / meme / pfp / background / poster 这类内容名词也该原样查。
已加进 TAIL。

### 判了一个，看清楚了竞争形态

`bam adebayo wallpaper` 第一页 10 个域名：

```
gettyimages.fr        图库
se/es/pt.wallpapers.com  同一家壁纸聚合站，四个语种
jp/kr/es/ru.pinterest.com  同一家，四个语种
wallpapers4screen.com  另一家壁纸站
```

不是「没人做」，是**壁纸聚合站给每个名人开一页**，加 Pinterest。需求是「下载一张图」，
变现靠广告，不是付费工具。这跟我们现在的模板不是一门生意——记下来，别当空位。

## 2026-12-13 18:05 定时跑：踩到一个「改代码改掉了函数」

昨天把第六层从 style/filter 换成 wallpaper/meme 时，替换块把 `TRENDING_URL` 下面
整段删了，连同 `trending_names()` 和 `MIN_TREND_WORDS`——但 `main()` 里还在调它。

后果不是报错在开头，是**跑完第五层（$0.072 已花）之后才崩在 783 行 NameError**，
报告一个字没写出来。等于钱花了、结果没有。

修法：从 `5c6b9fc` 取回 `MIN_TREND_WORDS` + `trending_names()`。然后 `git checkout`
两个状态文件回滚到跑前快照，重跑一次（又 $0.072），报告才完整。

两条教训：
1. 删代码块之后要 `grep` 一遍被删掉的符号名，确认没有调用点。
2. 付费层跑完但报告没落盘 = 这次的钱白花。已经改掉：第五层算完立刻
   `trend_save()` 写进 `trend-roots.json` 的 `cache`，同一天重跑读缓存，
   **本次 $0**（`--reset` 才强制重花钱）。这样后面任何一层崩了，
   修完重跑都不用再付一次钱。

   验证方式：把 `trend_candidates()` 和 `trend_when()` 换成必抛异常的替身，
   再跑 `main()`——替身没被调到，输出是「复用今天已付过费的结果，本次 $0」。

3. 光有缓存还不够：缓存只保住「重跑不再花钱」，没保住「这次的失败会不会发生在
   花钱之后」。所以又挪了两处顺序：
   - 付费层从第二位挪到**最后一层**，免费层全跑完才动钱包。
   - `main()` 里那句 `if not recent: return` 是另一个坑——补全探针没东西可查时
     直接 return，等于整张报告不写了（那时付费层排在它前面，钱已经花了）。
     探针整块抽成 `probe_recent()`，空列表只代表「今天没查」。

同一趟顺手修了两个每天都会重复的小错：
- 报告第六节标题还写着「风格/滤镜」，改成「壁纸/梗图」，和实际形状对上。
- 报告章节顺序是代码执行顺序（一、二、三、六、五、四），落盘前三、四、五、六
  按编号重排，人读着才顺。
- 报告开头还写着「三层输入…全部免费」，改成六层 + 只有第五层花钱。

## 2026-12-14：key 搬进 macOS 钥匙串

主人把 `CLOUDFLARE_API_TOKEN` / `GITHUB_TOKEN` / `AISA_API_KEY` 加到登录钥匙串，
`account` 是 `$USER`，取法 `security find-generic-password -a "$USER" -s <名字> -w`。

`.env` 里还留着 AISA / GitHub 的旧值（和钥匙串不一样，已删）。另外 `spend.py`
单独跑本来就读不到用量——它从没调 `env.load()`，`~/.aisa/key` 也不存在；
这次顺带修了，跟钥匙串没关系。已处理：
- `.env` 删掉这两行（密钥还在钥匙串里）。
- `env.py` 的 `load()`：`KEYCHAIN` 里那三把跳过 `.env`，缺了就从钥匙串补；
  环境变量里已经有的不覆盖。
- `spend.py` 的 `_key()`：单独跑时自己调一次 `env.load()`，不然拿不到 key。
- `AGENTS.md` 密钥一节、`.env.example` 同步改。

验证：`python3 radar-probe/spend.py` 从「读不到用量」变成正常读出 $0.0000（过去 24h）。

## 2026-12-16：按「新词从源头找」改结构：砍趋势层、补官网、加 YouTube

主人转了《新词要从源头找》两张截图：Google Trends 是第二现场；不同词类源头不同——
模型新词看官网/博客/社区，玩法新词看刷屏的推特和 Higgsfield 这类网站。
按这个改了三处：

1. **砍掉第五层「趋势相关查询」**。付费 $0.072/天，跑了 15 天、共 $1.08，没出一个
   能做的词（产出全是「模型 + generator」或裸词全被注册）。连同 trend_candidates /
   trend_when / grade / modelish / TREND_* 常量和 trend-roots.json 一起删了。
   **monitor 现在全程 $0。**
2. **第一层官网名单 7 → 19 个 feed**：补 google_ai_blog / deepseek_updates / qwen_blog /
   meta_ai / mistral_rss / luma_news / bfl / higgsfield_blog / krea_blog / pika_blog /
   fal_blog / minimax_blog。全部逐个实测能抓。TECH 加了 mistral / krea / bfl。
   Midjourney（403）、Kling（抓不到）写进 MANUAL。
3. **新的第五层：YouTube 新玩法 / 新模板**。10 个查询 + YouTube 搜索「本周」过滤
   （sp=EgIIAw==），取 7 天内、播放量 ≥1000 的前 3 支，记进报告。
   只看标题、不自动抽词——标题里反复出现的名字（car aura / umbrella baby）人眼认。
   supply.search() 加了 sp 参数，monitor import supply 复用同一套解析。

17:30 全量测试（$0）：19 个 feed 全部抓到、新 feed 首次基线正常；YouTube 10 个查询
19 支新视频，标题里能看到 car transition / car aura / ai sibling filter 这些新效果。
测完把 monitor-state.json 回滚到跑前，让 18:05 的定时跑是真正的第一天。

## 2026-12-22：Cloudflare 钥匙串改成读合并项

主人新建了钥匙串项 `CLOUDFLARE_CREDENTIALS_JSON`（一行 JSON：`CLOUDFLARE_ACCOUNT_ID` +
`CLOUDFLARE_API_TOKEN`，与旧条目核对一致），旧的 `CLOUDFLARE_API_TOKEN` 还没删。
本项目 `env.py` 原来直接按旧名字读。现在：
- 优先读 `CLOUDFLARE_CREDENTIALS_JSON`，解析出两个环境变量；
- 它读不到才退回旧单条 `CLOUDFLARE_API_TOKEN`（所以旧条目删了也不影响）。
验证：load() 后两个变量都在、长度正常，且与旧条目值一致（只比布尔不打印值）。

## 2026-12-22 下午：env.py 只读本项目真正用的 key

查了一遍：Cloudflare 两项和 GITHUB_TOKEN 在本项目里没有任何代码用，只是被 env.py 的
KEYCHAIN 名单无条件预加载。已删掉，现在 KEYCHAIN 只剩 AISA_API_KEY；.env 照旧读
GOANYAPI_API_KEY / APIFY_TOKEN 等。钥匙串里的项不动，别的项目还要用。
验证：load() 不再写 CLOUDFLARE_* / GITHUB_TOKEN，AISA_API_KEY 正常有值。
