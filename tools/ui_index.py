# -*- coding: utf-8 -*-
# 作者: 海风（kele551）   https://github.com/kele551/hotnews
"""设计令牌索引：把「颜色/字号只认一份出处」这件事写进 AGENTS.md，让 AI 助手照着做。

【为什么有这个脚本】学 Meta Astryx 的做法 —— 它让 CLI 把组件索引、令牌、模板写进
项目的 AGENTS.md，助手一开就读到准确值，而不是凭记忆猜组件属性和色号。
这个仓库的结构是同构的：页面令牌在 `static/index.html` 的 `:root`（暗色档）和
`[data-theme="light"]`（亮色档）里，`server.py` 的 `CONSOLE_TOKENS` 是气泡用的镜像。
镜像一旦没跟上页面，气泡和页面就不是同一套色 —— 2026-12-23 实测就漂了：
暗色档 `--txt-3` 页面 #8b95a3 / 镜像 #76818f，`--danger` 页面 #ff6b70 / 镜像 #f2555a
（ff93146 那次只改了页面，镜像漏了，`tests/test_balloon_layout.py` 因此长期红一条）。

用法：
  python tools\\ui_index.py init     # 生成/刷新 AGENTS.md 里的受管块（幂等，可反复跑）
  python tools\\ui_index.py check    # 校验受管块是否过期 + 页面与 CONSOLE_TOKENS 是否一致
  python tools\\ui_index.py tokens   # 只打印令牌表

退出码：0 一切正常；1 有过期或漂移（`check` 可以直接当闸门用）。
"""
import ast
import hashlib
import io
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # tools/ 的上一级才是 repo
HTML = os.path.join(BASE, "static", "index.html")
SERVER = os.path.join(BASE, "server.py")
AGENTS = os.path.join(BASE, "AGENTS.md")

BEGIN = "<!-- UI:TOKENS:START"          # 行尾带 sha256=… -->
END = "<!-- UI:TOKENS:END -->"
BLOCK_TITLE = "## 设计令牌索引（`tools/ui_index.py` 生成，别手改）"

# CSS 令牌名 → CONSOLE_TOKENS 的键：去掉前缀 `--`、去掉连字符（--txt-2 → txt2）
def _key(css_name):
    return css_name.lstrip("-").replace("-", "").lower()


