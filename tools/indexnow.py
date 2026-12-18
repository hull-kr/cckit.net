# -*- coding: utf-8 -*-
"""IndexNow 로 새 주소 알리기 - 네이버, 빙, 얀덱스, Seznam 등이 함께 받는다

    python3 tools/indexnow.py indexnow-urls.txt

키는 사이트 맨 위의 <키>.txt 파일 이름에서 읽는다.
"""
import glob
import json
import os
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HOST = "cckit.net"
urls = [u.strip() for u in open(sys.argv[1], encoding="utf-8") if u.strip()]
if not urls:
    print("정보 알릴 새 주소 없음")
    sys.exit(0)
keys = [os.path.basename(p)[:-4] for p in glob.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}\.txt", os.path.basename(p))]
if not keys:
    print("실패 IndexNow 키 파일 없음")
    sys.exit(1)
key = keys[0]
body = json.dumps({"host": HOST, "key": key, "keyLocation": "https://%s/%s.txt" % (HOST, key), "urlList": urls}).encode()
fail = 0
# 한 곳에 보내면 IndexNow 참여 검색엔진이 서로 나눠 받지만, 네이버와 빙에는 직접도 보낸다
for ep in ["https://searchadvisor.naver.com/indexnow", "https://www.bing.com/indexnow", "https://api.indexnow.org/indexnow", "https://yandex.com/indexnow"]:
    req = urllib.request.Request(ep, data=body, headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "cckit-site-builder"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("성공 %s %d (%d개)" % (ep, r.status, len(urls)))
    except urllib.error.HTTPError as e:
        print("경고 %s %d %s" % (ep, e.code, e.read()[:200]))
        fail += 1
    except Exception as e:
        print("경고 %s %s" % (ep, e))
        fail += 1
sys.exit(1 if fail == 4 else 0)
