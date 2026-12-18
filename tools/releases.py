# -*- coding: utf-8 -*-
"""cckit.net 업데이트 내역 만들기 - 릴리즈 페이지, feed.xml, 사이트맵

공개 레포 hull-kr/Claude-Code-Kit 의 GitHub 릴리즈를 읽어 다음을 만든다.

    ko/releases/index.html          업데이트 내역 목록
    ko/releases/<태그>/index.html   버전마다 한 페이지
    feed.xml                        RSS 2.0 (네이버·구글·빙·다음에 제출한 주소)
    sitemap.xml                     위 페이지 주소를 덧붙임

배포 워크플로가 한 시간마다 돌린다. 새 버전이 없으면 changed=false 를 내고 끝난다.

    python3 tools/releases.py --out _site [--live https://cckit.net/feed.xml]

--live 를 주면 지금 사이트에 걸린 feed.xml 과 비교해, 새로 생긴 주소만
indexnow-urls.txt 에 적는다(배포 뒤 IndexNow 로 알릴 주소).
"""
import argparse
import datetime as dt
import html
import io
import json
import os
import re
import sys
import urllib.request
from email.utils import format_datetime

sys.stdout.reconfigure(encoding="utf-8")

REPO = "hull-kr/Claude-Code-Kit"
BASE = "https://cckit.net"
LIST_PATH = "/ko/releases/"
API = "https://api.github.com"


def call(url, data=None):
    req = urllib.request.Request(url, data=data)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "cckit-site-builder")
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def render(md):
    """GitHub 와 같은 모양으로 마크다운을 HTML 로 바꾼다"""
    out = call(API + "/markdown", json.dumps({"text": md, "mode": "gfm", "context": REPO}).encode("utf-8"))
    # 제목 옆 링크 아이콘 걷어 내기
    out = re.sub(r'<a id="user-content-[^"]*" class="anchor".*?</a>', "", out, flags=re.S)
    out = re.sub(r'<svg class="octicon.*?</svg>', "", out, flags=re.S)
    return out.strip()


def strip_tags(s):
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def summary(body_html, n=150):
    """첫 문단을 설명글로 - 그림·표만 있는 문단은 건너뛴다"""
    for p in re.findall(r"<p[^>]*>(.*?)</p>", body_html, flags=re.S):
        t = strip_tags(p)
        if len(t) >= 20:
            return t if len(t) <= n else t[: n - 1].rstrip() + "…"
    t = strip_tags(body_html)
    return t[: n - 1] + "…" if len(t) > n else t


EMOJI = re.compile("[\U0001F000-\U0001FFFF☀-➿️]+")


def title_of(rel):
    """본문 첫 줄이 「# 제목」 이면 그것을 쓰고 본문에서 뗀다"""
    body = (rel.get("body") or "").replace("\r\n", "\n").strip()
    m = re.match(r"#\s+(.+)\n", body + "\n")
    if m:
        title = EMOJI.sub("", m.group(1)).strip()
        body = body[m.end():].strip()
    else:
        title = (rel.get("name") or rel["tag_name"]).strip()
    title = title.replace("Claude Code Kit ", "CCKit ")
    if rel["tag_name"] not in title:
        title = "%s - %s" % (rel["tag_name"], title)
    title = title.replace("CCKit %s" % rel["tag_name"], rel["tag_name"])
    return "CCKit " + title if not title.startswith("CCKit") else title, body


HEAD = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="https://cckit.net/images/panel.png">
<meta property="og:url" content="{url}">
<meta property="og:type" content="{ogtype}">
<meta property="og:locale" content="ko_KR">
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="CCKit 업데이트 내역" href="https://cckit.net/feed.xml">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='7' fill='%238B6CF6'/><path d='M16 6l2.6 7.4L26 16l-7.4 2.6L16 26l-2.6-7.4L6 16l7.4-2.6z' fill='white'/></svg>">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css">
{extra}</head>
<body>
<a class="skip" href="#main">본문으로 건너뛰기</a>

<header class="top">
  <a class="brand" href="/ko/" aria-label="CCKit 소개">
    <svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="7"/><path d="M16 6l2.6 7.4L26 16l-7.4 2.6L16 26l-2.6-7.4L6 16l7.4-2.6z"/></svg>
    CCKit
  </a>
  <nav aria-label="주 메뉴">
    <a href="/ko/">소개</a>
    <a href="/ko/releases/"{cur}>업데이트 내역</a>
    <a href="https://github.com/hull-kr/Claude-Code-Kit">GitHub</a>
    <a href="/feed.xml">RSS</a>
  </nav>
