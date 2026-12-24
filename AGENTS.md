# AGENTS.md —— 给 AI 编程助手的协作说明（热点新闻 hotnews）

> 这份文件面向用 AI 助手（Claude Code / Codex / Cursor / DSH 等）改这个仓库的人。
> **动手前先读 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**（结构、改哪儿、怎么验）；
> ⚠ 动**升级链路**（`version.json` / `updater.py`）之前，先读 [CONTRIBUTING.md](docs/CONTRIBUTING.md) 第 5.2 节的两条红线。

## 这是什么

本机网页应用：`app.py` 选端口起服务 → `server.py`（FastAPI，约 7000 行）抓取、去重、国内/国际分流、翻译、图片代理 →
页面在 `static/`；`updater.py` 负责在线升级（`version.json` + **Ed25519 签名**校验）。

**合规底线**：只聚合**公开的标题与链接**，不存储、不转载正文，每条保留原文跳转；
不做新闻采编发布；用户数据不采集不上传；数据源默认只用境内权威媒体
（**新闻内容源**只有两家境外娱乐媒体这一个例外；另有一栏非新闻的「开源热榜」走 GitHub 官方接口，
两处都登记在 `docs/COMPLIANCE.md` 第 7 节（7.1 / 7.3），各有可一键关闭的总开关 `INTL_ENT_OVERSEAS` / `OSS_ENABLED`）。

## 环境与命令

```powershell
pip install -r requirements.txt
python app.py                        # 跑起来（浏览器自动打开，默认 8000 起找端口）
python -m py_compile server.py app.py updater.py
python build.py --list               # 打包清单核对（不该出现历史 exe / 调试快照 / PyInstaller 中间目录）
python build.py                      # 打包
python tools/preflight_release.py    # 发版前自检（发布前必须全绿；含真机语料断言）
```

## 禁区（先看这里，再改）

1. **`version.json` 的 `launcher` 段只能在 exe 定型之后写**。`build_exe.spec` 会把这份文件
   打进 exe，而打包只读它的 `version` 字段；如果打包前先写 `launcher.sha256`，那个值就是
   "本 exe 的哈希"，一改文件 exe 又变 —— 自引用死循环。所以发版顺序是「打包 → 算真实
   sha256/size → 补写完整版 `version.json` → 重签 → 提交」，不是「先写好清单再打包」。
2. **绝对不要强推（`git push -f`）任何远端任何分支**。线上 `main` 的完整版 `version.json`
   与它的 `.sig` 就是**所有已装用户的升级数据**，冲掉 = 在线升级当场失效（历史教训来自
   老仓库 `master`：它比本地多两个提交，正是这两份文件）。发布顺序见 CONTRIBUTING 5.2。
3. **替换脚本 `hotnews_update.vbs` 必须写成 UTF-16**（写成 UTF-8 带 BOM 会让 Windows Script Host 报错，升级整个失效）。
4. **分流口径不要随手改**：国际栏**不收主体是中国**的稿件；纯外国宏观财经从国内财经挪到国际财经。
   改了判据请在 `tools/preflight_release.py` 的真机语料断言里补一条（红了必须能解释为什么）。
5. **对外文案红线词**：绕过 / 翻墙 / 梯子 / 科学上网 / 墙 / 破解 / 屏蔽 —— 一个都不要出现。
6. **用户可见文案不要出现"参赛 / 评委 / 组委会"**这类内部字样。
7. **行尾**：入库/检出一律 **LF**（`.gitattributes` 已固定），**只有 `说明.txt` 保持 CRLF**；不要整文件重写行尾。
8. **署名与产品名不要改**：`海风（kele551）`；产品名「热点新闻 hotnews」。
9. **仓库里不许出现本机路径、私人邮箱、令牌**（`tools/preflight_release.py` 的 ⑥ 节会拦，且已把 `tools/*.py` 一起纳入扫描）。
10. **严禁向 Gitee 推送任何内容**（代码 / tag / Release 附件）：该仓库早已被平台禁止上传（内容审查返回 451），
    `git push gitee ...` 一律不许执行，上传附件、重发 Release 同样不许。2026-11-11 线上仓库已全部清空，
    本机 `gitee` remote 与跟踪引用也已全部删除、禁止再添加 —— **它既不是对照平台，也不是可推目标**。
    实际推送目标一律以 `git remote -v` 实测为准（现 GitHub remote 叫 `origin`；`gitcode` 是纯 Pull 被动镜像，不主动 push），别照抄下面「平台」一节的历史命令。

