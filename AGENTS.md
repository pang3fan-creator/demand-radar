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
- `monitor.py` 是 $0，随便跑。`judge.py` 每词 $0.006–0.008，跑之前先确认。

## 密钥

`.env`（已 ignore，模板见 `.env.example`）。脚本自己读，不用 export。
