"""检查 Markdown 里的相对链接是否指向真实文件（CI 用，零第三方依赖）。

跳过：外链（http/https/mailto）、纯锚点、代码块内的示例、第三方快照目录。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parents[1]

SKIP_DIRS = {".git", ".venv", "venv", "third_party", "build", "install", "log",
             "node_modules", "__pycache__", ".pytest_cache", "assets"}
SKIP_SCHEMES = ("http://", "https://", "mailto:", "tel:", "ftp://", "data:")

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


def iter_markdown(root: Path):
    for path in sorted(root.rglob("*.md")):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        yield path


def strip_code_blocks(text: str) -> str:
    lines, in_fence, kept = text.splitlines(), False, []
    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            kept.append(line)
    return "\n".join(kept)


def targets(text: str):
    for raw in LINK_RE.findall(strip_code_blocks(text)):
        target = raw.strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        target = target.split(" ")[0]  # 去掉可选的 title
        if not target or target.startswith("#"):
            continue
        if target.lower().startswith(SKIP_SCHEMES):
            continue
        if target.startswith("/"):
            continue  # 站点绝对路径，本项目不用
        yield unquote(target.split("#", 1)[0])


def main() -> int:
    broken = []
    for md in iter_markdown(REPO_ROOT):
        for target in targets(md.read_text(encoding="utf-8")):
            if not target:
                continue
            resolved = (md.parent / target).resolve()
            if not resolved.exists():
                broken.append((md.relative_to(REPO_ROOT), target))

    if broken:
        print(f"❌ 发现 {len(broken)} 个失效的相对链接：")
        for md, target in broken:
            print(f"   {md}: {target}")
        return 1

    print("✅ Markdown 相对链接全部有效")
    return 0


if __name__ == "__main__":
    sys.exit(main())
