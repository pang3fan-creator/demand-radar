# new-term-radar: how a raw signal becomes a scored keyword row

Repo: `/Volumes/workspace/5-MyRadar/new-term-radar`, package `radar/` (6,219 lines).
Artifact used for illustration (it is a local, untracked run output, and its lead table prints 35 rows where current `SHOWN=20` would print 20, so row counts from it are indicative, not reproducible from this exact tree): `/Volumes/workspace/5-MyRadar/new-term-radar/report.md` (2026-11-04 run, 5 names read, 23 phrases proposed, 18 passed the screen, 3 survived the volume gate).

## 0. Pipeline in one line

source snapshot diff → candidate *names* → LLM "is this a proper noun" score → pick ≤5 names → X search + README as evidence → LLM writes 2–4 word "generic keyword" per job → GoAnyAPI related queries → LLM relevance screen → Google Ads volume (≥50/mo) → Trends solo+pair series (90 d) and one-country 30 d series → shape/size/decide → page-one check demotes crowded `prioritize` → render 16-column table.

## 1. Stage map (file:line)

| # | Stage | Where | What it does |
|---|---|---|---|
| S1a | X signals | `radar/sources.py:64-65` | `x_new` keeps terms that ≥2 accounts used, or a "sure" name with ≥100 likes; 30 h lookback, 60-day vocab dedup (`sources.py:53`). |
| S1b | HF trending | `radar/sources.py:113-149`, `sources.py:179` | Top 100 models + 100 spaces fetched, only the first `HF_TOP=50` are checked for *entry* since the last snapshot; base name stripped of `gguf/fp8/instruct/base/preview/turbo/quant/Nb` via `_HF_NOISE`; last line `out["terms"] = out["terms"][:TOP]` (TOP=25). |
| S1c | GitHub breakout | `radar/breakout.py:50-67`, `:100-101` | stars/age ≥ 200/day (or +400 in a day), repo newer than 14 days, `min_stars=300`; `row["new"] = r["repo"] not in flagged` (30-day flag). |
| S1d | Sitemap/MCP/skills directories | `radar/sitemaps.py` (12 sources, config `sitemaps`) | Diff of sitemap URL sets; words from slug, e.g. `kr.co.klisten.api` (the code itself calls these noise, `usecases.py:565-569`). |
| S1e | Asks (Reddit) | `radar/asks.py:33-45`, `:192-193`, `:208-209` | LLM turns Reddit requests/complaints into "the JOB as the 2 to 6 words an ordinary person would type"; only rows with Ads volume ≥50 become leads, the rest are printed as "quiet" ideas. |
| S2 | Name scoring | `radar/judge.py:19-29`, `:45`, `:63-64` | gpt-4.1-mini, 25 terms/call, score 0–1 "how likely it is the NAME of one specific product…"; writes `r["named"]`. |
| S3 | Choose names to read | `radar/usecases.py:560-574` + `radar/__main__.py:124` | `READ_KINDS={"x","hf","breakout","newsite","revenue","seller"}`, `READ_MIN=0.8`; order comes from `report.leads` sort (`report.py:39-40`), then `due()` takes 5/day. |
| S4 | Evidence | `radar/usecases.py:136-154` | X advanced search `"{name}" min_faves:50 -filter:replies since:14d`, top 12 by likes; GitHub README (3,000 chars) or the product listing text. |
| S5 | Name → generic terms | `radar/usecases.py:83-105` (prompt), `:157-179` | claude-sonnet-4-6 writes ≤6 keywords + a 160-char `evidence` quote per keyword. |
| S6 | Related queries | `radar/goanyapi.py:62-66` | Google Trends related queries for the name (`today 1-m`, geo US): name's own tails vs candidate phrases (`usecases.py:211-227`). |
| S7 | Relevance screen | `radar/usecases.py:181-257` | Same model scores each candidate 0–1 for "would a page about NAME serve this search", plus `brand`, `name`, `established`. |
| S8 | Volume gate | `radar/usecases.py:282-301`, `:527-528` | One Ads batch (US 2840, en); keep `volume >= min_volume (50)`, sort desc, `[:trends_max]` (10). |
| S9 | Trends | `radar/usecases.py:443-452`, `:344-378` | Two DataForSEO Trends calls per phrase: `[k]` and `[k, benchmark="gpts"]`, 90 days; plus GoAnyAPI 30-day one-country series for names and the 8 biggest generics. |
| S10 | Shape | `radar/usecases.py:304-346` | Rise = ≥2 days above `max(base*2.0, base+10)` inside the last 30 days; `new = rose and base < 10`; `now ∈ {rising, holding, fading, flat}`. |
| S11 | Size / per-day | `radar/usecases.py:384-422` | `own_per_day` for terms with Ads volume; benchmark calibration (`bench_daily`) for names. |
| S12 | Decision | `radar/usecases.py:424-433` | prioritize / watch / skip. |
| S13 | Competition demote | `radar/competition.py:139-147`, `:193-194` | crowded `prioritize` → `watch` (+`demoted`). |
| S14 | Extras | `markets.py:85-133`, `wordage.py:45-74`, `curve.py:55-75`, `dotcom.py`, `yours.py`, `serpshape.py` | 4-country volume/KD, 5-year first-seen, 12-month Ads curve, .com check, your own rankings, page-one shape. |
| S15 | Render | `radar/report.py:625-686` | 16 columns; `t('uc_yes' if r['new'] else 'uc_no')` is the "新词?" cell (`report.py:649`); `_age` is "首次有搜索" (`report.py:472-479`). |

