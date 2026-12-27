"""공개용 파일을 만든다. 기록은 work/history/(1982~2026)에서 읽는다.

data/batting.csv, pitching.csv   전체 기록(내려받기용)
data/seasons/연도.json, career.json 기록 표가 고른 해만 읽는다
data/players/00~99.json          선수 페이지가 번호 끝 두 자리의 묶음만 읽는다. 선수 유형(tools/player_types.py)도 들어 있다
data/site.json                   유형 설명, 주요 선수, 시즌 목록
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import advanced as A
import player_types as T
from build_records import ROOT

sys.path.insert(0, str(Path(__file__).parent / "history"))
from common import base  # noqa: E402
from merge import GAMES  # noqa: E402

BAT = ["G", "PA", "AB", "R", "H", "2B", "3B", "HR", "TB", "RBI", "SB", "CS", "BB", "HBP", "SO", "GDP", "SH", "SF", "AVG", "OBP", "SLG", "OPS", "K_pct", "BB_pct", "wOBA", "wRC", "wRC+", "OPS+", "ISO", "BABIP", "BB_K", "SB_pct"]
PIT = ["G", "GS", "W", "L", "SV", "HLD", "CG", "SHO", "IP", "BF", "H", "HR", "BB", "HBP", "SO", "R", "ER", "ERA", "AVG", "WHIP", "K9", "BB9", "HR9", "K_pct", "BB_pct", "FIP", "ERA+", "BABIP", "LOB_pct", "K_BB", "KBB_pct"]
SUM = {"batting": [*BAT[:18], *A.SUM_BAT], "pitching": ["G", "GS", "W", "L", "SV", "HLD", "CG", "SHO", "outs", "BF", "AB", "H", "HR", "BB", "HBP", "SO", "R", "ER", *A.SUM_PIT]}
ROUND = {"AVG": 3, "OBP": 3, "SLG": 3, "OPS": 3, "ERA": 2, "WHIP": 2, "K9": 2, "BB9": 2, "HR9": 2, "K_pct": 1, "BB_pct": 1,
         "wOBA": 3, "wRC": 1, "wRC+": 0, "OPS+": 0, "ISO": 3, "BABIP": 3, "BB_K": 2, "SB_pct": 1, "FIP": 2, "ERA+": 0, "LOB_pct": 1, "K_BB": 2, "KBB_pct": 1}
CAREER_PA, CAREER_OUTS = 3000, 3000  # 통산 비율 기록의 기준: 3,000타석, 1,000이닝
FEATURED_DEFAULT = 6  # data/featured.csv가 비어 있을 때 타자와 투수에서 각각 뽑는 수
NAME = {"G": "경기", "PA": "타석", "AB": "타수", "R": "득점", "H": "안타", "2B": "2루타", "3B": "3루타", "HR": "홈런", "TB": "루타", "RBI": "타점", "SB": "도루", "CS": "도루실패", "BB": "볼넷", "HBP": "사구", "SO": "삼진", "GDP": "병살타", "SH": "희생번트", "SF": "희생플라이",
        "W": "승", "L": "패", "SV": "세이브", "HLD": "홀드", "CG": "완투", "SHO": "완봉", "outs": "이닝", "BF": "상대 타자", "ER": "자책점", "BBHBP": "4사구"}


def rates(t: pd.DataFrame, kind: str) -> pd.DataFrame:
    """비율 기록을 센 값에서 다시 계산한다. 분모가 0이면 비운다."""
    div = lambda a, b: a / b.where(b > 0)  # noqa: E731
    if kind == "batting":
        t["AVG"], t["OBP"], t["SLG"] = div(t.H, t.AB), div(t.H + t.BB + t.HBP, t.AB + t.BB + t.HBP + t.SF), div(t.TB, t.AB)
        t["OPS"], n = t.OBP + t.SLG, t.PA
    else:
        t["ERA"], t["WHIP"], t["K9"], t["BB9"], t["HR9"] = (div(k * x, t.outs) for k, x in ((27, t.ER), (3, t.H + t.BB), (27, t.SO), (27, t.BB), (27, t.HR)))
        t["AVG"], t["IP"], n = div(t.H, t.AB), t.outs // 3 + (t.outs % 3) / 10, t.BF
    t["K_pct"], t["BB_pct"] = div(100 * t.SO, n), div(100 * t.BB, n)
    t = (A.rate_batting if kind == "batting" else A.rate_pitching)(t)
    for c, d in ROUND.items():
        if c in t:
            t[c] = (t[c] + 1e-9).round(d)  # 표시 자릿수와 같으므로 두 번 반올림되지 않는다
            if d == 0:
                t[c] = t[c].astype("Int64")
    return t


def differs(text: str) -> str:
    """'GDP:4 outs:155' → '병살타 4, 이닝 51.2'"""
    out = []
    for x in str(text).split():
        c, v = x.split(":")
        v = f"{int(float(v)) // 3}.{int(float(v)) % 3}" if c == "outs" else v
        out.append(f"{NAME.get(c, c)} {v}")
    return ", ".join(out)


def verdict(r: dict) -> tuple[str, str]:
    """어디까지 확인된 기록인지와 다른 자료의 값."""
    plays, wiki = r["plays"], "diff" if r["wiki"] == "stale" else r["wiki"]
    note = []
    if plays == "diff":
        note.append(f"타석 자료: {differs(r['plays_diff'])}")
    if wiki == "diff":
        note.append(f"위키백과: {differs(r['wiki_diff'])}")
    level = "타석·위키" if plays == "same" and wiki == "same" else "타석" if plays == "same" else "위키" if wiki == "same" else "차이" if note else "합계" if plays == "sum" or r["team_ok"] else "일부" if plays == "part" else "미대조"
    return level, " / ".join(note)


def records(kind: str, lg: pd.DataFrame, pf: pd.DataFrame) -> pd.DataFrame:
    t = pd.read_csv(ROOT / f"work/history/{kind}.csv", dtype={"id": str}, keep_default_na=False, na_values=[""])
    t["plays_diff"], t["wiki_diff"] = t.plays_diff.fillna(""), t.wiki_diff.fillna("")
    if kind == "pitching":
        # 선발 횟수와 상대 타수는 시즌 자료에 없다. 타석 자료의 다른 항목이 모두 맞은 선수만 옮긴다.
        box = pd.read_csv(ROOT / "work/history/box_pitching.csv", dtype={"id": str})[["season", "id", "GS", "AB"]]
        own = pd.read_csv(ROOT / "work/pitching.csv", dtype={"id": str})[["season", "id", "GS", "AB"]]
        t = t.merge(pd.concat([box, own]), on=["season", "id"], how="left", validate="1:1")
        t.loc[t.plays.ne("same") & t.season.lt(2023), ["GS", "AB"]] = np.nan
        t.loc[t.season < 2000, "HLD"] = np.nan  # 홀드는 2000년부터 집계했다
        t["qualified"] = t.outs >= 3 * t.season.map(GAMES)
    else:
        t["qualified"] = t.PA >= (t.season.map(GAMES) * 3.1 + 1e-9).astype(int)
    t = rates((A.batting if kind == "batting" else A.pitching)(A.attach(t, lg, pf)), kind)
    t["check"], t["note"] = zip(*(verdict(r) for r in t.to_dict("records")))
    t = t.sort_values(["season", "name", "id"])
    whole = [c for c in SUM[kind] if c not in (*A.SUM_BAT, *A.SUM_PIT) and c not in (("GS", "AB", "HLD") if kind == "pitching" else ())]
    t[whole] = t[whole].astype(int)
    for c in ("GS", "AB", "HLD"):
        if c in t:
            t[c] = t[c].astype("Int64")
    return t


def career(t: pd.DataFrame, kind: str) -> pd.DataFrame:
    g = t.sort_values("season").groupby("id")
    c = g[SUM[kind]].sum(min_count=1)
    if kind == "pitching":
        for k in ("GS", "AB"):  # 한 해라도 비면 통산도 비운다
            c[k] = c[k].where(g[k].count() == g.size())
    c["name"], c["team"] = g.name.last(), g.team.agg(lambda s: "·".join(dict.fromkeys("·".join(s).split("·"))))
    c["first"], c["last"], c["years"] = g.season.min(), g.season.max(), g.size()
    c["season"] = "통산"
    c["qualified"] = c.PA >= CAREER_PA if kind == "batting" else c.outs >= CAREER_OUTS
    return rates(c.reset_index(), kind).sort_values(["name", "id"])


def featured(rec: dict[str, pd.DataFrame]) -> list[dict]:
    """첫 화면의 주요 선수: data/featured.csv에 적은 선수. 비어 있으면 최근 시즌 규정타석·규정이닝의 wRC+와 ERA+ 상위 선수로 채운다."""
    lines = [x for x in open(ROOT / "data/featured.csv", encoding="utf-8") if x.strip() and not x.startswith("#")]
    rows = [{"id": r["id"].strip(), "note": (r.get("note") or "").strip()} for r in csv.DictReader(lines)]
    if not rows:
        for k, c in (("batting", "wRC+"), ("pitching", "ERA+")):
            t = rec[k][rec[k].qualified & rec[k].season.eq(rec[k].season.max())]
            rows += [{"id": i, "note": ""} for i in t.sort_values(c, ascending=False).head(FEATURED_DEFAULT).id]
    missing = [r["id"] for r in rows if not any((t.id == r["id"]).any() for t in rec.values())]
    assert not missing, f"featured.csv에 기록이 없는 선수 번호가 있다: {missing}"
    return rows


def table(t: pd.DataFrame) -> dict:
    t = t.astype(object).where(t.notna(), None)
    rows = [[int(v) if isinstance(v, (np.integer, np.bool_)) and not isinstance(v, np.bool_) else bool(v) if isinstance(v, np.bool_) else v for v in r] for r in t.to_numpy().tolist()]
    return {"cols": list(t.columns), "rows": rows}


def dump(path: Path, x: object) -> int:
    path.write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return path.stat().st_size


def notes(lg: pd.DataFrame, pf: pd.DataFrame) -> None:
    """지표 설명 페이지에 끼워 넣을 표."""
    f = lambda v: f"{v:.3f}"  # noqa: E731
    out = ["| 시즌 | wOBA 평균 | wOBA 배율 | 볼넷 | 사구 | 안타 | 2루타 | 3루타 | 홈런 | 타석당 득점 | 평균자책점 | FIP 상수 |", "|---|" + "---:|" * 11]
    out += [f"| {y} | " + " | ".join([*(f(r[c]) for c in ("wOBA", "scale", *(f"w{e}" for e in A.EVENTS), "R_PA")), f"{r.ERA:.2f}", f"{r.cFIP:.2f}"]) + " |" for y, r in lg.sort_index(ascending=False).iterrows()]
    (ROOT / "records/_league.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    last = pf[pf.season == pf.season.max()].sort_values("PF", ascending=False)
    out = [f"| {last.season.iloc[0]}년 팀 | 홈구장 | 묶은 시즌 | 구장 | 선수 기록에 쓰는 값 |", "|---|---|---:|---:|---:|"]
    out += [f"| {r.team} | {r.park} | {r.years} | {f(r.factor)} | {f(r.PF)} |" for r in last.itertuples()]
    (ROOT / "records/_parks.md").write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    data = ROOT / "data"
    for d in ("seasons", "players"):
        (data / d).mkdir(exist_ok=True)
    key = ["season", "id", "name", "team"]
    lg, pf = A.league(*base()), A.parks()
    lg.round(5).to_csv(data / "league.csv")
    pf.assign(**pf[["factor", "PF"]].round(4), share=pf.share.round(3))[["season", "team", "park", "years", "factor", "share", "PF"]].to_csv(data / "park_factors.csv", index=False)
    notes(lg, pf)
    rec = {"batting": records("batting", lg, pf), "pitching": records("pitching", lg, pf)}
    show = {"batting": BAT, "pitching": PIT}
    tail = ["qualified", "check", "note"]
    for k, t in rec.items():
        t[[*key, *show[k], *tail]].to_csv(data / f"{k}.csv", index=False)
    seasons = sorted(set(rec["batting"].season))
    size = [dump(data / f"seasons/{s}.json", {k: table(t[t.season == s][[*key, *show[k], *tail]]) for k, t in rec.items()}) for s in seasons]
    whole = {k: career(t, k) for k, t in rec.items()}
    big = dump(data / "seasons/career.json", {k: table(c[[*key, "first", "last", "years", *show[k], "qualified"]]) for k, c in whole.items()})
    kinds = {k: T.classify(t, k) for k, t in rec.items()}
    T.page(kinds, whole["batting"].set_index("id").name.to_dict() | whole["pitching"].set_index("id").name.to_dict())
    shard = []
    for n in range(100):
        pick = {k: t[t.id.str[-2:] == f"{n:02d}"] for k, t in rec.items()}
        end = {k: c[c.id.str[-2:] == f"{n:02d}"] for k, c in whole.items()}
        shard.append(dump(data / f"players/{n:02d}.json", {**{k: table(t[[*key, *show[k], *tail]]) for k, t in pick.items()}, "career": {k: table(c[[*key, "first", "last", "years", *show[k]]]) for k, c in end.items()}, "types": {k: table(t[t.id.str[-2:] == f"{n:02d}"].drop(columns=["clear", "n"])) for k, t in kinds.items()}}))
    chosen = featured(rec)
    ids = {r["id"] for r in chosen}
    site = {"seasons": [{"season": s, "pa": int(GAMES[s] * 3.1 + 1e-9), "ip": GAMES[s]} for s in seasons], "career": {"pa": CAREER_PA, "ip": CAREER_OUTS // 3},
            "types": pd.read_csv(ROOT / "content/types.csv").set_index("key").drop(columns="kind").to_dict("index"), "featured": chosen, "featured_records": {k: table(t[t.id.isin(ids)][[*key, *show[k]]]) for k, t in rec.items()}}
    n = dump(data / "site.json", site)
    print("타자", len(rec["batting"]), "투수", len(rec["pitching"]), "선수", len(set(rec["batting"].id) | set(rec["pitching"].id)), "| KB: site", n // 1024, "시즌 최대", max(size) // 1024, "통산", big // 1024, "선수 묶음 최대", max(shard) // 1024)
    for k, t in rec.items():
        print(k, t.check.value_counts().to_dict(), "규정", int(t.qualified.sum()))


if __name__ == "__main__":
    main()