## 提交与验收

- 提交信息：中文，`类型: 说明`（`fix:` / `feat:` / `docs:` / `chore:`），**一次一件事**；
- **版本号只在发版时改**；
- 加分/换源这类改动，请在 PR / 回复里附**实测三连**：能连通、带图（短边 ≥300）、有当天或近日内容；
- 界面/口径类改动，说明你**怎么验证的**（跑了哪条命令、看了哪个栏目）。

## 平台（只发 GitHub；GitCode/AtomGit 纯 Pull 被动镜像）

代码主线与对外地址、Release、附件、升级源与下载直链**一律只走 GitHub**。
**GitCode（=AtomGit）是纯 Pull 被动镜像**：不建版、不传附件、不验真、不主动 push；Gitee 早已禁推（451）。

```powershell
# 远端名字按本机 config 为准：origin=GitHub 主源（本机 remote 名叫 origin）
# ⛔ GitCode/AtomGit 只被动跟随，严禁 `git push gitcode ...`；
# ⛔ Gitee 早已禁止上传（451），严禁 `git push gitee ...`，也严禁往它传附件 / 发 Release；
#    线上仓库已清空、本机 remote 与跟踪引用已删除且禁止再添加；对外文案里也不要写它的地址。
#    推之前一律先 `git remote -v` 看现存远端。
git push origin main --tags                     # GitHub（唯一可推目标）
```

只推 GitHub；GitCode 镜像由其侧自行 Pull 跟随，本机不对它做任何写入。

## 任务从哪来

GitHub Issues 里带 `good first issue` / `help wanted` 标签的条目，每条都写了**验收标准**。
仓库里还有一份机器可读的任务清单 [TASKS.md](TASKS.md)。

---

## English summary (for AI agents)

- **What it is**: a local web app — `app.py` picks a port and starts `server.py` (FastAPI, ~7000 lines) which
  fetches, de-duplicates, splits domestic/international, translates and proxies images; the UI lives in
  `static/`; `updater.py` handles signed online updates.
- **Run / verify**: `python app.py` · `python -m py_compile server.py app.py updater.py` ·
  `python build.py --list` · `python tools/preflight_release.py` (the release gate — must be all green).
- **Never**:
  - **don't hand-edit `version.json` before building** — `launcher.url/sha256/size` are written
    *after* the exe is final (the exe bundles this file, so writing its own hash first is a loop);
  - **never push anything to Gitee** (code / tags / release assets): that repo is banned from uploads (451);
    `git push gitee ...` is forbidden; no Gitee remote or tracking ref remains locally (removed 2026-11-11,
    online repos deleted) and it must never be re-added. Check `git remote -v` for the actual push targets;
  - **never force-push** (`git push -f`) any remote/branch: the full signed `version.json` (+`.sig`)
    on `main` is the update data every installed client reads;
  - write `hotnews_update.vbs` as **UTF-16** (UTF-8 with BOM makes Windows Script Host fail and breaks updates);
  - change the domestic/international rules casually — the release gate asserts them with a real corpus;
  - rewrite line endings wholesale (this repo stores **LF**, except `说明.txt` which stays CRLF);
  - introduce local machine paths, private emails or tokens into the repo;
  - banned wording anywhere: 绕过 / 翻墙 / 梯子 / 科学上网 / 墙 / 破解 / 屏蔽.
- **Commits**: one change per commit, Chinese conventional prefixes (`fix:` / `feat:` / `docs:` / `chore:`),
  and state how you verified it (which command, which column).
- **Backlog**: [TASKS.md](TASKS.md) and issues labelled `good first issue`.

<!-- UI:TOKENS:START sha256=4be254f9b50ffc96 page=21afd0d251b0 -->
## 设计令牌索引（`tools/ui_index.py` 生成，别手改）

- 出处：`static/index.html`、`static/intl.html` 里的 `:root`（暗色档）与 `[data-theme="light"]`（亮色档），**只改这里**
- 镜像（代码里取色用的副本）必须逐字跟随页面。改完跑 `init` 刷本块，再跑 `check` 过闸
- **别在页面或代码里写死色号**：要新色就加令牌，要改色就改令牌
- 自检：`python tools\ui_index.py check`（块过期 / 跨副本漂移都会报出来并退 1）

