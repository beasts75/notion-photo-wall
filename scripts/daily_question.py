"""每日一题：在 Notion「每日一题」表里建好今天和明天那一行，把两人的选择抄进去，再把每天那一行的网址写进 daily/pages.json。

网页（daily/index.html）读 pages.json，「写几句」按钮就跳到当天那一行，两人在那一行的评论里聊。

需要的环境变量：
  NOTION_TOKEN        Notion 内部集成的密钥（和小盆栽同一个，放在仓库 Secrets 里）
  DAILY_DATA_SOURCE   「每日一题」表的 ID（可选，默认就是你们的那张表）
"""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

TOKEN = os.environ.get("NOTION_TOKEN", "").strip()
DS = os.environ.get("DAILY_DATA_SOURCE", "").strip() or "43b69245-4acf-81db-a516-000b176268ee"
VERSION = "2025-09-03"
NS = "zwxy-daily-h3v8p5"                      # 要和 daily/index.html 里的一致
WHO = {"zhuwen": "筑文选的", "xinyu": "鑫语选的"}
BJ = timezone(timedelta(hours=8))
HERE = os.path.join(os.path.dirname(__file__), "..", "daily")
BANK = json.load(open(os.path.join(HERE, "questions.json"), encoding="utf-8"))
OUT = os.path.join(HERE, "pages.json")
HIST = os.path.join(HERE, "history.json")   # 每天两人选了第几个，网页的「历史」读这个

if not TOKEN:
    print("还没设置 NOTION_TOKEN，跳过。"); sys.exit(0)


def notion(method, path, body=None):
    req = urllib.request.Request("https://api.notion.com/v1/" + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "Notion-Version": VERSION,
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        print("Notion 出错：", e.code, e.read()[:400].decode(errors="replace"))
        if e.code == 404:
            print("如果是 404：请在 Notion 里把「每日一题」表（或主页）连接给这个集成。")
        raise


def question(day):
    start = datetime.strptime(BANK["start"], "%Y-%m-%d").date()
    order = BANK["order"]
    return BANK["questions"][order[(day - start).days % len(order)]]


def choice(day, who, q):
    """从计数服务读某人某天的选择，返回（选项编号, 选项文字）；没选返回 (-1, "")。"""
    url = f"https://abacus.jasoncameron.dev/get/{NS}/q-{day:%Y%m%d}-{who}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "daily-question"}), timeout=20) as r:
            v = json.load(r)["value"]
    except urllib.error.HTTPError as e:
        if e.code != 404: print("读取失败", day, who, e)
        return -1, ""
    except Exception as e:
        print("读取失败", day, who, e); return -1, ""
    if v <= 0: return -1, ""
    i = (v - 1) % (len(q["opts"]) + 1)
    return i, (q["opts"][i] if i < len(q["opts"]) else "自定义（见评论）")


def text(s):
    return [{"type": "text", "text": {"content": s}}] if s else []


def plain(prop):
    return "".join(x.get("plain_text", "") for x in (prop or {}).get("rich_text", []))


pages = {}
try:
    pages = json.load(open(OUT, encoding="utf-8"))
except Exception:
    pass

history = {}
try:
    history = json.load(open(HIST, encoding="utf-8"))
except Exception:
    pass

today = datetime.now(BJ).date()
for day in [today - timedelta(days=d) for d in (3, 2, 1, 0)] + [today + timedelta(days=1)]:
    q, iso = question(day), day.isoformat()
    found = notion("POST", f"data_sources/{DS}/query",
                   {"filter": {"property": "日期", "date": {"equals": iso}}, "page_size": 5}).get("results", [])
    if day <= today:   # 先存选择记录：就算 Notion 出问题也不丢
        for who in WHO:
            i, _ = choice(day, who, q)
            if i >= 0: history.setdefault(iso, {})[who] = i
    if found:
        page = found[0]
    elif day >= today:
        opts = "　/　".join(q["opts"]) + "　/　自定义"
        page = notion("POST", "pages", {
            "parent": {"type": "data_source_id", "data_source_id": DS},
            "properties": {"题目": {"title": text(q["q"])}, "日期": {"date": {"start": iso}},
                           "类别": {"select": {"name": q["cat"]}}, "编号": {"rich_text": text(q["id"])}},
            "children": [
                {"object": "block", "type": "paragraph", "paragraph": {"rich_text": text("选项：" + opts)}},
                {"object": "block", "type": "paragraph", "paragraph": {"rich_text": text(
                    "在「每日一题」小页面上选好之后，选择会自动抄到上面。想说为什么这么选、或者选了自定义，就在下面评论吧～")}},
            ]})
        print("新建", iso, q["q"])
    else:
        continue
    pages[iso] = page["url"]

    if day <= today:
        props = page.get("properties", {})
        upd = {}
        for who, col in WHO.items():
            c = choice(day, who, q)[1]
            if c and c != plain(props.get(col)):
                upd[col] = {"rich_text": text(c)}
        if upd:
            notion("PATCH", f"pages/{page['id']}", {"properties": upd})
            print("更新选择", iso, {k: v["rich_text"][0]["text"]["content"] for k, v in upd.items()})

with open(HIST, "w", encoding="utf-8") as f:
    json.dump(dict(sorted(history.items())), f, ensure_ascii=False, separators=(",", ":")); f.write("\n")
pages = dict(sorted(pages.items()))
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(pages, f, ensure_ascii=False, indent=0); f.write("\n")
print("pages.json：", len(pages), "天")