</header>

<main id="main" class="notes">
"""

FOOT = """</main>

<footer>
  <p>Claude Code 강사가 만든 무료 도구입니다. Anthropic 과 관계없습니다. Claude 와 Claude Code 는 Anthropic 의 상표입니다.</p>
  <p><a href="/ko/">CCKit 소개</a> <a href="https://github.com/hull-kr/Claude-Code-Kit/releases/latest">최신 버전 받기</a> <a href="/feed.xml">RSS 구독</a></p>
</footer>
</body>
</html>
"""


def ld(obj):
    return '<script type="application/ld+json">\n%s\n</script>\n' % json.dumps(obj, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="사이트 폴더(배포할 복사본)")
    ap.add_argument("--live", help="지금 걸린 feed.xml 주소 - 새 주소만 골라 낼 때")
    a = ap.parse_args()

    rels = json.loads(call(API + "/repos/%s/releases?per_page=100" % REPO))
    rels = [r for r in rels if not r.get("draft") and not r.get("prerelease")]
    rels.sort(key=lambda r: r["published_at"], reverse=True)
    print("정보 릴리즈 %d개" % len(rels))

    items = []
    for r in rels:
        tag = r["tag_name"]
        title, body_md = title_of(r)
        body = render(body_md) if body_md else "<p>%s</p>" % html.escape(title)
        when = dt.datetime.strptime(r["published_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        url = "%s%s%s/" % (BASE, LIST_PATH, tag)
        items.append({"tag": tag, "title": title, "body": body, "when": when, "url": url,
                      "desc": summary(body), "gh": r["html_url"]})

    out = a.out
    kst = dt.timezone(dt.timedelta(hours=9))

    # 버전마다 한 페이지
    for i, it in enumerate(items):
        newer = items[i - 1] if i > 0 else None
        older = items[i + 1] if i + 1 < len(items) else None
        nav = []
        if older:
            nav.append('<a href="%s%s/">이전 버전 %s</a>' % (LIST_PATH, older["tag"], older["tag"]))
        if newer:
            nav.append('<a href="%s%s/">다음 버전 %s</a>' % (LIST_PATH, newer["tag"], newer["tag"]))
        extra = ld({
            "@context": "https://schema.org", "@type": "BlogPosting",
            "headline": it["title"], "description": it["desc"], "inLanguage": "ko",
            "datePublished": it["when"].isoformat(), "url": it["url"],
            "image": "https://cckit.net/images/panel.png",
            "author": {"@type": "Organization", "name": "hull.kr", "url": "https://hull.kr"},
            "about": {"@type": "SoftwareApplication", "name": "CCKit", "softwareVersion": it["tag"].lstrip("v"),
                      "url": "https://cckit.net/", "applicationCategory": "DeveloperApplication",
                      "operatingSystem": "Windows 10, Windows 11"},
        })
        page = HEAD.format(title=html.escape(it["title"]), desc=html.escape(it["desc"]), url=it["url"],
                           ogtype="article", extra=extra, cur="")
        page += """  <article class="rel">
    <p class="crumbs"><a href="/ko/releases/">업데이트 내역</a></p>
    <h1>{title}</h1>
    <p class="when"><time datetime="{iso}">{day}</time> · <a href="{gh}">GitHub 릴리즈</a></p>
    <div class="note-body">
{body}
    </div>
    <p class="cta"><a class="btn primary" href="https://github.com/hull-kr/Claude-Code-Kit/releases/latest/download/CCKitSetup.exe">최신 버전 받기 (Windows)</a></p>
    <nav class="pager" aria-label="다른 버전">{nav}</nav>
  </article>
