"""读 Notion「留言箱」里有几条留言，写进 plant/count.json，小盆栽网页只读这个文件。

需要的环境变量：
  NOTION_TOKEN           Notion 内部集成的密钥（放在 GitHub 仓库的 Secrets 里，不会公开）
  NOTION_DATA_SOURCE_ID  留言箱的 ID（可选，默认就是你们的留言箱）
"""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

BJ = timezone(timedelta(hours=8))  # 北京时间

TOKEN = os.environ.get("NOTION_TOKEN", "").strip()
DS = os.environ.get("NOTION_DATA_SOURCE_ID", "").strip() or "3c869245-4acf-80b6-9bab-000b0e74dbf4"
DB = os.environ.get("NOTION_DATABASE_ID", "").strip() or "3c8692454acf801c8370e9eec595e205"
OUT = os.path.join(os.path.dirname(__file__), "..", "plant", "count.json")

if not TOKEN:
    print("还没设置 NOTION_TOKEN，跳过。"); sys.exit(0)


def post(url, body, version):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": f"Bearer {TOKEN}", "Notion-Version": version, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def count(url, version):
    """返回：总数、每人条数、最近一条的时间、每人每条留言的时间。"""
    total, by, cursor = 0, {}, None
    last, times, pending, people = "", {}, [], {}
    while True:
        body = {"page_size": 100}
        if cursor: body["start_cursor"] = cursor
        d = post(url, body, version)
        for page in d.get("results", []):
            total += 1
            who = ((page.get("properties", {}).get("发起人") or {}).get("select") or {}).get("name")
            if who: by[who] = by.get(who, 0) + 1
            t = page.get("created_time") or ""
            if t > last: last = t
            uid = (page.get("created_by") or {}).get("id")
            if who and uid: people.setdefault(uid, set()).add(who)
            if t:
                if who: times.setdefault(who, []).append(t[:16] + "Z")
                else: pending.append((uid, t[:16] + "Z"))
        if not d.get("has_more"):
            # 忘了选「发起人」的留言：按是谁新建的，归到那个人名下（只用于算连续，不改总数）；认不出来的放「未填」
            for uid, t in pending:
                ws = people.get(uid, ())
                times.setdefault(next(iter(ws)) if len(ws) == 1 else "未填", []).append(t)
            return total, by, last, times
        cursor = d["next_cursor"]


try:
    total, by, last, times = count(f"https://api.notion.com/v1/data_sources/{DS}/query", "2025-09-03")
except urllib.error.HTTPError as e:
    print("新版接口失败：", e.code, e.read()[:300].decode(errors="replace"))
    print("如果是 404：请确认在 Notion 里把留言箱「连接」给了这个集成。")
    # 旧版接口兜底：用数据库 ID
    total, by, last, times = count(f"https://api.notion.com/v1/databases/{DB}/query", "2022-06-28")

old = {}
try:
    with open(OUT, encoding="utf-8") as f: old = json.load(f)
except Exception: pass

# 只留最近 40 天每个人的留言时间（到分钟），用来算「两个人是不是都连续在留言」
cut = (datetime.now(timezone.utc) - timedelta(days=40)).strftime("%Y-%m-%dT%H:%MZ")
times = {k: sorted(x for x in v if x >= cut) for k, v in sorted(times.items())}
last = last[:19] + "Z" if last else ""

data = {"total": total, "by": by, "last": last, "times": times}
if all(old.get(k) == v for k, v in data.items()):
    print(f"没有变化：{total} 条"); sys.exit(0)

data["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False); f.write("\n")
print(f"更新：{old.get('total')} → {total} 条", by)