## 2. Q1 — How "pika h3 flex" becomes "ai video generator"

**LLM-based, one call per name, no retrieval from a fixed list and no rules.** Model: `cfg["usecases"]["model"]` = `claude-sonnet-4-6` (`config.example.json`). Prompt at `usecases.py:83-105`:

```
"Step 2: for each job, write the KEYWORD a keyword tool would list for it: the short head term people type into "
"Google when they want that job done and have never heard of this product.\n"
"A keyword is a noun phrase for a tool or a task, 2 to 4 words, lowercase: 'ai image detector', 'psd editor online', …"
"Never use the NAME itself or the name of its maker. Prefer keywords with no names at all. When the evidence shows "
"people comparing it to an established product … you may add up to two keywords built on that established name …"
"Every keyword needs a short quote from the evidence showing people doing that job. No evidence of a concrete job "
"(only an announcement, prices or benchmarks): return an empty list. Do not guess.\n"
"Answer with JSON only: {…}, at most 6, the most specific job first."
```

The evidence fed in is: 12 X posts (top by likes, 14 days, `min_faves:50`) + the model card README (3,000 chars) or the vendor's own listing blurb (`usecases.py:136-154`). So "原话" is **the LLM's chosen 160-char substring of that evidence**, printed verbatim under the table (`report.py:668`). It is not a search query, not a Search Console query, and not necessarily a human sentence — the artifact shows it is usually vendor marketing copy:

- `ai video generator` (pika h3 flex): *"Create 15-second videos in just 7 seconds, Support for up to 12 references, 5 separate audio stems, Upscale videos up to 4K"* (`report.md:36`) — Pika's own feature list.
- `image to video ai` (pika h3 flex): *"raising the bar in human preference evaluations across text, image, and reference-to-video generation"* (`report.md:37`) — a benchmark claim, exactly what the prompt says must yield an empty list.

Counts and filters, in order:

1. `return out[:MAX_PER_NAME]` with `MAX_PER_NAME = 6` (`usecases.py:81`, `:171`) — hard cap 6 per name; validator accepts 2–5 words (`usecases.py:166`) although the prompt says 2–4.
2. Name must not appear in the phrase: `or name in phrase` (`usecases.py:166`) — but only the *exact* name string; "pika" alone passes.
3. Related-query candidates are merged before screening (`usecases.py:504-515`).
4. Screen: `RELEVANT_MIN = 0.6` (`usecases.py:201`), `relevant()` at `usecases.py:277-279`:
   `return [c for c in cands if not c.get("is_name") and c.get("relevance", 1.0) >= RELEVANT_MIN]`
   — a failed screen call returns candidates **unscored**, and the default 1.0 lets them all through (`usecases.py:239-240` docstring: "the screen narrows the table, it never empties it").
