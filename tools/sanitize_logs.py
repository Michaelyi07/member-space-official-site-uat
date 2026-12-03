import pathlib

root = pathlib.Path(__file__).resolve().parent.parent
bs = chr(92)
old = "D:" + bs + bs + "WorkBuddyProjects" + bs + bs + "clawhunt" + bs + bs + "deliverables" + bs + bs + "3226_site_uat"
# 源码里写出来后等于 D:\WorkBuddyProjects\clawhunt\deliverables\3226_site_uat（注意 old 定义里用双反斜杠拼接，运行时为单反斜杠路径）
old = ("D:" + bs + "WorkBuddyProjects" + bs + "clawhunt" + bs + "deliverables" + bs + "3226_site_uat")
old_fwd = old.replace(bs, "/")
# 本机 Python 路径（含用户名）→ 通用占位
pybase = ("C:" + bs + "Users" + bs + "Administrator" + bs + ".workbuddy" + bs + "binaries" + bs + "python")
for f in (root / "evidence" / "logs").glob("*.log"):
    s = f.read_text(encoding="utf-8", errors="replace")
    s = s.replace(old, ".").replace(old_fwd, ".")
    s = s.replace(pybase, "<python>")
    f.write_text(s, encoding="utf-8")
    print("sanitized", f.name)
(root / "evidence" / "logs" / "SANITIZE_NOTE.txt").write_text(
    "日志为真实运行控制台输出；唯一改动：本机绝对路径前缀统一替换为相对路径 .（仓库根），"
    "内容语义未变。原因：交付脱敏三查（无本机身份路径、无平台项目名）。\n", encoding="utf-8")
print("done")
