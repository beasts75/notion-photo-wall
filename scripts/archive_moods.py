"""把最近两周的心情从计数服务抄进 mood/data.json 永久保存（心情打卡网页的格子图读这个文件）。

每人每天一个计数：abacus.jasoncameron.dev/get/<NS>/mood-YYYYMMDD-<人>，
计数除以心情个数（6）的余数就是心情编号。不需要任何密钥。
"""
import json, os, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

NS = "zwxy-mood-r4t8n2"
K = 6                      # 心情个数，要和 mood/index.html 里的 MOODS 一致
WHO = ["zhuwen", "xinyu"]
DAYS = 14
TZ = timezone(timedelta(hours=8))   # 北京时间
OUT = os.path.join(os.path.dirname(__file__), "..", "mood", "data.json")

data = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
for w in WHO:
    data.setdefault(w, {})

now = datetime.now(TZ)
for i in range(DAYS):
    day = (now - timedelta(days=i)).strftime("%Y%m%d")
    for w in WHO:
        url = f"https://abacus.jasoncameron.dev/get/{NS}/mood-{day}-{w}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "mood-archive"}), timeout=20) as r:
                v = json.load(r)["value"]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            print("读取失败", day, w, e); continue
        except Exception as e:
            print("读取失败", day, w, e); continue
        if v > 0:
            data[w][day] = (v - 1) % K

for w in WHO:
    data[w] = dict(sorted(data[w].items()))
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    f.write("\n")
print({w: len(data[w]) for w in WHO})