5. Volume: `min_volume = 50` (`config.example.json`), applied only to generic phrases (`usecases.py:527-528`).
6. Global cap `trends_max = 10`, sorted **by volume descending** (`usecases.py:527-528`), so head terms always win the slots.

Run totals: 5 names → 23 proposals → 18 after screen → **3** after the 50/mo gate (`report.md:5`).

## 3. Q2 — Is the generic term ever actually new?

There are two different "new" notions in the code, and only the weak one is displayed as 新词?.

**(a) The 新词? column is a 30-day test.** `report.py:649` prints `r["new"]`, which is produced by `shape()` at `usecases.py:331`:

```python
"rose": rose, "new": rose and base < NEW_BASE_MAX,
```
with `NEW_BASE_MAX = 10` (`usecases.py:79`) and `base = statistics.mean(old)` where `old` is everything before the 30-day window (`usecases.py:324`). So "是" means *"it rose in the last 30 days from a <10/100 baseline"*, not *"it did not exist"*. A term that died and revived, or a seasonal term coming back from near zero, prints 是. There is no history beyond the 90-day Trends window used here.

**(b) The real 5-year check exists but never filters anything.** `wordage.first_seen` (`wordage.py:45-54`):

```python
since_start = first == points[0][2]
return {… "is_new": not since_start and (today - first).days <= new_days}
```
`new_days = 180`. It pads the "首次有搜索" column (`report.py:472-479`) and is passed to `competition.verdict(weak, kd, bool(r.get("is_new")))` (`competition.py:184`), where it only makes the page-one verdict **one step easier** (`EASIER`, `competition.py:136`, `:147`). Nothing removes a row because it is old. Evidence in the artifact:

- `image to video ai`: 首次有搜索 **2023-01-01**, 40.5k/mo US, 1,060 pages built, and it is still row 2 of the "新词表" with decision 观察 (`report.md:11`).
- `ai video generator`: 246k/mo US, KD 65, 4 pages built, 4 advertisers — still row 1, 观察 (`report.md:10`).

**(c) There is no market-existence check at all.** The only signals that touch "does this market already exist" are competitive: KD and `intitle` count (`competition.py:84-88`, `goanyapi.intitle`), and they cannot remove a row — at most they demote `prioritize` to `watch`. Note also that `wordage.assess` runs only on `acted` rows (`usecases.py:534`), and its failure is non-fatal: in this run it failed for `ai video generator`, which then printed "—" for 首次有搜索 (`report.md:10`, `:28`) and was still reported.

## 4. Q3 — Where "估算日搜" comes from

**Generic terms (measured path)** — `own_per_day`, `usecases.py:384-390`:

```python
anchor = _mean([v for d, v in points if _in_month(d, month)])
recent = _mean([v for _, v in points[-RECENT_DAYS:]])
return round(volume / 30 * recent / anchor) if anchor and volume else None
```
i.e. `Ads monthly volume / 30 × (last-7-day Trends level ÷ that month's mean Trends level)`. It overrides the benchmark estimate (`usecases.py:478-479`: `if own is not None: z["per_day"] = own`).

**Names (calibrated path)** — a name row never carries its own Ads volume: `volumes()` is called only on `proposed` phrases, not on names (`usecases.py:526`), so `vol.get(n, {})` is empty for name rows (`:529`) and `r["volume"]` stays unset (the separate 4-country lookup in `markets.assess` later fills only the 市场 cell). Instead `bench_daily()` (`usecases.py:393-408`) infers the benchmark's daily size:

