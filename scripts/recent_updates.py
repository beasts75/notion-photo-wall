"""看看对方最近在 Notion 里写了、改了什么，加密后写进 recent/data.json，「最近更新」网页只读这个文件。

需要的环境变量（都放在 GitHub 仓库的 Secrets 里，不会公开）：
  NOTION_TOKEN     Notion 内部集成的密钥（和小盆栽用的是同一个）
  RECENT_PASSWORD  网页上要输入的密码；内容用它加密，没有密码的人看不到

集成要「连接」到主页「追忆似水年华」，它才看得到所有子页面。
"""
import base64, hashlib, json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

TOKEN = os.environ.get("NOTION_TOKEN", "").strip()
PASSWORD = os.environ.get("RECENT_PASSWORD", "")
MSG_DS = "3c869245-4acf-80b6-9bab-000b0e74dbf4"  # 留言箱
NAMES = ("鑫语", "筑文")
DAYS = 14             # 只看最近两周
PER_PERSON = 60       # 每人最多列多少条
VERSION = "2025-09-03"
OUT = os.path.join(os.path.dirname(__file__), "..", "recent", "data.json")

if not TOKEN or not PASSWORD:
    print("还没设置 NOTION_TOKEN 或 RECENT_PASSWORD，跳过。"); sys.exit(0)

NOW = datetime.now(timezone.utc)
CUT = (NOW - timedelta(days=DAYS)).strftime("%Y-%m-%dT%H:%M:%S")