""".format(title=html.escape(it["title"]), iso=it["when"].isoformat(),
           day=it["when"].astimezone(kst).strftime("%Y년 %m월 %d일").replace(" 0", " "),
           gh=it["gh"], body=it["body"], nav=" ".join(nav))
        page += FOOT
        d = os.path.join(out, "ko", "releases", it["tag"])
        os.makedirs(d, exist_ok=True)
        io.open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n").write(page)

    # 목록 페이지
    rows = []
    for it in items:
        rows.append("""    <li>
      <h2><a href="{u}">{t}</a></h2>
      <p class="when"><time datetime="{iso}">{day}</time></p>
      <p>{d}</p>
    </li>""".format(u=LIST_PATH + it["tag"] + "/", t=html.escape(it["title"]), iso=it["when"].isoformat(),
                    day=it["when"].astimezone(kst).strftime("%Y년 %m월 %d일").replace(" 0", " "),
                    d=html.escape(it["desc"])))
    list_url = BASE + LIST_PATH
    page = HEAD.format(title="CCKit 업데이트 내역", url=list_url, ogtype="website", cur=' aria-current="page"',
                       desc="CCKit(Claude Code Kit) 버전별 바뀐 점. 새 버전이 나오면 이 페이지와 RSS(feed.xml)에 바로 올라옵니다.",
                       extra="")
    page += """  <h1>업데이트 내역</h1>
  <p class="lede">CCKit 버전별로 바뀐 점입니다. 새 버전이 나오면 여기와 <a href="/feed.xml">RSS</a>에 올라옵니다.</p>
  <ol class="note-list">
%s
  </ol>
""" % "\n".join(rows)
    page += FOOT
    os.makedirs(os.path.join(out, "ko", "releases"), exist_ok=True)
    io.open(os.path.join(out, "ko", "releases", "index.html"), "w", encoding="utf-8", newline="\n").write(page)

    # RSS 2.0
    now = items[0]["when"] if items else dt.datetime.now(dt.timezone.utc)
    feed = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
            "<channel>",
            "  <title>CCKit 업데이트 내역</title>",
            "  <link>%s</link>" % list_url,
            '  <atom:link href="%s/feed.xml" rel="self" type="application/rss+xml"/>' % BASE,
            "  <description>Windows와 Mac에서 Claude Code를 한 번에 설치하고 세션을 패널로 관리하는 CCKit의 새 버전 소식</description>",
            "  <language>ko</language>",
            "  <lastBuildDate>%s</lastBuildDate>" % format_datetime(now),
            "  <image><url>https://cckit.net/images/panel.png</url><title>CCKit 업데이트 내역</title><link>%s</link></image>" % list_url]
    for it in items:
        feed += ["  <item>",
                 "    <title>%s</title>" % html.escape(it["title"]),
                 "    <link>%s</link>" % it["url"],
                 '    <guid isPermaLink="true">%s</guid>' % it["url"],
                 "    <pubDate>%s</pubDate>" % format_datetime(it["when"]),
                 "    <description><![CDATA[%s]]></description>" % it["body"].replace("]]>", "]]&gt;"),
                 "  </item>"]
    feed += ["</channel>", "</rss>", ""]
    io.open(os.path.join(out, "feed.xml"), "w", encoding="utf-8", newline="\n").write("\n".join(feed))

    # 사이트맵에 덧붙이기
    sm_path = os.path.join(out, "sitemap.xml")
    sm = io.open(sm_path, encoding="utf-8").read()
    add = ["  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>" % (list_url, now.date().isoformat())]
    for it in items:
        add.append("  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>" % (it["url"], it["when"].date().isoformat()))
    if LIST_PATH not in sm:
        sm = sm.replace("</urlset>", "\n".join(add) + "\n</urlset>")
        io.open(sm_path, "w", encoding="utf-8", newline="\n").write(sm)

    # 새로 생긴 주소 고르기
    urls = [it["url"] for it in items]
    new = urls
    if a.live:
        try:
            live = urllib.request.urlopen(urllib.request.Request(a.live, headers={"User-Agent": "cckit-site-builder"}), timeout=20).read().decode("utf-8")
            old = set(re.findall(r"<guid[^>]*>([^<]+)</guid>", live))
            new = [u for u in urls if u not in old]
        except Exception as e:  # 처음 배포라 피드가 없을 때
            print("경고 지금 피드를 못 읽음(%s) - 전부 새 주소로 봄" % e)
    if new:
        new = new + [list_url, BASE + "/feed.xml"]
    io.open("indexnow-urls.txt", "w", encoding="utf-8", newline="\n").write("\n".join(new) + ("\n" if new else ""))
    print("성공 페이지 %d개, 새 주소 %d개" % (len(items) + 1, len(new)))
    for u in new:
        print("  새 주소 " + u)

    gho = os.environ.get("GITHUB_OUTPUT")
    if gho:
        with io.open(gho, "a", encoding="utf-8") as f:
            f.write("changed=%s\n" % ("true" if new else "false"))


if __name__ == "__main__":
    main()