```python
if not month or r.get("volume", 0) < CALIBRATE_MIN: continue      # 1000
found.append(r["volume"] / 30 * bench / term)
...
return statistics.median(found) if found else None
```
and `size()` (`usecases.py:410-421`) scales the name against the benchmark level:

```python
level = _mean([b for _, _, b in pair])
out = {"peak_vs": max(v for _, v, _ in window), "bench_level": round(level, 1)}
out["per_day"] = round(_mean([v for _, v, _ in pair[-RECENT_DAYS:]]) / level * daily)
```

Artifact: `bench_daily = 453` (`report.md:6`, "约每天 453 次"), derived from the 3 generic rows only; `pika h3 flex` gets 57/day from `peak 32 vs 56.0` and a 7-day mean of ~7/100 of gpts.

**"峰值 vs gpts"** = `max` of the term's values in the *pair* series over the last 30 days, against the *mean* of gpts in that same pair series (`usecases.py:420-421`). Two different statistics (max vs mean) on a 0–100 scale normalised per query. Consequences:

- each row's denominator is computed in its own two-keyword query, so "90 vs 4.5" and "32 vs 56.0" are not on a comparable scale across rows;
- a big term shows "20× gpts" while a new name shows "0.6× gpts"; neither number is a search count;
- `ai video generator` prints `90 vs 4.5` next to 7,777/day, i.e. the column and the per-day column are on unrelated scales.

**Error sources, concretely:**

1. **Ads volume granularity.** The API rounds small volumes into buckets (the code says so itself: `curve.py:5-7` "Google Ads rounds small volumes into buckets (10, 20, 30, 40, 50, 70, 90, …)"). `volume/30` of 50 is 1.67/day; the "50" may be anything from 10 to 50.
2. **Stale month × current week.** `month` is the newest Ads month; the code documents it as 1–2 months behind (`curve.py:5-6`). `recent/anchor` multiplies a two-month-old volume by this week's level relative to that old month — for a term still rising this extrapolates forward and can double-count the trend.
3. **Trends quantisation.** Values are ints on 0–100. A name sitting at 0,1,2 yields per-day estimates of 0, 57, 114 (`audio8` → 0, `pika h3 flex` → 57). The denominator `level` (gpts mean) in the same series is ~4.5–65, so ±1 point is ±1.5–22% error.
4. **Benchmark calibration is a median over 2–3 numbers.** `CALIBRATE_MIN=1000` excludes almost everything; in this run at most the three generic rows qualified, and two of them are the same family (246k and 40.5k). A single outlier sets every name's per-day.
5. **Threshold inconsistency.** `min_daily=300` is applied to both a *measured* generic term and an *extrapolated* name value (`usecases.py:428`), so 300/day means different things in the same column.
6. `own_per_day` returns `None` when `anchor == 0` (term absent from Trends in that month) and the code then silently keeps the benchmark figure for that row (`usecases.py:478-479`), mixing two estimators in one column.

## 5. Q4 — The 优先 / 观察 / 跳过 rules

`usecases.py:424-433`, complete:

```python
big = (per_day or 0) >= min_daily                      # 300
if s.get("no_data"):            return "watch"
if s["now"] == "fading":        return "skip"
if s["now"] == "flat":          return "watch" if big else "skip"
return "prioritize" if big else "watch"
```
with `now` from `shape()` (`usecases.py:345`):

```python
out["now"] = "rising" if (end - peak_day).days < NOW_DAYS else "holding" if latest >= HOLD_SHARE * peak else "fading"
```
and `if not rose: return {**out, "now": "flat"}` (`usecases.py:334`). "rose" requires ≥2 days above `max(base*2.0, base+10)` within 30 days (`:326-328`). Then the crowded demotion (`competition.py:193-194`):

```python
if r["decision"] == "prioritize" and r["competition"]["verdict"] == "crowded":
    r["decision"], r["demoted"] = "watch", True
```

**Ways to sit in 观察 forever:**

