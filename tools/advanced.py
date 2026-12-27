"""널리 쓰이는 세이버 지표(wOBA, wRC+, OPS+, FIP, ERA+ 등)를 시즌 기록에서 계산한다.

league()  시즌마다의 리그 평균과 가중치. 가중치는 톰 탱고가 공개한 방식(리그의 아웃당 득점에서 구함)을 따른다.
parks()   2001년 이후 팀마다의 구장 보정값. 경기별 점수에서 구한다. 그 전은 경기별 점수가 없어 보정하지 않는다.
batting(), pitching()  선수 기록에 지표를 붙인다.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from build_records import ROOT, SEASONS, SOURCE, TEAM

WORK = ROOT / "work/history"
EVENTS = ["BB", "HBP", "1B", "2B", "3B", "HR"]
WINDOW = 2  # 앞뒤 두 해까지 묶는다


def league(b: pd.DataFrame, p: pd.DataFrame) -> pd.DataFrame:
    s = b.groupby("season")[["PA", "AB", "R", "H", "2B", "3B", "HR", "TB", "SB", "CS", "BB", "HBP", "SO", "SF"]].sum()
    q = p.groupby("season")[["outs", "R", "ER", "HR", "BB", "HBP", "SO"]].sum()
    s["1B"] = s.H - s["2B"] - s["3B"] - s.HR
    per_out = q.R / q.outs
    run = pd.DataFrame({"BB": per_out + .14, "HBP": per_out + .165, "1B": per_out + .295, "2B": per_out + .595, "3B": per_out + .865, "HR": 1.4})
    total = sum(run[e] * s[e] for e in EVENTS) + .2 * s.SB - (2 * per_out + .075) * s.CS
    reach = s.H + s.BB + s.HBP
    minus, plus = total / (s.AB - s.H + s.SF), total / reach
    out = pd.DataFrame({"scale": 1 / (plus + minus)})
    for e in EVENTS:
        out[f"w{e}"] = (run[e] + minus) * out.scale
    out["wOBA"] = sum(out[f"w{e}"] * s[e] for e in EVENTS) / (s.AB + s.BB + s.HBP + s.SF)
    out["R_PA"], out["OBP"], out["SLG"] = s.R / s.PA, reach / (s.AB + s.BB + s.HBP + s.SF), s.TB / s.AB
    out["ERA"] = 27 * q.ER / q.outs
    out["cFIP"] = out.ERA - 3 * (13 * q.HR + 3 * (q.BB + q.HBP) - 2 * q.SO) / q.outs
    return out


def games() -> pd.DataFrame:
    """2001년 이후 모든 경기의 두 팀 득점."""
    new = []
    for y in SEASONS:
        d = pd.read_parquet(SOURCE / f"data/kbo_pbp_{y}.parquet", columns=["game_pk", "home_team", "away_team", "post_home_score", "post_away_score"])
        g = d.groupby("game_pk").agg(home=("home_team", "first"), away=("away_team", "first"), home_r=("post_home_score", "max"), away_r=("post_away_score", "max")).reset_index(names="game")
        new.append(g.assign(season=y, home=g.home.map(lambda x: TEAM.get(x, x)), away=g.away.map(lambda x: TEAM.get(x, x))))
    t = pd.concat([pd.read_csv(WORK / "box_scores.csv").drop(columns="park"), *new], ignore_index=True)
    assert set(t.season[t.home.isna() | t.away.isna()]) <= {2009}
    return t.fillna({"home": "히어로즈", "away": "히어로즈"}).assign(runs=t.home_r + t.away_r)  # 2009년 히어로즈는 자료에 이름이 비어 있다


def park_of(team: str, season: int) -> str:
    """주로 쓰는 홈구장. 청주, 포항 같은 제2구장 경기는 홈구장에 함께 넣는다."""
    moves = {"KIA": [(2014, "광주 무등"), (9999, "광주 챔피언스필드")], "삼성": [(2016, "대구 시민"), (9999, "대구 라이온즈파크")], "NC": [(2019, "마산"), (9999, "창원NC파크")], "한화": [(2025, "대전 한밭"), (9999, "대전 한화생명볼파크")],
             "SK": [(2002, "인천 숭의"), (9999, "인천 문학")], "넥센": [(2016, "목동"), (9999, "고척")]}
    fixed = {"LG": "잠실", "두산": "잠실", "롯데": "사직", "KT": "수원", "현대": "수원(현대)", "SSG": "인천 문학", "키움": "고척", "우리": "목동", "히어로즈": "목동"}
    return fixed.get(team) or next(p for until, p in moves[team] if season < until)


def parks() -> pd.DataFrame:
    """팀-시즌마다 구장 보정값(1보다 크면 점수가 많이 나는 구장)."""
    g = games()
    g["park"] = [park_of(t, s) for t, s in zip(g.home, g.season)]
    one = []
    for (s, k), x in g.groupby(["season", "park"]):
        teams = set(x.home)
        y = g[(g.season == s) & (g.home.isin(teams) | g.away.isin(teams)) & (g.park != k)]
        one.append({"season": s, "park": k, "teams": teams, "n_in": len(x), "in": x.runs.mean(), "n_out": len(y), "out": y.runs.mean(), "n_parks": g[g.season == s].park.nunique()})
    one = pd.DataFrame(one)
    sd2 = g.groupby("season").runs.var().mean() / g.groupby("season").runs.mean().mean() ** 2  # 한 경기 점수의 흔들림(평균 대비)
    rows = []
    for r in one.itertuples():
        w = one[(one.park == r.park) & ((one.season - r.season).abs() <= WINDOW)]
        ratio = (w["in"] * w.n_in).sum() / (w["out"] * w.n_in).sum()  # 해마다 원정 평균에 견준 홈 득점
        rows.append({"season": r.season, "park": r.park, "years": len(w), "raw": np.log(ratio), "noise": sd2 * (1 / w.n_in.sum() + 1 / w.n_out.sum()), "n_parks": r.n_parks, "teams": r.teams, "n_in": r.n_in})
    t = pd.DataFrame(rows)
    single = one.assign(raw=np.log(one["in"] / one["out"]), noise=sd2 * (1 / one.n_in + 1 / one.n_out))
    tau2 = max(single.raw.var() - single.noise.mean(), 0)  # 구장마다의 진짜 차이
    t["keep"] = tau2 / (tau2 + t.noise)
    f = np.exp(t.raw * t.keep)
    t["factor"] = f * t.n_parks / (t.n_parks - 1 + f)  # 원정 평균 대신 리그 평균(자기 구장 포함)에 견준 값
    t.attrs.update(tau=tau2 ** .5, game_sd=sd2 ** .5)
    out = []
    for r in t.itertuples():
        for team in sorted(r.teams):
            m = g[(g.season == r.season) & ((g.home == team) | (g.away == team))]
            share = (m.park == r.park).mean()
            out.append({"season": r.season, "team": team, "park": r.park, "years": r.years, "keep": r.keep, "factor": r.factor, "share": share, "PF": 1 + (r.factor - 1) * share})
    out = pd.DataFrame(out).sort_values(["season", "team"]).reset_index(drop=True)
    out["PF"] /= out.groupby("season").PF.transform("mean")  # 그해 팀 평균이 1이 되게
    out.attrs.update(t.attrs)
    return out


def div(a: pd.Series, b: pd.Series) -> pd.Series:
    return a / b.where(b > 0)


def attach(t: pd.DataFrame, lg: pd.DataFrame, pf: pd.DataFrame) -> pd.DataFrame:
    """선수-시즌 표에 그해의 리그 값(lg_)과 팀의 구장 보정값(PF, 없으면 1)을 붙인다."""
    t = t.merge(lg.add_prefix("lg_"), left_on="season", right_index=True, how="left", validate="m:1")
    t = t.merge(pf[["season", "team", "PF"]], on=["season", "team"], how="left", validate="m:1")
    assert t.PF.notna()[t.season >= 2001].all(), t[(t.season >= 2001) & t.PF.isna()][["season", "team"]].drop_duplicates()
    t["PF"] = t.PF.fillna(1.0)
    return t


# 통산을 낼 수 있도록 더할 수 있는 양을 함께 남긴다(이름이 _로 시작).
SUM_BAT = ["_woba", "_wden", "wRC", "_wrc_adj", "_wrc_exp", "_opsp"]
SUM_PIT = ["_fipc", "_er_exp"]


def batting(t: pd.DataFrame) -> pd.DataFrame:
    """시즌 기록에 더할 수 있는 양을 붙인다. 비율은 rate_batting()에서 낸다."""
    one = {**{e: t[e] for e in EVENTS if e != "1B"}, "1B": t.H - t["2B"] - t["3B"] - t.HR}
    t["_woba"] = sum(t[f"lg_w{e}"] * one[e] for e in EVENTS)
    t["_wden"] = t.AB + t.BB + t.HBP + t.SF
    raa = (t._woba - t.lg_wOBA * t._wden) / t.lg_scale
    t["wRC"] = raa + t.lg_R_PA * t.PA
    t["_wrc_adj"] = t.wRC + (1 - t.PF) * t.lg_R_PA * t.PA
    t["_wrc_exp"] = t.lg_R_PA * t.PA
    obp, slg = div(t.H + t.BB + t.HBP, t._wden), div(t.TB, t.AB)
    t["_opsp"] = 100 * (obp.fillna(0) / t.lg_OBP + slg.fillna(0) / t.lg_SLG - 1) / t.PF * t.PA
    return t


def rate_batting(t: pd.DataFrame) -> pd.DataFrame:
    t["wOBA"], t["wRC+"] = div(t._woba, t._wden), 100 * div(t._wrc_adj, t._wrc_exp)
    t["OPS+"] = div(t._opsp, t.PA).where(t.AB > 0)
    t["ISO"], t["BABIP"] = div(t.TB - t.H, t.AB), div(t.H - t.HR, t.AB - t.SO - t.HR + t.SF)
    t["BB_K"], t["SB_pct"] = div(t.BB, t.SO), 100 * div(t.SB, t.SB + t.CS)
    return t


def pitching(t: pd.DataFrame) -> pd.DataFrame:
    t["_fipc"] = t.lg_cFIP * t.outs
    t["_er_exp"] = t.lg_ERA * t.PF * t.outs / 27
    return t


def rate_pitching(t: pd.DataFrame) -> pd.DataFrame:
    t["FIP"] = div(3 * (13 * t.HR + 3 * (t.BB + t.HBP) - 2 * t.SO) + t._fipc, t.outs)
    t["ERA+"] = 100 * div(t._er_exp, t.ER)
    t["BABIP"] = div(t.H - t.HR, t.BF - t.BB - t.HBP - t.SO - t.HR)
    t["LOB_pct"] = 100 * div(t.H + t.BB + t.HBP - t.R, t.H + t.BB + t.HBP - 1.4 * t.HR)
    t["K_BB"], t["KBB_pct"] = div(t.SO, t.BB), 100 * div(t.SO - t.BB, t.BF)
    return t