def _parse_block(src, start_marker):
    """取 start_marker 起的第一个 {…} 花括号块里的 --name:value; 对。"""
    i = src.find(start_marker)
    if i < 0:
        return None
    j = src.find("{", i)
    if j < 0:
        return None
    depth, k = 0, j
    while k < len(src):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                break
        k += 1
    body = src[j + 1:k]
    out = {}
    for m in re.finditer(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", body, re.I):
        out[m.group(1)] = m.group(2).strip()
    return out or None


def page_tokens():
    """从 index.html 读两档令牌。带 `--card` 的那块 `:root` 才是设计令牌块。"""
    src = open(HTML, encoding="utf-8").read()
    dark = None
    for m in re.finditer(r":root\s*\{", src):
        blk = _parse_block(src, m.group(0))
        if blk and "--card" in blk:
            dark = blk
            break
    light = _parse_block(src, '[data-theme="light"]')
    return dark or {}, light or {}


def mirror_tokens():
    """从 server.py 的 CONSOLE_TOKENS 读镜像（用 ast 取值，不 exec）。"""
    tree = ast.parse(open(SERVER, encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "CONSOLE_TOKENS" for t in node.targets):
            return ast.literal_eval(node.value)
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "CONSOLE_TOKENS":
            return ast.literal_eval(node.value)
    return {}


def diffs(dark, light, mirror):
    """页面 vs 镜像的差异：[('dark', '--txt-3', '#8b95a3', '#76818f'), …]"""
    out = []
    for theme, blk in (("dark", dark), ("light", light)):
        mir = mirror.get(theme) or {}
        for css_name, val in blk.items():
            k = _key(css_name)
            if k in mir and str(mir[k]).lower() != str(val).lower():
                out.append((theme, css_name, val, mir[k]))
    return out


def build_block(dark, light, page_sha):
    rows = []
    for css_name in dark:
        d = dark.get(css_name, "-")
        l = light.get(css_name, "-")
        rows.append("| `%s` | `%s` | `%s` |" % (css_name, d, l))
    body = "\n".join([
        BLOCK_TITLE,
        "",
        "- 出处：`static/index.html` 的 `:root`（暗色档）与 `[data-theme=\"light\"]`（亮色档）",
        "- 镜像：`server.py` 的 `CONSOLE_TOKENS`（气泡取色），**必须逐字跟随页面**；"
        "`tests/test_balloon_layout.py` 在闸",
        "- 改色/改字号：只改页面那两块 → `python tools\\ui_index.py init` 刷新本块 → 跑测试；"
        "**别在页面或气泡里写死色号**",
        "- 自检：`python tools\\ui_index.py check`（块过期、页面与镜像漂移都会报出来并退 1）",
        "- 令牌 `--src-*` 是来源标签的 HSL 参数（`hsl(var(--sh) var(--src-s) var(--src-l))`），不是色号",
        "",
        "| 令牌 | 暗色档 | 亮色档 |",
        "|---|---|---|",
    ] + rows)
    sha = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
    return "<!-- UI:TOKENS:START sha256=%s page=%s -->\n%s\n%s" % (sha, page_sha, body, END), sha


def page_sha():
    return hashlib.sha256(open(HTML, "rb").read()).hexdigest()[:12]


def main(argv):
    cmd = (argv[1] if len(argv) > 1 else "check").lower()
    dark, light = page_tokens()
    if not dark:
        print("  ✗ index.html 里没找到设计令牌块（带 --card 的 :root）")
        return 1
    block, sha = build_block(dark, light, page_sha())
    mark = mirror_tokens()
    bad = diffs(dark, light, mark)

    if cmd == "tokens":
        print(block.split("\n", 1)[1])
        return 0

    if cmd == "check":
        cur = open(AGENTS, encoding="utf-8").read() if os.path.exists(AGENTS) else ""
        m = re.search(re.escape(BEGIN) + r"[^>]*-->", cur)
        ok = True
        if not m:
            print("  ✗ AGENTS.md 里没有令牌受管块 —— 跑 `python tools\\ui_index.py init`")
            ok = False
        else:
            old = m.group(0)
            if "sha256=%s" % sha not in old:
                print("  ✗ 受管块过期（令牌或页面变了，块没刷新）—— 跑 init")
                print("    块里：%s" % old)
                ok = False
            else:
                print("  ✓ 受管块与当前令牌一致（sha256=%s）" % sha)
        if bad:
            ok = False
            print("  ✗ 页面与 CONSOLE_TOKENS 漂移 %d 处：" % len(bad))
            for theme, name, pv, mv in bad:
                print("    %-5s %-12s 页面 %s ≠ 镜像 %s" % (theme, name, pv, mv))
        else:
            print("  ✓ 页面与 CONSOLE_TOKENS 逐字一致（%d 个令牌）" % len(dark))
        return 0 if ok else 1

    if cmd == "init":
        cur = open(AGENTS, encoding="utf-8").read() if os.path.exists(AGENTS) else ""
        m = re.search(re.escape(BEGIN) + r".*?" + re.escape(END), cur, re.S)
        if m:
            new = cur[:m.start()] + block + cur[m.end():]
            action = "已刷新"
        else:
            sep = "" if cur.endswith("\n\n") else ("\n" if cur.endswith("\n") else "\n\n")
            new = cur + sep + block + "\n"
            action = "已追加"
        open(AGENTS, "w", encoding="utf-8", newline="").write(new)
        print("  %s受管块（sha256=%s，%d 个令牌）→ %s" % (action, sha, len(dark), AGENTS))
        if bad:
            print("  ⚠ 顺手发现页面与镜像漂移 %d 处，`check` 会退 1，先修再提交" % len(bad))
        return 0

    print("用法：python tools\\ui_index.py [init|check|tokens]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
