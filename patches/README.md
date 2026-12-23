# 补丁目录（v1.8.0 起）

小修不再整包发版：把改动过的代码文件打进签名补丁，放这里，客户端下次启动自动装。**版本号不动。**

## 发一个补丁

```powershell
$py = 'F:\AgentWorkspace\toolchain\python\envs\default\Scripts\python.exe'
$t  = 'F:\AgentWorkspace\projects\热点新闻\repo'
# 一行打包（自动算 sha256、签名、自验，并同时写 patches 与 docs/patches 两份）
& $py 'F:\AgentWorkspace\tools\热更打包.py' --app hotnews --seq <下一个序号> --repo $t `
    --files server.py --min-launcher 1.8.0 `
    --pubkey f6931bd24749559c36fc14aa8fcdedd638502fec39bb010ef505a120f9a2dfbd `
    --key 'F:\AgentWorkspace\secrets\raw\hotnews-ed25519.key'

# 2) 提交补丁三件套（zip 被 *.zip 忽略，要 -f）
git -C $t add patches docs/patches; git -C $t add -f patches/*.zip docs/patches/*.zip
git -C $t commit -m "patch: seq <n> 修 xxx"
```

## 规矩

- `seq` 必须比上一号大（客户端拒绝回滚）；**别删旧补丁**，老客户端要按序号追。
- 只放代码文件（server.py、app.py、patcher.py 这类）；配置、缓存、日志不进补丁。
- 补丁下载后**下次启动**才生效；启动后 20 秒自证健康，连着两次起不来会自动退回上一版。
- 打包用仓库外那把私钥（`F:\AgentWorkspace\secrets\raw\hotnews-ed25519.key`），公钥已在客户端里（`f6931bd2…`）。
- 本地验证：`python tools\热更通道自测.py`；真机滚动验证见 `F:\AgentWorkspace\tmp\hn-hotpatch-e2e` 的做法（`HOTNEWS_PATCH_BASE` 指本地 http.server，别用 C 盘临时目录）。

## 速榜候选池与请求成本（seq 12 起）

速榜（第三档「老仓加速」）吃的是**老仓池**：建库 30 天以上、近 7 天有推送。池子由**两路搜索**并起来，按仓库名去重：

| 路 | 查询 | 每轮抓多少 | 覆盖节奏 |
|---|---|---|---|
| 主池 | `stars:>=2000`，`sort=stars` | 第 1~4 页轮转，每页 ≤60 条 | 4 小时扫完一轮（400 条候选） |
| 中量级流 | 每 5000 星切一段（5k→30k 共 5 段），`stars:lo..hi`，`sort=stars` | 一段一页，每页 ≤100 条 | 5 小时把每段前 100 条过一遍；满覆盖 5 段×10 页 ≈ 2 天 |

**每轮（1 小时）成本**：2 次 search（主池 1 + 中量级 1）＋ ≤160 次逐仓 REST 星标核对（带 ETag，命中 304 不占额度）。带 PAT 是 5000/h、匿名 60/h，主池+中量级两路合计远在额度内；没有 PAT 时核对会在限流前自动 break，不影响出榜。

**游标落盘**：`%LOCALAPPDATA%\hotnews\oss_old_cache.json` 里的 `page`（主池页码）与 `mid_i`（中量级游标，页在外、段在内），重启不回退。

**两条走过没走通的路，别再踩**：

- `sort=updated`：一页全被「刚推过代码」的活跃大仓（chromium、cve list 之流）占满，按推送时间排 ≠ 按涨星排，中量级爆款照样进不来。
- 「同一条查询翻到第 22 页」：GitHub search **单查询最多 1000 条结果**，`page×per_page` 超了直接 403/422，所以必须切段。

**实测锚点（2026-12-23）**：`stars:5000..10000` 第 1 页 = 87 条、星标 9634~9998，含 `NVIDIA/NOCA`（★9.6k，一天 +2.5k，此前三榜全漏）。
