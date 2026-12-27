"""문자중계(타석·투구 단위)에서 선수 기본 기록을 만든다. 결과는 work/에 저장하며 공개하지 않는다.

공개할 항목은 build_site_data.py가 골라 data/에 옮긴다.
만들 수 없는 기록: 도루(폭투·보크와 구분할 수 없음), 자책점(기록원 판단이 필요함), 승·패·세이브·홀드.
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(os.environ.get("KBO_PROJECT", Path.home() / "Desktop/antigravity/kbo_abs_metrics"))
SEASONS = (2023, 2024, 2025, 2026)
TEAM = {"WO": "키움", "OB": "두산", "HT": "KIA", "SK": "SSG", "SS": "삼성", "HH": "한화", "LT": "롯데", "LG": "LG", "KT": "KT", "NC": "NC"}
HITS = ["single", "double", "triple", "home_run"]
GAMES = 144
QUAL_PA, QUAL_IP = int(GAMES * 3.1), GAMES  # 규정타석 446, 규정이닝 144


def load(season: int) -> pd.DataFrame:
    """한 행이 한 타석인 표. 도중에 끝난 타석(견제사로 이닝 종료 등)은 done=False로 남긴다."""
    d = pd.read_parquet(SOURCE / f"data/kbo_pbp_{season}.parquet").sort_values(["game_pk", "at_bat_number", "pitch_number"])
    keys = ["game_pk", "at_bat_number"]
    first, last = d.drop_duplicates(keys), d.drop_duplicates(keys, keep="last").reset_index(drop=True)
    last["start_score"] = (first.home_score + first.away_score).to_numpy()
    last["season"], last["done"] = season, last.events.notna()
    top = last.inning_topbot == "top"
    last["bat_team"], last["pit_team"] = np.where(top, last.away_team, last.home_team), np.where(top, last.home_team, last.away_team)
    last["runs_mid"] = last.home_score + last.away_score - last.start_score           # 타석 도중(폭투·도루 등)에 들어온 점수
    last["runs_end"] = last.post_home_score + last.post_away_score - last.home_score - last.away_score
    last["outs_made"] = (last.post_outs - last.outs_when_up).clip(lower=0)
    last["batter_c"], last["pitcher_c"] = credited(d, last, "batter"), credited(d, last, "pitcher")
    return last


def credited(d: pd.DataFrame, last: pd.DataFrame, who: str) -> np.ndarray:
    """타석 결과를 기록할 선수. 타석 도중에 바뀌었으면 야구규칙을 따른다.

    9.15(b): 2스트라이크에서 나온 대타가 삼진을 당하면 앞 타자의 기록이다.
    9.16(h): 볼카운트 2-0, 2-1, 3-0, 3-1, 3-2에서 나온 투수가 볼넷을 내주면 앞 투수의 기록이다.
    """
    keys = ["game_pk", "at_bat_number"]
    out = last.set_index(keys)[who].copy()
    for key, g in d[d.groupby(keys)[who].transform("nunique") > 1].groupby(keys, sort=False):
        event, x = g.events.iloc[-1], g[who].to_numpy()
        for i in range(len(g) - 1, 0, -1):
            if x[i] == x[i - 1]:
                continue
            count = (g.balls.iloc[i], g.strikes.iloc[i])
            if (who == "batter" and event == "strikeout" and count[1] == 2) or (who == "pitcher" and event == "walk" and count in ((2, 0), (2, 1), (3, 0), (3, 1), (3, 2))):
                out[key] = x[i - 1]
    return out.to_numpy()


def outs_by_pitcher(p: pd.DataFrame) -> pd.Series:
    """투수가 잡은 아웃. 타석 안의 아웃에 타석과 타석 사이의 아웃(견제사 등)을 더한다."""
    half = p.groupby(["game_pk", "inning", "inning_topbot"], sort=False)
    after = half.outs_when_up.shift(-1)
    between = (after - p.post_outs).clip(lower=0).fillna(0)  # 다음 타석이 시작될 때 아웃이 늘어 있으면 다음 타석의 투수가 잡은 것
    taker = half.pitcher.shift(-1).where(between > 0, p.pitcher)
    final = p.groupby("game_pk").cumcount(ascending=False) == 0
    closing = (after.isna() & ~final) * (3 - p.post_outs).clip(lower=0)  # 마지막 타석 뒤 주자가 잡혀 끝난 이닝
    return p.groupby("pitcher").outs_made.sum().add(between.groupby(taker).sum(), fill_value=0).add(closing.groupby(p.pitcher).sum(), fill_value=0).astype(int)


def runs_by_player(p: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """득점자를 되살린다. 타석 전에 있던 주자와 타자 가운데 타석 뒤에 사라진 사람이 앞선 주자부터 득점한 것으로 본다.

    투수의 실점은 그 주자를 내보낸 투수에게 기록한다.
    """
    scored, charged = {}, {}
    for _, g in p.groupby(["game_pk", "inning", "inning_topbot"], sort=False):
        owner = {}
        for r in g.itertuples():
            before = [x for x in (r.on_3b, r.on_2b, r.on_1b) if isinstance(x, str)]
            after = {x for x in (r.post_on_1b, r.post_on_2b, r.post_on_3b) if isinstance(x, str)}
            line = before + ([r.batter] if r.done else [])
            gone = [x for x in line if x not in after]
            owner.setdefault(r.batter, r.pitcher)
            runs = int(r.runs_mid + r.runs_end)
            for x in gone[:runs]:
                scored[x] = scored.get(x, 0) + 1
                q = owner.get(x, r.pitcher)
                charged[q] = charged.get(q, 0) + 1
            left = gone[runs:]
            for x in after - set(line):  # 대주자는 바뀐 주자를 내보낸 투수를 이어받는다
                owner[x] = owner.get(left[0], r.pitcher) if left else r.pitcher
    return pd.Series(scored, dtype=float), pd.Series(charged, dtype=float)


def batting(p: pd.DataFrame, runs: pd.Series) -> pd.DataFrame:
    q = p[p.done]
    e = q.events
    t = pd.DataFrame({"PA": 1, "H": e.isin(HITS), "2B": e == "double", "3B": e == "triple", "HR": e == "home_run", "BB": e == "walk", "HBP": e == "hit_by_pitch",
                      "SO": e == "strikeout", "SH": e == "sac_bunt", "SF": e == "sac_fly", "RBI": np.where(e.isin(["double_play", "triple_play", "field_error", "strikeout"]), 0, q.runs_end)}).astype(int)
    t["CI"] = (e == "catcher_interference").astype(int)
    t = t.groupby(q.batter_c.to_numpy()).sum()
    t.insert(0, "G", q.groupby("batter").game_pk.nunique())
    t["R"] = runs.reindex(t.index).fillna(0).astype(int)
    t["AB"] = t.PA - t.BB - t.HBP - t.SH - t.SF - t.CI
    t["TB"] = t.H + t["2B"] + 2 * t["3B"] + 3 * t.HR
    t["AVG"], t["OBP"], t["SLG"] = t.H / t.AB, (t.H + t.BB + t.HBP) / (t.AB + t.BB + t.HBP + t.SF), t.TB / t.AB
    t["OPS"] = t.OBP + t.SLG
    t["BABIP"] = (t.H - t.HR) / (t.AB - t.SO - t.HR + t.SF)
    t["K_pct"], t["BB_pct"] = 100 * t.SO / t.PA, 100 * t.BB / t.PA
    t["qualified"] = t.PA >= QUAL_PA
    return t


def pitching(p: pd.DataFrame, charged: pd.Series) -> pd.DataFrame:
    q = p[p.done]
    e = q.events
    t = pd.DataFrame({"BF": 1, "H": e.isin(HITS), "HR": e == "home_run", "BB": e == "walk", "HBP": e == "hit_by_pitch", "SO": e == "strikeout",
                      "AB": ~e.isin(["walk", "hit_by_pitch", "sac_bunt", "sac_fly", "catcher_interference"]), "SF": e == "sac_fly"}).astype(int).groupby(q.pitcher_c.to_numpy()).sum()
    starters = p[p.inning == 1].drop_duplicates(["game_pk", "pit_team"])
    t.insert(0, "G", p.groupby("pitcher").game_pk.nunique())
    t.insert(1, "GS", starters.pitcher.value_counts().reindex(t.index).fillna(0).astype(int))
    t["outs"] = outs_by_pitcher(p)
    t["IP"] = t.outs // 3 + (t.outs % 3) / 10  # 표기용: 197.1은 197과 1/3이닝
    t["R"] = charged.reindex(t.index).fillna(0).astype(int)
    ip = t.outs.where(t.outs > 0) / 3
    t["RA9"], t["WHIP"], t["K9"], t["BB9"], t["HR9"] = 9 * t.R / ip, (t.H + t.BB) / ip, 9 * t.SO / ip, 9 * t.BB / ip, 9 * t.HR / ip
    t["K_pct"], t["BB_pct"] = 100 * t.SO / t.BF, 100 * t.BB / t.BF
    t["AVG"] = t.H / t.AB.where(t.AB > 0)
    t["OBP"] = (t.H + t.BB + t.HBP) / (t.AB + t.BB + t.HBP + t.SF)
    t["qualified"] = ip >= QUAL_IP
    return t


def label(t: pd.DataFrame, p: pd.DataFrame, role: str, side: str) -> pd.DataFrame:
    """이름과 팀을 붙인다. 시즌 중 팀을 옮긴 선수는 두 팀을 차례로 적는다."""
    g = p.groupby(role)
    t.insert(0, "name", g[f"{role}_name"].last())
    t.insert(1, "team", g[side].agg(lambda s: "·".join(TEAM[x] for x in dict.fromkeys(s))))
    t.insert(0, "season", int(p.season.iloc[0]))
    return t.rename_axis("id").reset_index()


def season_tables(s: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    p = load(s).sort_values(["game_date", "game_pk", "at_bat_number"])
    runs, charged = runs_by_player(p)
    total = int((p.runs_mid + p.runs_end).sum())
    assert runs.sum() == charged.sum() == total, f"{s}: 득점자를 찾지 못한 점수가 있다"
    g = p.groupby("game_pk").agg(h=("home_team", "first"), a=("away_team", "first"), hs=("post_home_score", "max"), as_=("post_away_score", "max"))
    z = pd.concat([pd.DataFrame({"team": g.h, "f": g.hs, "ag": g.as_}), pd.DataFrame({"team": g.a, "f": g.as_, "ag": g.hs})])
    w = pd.DataFrame({"W": z.f > z.ag, "D": z.f == z.ag, "L": z.f < z.ag, "RS": z.f, "RA": z.ag}).astype(int).groupby(z.team.map(TEAM)).sum()
    print(f"{s}: 경기 {p.game_pk.nunique()}, 타석 {int(p.done.sum()):,}, 점수 {total:,}", flush=True)
    return label(batting(p, runs), p, "batter", "bat_team"), label(pitching(p, charged), p, "pitcher", "pit_team"), w.assign(season=s).reset_index()


def main() -> None:
    out = ROOT / "work"
    out.mkdir(exist_ok=True)
    with ProcessPoolExecutor(len(SEASONS)) as pool:
        parts = list(pool.map(season_tables, SEASONS))
    for name, tables in zip(("batting", "pitching", "teams"), zip(*parts)):
        pd.concat(tables).to_csv(out / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