1. **`flat` + big is a permanent watch by construction.** 优先 needs `now ∈ {rising, holding}`; an established head term that simply holds steady is `flat` → `watch`. That is exactly `ai video generator`: ×1.0, 没动, 7,777/day, 观察 (`report.md:10`). The docstring admits this is intentional ("a term that did not move but has steady demand … a need the new thing serves").
2. **`no_data` → watch, unconditionally** (`:429`), before any volume test.
3. **Rising but <300/day → watch**, and the value is recomputed from a rolling 7-day window every run, so a small term never accumulates its way to 300.
4. **Rising + ≥300 + crowded page one → watch (`demoted`).** For established generics the page is crowded by definition (`image to video ai`: KD 40, 0 weak, 1,060 built pages), so the demotion is also permanent. The two generic 观察 rows in the artifact both read `挤满 · 0 个弱站 · KD 40–65` (`report.md:10-11`); the name row reads `一般`, only because `is_new` eased it one step (`competition.py:147`).
5. **Re-reading stops after the second read.** `due()` selects `new` + `s["runs"] == 1 and s["first"] <= today-3` (`usecases.py:108-112`), then `s["runs"] += 1` (`:546`). So a name is read at most twice, 3 days apart; a row that is `watch` on those two days can never become 优先 later, because it is never re-measured.
6. State is pruned after 30 days (`usecases.py:547-548`), so a name that disappears comes back as "new" and is read again from scratch.

## 6. Q5 — Source weighting: HF vs X vs GitHub

Ordering is explicit in `report.py:13` and `:39-40`:

```python
KINDS = ["x", "hf", "breakout", "sitemap", "newsite", "revenue", "ask", "seller", "builder", "feed", "money", "usecase", "cosearch", "watch"]
rows.sort(key=lambda r: (-(r.get("named", 0) >= cut), -len(r["kinds"]),
                         min(KINDS.index(k) for k in r["kinds"]), opportunity.RANK[r["format"]], -r.get("named", 0)))
```
X beats HF beats GitHub breakout on ties; a term with more signals beats a single-signal term; then video > voice > image > text (`opportunity.RANK`).

Then `names_to_read` (`usecases.py:563-574`) takes the first 5 rows of `to_record`, i.e. the first 20 *named, non-covered* rows. In the artifact all 5 names read are HF checkpoints surfaced through X (`pika h3 flex`, `open h3 regenerate 2k`, `nvidia nemotron 3.5 transcribe`, `audio8 tts realistic air`, `lfm3 audio`), and 21 of the 35 lead rows in that table are HF model ids such as `deepseek v4.1 flash 1017 nvfp4` and `qwen3.8-27b atx ai2` (`report.md:52-95`).

**Are HF research checkpoints treated like consumer products? Yes.**
- `READ_KINDS` includes `"hf"` and `"x"` with no distinction (`usecases.py:560`).
- The only gate is `named >= READ_MIN (0.8)` (`:570`) — which is *proper-noun-ness*, and a version string like `qwen3.8-27b atx ai2` scores 0.85 precisely because it looks like a name (`report.md:59`).
- `judge` never asks "would anyone search this" (`judge.py:20-28`): the question is "how likely it is the NAME of one specific product, model, tool, library, company or technique".
- The screen asks a *supply-side* question, not a demand one (`usecases.py:185-186`): "`score`: 0.0 to 1.0: how well NAME answers that search. Would someone who typed the keyword be served by a page about using NAME for it?" Nothing asks whether anyone types it.
- Format tags (🎬/🎙/🖼) come from regex over the name, the examples and the vendor description (`opportunity.py:16-49`); for HF rows the "example" string contains the pipeline tag (`"…-Pika-H3-Flex (image-to-video, ♥377)"`, `report.md:76`), so the tag is applied from repository metadata, not from demand.

Net effect in this run: the entire scored keyword table is driven by one X thread + HF trending; GitHub breakout, sitemaps and Product Hunt feed only the unscored lead list below the table.

## 7. Q6 — Dedup and memory

