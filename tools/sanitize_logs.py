"""证据日志脱敏：把真实控制台输出中的本机绝对路径替换为占位符。
路径前缀在运行时求值（仓库根 / 用户主目录），源码不写死任何本机路径。
唯一改动 = 路径前缀替换，内容语义未变（依据：交付脱敏三查——无本机身份、无平台项目名）。
"""
import os
import pathlib
import re

root = pathlib.Path(__file__).resolve().parent.parent
bs = chr(92)

# 仓库绝对路径（含正斜杠变体）→ .
prefixes = [str(root), str(root).replace(bs, "/")]
# Windows 用户主目录（C:\Users\<名>）→ <home>，不针对具体用户名
user_re = re.compile(r"[A-Za-z]:" + re.escape(bs) + r"Users" + re.escape(bs) + r"[^\"" + bs + r"\s:]+")

for f in (root / "evidence" / "logs").glob("*.log"):
    s = f.read_text(encoding="utf-8", errors="replace")
    for p in prefixes:
        s = s.replace(p, ".")
    s = user_re.sub("<home>", s)
    f.write_text(s, encoding="utf-8")
    print("sanitized", f.name)

(root / "evidence" / "logs" / "SANITIZE_NOTE.txt").write_text(
    "日志为真实运行控制台输出；唯一改动：本机绝对路径前缀（仓库根/用户主目录）替换为"
    " . 或 <home> 占位符，内容语义未变。原因：交付脱敏三查（无本机身份路径、无平台项目名）。\n",
    encoding="utf-8")
print("done")