| 令牌 | index.html·暗 | index.html·亮 | intl.html·暗 | intl.html·亮 | 镜像·镜像 server.py·暗 |
|---|---|---|---|---|---|
| `--bg` | `#171a20` | `#f3f5f9` | `#171a20` | `#f3f5f9` | - |
| `--card` | `#20252d` | `#ffffff` | `#20252d` | `#ffffff` | `#20252d` |
| `--accent` | `#ef6a3a` | `#c94a1a` | `#ef6a3a` | `#c94a1a` | `#ef6a3a` |
| `--accent-ink` | `#2a0f05` | `#fff` | `#2a0f05` | `#fff` | - |
| `--accent_ink` | - | - | - | - | `#2a0f05` |
| `--bg-1` | `#1c2027` | `#e9edf4` | `#1c2027` | `#e9edf4` | - |
| `--card-2` | `#262d37` | `#f7f9fc` | `#262d37` | `#f7f9fc` | - |
| `--card2` | - | - | - | - | `#262d37` |
| `--danger` | `#ff6b70` | `#d13438` | `#ff6b70` | `#d13438` | `#ff6b70` |
| `--font` | `"Manrope","Geist","Microsoft YaHei UI","Microsoft YaHei","PingFang SC",system-ui,sans-serif` | - | `"Manrope","Geist","Microsoft YaHei UI","Microsoft YaHei","PingFang SC",system-ui,sans-serif` | - | - |
| `--fs-body` | `13px` | - | `13px` | - | - |
| `--fs-h` | `14px` | - | `14px` | - | - |
| `--fs-meta` | `12px` | - | `12px` | - | - |
| `--fs-micro` | `11px` | - | `11px` | - | - |
| `--fs-title` | `20px` | - | `20px` | - | - |
| `--info` | `#4f8cff` | `#1a5fd0` | `#4f8cff` | `#1a5fd0` | `#4f8cff` |
| `--line` | `#303844` | `#e2e7ef` | `#303844` | `#e2e7ef` | `#303844` |
| `--line-2` | `#3e4856` | `#d3dae5` | `#3e4856` | `#d3dae5` | - |
| `--line2` | - | - | - | - | `#3e4856` |
| `--mono` | `"Cascadia Mono",Consolas,"Courier New",monospace` | - | `"Cascadia Mono",Consolas,"Courier New",monospace` | - | - |
| `--ok` | `#3ecf8e` | `#12a150` | `#3ecf8e` | `#12a150` | `#3ecf8e` |
| `--r-btn` | `8px` | - | `8px` | - | - |
| `--r-card` | `10px` | - | `10px` | - | - |
| `--r-pill` | `999px` | - | `999px` | - | - |
| `--shadow-1` | `0 1px 0 rgba(0,0,0,.18)` | `0 1px 0 rgba(16,30,54,.04)` | `0 1px 0 rgba(0,0,0,.18)` | `0 1px 0 rgba(16,30,54,.04)` | - |
| `--shadow-2` | `0 14px 40px rgba(0,0,0,.45)` | `0 18px 40px rgba(20,34,60,.14)` | `0 14px 40px rgba(0,0,0,.45)` | `0 18px 40px rgba(20,34,60,.14)` | - |
| `--src-b` | `36%` | `74%` | `36%` | `74%` | - |
| `--src-bg` | `.12` | `.08` | `.12` | `.08` | - |
| `--src-l` | `70%` | `33%` | `70%` | `33%` | - |
| `--src-s` | `50%` | `56%` | `50%` | `56%` | - |
| `--src_a` | - | - | - | - | `0.12` |
| `--src_b` | - | - | - | - | `36` |
| `--src_l` | - | - | - | - | `70` |
| `--src_s` | - | - | - | - | `50` |
| `--sw-knob` | `#fff` | `#fff` | - | - | - |
| `--top-h` | `64px` | - | - | - | - |
| `--txt` | `#e7ebf1` | `#17202b` | `#e7ebf1` | `#17202b` | `#e7ebf1` |
| `--txt-2` | `#a3aebe` | `#5b6675` | `#a3aebe` | `#5b6675` | - |
| `--txt-3` | `#8b95a3` | `#8a96a5` | `#8b95a3` | `#8a96a5` | - |
| `--txt2` | - | - | - | - | `#a3aebe` |
| `--txt3` | - | - | - | - | `#8b95a3` |
| `--warn` | `#f0b429` | `#a86f00` | `#f0b429` | `#a86f00` | `#f0b429` |
<!-- UI:TOKENS:END -->
