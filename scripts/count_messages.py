"""读 Notion「留言箱」里有几条留言，写进 plant/count.json，小盆栽网页只读这个文件。

需要的环境变量：
  NOTION_TOKEN           Notion 内部集成的密钥（放在 GitHub 仓库的 Secrets 里，不会公开）
  NOTION_DATA_SOURCE_ID  留言箱的 ID（可选，默认就是你们的留言箱）
"""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime, timezone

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
    total, by, cursor = 0, {}, None
    while True:
        body = {"page_size": 100}
        if cursor: body["start_cursor"] = cursor
        d = post(url, body, version)
        for page in d.get("results", []):
            total += 1
            who = ((page.get("properties", {}).get("发起人") or {}).get("select") or {}).get("name")
            if who: by[who] = by.get(who, 0) + 1
        if not d.get("has_more"): return total, by
        cursor = d["next_cursor"]


try:
    total, by = count(f"https://api.notion.com/v1/data_sources/{DS}/query", "2025-09-03")
except urllib.error.HTTPError as e:
    print("新版接口失败：", e.code, e.read()[:300].decode(errors="replace"))
    print("如果是 404：请确认在 Notion 里把留言箱「连接」给了这个集成。")
    # 旧版接口兜底：用数据库 ID
    total, by = count(f"https://api.notion.com/v1/databases/{DB}/query", "2022-06-28")

old = {}
try:
    with open(OUT, encoding="utf-8") as f: old = json.load(f)
except Exception: pass

if old.get("total") == total and old.get("by") == by:
    print(f"没有变化：{total} 条"); sys.exit(0)

data = {"total": total, "by": by, "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False); f.write("\n")
print(f"更新：{old.get('total')} → {total} 条", by)