Four memories exist, none of them keyed on the scored generic phrases:

1. **`state/usecases.json.gz`** — `{name: {"first", "runs"}}`, 30-day TTL (`usecases.py:492-493`, `:544-548`). Used only to decide *which names to read today*. There is no record of which keywords were emitted, so the same `ai video generator` row can be produced again on the next read of the same name (second reading 3 days later) and every time the name re-enters after the 30-day prune.
2. **`state/vocab.json`** (X) — 60-day term vocab; `if term in vocab: continue` (`sources.py:53`). Suppresses re-reporting a *name* in the lead list, not a generic term.
3. **Source snapshots** — HF top-50 id list (`sources.py:167`), sitemap URL sets, breakout `flagged` 30 days (`breakout.py:100`). Per-source "already seen", reset by first-run (`out["first_run"]`).
4. **`state/radar.db`** — `leads` table with `term TEXT PRIMARY KEY`, `first_seen`, `last_seen` (`store.py:22-35`). `record()` upserts (`store.py:51-68`) but **nothing reads it before printing**: it feeds the 14-day review (`store.due`, `store.py:71-74`) and the "what the frequent job kept since yesterday" list (`store.recent_sources`, `:84-89`). `to_record` also truncates to the first 20 named rows (`report.py:50-51`), so terms ranked below 20 are never stored at all.
5. **`known_terms`** — the manual "already covered" list: `["claude code", "remotion"]` in the example config. Displayed as 已覆盖 and excluded from `to_record` (`report.py:51`), but **not applied to the keyword table** (`report.py:641-655` has no `known` check), so a generic phrase equal to a covered term still appears.

So: dedup works *within* a source between two runs (snapshot diff), and for names via a 60-day vocab. It does not work across days for the keyword table.

## 8. Q7 — 名字得分 and 已覆盖

**名字得分 is a proper-noun-ness score, not demand and not novelty.** `judge.py:19-29` prompt: "score from 0.0 to 1.0 how likely it is the NAME of one specific product, model, tool, library, company or technique, as opposed to a common word, a generic category, a feature description or a fragment of a sentence". Five positive and eight negative examples, no dates, no volume, no market context; the input per term is `{"i", "term", "examples": […3 × 160 chars]}` (`judge.py:57-58`).

The 0.5–0.9 range in the artifact is what the model happened to emit; the code accepts the full 0.0–1.0 (`judge.py:45`: `if 0 <= i < n and 0.0 <= score <= 1.0`). The prompt anchors 0.5 for old families (`judge.py:27`: "A known company or product family alone ('google', 'claude') is a name, but an old one: score it 0.5"), which is why `git` = 0.50 and `math-500` (a benchmark dataset) = 0.85 (`report.md:64-65`, `:56`).

**Missing score = full pass.** `report.py:44-47`: `return [r for r in lead if r.get("named", 1.0) >= cut]` — a row the judge never scored counts as 1.0. The artifact shows 21 HF rows printed with 名字得分 "—" and still listed (`report.md:75-95`), next to "名字判断:14 个新名字" (`report.md:160`): scoring coverage was partial, and the unscored rows were kept.

**已覆盖** = `config.known(cfg, term)` (`config.py:107-112`): substring match in both directions over the manual `known_terms` list — "what you have a page for, or never want reported". It is an editorial blocklist, not a market check. The artifact shows 无 for every row (`report.md:54-70`).

## 9. Q8 — Rows listed with zero search demand

1. **Every name row is in the table regardless of volume, and names never get a volume lookup.**
   `usecases.py:529`: `rows = [{"term": n, …, **vol.get(n, {})} for n in todo] + generic`, while `volumes()` was called only on `proposed` (`:526`). Artifact: `audio8 tts realistic air` — 估算日搜 **0**, 峰值 `0 vs 44.4`, 市场 US 0/DE 0/FR 0/JP 0, decision 跳过, still row 7 (`report.md:17`); `open h3 regenerate 2k` 19/day, `lfm3 audio` 11/day, also listed.
