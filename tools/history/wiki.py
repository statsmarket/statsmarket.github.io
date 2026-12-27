"""한국어 위키백과 선수 문서의 연도별 기록표를 읽는다(CC BY-SA 4.0).

`wiki.py fetch`는 정식 API로 문서를 천천히 내려받고(20분쯤), `wiki.py`는 내려받은 문서에서 표를 읽는다.
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

from common import RAW, WORK, base

PAGES = RAW / "wiki"
QUERIES = ['insource:"통산 기록" insource:"한국프로야구"', 'insource:"통산 기록" insource:"KBO"', 'insource:"연도별 투수 성적"', 'insource:"출장" insource:"타석" insource:"루타" insource:"KBO"', 'insource:"이닝" insource:"피안타" insource:"KBO"',
           'insource:"야구 선수 정보" insource:"KBO"', 'insource:"야구 선수 정보" insource:"한국프로야구"', 'insource:"투수 기록" insource:"KBO"', 'insource:"타자 기록" insource:"KBO"']
YEAR, TEAM = ("년도", "연도", "시즌", "년"), ("소속", "팀", "소속팀", "팀명", "구단")
BAT = {"출장": "G", "경기": "G", "경기수": "G", "타석": "PA", "타수": "AB", "득점": "R", "안타": "H", "2루타": "2B", "3루타": "3B", "홈런": "HR", "타점": "RBI", "도루": "SB", "도실": "CS", "도루자": "CS", "볼넷": "BB", "삼진": "SO", "루타": "TB", "루타수": "TB", "병살타": "GDP", "병살": "GDP", "몸맞": "HBP", "사구": "HBP", "희타": "SH", "희번": "SH", "희플": "SF", "희비": "SF"}
PIT = {"승리": "W", "승": "W", "패전": "L", "패": "L", "평자책": "ERA", "평균자책": "ERA", "평균자책점": "ERA", "방어율": "ERA", "ERA": "ERA", "출장": "G", "경기": "G", "경기수": "G", "등판": "G", "완투": "CG", "완봉": "SHO", "세이브": "SV", "세": "SV", "홀드": "HLD", "홀": "HLD", "이닝": "IP", "피안타": "H", "안타": "H", "피홈런": "HR", "홈런": "HR",
       "볼넷": "BB", "탈삼진": "SO", "삼진": "SO", "몸맞": "HBP", "사구": "HBP", "실점": "R", "자책": "ER", "자책점": "ER", "타자수": "BF", "타자": "BF", "상대타자": "BF"}


def api(**p) -> dict:
    p.update(format="json", formatversion=2, maxlag=5)
    for _ in range(20):
        try:
            r = urllib.request.Request("https://ko.wikipedia.org/w/api.php", data=urllib.parse.urlencode(p).encode(), headers={"User-Agent": "records-check/0.1 (python-urllib)"})
            d = json.load(urllib.request.urlopen(r, timeout=60))
            time.sleep(4)
            if "error" not in d:
                return d
        except urllib.error.HTTPError as e:
            time.sleep(min(int(e.headers.get("Retry-After") or 10), 90) + 1)
    raise SystemExit("위키백과 API가 응답하지 않는다")


def fetch() -> None:
    PAGES.mkdir(parents=True, exist_ok=True)
    titles, (b, p) = set(), base()
    for q in QUERIES:
        at = 0
        while at is not None:
            d = api(action="query", list="search", srsearch=q, srlimit=500, sroffset=at, srprop="")
            titles |= {x["title"] for x in d["query"]["search"]}
            at = d.get("continue", {}).get("sroffset")
    names = set(b.name) | set(p.name)
    plain_name = lambda x: re.sub(r"\s*\(.*\)$", "", x)  # noqa: E731
    keep = sorted(x for x in titles if plain_name(x) in names or plain_name(x).split(" ")[-1] in names)
    for i in range(0, len(keep), 50):
        f = PAGES / f"b{i:05d}.json"
        if not f.exists():
            d = api(action="query", prop="revisions", rvprop="content|ids|timestamp", rvslots="main", titles="|".join(keep[i:i + 50]))
            f.write_text(json.dumps(d["query"]["pages"], ensure_ascii=False), encoding="utf-8")


def plain(s: str) -> str:
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", s, flags=re.S)
    for _ in range(4):
        s = re.sub(r"\{\{[^{}]*?\|?([^{}|]*)\}\}", r"\1", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    return re.sub(r"'''?|&nbsp;|\s+", "", re.sub(r"<[^>]+>", "", s))


def cell(c: str) -> tuple[str, int, int]:
    m, a = re.match(r"^([^\[\]{}|]*?)\|(?!\|)(.*)$", c, re.S), ""
    if m and ("=" in m.group(1) or not m.group(1).strip()):
        a, c = m.groups()
    span = [re.search(rf'{k}\s*=\s*"?\s*(\d+)', a) for k in ("rowspan", "colspan")]
    return plain(c), *(int(x.group(1)) if x else 1 for x in span)


def grid(t: str) -> list[list[str]]:
    """위키 표를 칸의 행렬로 편다. 여러 줄에 걸친 칸(rowspan)은 아래 줄에도 채운다."""
    rows, carry = [], {}
    for r in re.split(r"\n\s*\|-[^\n]*", t):
        cells = []
        for s in re.split(r"\n(?=\s*[|!])", "\n" + r):
            s = s.strip()
            if s and not s.startswith(("{|", "|}", "|+")) and s[0] in "|!":
                cells += [cell(x) for x in re.split(r"\|\||!!" if s[0] == "!" else r"\|\|", s[1:])]
        if not cells:
            continue
        out = []
        while cells or len(out) in carry:
            i = len(out)
            if i in carry:
                v, n = carry.pop(i)
                out.append(v)
                if n > 1:
                    carry[i] = (v, n - 1)
                continue
            v, down, right = cells.pop(0)
            for _ in range(right):
                if down > 1:
                    carry[len(out)] = (v, down - 1)
                out.append(v)
        rows.append(out)
    return rows


def parse() -> None:
    b, p = base()
    who = pd.concat([b, p])[["id", "name", "Born"]].drop_duplicates()
    rows = {"batting": [], "pitching": []}
    pages = people = 0
    for f in sorted(PAGES.glob("b*.json")):
        for page in json.loads(f.read_text(encoding="utf-8")):
            if "revisions" not in page:
                continue
            pages += 1
            text, title = page["revisions"][0]["slots"]["main"]["content"], page["title"]
            m = re.search(r"\|\s*(?:생년월일|출생일)\s*=[^\n]*?(\d{4})\D{1,12}?(\d{1,2})\D{1,8}?(\d{1,2})", text)
            born = "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3))) if m else None
            name = re.sub(r"\s*\(.*\)$", "", title)
            c = who[(who.name == name) | (who.name == name.split(" ")[-1])]
            sure = c[c.Born == born]
            ids = list((sure if len(sure) else c).id)  # 생일이 다르게 적힌 문서도 있어, 이름이 같은 사람을 모두 후보로 두고 기록으로 가린다
            people += bool(ids)
            for t in re.findall(r"\{\|.*?\n\s*\|\}", text, re.S) if ids else []:
                g = grid(t)
                at = next((i for i, r in enumerate(g[:4]) if len(r) > 8 and any(x in YEAR for x in r)), None)
                if at is None:
                    continue
                side = "pitching" if "이닝" in g[at] else "batting" if "타수" in g[at] or "타석" in g[at] else None
                for r in g[at + 1:] if side else []:
                    d = {"title": title, "rev": page["revisions"][0]["revid"], "ids": ids, "sure": len(sure) > 0}
                    for k, v in zip(g[at], r):
                        k = "season" if k in YEAR else "team" if k in TEAM else (PIT if side == "pitching" else BAT).get(k)
                        if k and k not in d:
                            d[k] = v
                    y = re.match(r"(\d{4})(?!\d)", d.get("season", ""))
                    if y and len(r) == len(g[at]) and 1982 <= int(y.group(1)) <= 2026:
                        rows[side].append({**d, "season": int(y.group(1))})
    print("문서", pages, "선수로 이어진 문서", people)
    for side, o, key in (("batting", b, "AB"), ("pitching", p, "outs")):
        t = pd.DataFrame(rows[side])
        num = [c for c in t.columns if c not in ("title", "rev", "ids", "sure", "season", "team", "IP", "ERA")]
        for c in num:
            t[c] = pd.to_numeric(t[c].str.replace(",", ""), errors="coerce")
        if side == "pitching":
            ip = t.IP.str.extract(r"^(\d*)(?:\.([012])|([⅓⅔])|(?:과)?([12])/3)?$")
            third = ip[1].fillna(ip[2].map({"⅓": "1", "⅔": "2"})).fillna(ip[3]).fillna("0").astype(int)
            t["outs"] = (3 * pd.to_numeric(ip[0], errors="coerce") + third).where(t.IP.fillna("").ne(""))
            t["ERA"] = pd.to_numeric(t.ERA, errors="coerce")
            num += ["outs"]
        # 후보 가운데 그해 기록이 가장 많이 같은 사람. 생일로 정해지지 않았으면 다섯 항목 이상 같아야 한다.
        o = o.set_index(["season", "id"])
        o["TB"] = o.H + o["2B"] + 2 * o["3B"] + 3 * o.HR if side == "batting" else 0
        same = [c for c in num if c in o]
        pick = []
        for r in t.to_dict("records"):
            s = [(sum(r[c] == o.at[(r["season"], i), c] for c in same), i) for i in r["ids"] if (r["season"], i) in o.index]
            n, i = max(s, default=(0, None))
            pick.append(i if n >= (1 if r["sure"] else 5) else None)
        t["id"] = pick
        print(side, "표의 행", len(t), "KBO 시즌에 이어진 행", t.id.notna().sum())
        t = t[t.id.notna()].drop(columns=["ids", "sure"])
        # 시즌 중 팀을 옮겨 두 줄로 나뉜 해는 더한다. 합계 줄이 따로 있으면 합계 줄만 쓴다.
        t["n"] = t.groupby(["season", "id"]).id.transform("size")
        t.to_csv(WORK / f"wiki_{side}.csv", index=False)
        print("같은 해가 여러 줄인 선수", t[t.n > 1].groupby(["season", "id"]).ngroups)


if __name__ == "__main__":
    fetch() if sys.argv[1:] == ["fetch"] else parse()
