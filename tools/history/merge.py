"""시즌 자료를 타석 계산(2001~)과 위키백과에 맞춰 보고, 선수-시즌마다 어디까지 확인됐는지 적는다."""
from __future__ import annotations

import json
import zipfile
from itertools import combinations

import pandas as pd

from common import RAW, ROOT, WORK, base, line

GAMES = {**dict.fromkeys((1982,), 80), **dict.fromkeys((1983, 1984), 100), 1985: 110, **dict.fromkeys(range(1986, 1989), 108), **dict.fromkeys((1989, 1990), 120), **dict.fromkeys(range(1991, 1999), 126), 1999: 132, **dict.fromkeys(range(2000, 2005), 133),
         **dict.fromkeys(range(2005, 2009), 126), **dict.fromkeys(range(2009, 2013), 133), 2013: 128, 2014: 128, **dict.fromkeys(range(2015, 2027), 144)}
BOX = {"batting": ["G", "PA", "AB", "R", "H", "2B", "3B", "HR", "RBI", "SB", "CS", "BB", "HBP", "SO", "GDP", "SF", "SH"], "pitching": ["G", "W", "L", "SV", "HLD", "BF", "outs", "H", "HR", "BBHBP", "SO", "R", "ER"]}
PITCH = {"batting": ["PA", "AB", "H", "2B", "3B", "HR", "TB", "BB", "HBP", "SO", "SF", "SH"], "pitching": ["BF", "outs", "H", "HR", "BB", "HBP", "SO"]}
KEY = {"batting": "PA", "pitching": "BF"}


SR_TEAM = {"MBC Blue Dragons": "MBC", "Binggre Eagles": "빙그레", "Chungbo Pintos": "청보", "Doosan Bears": "두산", "Haitai Tigers": "해태", "Hanwha Eagles": "한화", "Hyundai Unicorns": "현대", "KT Wiz": "KT", "Kia Tigers": "KIA", "Kiwoom Heroes": "키움", "LG Twins": "LG", "Lotte Giants": "롯데", "NC Dinos": "NC",
           "Nexen Heroes": "넥센", "OB Bears": "OB", "Pacific Dolphins": "태평양", "SK Wyverns": "SK", "SSG Landers": "SSG", "Sammi Superstars": "삼미", "Samsung Lions": "삼성", "Ssangbangwool Raiders": "쌍방울", "Woori Heroes": "우리"}
SR = {"batting": ("baseball-kbo-batting-data-1982-2021.zip", "kbobattingdata.csv", {"AB": "at_bats", "H": "hits", "2B": "doubles", "3B": "triples", "HR": "homeruns", "R": "runs", "RBI": "RBI", "BB": "bases_on_balls", "SO": "strikeouts", "HBP": "HBP", "SH": "sacrifice_hits", "SF": "sacrifice_flies", "GDP": "GDP"}),
      "pitching": ("korean-baseball-pitching-data-1982-2021.zip", "kbopitchingdata.csv", {"BF": "batters_faced", "H": "hits", "HR": "home_runs", "SO": "strikeouts", "R": "runs", "W": "wins", "L": "losses", "SV": "saves"})}


def left_out(rows: list[tuple], gap: tuple) -> tuple | None:
    """팀 합의 차이가 어떤 선수 1~4명의 기록을 더한 값과 모든 항목에서 같으면 그 선수들의 위치."""
    if min(gap) < 0:
        return None
    add = lambda a, b: tuple(x + y for x, y in zip(a, b))  # noqa: E731
    one = [(i, r) for i, r in enumerate(rows) if any(r) and all(x <= y for x, y in zip(r, gap))]
    pair = {}
    for (i, a), (j, b) in combinations(one, 2):
        pair.setdefault(add(a, b), (i, j))
    single = {r: (i,) for i, r in reversed(one)}
    if gap in single or gap in pair:
        return single.get(gap) or pair[gap]
    for few in (single, pair):  # 3명, 4명
        for r, ids in pair.items():
            rest = few.get(tuple(x - y for x, y in zip(gap, r)))
            if rest and not set(rest) & set(ids):
                return ids + rest
    return None


def teams(side: str, own: pd.DataFrame) -> pd.DataFrame:
    """팀-시즌마다 선수 기록의 합이 Sports Reference의 팀 기록과 모든 항목에서 같은지.

    그 자료의 1982~2000년 팀 기록에는 시즌 중에 옮긴 선수가 빠져 있다. 그래서 차이가 선수 몇 명의 기록과
    정확히 같으면 그 선수들(out)을 뺀 나머지는 확인된 것으로 본다.
    """
    z, f, cols = SR[side]
    r = pd.read_csv(zipfile.ZipFile(RAW / z).open(f))
    r["team"] = r.team.map(SR_TEAM)
    assert r.team.notna().all()
    r = r.set_index(["year", "team"])[list(cols.values())].set_axis(list(cols), axis=1)
    own = own.replace({"team": {"히어로즈": "우리"}})
    out = []
    for (y, t), g in own.groupby(["season", "team"]):
        if (y, t) not in r.index:
            continue
        gap = tuple(int(x) for x in g[list(cols)].sum() - r.loc[(y, t)])
        gone = left_out([tuple(map(int, x)) for x in g[list(cols)].to_numpy()], gap) if any(gap) and "id" in g else None
        out.append({"year": y, "team": t, "same": not any(gap), "ok": not any(gap) or gone is not None, "out": list(g.id.iloc[list(gone)]) if gone else [], "names": list(g["name"].iloc[list(gone)]) if gone else []})
    return pd.DataFrame(out).set_index(["year", "team"])