2. **The 候选新词 table (up to 20/day) has no demand column at all.** It is built from `named(cfg, lead)[:SHOWN]` (`report.py:405-407`); the columns are term, signal, name score, covered, variants, examples (`report.md:54`). Terms like `pika h3 flex` enter with "—" for the score and no volume check.
3. **`asks` quiet list**: jobs whose Ads volume is below 50 are printed as "ideas, not keywords" (`asks.py:208-209`).
4. **`cosearch` leads**: `other_names()` keeps rising names seen beside the read name and records them for the 14-day review with **no volume lookup** (`usecases.py:259-275`, `report.py:687-693`).
5. **`sidelights` / `tails`**: name long-tails and per-name evidence, printed without any demand test (`report.py:593-602`).

## 10. Structural reasons the output may not represent genuine new demand (ranked)

**1. The "generic term" is a supply-side rewrite of a launch, not an observation of demand.**
`SYSTEM` tells the model: "write the KEYWORD a keyword tool would list for it: the short head term people type into Google when they want that job done **and have never heard of this product**" (`usecases.py:90-92`). The model is asked to produce the *category* the launch belongs to, so for any video model it will produce `ai video generator` — the largest, oldest, most competitive term in the space. The only guard is `'do not guess'` plus the relevance screen's "would a page about NAME serve this search" (`usecases.py:185-186`), which is satisfied precisely when the term is the established category. Artifact: `ai video generator` — 246k/mo, KD 65, 4 pages already built, 4 advertisers — is printed as the *generic term behind* a 5-day-old HF model (`report.md:10`), with the vendor's own feature list as "原话" (`:36`).

**2. "新词?" measures 30 days of Trend movement, not novelty.**
`new = rose and base < 10` (`usecases.py:331`) with a 30-day baseline. It cannot see that a term existed in 2023 — and the one signal that can (`wordage`, 5-year range) is display-only and only consulted for the competition easing (`competition.py:147`). `image to video ai` is labelled 否 but is still a row of the "新词表"; a revived or seasonal term can be labelled 是. There is no gate anywhere on "this market already exists" — a 246k/mo term and a 57-day-old model share one table and one decision vocabulary.

**3. Volume and per-day are estimates with 2–10× error, then used as a hard 300/day threshold.**
`own_per_day = volume/30 × recent/anchor` (`usecases.py:390`) multiplies a bucketed, 1–2-month-old Ads figure by a 0–100 Trends ratio; names have no Ads volume at all and are priced against a median over 2–3 generic terms (`bench_daily`, `:393-408`), whose denominator `level` is a mean of the benchmark series in a *pair* query. A name at Trends level 1 vs 2 flips its estimate by 100% (`audio8` 0 vs `pika` 57). The 300 threshold (`:428`) is then applied to both estimators identically, so the decision boundary is noise for small terms and unreachable for them within the two readings they get.

**4. `观察` is an absorbing state for exactly the rows that matter.**
`flat + big → watch` and `crowded prioritize → watch` (`usecases.py:431`, `competition.py:193-194`) both hit established head terms permanently; `no_data → watch` (`:429`) catches everything Trends cannot resolve. Combined with `due()` reading a name at most twice (`:108-112`, `runs == 1`), a row that is 观察 today is not re-measured in a way that could ever make it 优先. In the artifact all eight rows are 观察 or 跳过 — none is 优先 — and the only 优先-capable category (rising + ≥300/day + not crowded) is structurally rare.

**5. HF trending checkpoints are treated as consumer product names.**
`READ_KINDS` includes `hf` and `x` with no consumer-intent filter (`usecases.py:560`); the gate is a proper-noun-ness score ≥0.8 (`:570`), which favours version strings (`qwen3.8-27b atx ai2`, 0.85). The judge prompt never mentions searchability (`judge.py:20-28`), and the screen asks only whether a page about the name would answer the keyword. Result: 21 of 35 lead rows are research checkpoints (`deepseek v4.1 flash 1017 nvfp4`, `sensenova loop`, `d1`), and 5/5 names read for keywords were HF models (`report.md:5`, `:75-95`).

