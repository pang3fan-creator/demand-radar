# TikTok 榜单 → 搜索验证（2026-11-05 第一次跑）

## 为什么加这一层

`demand.py` 只找「工具词」——它来自补全，而补全只在**已经有人搜**的时候才出现。
能做的是「有人出镜的梗」，梗的传播源在 TikTok，不在搜索框。

## 它做什么

1. Apify 抓 US 的 popular / viral 曲名榜（$0.003/行，今天 100 行约 $0.06）
2. 对每个标题打 5 个补全前缀：`<标题> ai`、`ai <标题>`、`<标题> filter/effect/template`
3. **把「AI 翻唱/歌词」这一类排除掉**，只留画面需求（video / image / photo / movie / generator…）

## 第一次的结果（75 个梗）

| 类别 | 数量 |
|---|---|
| 补全里完全没有 ai 关联 | 58 |
| 只有 AI 翻唱 / 歌词（音频需求） | 11 |
| **有画面需求** | **5** |

有画面需求的 5 个：

```
Housewife       pop #2    housewife ai images
Nicole Kidman   pop #7    nicole kidman ai（+ movie）
Baby            vir #20   baby ai generator
Dame Hombro     pop #21   dame hombro ai
Runaway         pop #38   runaway ai
```

查了这 5 个的首页（$0.010）：

```
ai Housewife        1/7   第一名 businessinsider.com
ai Nicole Kidman    0/8   sfchronicle.com
ai Baby             2/6
ai Dame Hombro      0/9   music.youtube.com
ai Runaway          0/8   runway.com
```

## 读出来的东西

1. **这个信噪比比补全 delta 高得多。** 补全 delta 一天 488 条噪声，这里 75 个梗能收敛到 5 个候选、人人可看。
2. **零精确页的，第一名都是新闻媒体**（Business Insider、SF Chronicle）。说明这个词刚被搜，还没有人做产品页——正是「绿区」。
3. **但候选仍然不能直接做。** `ai Housewife` 大概率是某条新闻/广告，不是「让照片里的人做这个动作」。要判断还得人看一眼原视频：**有没有人出镜、动作能不能复刻**。
4. 「AI 翻唱」占了 11/75——曲名榜的天然噪声。不做这一层过滤，排序会被 `<歌名> ai cover` 淹掉。

## 用法

```bash
python3 local/radar-probe/memes.py 30 --serp 5     # 每榜 30 行，约 $0.18 + $0.01
```

结果落在 `local/radar-probe/memes/<日期>.json`，榜单原始数据缓存在 `raw-<日期>.json`（同一天重跑不再花钱，加 `--force` 才重抓）。

## 和 demand.py 的分工

- `demand.py`：**已经有人搜的新工具词**（日更，8–9 点）
- `memes.py`：**还没变成搜索的梗**（滞后 1–3 天，每天跑一次）

两边都指向同一个判据：**首页有没有人用这句话做页面**。

---

## 试过的另外两个源（2026-11-05 当天）

### 1. 话题标签榜（TikTok Creative Center，Apify `dami_studio/tiktok-creative-center-trends`）

$0.0014/个 + 起跑费，跑一次 46 个标签约 $0.08。结果**不适合**：

- 它是**按行业分组的，每个行业只给前 3 名**，不是全站榜
- 全是节令和日期标签：`#saturween`、`#november1st`、`#halloweekend`、`#christmastree`
- 少数像梗的（`#petethecat`、`#catwoman`）被淹没在节日标签里

**结论：不用。** 标签榜衡量的是「这个话题有多少人发」，不是「有多少人想复刻」。

### 2. Google News RSS（免费）

抓 4 组查询（`tiktok meme` / `tiktok trend` / …），从标题里抠引号短语和「the X trend」句式。
免费、且**通常比搜索早 1–5 天**，但抽取很粗：26 个名字里混进 `Viral`（从「the viral trend」抠出来的）这种垃圾。

已加成 `--news` 开关，默认不启用。

## 下一步该改的

曲名榜里 90% 是歌名，而歌名很少转化成画面需求（今天 75 个里只有 5 个，其中 1 个是 `Baby` 这种通用词）。
**真正该找的是「梗」，不是「歌」。** 榜单这条线更适合当「正在传播什么」的体温计，不适合当词源。
