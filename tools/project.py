"""Offline, read-only handoff checks. No private database or network needed."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PHASES = {f"P{i}" for i in range(11)}
METRICS = set("目录 页面身份 源码 展开 模板 模块 重定向 媒体 原件 表格 术语 翻译 人审 增量 发布".split())
CLOSED = {"verified", "accepted"}
STATES = CLOSED | {"planned", "active", "sample", "review", "blocked", "deferred"}
REQUIRED = ["README.md", "AGENTS.md", "NOTICE.md", "docs/sources/warframe-wiki.md"] + [
    f"docs/{name}.md" for name in
    "HANDOFF ARCHITECTURE ROADMAP LIFECYCLE ACCEPTANCE RECOVERY DECISIONS P0".split()]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"重复字段 {key}")
        obj[key] = value
    return obj


def load(root=ROOT):
    def read(name):
        return json.loads((root / "project" / name).read_text("utf8"), object_pairs_hook=unique)
    return read("state.json"), read("milestones.json")


def validate(s, rows, root=ROOT):
    def file(name, base=root):
        require(isinstance(name, str) and name and not Path(name).is_absolute(), "需要相对路径")
        p = (base / name).resolve()
        require(p.is_relative_to(root) and not any(x.startswith(".") for x in p.relative_to(root).parts)
                and p.is_file() and p.stat().st_size, f"缺失或非公开入口 {name}")
        return p

    def nonempty(x):
        return isinstance(x, str) and x.strip()

    for name in REQUIRED:
        p = file(name)
        if name not in ("README.md", "NOTICE.md"):
            for link in re.findall(r"\]\(([^)]+)\)", p.read_text("utf8")):
                if not link.startswith(("https://", "http://", "#")):
                    file(link.split("#")[0], p.parent)
    require(s["schema"] == 1 and s["project"] == "Ws-Web-wiki", "项目或格式错误")
    date.fromisoformat(s["updated"])
    require(set(s["phases"]) == PHASES and all(map(nonempty, s["phases"].values())), "阶段不全")
    require(nonempty(s["next"]) and isinstance(s["blockers"], list)
            and all(map(nonempty, s["blockers"])), "下一步或阻塞格式错误")
    items = {}
    for row in rows:
        key, state = row["id"], row["status"]
        require(re.fullmatch(r"P(?:10|[0-9])-M[0-9]{2,}", key) and key not in items, f"编号异常 {key}")
        require(state in STATES and nonempty(row["name"]), f"状态或名称异常 {key}")
        if state in CLOSED | {"sample", "review"} or "evidence" in row:
            file(row.get("evidence"))
        if state == "accepted":
            require(nonempty(row.get("acceptance")), f"缺少确认依据 {key}")
            date.fromisoformat(row.get("accepted_on", ""))
        if key in {"P0-M11", "P0-M12"}:
            require(state != "verified", f"{key} 必须独立接手或人工确认")
        items[key] = row
    require({k.split("-")[0] for k in items} == PHASES, "缺少阶段里程碑")
    require(all(f"P0-M{i:02d}" in items and f"P1-M{i:02d}" in items for i in range(1,13)),
            "缺少 P0/P1 基线编号")
    for gate in ("P0-M11", "P0-M12"):
        require(items[gate]["status"] != "deferred", f"不可跳过 {gate}")
    if items["P0-M12"]["status"] == "accepted" or s["current"] == "P0-M12":
        require(items["P0-M11"]["status"] == "accepted", "独立接手未通过")
    cur = s["current"]
    pending = [k for k, r in items.items() if r["status"] not in CLOSED | {"deferred"}]
    require((cur in pending) if pending else cur is None, "接手指针与未完成项冲突")
    if cur in {"P0-M11", "P0-M12"}:
        require(all(items[f"P0-M{i:02d}"]["status"] in CLOSED for i in range(1, 11)), "P0 基线未验证")
    if cur:
        phase = int(cur.split("-")[0][1:])
        require(all(int(k.split("-")[0][1:]) >= phase for k in pending), "前序阶段未关闭")
        require(items[cur]["status"] != "blocked" or s["blockers"], "缺少阻塞原因")
    require(set(s["coverage"]) == METRICS, "覆盖维度缺失")
    for key, m in s["coverage"].items():
        if m is None:
            continue
        require(all(type(m[k]) is int and m[k] >= 0 for k in
                    ("done", "total", "failed", "excluded", "unknown")), f"{key} 数量异常")
        require(m["done"] + m["failed"] + m["unknown"] <= m["total"], f"{key} 超过分母")
        require(nonempty(m["source"]) and nonempty(m["version"]), f"{key} 来源或版本缺失")
        date.fromisoformat(m["observed"])
        file(m["evidence"])
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["handoff", "check", "status", "next", "coverage"])
    cmd = parser.parse_args().command
    try:
        s, rows = load()
        items = validate(s, rows)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        print(f"检查失败，请核对项目状态及证据：{e}", file=sys.stderr)
        return 1
    cur = s["current"]
    if cmd == "check":
        print(f"记录结构与入口通过，{len(items)} 项。未验证私人数据、上游或人工结论。")
    elif cmd == "coverage":
        for k, m in s["coverage"].items():
            print(k, "未核" if m is None else json.dumps(m, ensure_ascii=False))
    else:
        print(s["project"], s["updated"], "当前", cur or "无")
        if cur:
            print(items[cur]["name"], items[cur]["status"])
        if cmd == "handoff":
            print("工程记录与入口检查通过。先读 AGENTS.md、docs/HANDOFF.md。")
            if cur:
                print("阶段", s["phases"][cur.split("-")[0]])
                print("依据", items[cur].get("evidence", "docs/ROADMAP.md"))
            print("验收 docs/ACCEPTANCE.md · 决策 docs/DECISIONS.md · 恢复 docs/RECOVERY.md")
            print("覆盖未核", sum(v is None for v in s["coverage"].values()), "/", len(METRICS))
            print("仅核工程记录。请另核 Git 与现场，下一项不自动授予执行权限。")
        if cmd == "status":
            for key, name in s["phases"].items():
                group = [r for r in rows if r["id"].split("-")[0] == key]
                print(key, name, " ".join(r["id"].split("-")[1] + "=" + r["status"] for r in group))
        print("下一步", s["next"])
        for x in s["blockers"]:
            print("待解决", x)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