def games_seen() -> tuple[pd.Series, pd.Series]:
    """타석 자료에 들어 있는 경기 수와 그해 전체 경기 수."""
    seen = pd.read_csv(WORK / "box_games.csv").set_index("season").games
    teams = seen.index.map(lambda s: 8 if s < 2013 else 9 if s < 2015 else 10)
    return seen, pd.Series([GAMES[s] * t // 2 for s, t in zip(seen.index, teams)], index=seen.index)


def check_box(o: pd.DataFrame, side: str) -> pd.DataFrame:
    """2001~2022년. same 모두 일치, sum 이름이 같은 두 사람을 합쳐 일치, part 빠진 경기만큼 적음, diff 다름, none 이어지지 않음."""
    cols, x = BOX[side], pd.read_csv(WORK / f"box_{side}.csv", dtype={"id": str}).set_index(["season", "id"])
    lost = pd.read_csv(WORK / f"box_{side}_unlinked.csv").groupby(["season", "team", "name"])[cols].sum()
    seen, total = games_seen()
    out = {}
    for r in o[(o.season >= 2001) & (o.season <= 2022)].to_dict("records"):
        k = (r["season"], r["id"])
        if k not in x.index:
            continue
        d = [c for c in cols if x.at[k, c] != r[c]]
        short = seen[r["season"]] < total[r["season"]] and all(x.at[k, c] <= r[c] for c in cols)
        out[k] = ("same", "") if not d else ("part", "") if short else ("diff", " ".join(f"{c}:{int(x.at[k, c])}" for c in d))
    for (season, team, name), v in lost.iterrows():
        c = o[(o.season == season) & (o.name == name) & (o.team.map(line) == line(team))]
        if len(c) > 1 and (c[cols].sum() == v).all():
            out.update({(season, i): ("sum", "") for i in c.id})
    return pd.DataFrame([(*k, *v) for k, v in out.items()], columns=["season", "id", "plays", "plays_diff"])


def check_pitch(o: pd.DataFrame, side: str) -> pd.DataFrame:
    """2023~2026년. 투구 단위 자료(build_records.py)로 계산한 값과 비교한다."""
    x = pd.read_csv(ROOT / f"work/{side}.csv", dtype={"id": str})
    m = o.merge(x, on=["season", "id"], suffixes=("", "_x"))
    bad = m.apply(lambda r: " ".join(f"{c}:{int(r[c + '_x'])}" for c in PITCH[side] if r[c] != r[c + "_x"]), axis=1)
    return pd.DataFrame({"season": m.season, "id": m.id, "plays": bad.eq("").map({True: "same", False: "diff"}), "plays_diff": bad})


def check_wiki(o: pd.DataFrame, side: str) -> pd.DataFrame:
    w = pd.read_csv(WORK / f"wiki_{side}.csv", dtype={"id": str})
    cols = [c for c in w.columns if c in o and c not in ("season", "id", "team", "IP", "ERA", "name")]
    base_ = o.set_index(["season", "id"])
    out = []
    for (season, i), g in w.groupby(["season", "id"]):
        r = base_.loc[(season, i)]
        best = None
        for v in [g[cols].iloc[j] for j in range(len(g))] + ([g[cols].sum(min_count=len(g))] if len(g) > 1 else []):  # 팀별 두 줄은 합도 시험
            have = [c for c in cols if pd.notna(v[c])]
            d = [c for c in have if v[c] != r[c]]
            if best is None or len(d) < len(best[1]):
                best = (have, d, v)
        have, d, v = best
        # 시즌 도중에 멈춘 표: 모든 값이 시즌 합보다 작거나 같고 경기 수가 적다
        stale = bool(d) and "G" in d and all(v[c] <= r[c] for c in have)
        out.append((season, i, len(have), "same" if not d else "stale" if stale else "diff", " ".join(f"{c}:{v[c]:g}" for c in d), g.title.iloc[0], g.rev.iloc[0]))
    return pd.DataFrame(out, columns=["season", "id", "wiki_n", "wiki", "wiki_diff", "wiki_title", "wiki_rev"])


def main() -> None:
    summary = {}
    for side, o in zip(("batting", "pitching"), base()):
        if side == "pitching":
            o["BBHBP"] = o.BB + o.HBP
        else:
            assert (o.TB == o.H + o["2B"] + 2 * o["3B"] + 3 * o.HR).all()
        plays = pd.concat([check_box(o, side), check_pitch(o, side)])
        t = o.merge(plays, on=["season", "id"], how="left", validate="1:1").merge(check_wiki(o, side), on=["season", "id"], how="left", validate="1:1")
        t[["plays", "wiki"]] = t[["plays", "wiki"]].fillna("none")
        ok = teams(side, o)
        sure, gone = set(ok.index[ok.ok]), {(k[0], i) for k, ids in ok.out.items() for i in ids}
        t["team_ok"] = [(s, "우리" if x == "히어로즈" else x) in sure and (s, i) not in gone for s, x, i in zip(t.season, t.team, t.id)]
        t.to_csv(WORK / f"{side}.csv", index=False)
        era = pd.cut(t.season, [1981, 2000, 2022, 2026], labels=["1982-2000", "2001-2022", "2023-2026"])
        print(f"== {side}", len(t))
        print(pd.crosstab([era, t.plays], t.wiki).to_string())
        big = t[KEY[side]] >= 100
        print("100타석(상대 타자) 이상에서 위키백과로 확인된 비율", (t[big].wiki == "same").groupby(era[big], observed=True).mean().round(3).to_dict(), "있는 비율", (t[big].wiki != "none").groupby(era[big], observed=True).mean().round(3).to_dict())
        summary[side] = {str(e): {f"{a}/{b}": int(n) for (a, b), n in g.groupby(["plays", "wiki"]).size().items()} for e, g in t.groupby(era, observed=True)}
    (WORK / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