def api(path, body=None, method=None):
    for attempt in range(4):
        req = urllib.request.Request("https://api.notion.com/v1/" + path,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     method=method or ("POST" if body is not None else "GET"),
                                     headers={"Authorization": f"Bearer {TOKEN}", "Notion-Version": VERSION,
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(0.35)  # Notion 限速大约每秒 3 次
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(2 + attempt * 3); continue
            raise
    raise RuntimeError("Notion 一直忙，下次再试")


def plain(rich):
    return "".join(x.get("plain_text", "") for x in rich or []).strip()


def title_of(page):
    for p in (page.get("properties") or {}).values():
        if p.get("type") == "title":
            return plain(p.get("title"))
    return ""


def icon_of(obj, default="📄"):
    ic = obj.get("icon") or {}
    return ic.get("emoji") if ic.get("type") == "emoji" else default


def short(s, n=90):
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n] + "…"


def full(parts, n=800):
    """点开后展开看的完整内容（保留换行，太长截断）。"""
    s = "\n".join(p.strip() for p in parts if p and p.strip())
    return s if len(s) <= n else s[:n] + "…"


# ---------- 1. 认人：用留言箱里「发起人」和「是谁新建的」对上号 ----------
people = {}
cursor = None
while True:
    body = {"page_size": 100}
    if cursor: body["start_cursor"] = cursor
    d = api(f"data_sources/{MSG_DS}/query", body)
    for pg in d["results"]:
        who = ((pg["properties"].get("发起人") or {}).get("select") or {}).get("name")
        uid = (pg.get("created_by") or {}).get("id")
        if who in NAMES and uid:
            people.setdefault(uid, {}).setdefault(who, 0)
            people[uid][who] += 1
    if not d.get("has_more"): break
    cursor = d["next_cursor"]
# 每个账号取它最常填的那个名字
WHO = {uid: max(c, key=c.get) for uid, c in people.items()}
if len(set(WHO.values())) < 2:
    print("提示：只认出了", set(WHO.values()), "，另一个人的账号还没对上。")


def who(user):
    return WHO.get((user or {}).get("id"))


# ---------- 2. 找最近两周改过的页面 ----------
pages, cursor = [], None
while True:
    body = {"page_size": 100, "filter": {"property": "object", "value": "page"},
            "sort": {"direction": "descending", "timestamp": "last_edited_time"}}
    if cursor: body["start_cursor"] = cursor
    d = api("search", body)
    batch = d["results"]
    pages += [p for p in batch if p.get("last_edited_time", "") >= CUT and not p.get("in_trash") and not p.get("archived")]
    if not d.get("has_more") or (batch and batch[-1].get("last_edited_time", "") < CUT): break
    cursor = d["next_cursor"]
print(f"最近 {DAYS} 天改过的页面：{len(pages)} 个")

ds_names = {}


def ds_name(ds_id):
    if ds_id not in ds_names:
        try:
            d = api(f"data_sources/{ds_id}")
            ds_names[ds_id] = (plain(d.get("title")) or "", icon_of(d, ""))
        except Exception:
            ds_names[ds_id] = ("", "")
    return ds_names[ds_id]


BLOCK_TEXT = ("paragraph", "heading_1", "heading_2", "heading_3", "bulleted_list_item", "numbered_list_item",
              "to_do", "toggle", "quote", "callout", "code")


def block_text(b):
    t = b.get("type")
    if t in BLOCK_TEXT:
        s = plain(b[t].get("rich_text"))
        return ("☑ " if t == "to_do" and b[t].get("checked") else "") + s
    if t in ("image", "file", "pdf", "video"):
        return {"image": "[图片]", "video": "[视频]"}.get(t, "[文件]")
    if t == "child_page":
        return "📄 " + b["child_page"].get("title", "")
    return ""


def recent_blocks(block_id, depth=0, budget=[0]):
    """页面里最近两周改过的段落（往下最多看两层，避免太慢）。"""
    out, cursor = [], None
    while True:
        q = f"blocks/{block_id}/children?page_size=100" + (f"&start_cursor={cursor}" if cursor else "")
        try:
            d = api(q)
        except urllib.error.HTTPError:
            return out
        budget[0] += 1
        for b in d["results"]:
            if b.get("last_edited_time", "") >= CUT:
                txt = block_text(b)
                if txt and who(b.get("last_edited_by")):
                    out.append((b["last_edited_time"], who(b["last_edited_by"]), txt))
                if b.get("has_children") and depth < 2 and b["type"] not in ("child_page", "child_database") and budget[0] < 400:
                    out += recent_blocks(b["id"], depth + 1, budget)
        if not d.get("has_more"): return out
        cursor = d["next_cursor"]


def recent_comments(page_id):
    try:
        d = api(f"comments?block_id={page_id}&page_size=100")
    except urllib.error.HTTPError:
        return []  # 集成没开「读评论」权限就跳过
    return [(c["created_time"], who(c.get("created_by")), plain(c.get("rich_text")))
            for c in d.get("results", []) if c.get("created_time", "") >= CUT and who(c.get("created_by"))]


def stamp(t):
    return t[:16] + "Z"


# ---------- 3. 整理成一条条动静 ----------
items = {n: [] for n in NAMES}
for pg in pages:
    parent = pg.get("parent") or {}
    ds = parent.get("data_source_id")
    title = title_of(pg) or "无标题"
    icon = icon_of(pg, "")
    label = title
    if ds:
        name, ds_icon = ds_name(ds)
        icon = icon or ds_icon
        if ds != MSG_DS and name: label = f"{name} · {title}"
    icon = icon or "📄"
    url = pg.get("url", "")
    creator = who(pg.get("created_by"))
    new = pg.get("created_time", "") >= CUT

    if ds == MSG_DS:
        # 留言箱：新留言算一条；之后补写的正文另算；只勾「已读/已回复」不算
        sender = ((pg["properties"].get("发起人") or {}).get("select") or {}).get("name") or creator
        # 正文里新建后半小时以内写的算这条留言本身，之后写的算「补充」（也可能是对方在里面回复）
        later = (datetime.fromisoformat(pg["created_time"].replace("Z", "+00:00")) + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M")
        blocks = recent_blocks(pg["id"])
        if new and sender in items:
            body = [txt for t, w, txt in blocks if t < later]
            items[sender].append({"t": stamp(pg["created_time"]), "kind": "msg", "icon": "🥑", "page": "留言箱", "sn": short(title), "full": full([title] + body), "url": url})
        for t, w, txt in blocks:
            if w in items and t >= later:
                items[w].append({"t": stamp(t), "kind": "add" if w == sender else "reply", "icon": "🥑", "page": "留言箱 · " + short(title, 24), "sn": short(txt), "full": full([txt]), "url": url})
        for t, w, txt in recent_comments(pg["id"]):
            items[w].append({"t": stamp(t), "kind": "cmt", "icon": "🥑", "page": "留言箱 · " + short(title, 24), "sn": short(txt), "full": full([txt]), "url": url})
        continue

    edits, edits_order = {}, {}
    for t, w, txt in recent_blocks(pg["id"]):  # 按页面里从上到下的顺序
        edits.setdefault(w, []).append((t, txt))
        edits_order.setdefault(w, []).append((t, txt))
    if new and creator in items:
        mine_parts = edits.pop(creator, [])
        first = sorted(mine_parts)
        sn = " / ".join(x[1] for x in first[:2]) or "新建了一条"
        last_t = max([pg["created_time"]] + [x[0] for x in first])
        items[creator].append({"t": stamp(last_t), "kind": "new", "icon": icon, "page": label, "sn": short(sn), "full": full([x[1] for x in mine_parts]), "url": url})
    for w, lst in edits.items():
        if w not in items: continue
        lst.sort(reverse=True)
        items[w].append({"t": stamp(lst[0][0]), "kind": "edit", "icon": icon, "page": label,
                         "sn": short(" / ".join(x[1] for x in lst[:2])), "full": full([x[1] for x in edits_order[w]]), "url": url})
    editor = who(pg.get("last_edited_by"))
    if ds and editor in items and not (new and editor == creator) and editor not in edits:
        # 数据库里的一行，只改了评分、状态这类栏目
        items[editor].append({"t": stamp(pg["last_edited_time"]), "kind": "edit", "icon": icon, "page": label, "sn": "更新了信息", "url": url})
    for t, w, txt in recent_comments(pg["id"]):
        items[w].append({"t": stamp(t), "kind": "cmt", "icon": icon, "page": label, "sn": short(txt), "full": full([txt]), "url": url})

for n in items:
    items[n] = sorted(items[n], key=lambda x: x["t"], reverse=True)[:PER_PERSON]
    print(n, len(items[n]), "条")

# ---------- 4. 加密保存 ----------
plain_json = json.dumps({"items": items}, ensure_ascii=False, sort_keys=True)
h = hashlib.sha256((plain_json + PASSWORD).encode()).hexdigest()[:16]
try:
    with open(OUT, encoding="utf-8") as f:
        if json.load(f).get("h") == h:
            print("没有变化"); sys.exit(0)
except Exception:
    pass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ITER = 200_000
salt, iv = os.urandom(16), os.urandom(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(PASSWORD.encode())
ct = AESGCM(key).encrypt(iv, plain_json.encode(), None)
b64 = lambda b: base64.b64encode(b).decode()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"v": 1, "h": h, "updated": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "iter": ITER,
               "salt": b64(salt), "iv": b64(iv), "data": b64(ct)}, f)
    f.write("\n")
print("已更新")
