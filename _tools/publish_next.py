#!/usr/bin/env python3
"""Publish the next queued draft article.

Usage (from the repo root):  python3 _tools/publish_next.py [YYYY-MM-DD]
- Takes the first slug in _drafts/queue.txt, copies _drafts/articles/<slug>/index.html
  to articles/<slug>/index.html with __PUBDATE__ replaced by the date (default: today, Asia/Seoul),
  then updates the article hub, homepage strip, guide, about, README counts and sitemap.
- _drafts/ and _tools/ start with "_" so GitHub Pages (Jekyll) never serves them.
Prints the published slug, or "nothing to publish".
"""
import datetime, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BASE = "https://jeako1504-lgtm.github.io"

def rd(p): return open(p, encoding="utf-8").read()
def wr(p, s): open(p, "w", encoding="utf-8").write(s)

date = sys.argv[1] if len(sys.argv) > 1 else (
    datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime("%Y-%m-%d")
queue = [l.strip() for l in rd("_drafts/queue.txt").splitlines() if l.strip()]
if not queue:
    print("nothing to publish"); sys.exit(0)
slug = queue[0]
src = f"_drafts/articles/{slug}"
card = json.load(open(f"{src}/card.json", encoding="utf-8"))
html = rd(f"{src}/index.html").replace("__PUBDATE__", date)
assert "__PUBDATE__" not in html
# header nav: make sure 문의 is there
m = re.search(r'<nav class="head-nav" aria-label="사이트 바로가기">(.*?)</nav>', html, re.S)
if m and "/contact/" not in m.group(1):
    html = html[:m.end(1)].rstrip() + '\n      <a href="/contact/">문의</a>\n    ' + html[m.end(1):]
os.makedirs(f"articles/{slug}", exist_ok=True)
wr(f"articles/{slug}/index.html", html)

count = len([d for d in os.listdir("articles") if os.path.isfile(f"articles/{d}/index.html")])
art = html[html.index("<article"):html.index("</article>")]
chars = len(re.sub(r"\s+", "", re.sub(r"<[^>]+>", " ", art)))
mins = max(1, round(chars / 500))
title, tag, summ = card["title"], card["tag"], card["summary"]

def bump(s):
    s = re.sub(r"아티클 \d+편", f"아티클 {count}편", s)
    s = re.sub(r"까지 \d+편을 다루며", f"까지 {count}편을 다루며", s)
    return s

# ---- article hub ----
p = "articles/index.html"; s = bump(rd(p))
s = re.sub(r'"numberOfItems": \d+', f'"numberOfItems": {count}', s)
k = s.index('"itemListElement"', s.index('"@type": "ItemList"'))
k = s.index("]", s.rindex('"url"', 0, s.index("</script>", k)))
s = s[:k].rstrip() + ',\n        {\n          "@type": "ListItem",\n          "position": %d,\n          "name": %s,\n          "url": "%s/articles/%s/"\n        }\n      ' % (
    count, json.dumps(title, ensure_ascii=False), BASE, slug) + s[k:]
hub_card = f'''      <a class="hub-card" href="/articles/{slug}/">
        <span class="tag teal">{tag}</span>
        <h3>{title}</h3>
        <p>{summ}</p>
        <div class="hub-meta"><span>{date}</span><span>약 {chars:,}자</span><span>읽는 시간 약 {mins}분</span></div>
        <span class="go">글 읽기 →</span>
      </a>
'''
end = s.index('    </div>\n  </section>', s.index('class="hub-grid"'))
s = s[:end] + hub_card + s[end:]
s = re.sub(r"기준일 \d{4}-\d{2}-\d{2}", f"기준일 {date}", s, count=1)
wr(p, s)

# ---- homepage strip: newest first, keep at most 9 ----
p = "index.html"; s = bump(rd(p))
a = s.index('<div class="article-strip">') + len('<div class="article-strip">\n')
b = s.index("    </div>\n    <div style=\"margin-top:14px\">", a)
items = re.findall(r"      <a href=\"/articles/.*?</a>\n", s[a:b], re.S)
new = f'''      <a href="/articles/{slug}/">
        <span class="mini-tag">{tag}</span>
        <strong>{title}</strong>
        <small>{summ}</small>
      </a>
'''
items = [new] + items
s = s[:a] + "".join(items[:9]) + s[b:]
wr(p, s)

# ---- guide ----
p = "guide/index.html"; s = bump(rd(p))
i = s.index('id="article-guide"')
j = s.index('    </div>\n    <p class="related-line"><strong>아티클 전체 목록</strong>', i)
s = s[:j] + f'''      <a class="link-card" href="/articles/{slug}/">
        <span class="tag blue">{tag}</span>
        <strong>{title}</strong>
        <small>{summ}</small>
      </a>
''' + s[j:]
wr(p, s)

# ---- about / README ----
wr("about/index.html", bump(rd("about/index.html")))
p = "README.md"; s = rd(p)
s = re.sub(r"\*\*\d+ in-depth articles\*\*", f"**{count} in-depth articles**", s)
s = re.sub(r"\d+ in-depth guides", f"{count} in-depth guides", s)
s = re.sub(r"All \d+ articles", f"All {count} articles", s)
s = re.sub(r"\d+ article pages \(A1–A\d+\)", f"{count} article pages (A1–A{count})", s)
s = re.sub(r"실전 해설 아티클 \d+편", f"실전 해설 아티클 {count}편", s)
rows = re.findall(r"^\| A(\d+) \|", s, re.M)
if rows:
    last = max(int(r) for r in rows)
    line_end = s.index("\n", s.index(f"| A{last} |"))
    s = s[:line_end + 1] + f"| A{count} | {BASE}/articles/{slug}/ | {title} | see article |\n" + s[line_end + 1:]
wr(p, s)

# ---- sitemap ----
p = "sitemap.xml"; s = rd(p)
for loc in (f"{BASE}/", f"{BASE}/articles/"):
    s = re.sub(r"(<loc>%s</loc>\s*<lastmod>)[^<]*" % re.escape(loc), r"\g<1>" + date, s)
s = s.replace("</urlset>", f"""  <url>
    <loc>{BASE}/articles/{slug}/</loc>
    <lastmod>{date}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>
</urlset>""")
wr(p, s)

# ---- dequeue ----
shutil.rmtree(src)
wr("_drafts/queue.txt", "\n".join(queue[1:]) + ("\n" if queue[1:] else ""))
print(f"published {slug} ({date}), total {count} articles")
