"""wOBA 가중치가 KBO에 맞는지 2023~2026년 타석 자료로 확인한다.

아웃·주자 상황마다의 기대 득점(RE24)으로 사건별 득점 가치를 직접 구해, 리그 득점에서 유도한 가중치와 비교한다.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "history"))
import advanced as A  # noqa: E402
from build_records import SEASONS, load  # noqa: E402
from common import base  # noqa: E402

KIND = {"walk": "BB", "hit_by_pitch": "HBP", "single": "1B", "double": "2B", "triple": "3B", "home_run": "HR"}


def main() -> None:
    t = pd.concat([load(y) for y in SEASONS], ignore_index=True)
    half = ["game_pk", "inning", "inning_topbot"]
    t["state"] = t.outs_when_up.astype(int) * 8 + sum((t[f"on_{i}b"].notna() & t[f"on_{i}b"].ne(0) & t[f"on_{i}b"].ne("")).astype(int) * 2 ** (i - 1) for i in (1, 2, 3))
    t["runs"] = t.runs_mid + t.runs_end
    t = t[~t.inning.ge(9)].copy()  # 끝내기로 끊기는 이닝을 뺀다
    t["rest"] = t.groupby(half).runs.transform(lambda x: x[::-1].cumsum()[::-1])
    exp = t.groupby(["season", "state"]).rest.mean()
    t["re"] = exp.reindex(pd.MultiIndex.from_frame(t[["season", "state"]])).to_numpy()
    t["next"] = t.groupby(half).re.shift(-1).fillna(0)
    t["value"] = t.next + t.runs - t.re
    d = t[t.done]
    kind = d.events.map(KIND).fillna("OUT").where(~d.events.isin(["sac_bunt", "catcher_interference"]))
    v = d.groupby(["season", kind.rename("kind")]).value.mean().unstack()
    b, p = base()
    lg = A.league(b, p)
    s = b[b.season.isin(SEASONS)].copy()
    out = v.OUT
    raw = v[A.EVENTS].sub(out, axis=0)  # 아웃 대비 득점 가치
    one = s.assign(**{"1B": s.H - s["2B"] - s["3B"] - s.HR})
    sums = one.groupby("season")[A.EVENTS].sum()
    den = (one.AB + one.BB + one.HBP + one.SF).groupby(one.season).sum()
    scale = lg.wOBA.loc[list(SEASONS)] / ((raw * sums).sum(axis=1) / den)
    mine = raw.mul(scale, axis=0)
    print("실제 상황에서 구한 가중치\n", mine.round(3).to_string(), "\n유도한 가중치\n", lg.loc[list(SEASONS), [f"w{e}" for e in A.EVENTS]].round(3).to_string())
    print("scale", pd.DataFrame({"실제": scale, "유도": lg.scale.loc[list(SEASONS)]}).round(3).to_string())
    q = one[one.PA >= 446].copy()
    a = sum(q.season.map(lg[f"w{e}"]) * q[e] for e in A.EVENTS) / (q.AB + q.BB + q.HBP + q.SF)
    c = sum(q.season.map(mine[e]) * q[e] for e in A.EVENTS) / (q.AB + q.BB + q.HBP + q.SF)
    x = 100 * ((a - q.season.map(lg.wOBA)) / q.season.map(lg.scale) / q.season.map(lg.R_PA) + 1)
    y = 100 * ((c - q.season.map(lg.wOBA)) / q.season.map(scale) / q.season.map(lg.R_PA) + 1)
    print(f"규정타석 {len(q)}명: wOBA 상관 {np.corrcoef(a, c)[0, 1]:.4f}, wRC+ 차이 평균 {(x - y).mean():+.2f}, 절댓값 평균 {(x - y).abs().mean():.2f}, 최대 {(x - y).abs().max():.1f}")


if __name__ == "__main__":
    main()
