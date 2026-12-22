# demand-radar — agent 说明

挖「最早、刚要起来」的英文新需求词，只做普通人用的工具。方法、判据、已否掉的方向都在
[`README.md`](README.md)，先读它。

## 文档

- 文档只在 `docs/`。根目录只有 `README.md`（索引）和本文件。
- `README.md` 的「文档」表是唯一入口。新增、改名、删除 `docs/` 下的页面，同一次改动里同步那张表。
- 每个 `docs/` 页面第一行回链 `README.md`。
- **改行为就改文档，同一个提交。** 代码和文档对不上时，先假设文档是承诺、代码是违约。
- 一页一件事。装了两件互不相干的事就拆开，拆完在入口表加一行。

## 别跑

- `radar-probe/newdomains.py` —— 已证伪，DataForSEO 不收录新注册空站。
- 去水印方向 —— 已否，理由在 `README.md`「否掉的方向」。

## 钱

- 付费脚本跑完记 `radar-probe/spend.md`（跑 `spend.py`）。
- 不信脚本自报的 cost，以 AISA 日账 + 接口读数为准。
- `monitor.py` **$0**（2026-12-16 砍掉了唯一的付费趋势层，换成免费的 YouTube 层）。`judge.py` 每词 $0.006–0.008，跑之前先确认。

## 不确定就问哥飞 SEO Agent

流程、判据、数据口径**不确定的时候不要凭记忆猜**，用 `seo-webcafe` 技能去问
`seo.web.cafe` 的 SEO Agent——它是这套方法论的来源，2026-11-21 那次复评直接改掉了
我们两条判据（量不能当闸门、专门站数不能当阈值）。

问法：把当前的做法摊开给它评判，要它指「哪里错、顺序对不对、最可能死在哪一步」，
不要让它复述方案。它给的结论连同证据一起落进 `docs/`。

**它收费**：一次提问约 10–80 分（走每日赠送额度，北京时间 8:00 重置），
问之前想清楚，别拿它做闲聊。

**ego-browser 的 profile 已经登录着 seo.web.cafe**（杨肃观 VIP）。如果某个页面显示
「游客额度已用完」或看不到「赠送剩 N」，先回到首页或 reload 再看一次，别直接当成掉登录、
把手交回给主人。2026-12-11 就这样白等过一次。

## 密钥

`GITHUB_TOKEN`、`AISA_API_KEY` 在 macOS 登录钥匙串里，一项一把
（`account` 是 `$USER`），取法：`security find-generic-password -a "$USER" -s <名字> -w`。
不再放 `.env`。`radar-probe/env.py` 的 `load()` 会自动从钥匙串补，脚本自己读，不用 export。

**Cloudflare 两项合在一条 `CLOUDFLARE_CREDENTIALS_JSON` 里**（2026-12-22 起）：一行 JSON，
字段 `CLOUDFLARE_ACCOUNT_ID`、`CLOUDFLARE_API_TOKEN`。`load()` 优先读它，拆成两个环境变量；
读不到才退回旧的 `CLOUDFLARE_API_TOKEN` 单条。所以旧条目删了也不影响本项目。

其余 key（GOANYAPI_API_KEY、APIFY_TOKEN 等）还在 `.env`（已 ignore，模板见 `.env.example`）。

`.env` 里若还留着这些 key 的同名键，`load()` 会跳过，以钥匙串为准（2026-12-14 清掉了旧值）。
同一天顺手修了 `spend.py` 单独跑报「读不到用量」：它从没调过 `env.load()`，
环境变量和 `~/.aisa/key` 都没有就取不到 key，跟钥匙串无关。