**6. Established head terms crowd out the genuinely new terms, by design.**
`generic = sorted(..., key=lambda r: -r["volume"])[:c["trends_max"]]` (`usecases.py:527-528`) sorts candidates by Ads volume and keeps 10. Any old head term the model generates therefore occupies a slot ahead of a small new phrase; in this run 3 of 18 screened phrases survived the 50/mo gate, and all three were established (`ai video generator`, `image to video ai`, `text to video ai`), while 15 were dropped (`report.md:5`). The table's ratio of old-market rows to new-market rows is therefore biased upward by the ranking rule, not by the data.

**7. "原话" can be vendor copy, so the evidence column proves nothing about demand.**
The prompt demands "a short quote from the evidence showing people doing that job" (`usecases.py:101-102`), but the evidence bundle is 12 X posts (frequently the vendor's own launch thread — `x_accounts.labs` lists 27 vendor accounts, and `sources.py` accepts a single "sure" name at ≥100 likes, `sources.py:64-65`) plus the model card README. The artifact's three quotes are a spec sheet, a leaderboard claim and a benchmark ranking (`report.md:36-38`) — all three are the "only an announcement, prices or benchmarks" case the prompt says must return an empty list.

**8. No memory of emitted keywords, so the same old term returns as "today's finding".**
`usecases.json.gz` stores names only (`usecases.py:544-548`); `radar.db` stores terms but nothing consults it before rendering (`store.py:51-89`); `known_terms` is two manual entries and is not applied to the keyword table. A term can be printed on day N, re-derived on the name's second reading 3 days later, and again after the 30-day state prune — each time framed as what today's new name implies.

**9. Missing model output silently converts to "pass".**
`named()` defaults a missing judge score to 1.0 (`report.py:47`); `relevant()` defaults a missing screen score to 1.0 (`usecases.py:279`); `screen()` returns candidates untouched on API failure (`usecases.py:239-240`). A partial or failed LLM call therefore *widens* the table instead of narrowing it — visible in the artifact as 15 HF rows with 名字得分 "—" while the status line reports only 14 judged (`report.md:160`).

**10. `peak_vs gpts` is not comparable across rows, yet it is the column that looks most quantitative.**
`peak_vs` is a max and `bench_level` a mean of the *same* pair series (`usecases.py:420-421`), each query normalised to its own 0–100. Two rows in one table can read `90 vs 4.5` (7,777/day) and `32 vs 56.0` (57/day), so the column cannot be used to compare rows, and it does not encode a search count. The honest number (估算日搜) is one column to the left and carries all the error of §3.

---

### Worked example (artifact, `report.md:8-18`)

| keyword | type | behind | New? | est./day | now | decision |
|---|---|---|---|---|---|---|
| ai video generator | generic | pika h3 flex | 否 | 7777 | 没动 (US) | 观察 |
| image to video ai | generic | pika h3 flex | 否 | 1141 | 没动 (US) | 观察 |
| pika h3 flex | name | — | 是 | 57 | 维持 (US) | 观察 |
| text to video ai | generic | pika h3 flex | 否 | 286 | 没动 (US) | 跳过 |
| nvidia nemotron 3.5 transcribe | name | — | 是 | 28 | 回落 (US) | 跳过 |
| open h3 regenerate 2k | name | — | 否 | 19 | 没动 (US) | 跳过 |
| lfm3 audio | name | — | 否 | 11 | 没动 (US) | 跳过 |
| audio8 tts realistic air | name | — | 否 | 0 | 没动 (US) | 跳过 |

One 5-day-old video model produced three generic terms with 246k, 40.5k and ~10k monthly US searches, none of them new (`image to video ai` first drew searches in 2023-01), one of them with 1,060 pages already built — and the "new" column that could have flagged this is computed on 30 days of Trends, not on the five years of history the code already fetches.
