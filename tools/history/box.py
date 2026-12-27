"""2001~2022년 경기별 기록표의 타석 결과("좌안", "투희번", "2유병")를 세어 선수별 시즌 기록을 만든다.

자료: 한국외대 LOPES 모임의 KBO_data(GitHub). 이름만 있으므로 시즌 자료의 이름과 팀으로 선수 번호를 붙인다.
"""
from __future__ import annotations

import collections
import json
import re
import zipfile

import pandas as pd

from common import RAW, WORK, base, line, outs

CODE = {"HD": "현대", "HH": "한화", "HT": "KIA", "LT": "롯데", "OB": "두산", "SS": "삼성"}
BAT = ["G", "PA", "AB", "R", "H", "2B", "3B", "HR", "RBI", "SB", "CS", "BB", "HBP", "SO", "GDP", "SF", "SH"]
PIT = ["G", "GS", "AB", "W", "L", "SV", "HLD", "BF", "outs", "H", "HR", "BBHBP", "SO", "R", "ER"]


def result(t: str) -> str:
    """한 타석의 표기를 결과로 바꾼다. '32'는 3루수 쪽 2루타, '12안'은 1루수와 2루수 사이 안타다."""
    if t in ("4구", "고4"):
        return "BB"
    if t == "사구":
        return "HBP"
    if t in ("삼진", "스낫", "삼선"):
        return "SO"
    if t == "타방":
        return "CI"
    if t.endswith("안"):
        return "1B"
    if t.endswith("홈"):
        return "HR"
    if t.endswith(("희번", "희선")):
        return "SH"
    if t.endswith("희비"):
        return "SF"
    if t.endswith("희실"):
        return "SF" if t[0] in "좌중우" else "SH"
    if t.endswith("병"):
        return "GDP"
    if t.endswith("2"):
        return "2B"
    if t.endswith("3"):
        return "3B"
    return "OUT"


def games() -> dict:
    z = zipfile.ZipFile(RAW / "box_2001_2021.zip")
    d = json.loads(z.read("KBO_full_data.json"))
    for f in sorted((RAW / "box_month").glob("*.json")):
        x = json.loads(f.read_text(encoding="utf-8"))
        for g, v in ({i["id"]: i["contents"] for i in x} if isinstance(x, list) else x).items():
            d.setdefault(g, v)
    return d


def read(d: dict) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    bat, pit, ok = [], [], collections.Counter()
    for g, x in d.items():
        season = int(g[:4])
        rows = [r for s in ("away_batter", "home_batter") for r in x.get(s) or [] if "선수명" in r and "데이터가 없" not in str(r["선수명"])]
        if not rows:
            continue  # 기록표가 비어 있는 경기
        ok[season] += 1
        steal = {k: collections.Counter() for k in ("도루", "도루자")}
        for k in steal:
            v = (x.get("ETC_info") or {}).get(k) or []
            for t in v if isinstance(v, list) else [v]:  # "이병규(5회)", "박건우2(5 8회)"
                m = re.match(r"\s*(.+?)(\d*)\(", t + "(")
                steal[k][m.group(1)] += int(m.group(2) or 1)
        for r in rows:
            n = collections.Counter(result(t.strip()) for k, v in r.items() if k.isdigit() and isinstance(v, str) and "데이터" not in v for t in re.split(r"\\?/", v) if t.strip())
            if "볼넷" in r:  # 타석 표기가 없는 한 경기(2018-08-01)
                n = collections.Counter({"BB": int(r["볼넷"]), "SO": int(r["삼진"]), "HR": int(r["홈런"]), "1B": int(r["안타"]) - int(r["홈런"])})
            pa, h = sum(n.values()), n["1B"] + n["2B"] + n["3B"] + n["HR"]
            bat.append({"season": season, "game": g, "team": CODE.get(r["팀"], r["팀"]), "name": r["선수명"], "G": 1, "PA": pa, "AB": pa - n["BB"] - n["HBP"] - n["SH"] - n["SF"] - n["CI"], "R": int(r["득점"]), "H": h, "2B": n["2B"], "3B": n["3B"], "HR": n["HR"],
                        "RBI": int(r["타점"]), "SB": steal["도루"].pop(r["선수명"], 0), "CS": steal["도루자"].pop(r["선수명"], 0), "BB": n["BB"], "HBP": n["HBP"], "SO": n["SO"], "GDP": n["GDP"], "SF": n["SF"], "SH": n["SH"], "same": int(pa - n["BB"] - n["HBP"] - n["SH"] - n["SF"] - n["CI"] == int(r["타수"]) and h == int(r["안타"]))})
        for s in ("away_pitcher", "home_pitcher"):
            for r in x.get(s) or []:
                if "선수명" not in r or "데이터가 없" in str(r["선수명"]):
                    continue
                w = str(r.get("결과"))
                pit.append({"season": season, "game": g, "team": CODE.get(r["팀"], r["팀"]), "name": r["선수명"], "G": 1, "GS": int(r.get("등판") == "선발"), "AB": int(r["타수"]), "W": int(w == "승"), "L": int(w == "패"), "SV": int(w == "세"), "HLD": int(w == "홀드" or w == "홀"), "BF": int(r["타자"]), "outs": outs(r["이닝"]),
                            "H": int(r["피안타"]), "HR": int(r["홈런"]), "BBHBP": int(r["4사구"]), "SO": int(r["삼진"]), "R": int(r["실점"]), "ER": int(r["자책"])})
    return pd.DataFrame(bat), pd.DataFrame(pit), dict(ok)


def scores(d: dict) -> pd.DataFrame:
    """경기마다 두 팀의 득점과 구장(구장 보정에 쓴다)."""
    out = []
    for g, x in d.items():
        b = x.get("scoreboard") or []
        if len(b) == 2 and all(str(t.get("R", "")).isdigit() for t in b):
            out.append({"season": int(g[:4]), "game": g, "away": CODE.get(b[0]["팀"], b[0]["팀"]), "home": CODE.get(b[1]["팀"], b[1]["팀"]), "away_r": int(b[0]["R"]), "home_r": int(b[1]["R"]), "park": (x.get("ETC_info") or {}).get("구장")})
    return pd.DataFrame(out)


def renames() -> dict[str, str]:
    lines = (RAW / "rename_list.ini").read_text(encoding="utf-8").split()
    out = dict(x.split(":") for x in lines if ":" in x)
    return {**out, "유지현": "류지현"}


def link(t: pd.DataFrame, official: pd.DataFrame, key: str) -> pd.DataFrame:
    """이름과 팀으로 선수 번호를 붙인다. 가릴 수 없으면 비워 둔다."""
    new = renames()
    t = t.assign(line=t.team.map(line), id=None)
    who = {k: g for k, g in official.assign(line=official.team.map(line)).groupby("season")}
    for (season, name), ix in t.groupby(["season", "name"]).groups.items():
        o = who[season]
        c = o[o.name == name]
        if c.empty and name in new:
            c = o[o.name == new[name]]
        if c.empty and len(name) == 4:  # 네 글자까지만 적힌 외국인 이름
            c = o[o.name.str.startswith(name)]
        if c.id.nunique() == 1 and (len(ix) == 1 or t.loc[ix, key].sum() <= c[key].iloc[0]):
            t.loc[ix, "id"] = c.id.iloc[0]
            continue
        used = collections.Counter()
        rest = []
        for i in ix:
            x = c[c.line == t.at[i, "line"]]
            if len(x) == 1:
                t.at[i, "id"] = x.id.iloc[0]
                used[x.id.iloc[0]] += t.at[i, key]
            else:
                rest.append((i, len(x)))
        for i, n in rest:  # 옮기기 전 팀의 기록: 더했을 때 시즌 합이 맞는 사람의 것
            fit = [r.id for r in c.itertuples() if n == 0 and used[r.id] + t.at[i, key] == getattr(r, key)]
            if len(fit) == 1:
                t.at[i, "id"] = fit[0]
    # 이름이 달라 남은 행: 같은 해 같은 구단에서 모든 항목이 똑같은 선수가 한 명뿐이면 그 사람(개명 등)
    cols = [c for c in (BAT if key == "PA" else PIT) if c in official and c not in ("SB", "CS", "GDP")]
    used = set(zip(t.season, t.id))
    for i, r in t[t.id.isna() & (t[key] >= 5)].iterrows():
        o = who[r.season]
        o = o[(o.line == r.line) & (o[cols] == r[cols].astype(int)).all(axis=1)]
        if len(o) == 1 and (r.season, o.id.iloc[0]) not in used:
            t.at[i, "id"] = o.id.iloc[0]
    # 다른 해에 이렇게 찾은 이름은 경기가 빠져 합이 안 맞는 해에도 쓴다
    named = set(zip(official.id, official.name))
    alias = {n: g.id.iloc[0] for n, g in t[t.id.notna()].groupby("name") if g.id.nunique() == 1 and (g.id.iloc[0], n) not in named}
    used = set(zip(t.season, t.id))
    for i, r in t[t.id.isna()].iterrows():
        a = alias.get(r["name"])
        if a and (r.season, a) not in used and a in set(who[r.season].id):
            t.at[i, "id"] = a
    return t.drop(columns="line")


def main() -> None:
    d = games()
    scores(d).to_csv(WORK / "box_scores.csv", index=False)
    bat, pit, n = read(d)
    print("타석 표기로 센 타수·안타가 표의 타수·안타 칸과 같은 비율", f"{bat.same.mean():.5%}", "다른 행", int((1 - bat.same).sum()))
    b, p = base()
    for t, cols, o, key, name in ((bat, BAT, b, "PA", "batting"), (pit, PIT, p, "BF", "pitching")):
        t.groupby(["season", "team"], as_index=False)[cols].sum().to_csv(WORK / f"box_{name}_teams.csv", index=False)
        g = link(t.groupby(["season", "team", "name"], as_index=False)[cols].sum(), o, key)
        lost = g[g.id.isna()]
        print(name, "이름을 잇지 못한 행", len(lost), lost[lost[key] > 0][["season", "team", "name", key]].to_dict("records")[:20])
        g.groupby(["season", "id"], as_index=False)[cols].sum().to_csv(WORK / f"box_{name}.csv", index=False)
        lost.to_csv(WORK / f"box_{name}_unlinked.csv", index=False)
    pd.Series(n).rename_axis("season").rename("games").to_csv(WORK / "box_games.csv")


if __name__ == "__main__":
    main()
