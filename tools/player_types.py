"""선수 유형. 통산 기록을 그해 리그 평균과 견준 배수로 바꾸고 k-평균으로 다섯 묶음씩 나눈다.

잘하고 못하는 정도가 아니라 어떤 방식으로 하는지를 나눈다. 이름과 설명은 content/types.csv에서 고친다.
직접 실행하면 분류가 얼마나 되풀이되는지(홀수 해와 짝수 해)를 잰다.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans

from build_records import ROOT

MIN, FIT = 300, 1000  # 유형을 붙이는 최소 타석(상대 타자), 묶음의 기준을 정할 때 쓰는 최소 타석
NEAR = 0.85  # 가장 가까운 묶음과 두 번째 묶음까지의 거리 비. 이보다 크면 두 번째도 알려 준다
COUNT = {"batting": "PA", "pitching": "BF"}
RATE = {"batting": {"K": ("SO", "PA"), "BB": ("BB", "PA"), "POW": ("extra", "AB"), "RUN": ("tries", "on1")},
        "pitching": {"K": ("SO", "BF"), "BB": ("BB", "BF"), "HR": ("HR", "BF")}}
COLS = {"batting": ["K", "BB", "POW", "RUN"], "pitching": ["K", "BB", "HR", "IPG"]}
WEIGHT = {"HR": 0.8}  # 피홈런 비율은 홀수 해와 짝수 해의 상관이 .49로 낮아 덜 본다
# 묶음의 중심(표준점수). 자료가 늘어 다시 나누어도 가장 가까운 중심의 이름을 물려받는다
CENTER = {"batting": {"slugger": (.75, .90, 1.03, -1.03), "dynamo": (.77, -.01, .19, .61), "precise": (-.83, .43, .34, -.29), "speedster": (-.79, -.11, -1.17, .96), "aggressive": (-.01, -1.32, -.54, -.25)},
          "pitching": {"fireman": (.94, .66, -.26, -1.25), "ace": (.52, -1.09, -.55, 1.03), "finesse": (-1.05, -.34, .71, .46), "shield": (-.59, .11, .18, -.89), "storm": (.27, .80, -.10, .50)}}


def prepare(t: pd.DataFrame, kind: str) -> pd.DataFrame:
    if kind == "batting":  # 추가 진루, 도루 시도, 1루에 나간 횟수
        return t.assign(extra=t.TB - t.H, tries=t.SB + t.CS, on1=t.H - t["2B"] - t["3B"] - t.HR + t.BB + t.HBP)
    return t


def features(t: pd.DataFrame, kind: str, part: pd.Series | None = None) -> pd.DataFrame:
    """선수마다 (실제 횟수 ÷ 그해 리그 평균이라면 나왔을 횟수)의 로그. 기록이 적을수록 평균 쪽으로 당긴다."""
    out = {}
    u = t if part is None else t[part]
    for k, (num, den) in RATE[kind].items():
        lg = t.groupby("season")[[num, den]].sum()
        rate = lg[num] / lg[den]
        both = [pd.DataFrame({"id": x.id, "o": x[num], "e": x[den] * x.season.map(rate)}).groupby("id").sum() for x in (t, u)]
        w = both[0][both[0].e > 0]
        r, mu = w.o / w.e, w.o.sum() / w.e.sum()
        # 선수 사이의 실제 차이(우연을 뺀 분산)로 당기는 크기를 정한다
        var = max(((w.e * (r - mu) ** 2).sum() - mu * (len(w) - 1)) / (w.e.sum() - (w.e**2).sum() / w.e.sum()), 1e-4)
        out[k] = np.log((both[1].o + mu**2 / var) / (both[1].e + mu / var))
    x = pd.DataFrame(out)
    if kind == "pitching":
        g = u.groupby("id")[["outs", "G"]].sum()
        x["IPG"] = np.log((g.outs / 3 + 3) / (g.G + 3))  # 한 경기에 던진 이닝
    return x[COLS[kind]]


class Model:
    def __init__(self, t: pd.DataFrame, kind: str):
        self.kind, self.t = kind, prepare(t, kind)
        self.n = t.groupby("id")[COUNT[kind]].sum()
        self.x = features(self.t, kind)
        fit = self.x[self.n >= FIT]
        self.mean, self.sd, self.w = fit.mean(), fit.std(), np.array([WEIGHT.get(c, 1) for c in COLS[kind]])
        self.km = KMeans(5, n_init=50, random_state=0).fit(self.z(fit))
        far = np.linalg.norm(self.km.cluster_centers_[:, None] / self.w - np.array(list(CENTER[kind].values()))[None], axis=2)
        i, j = linear_sum_assignment(far)
        assert far[i, j].max() < 0.8, f"묶음의 성격이 달라졌다. CENTER와 content/types.csv를 다시 정해야 한다: {far[i, j].round(2)}"
        self.names = np.array(list(CENTER[kind]))[j]

    def z(self, x: pd.DataFrame) -> np.ndarray:
        return ((x - self.mean) / self.sd).clip(-3, 3).to_numpy() * self.w

    def label(self, x: pd.DataFrame) -> pd.DataFrame:
        d = self.km.transform(self.z(x))
        o = d.argsort(1)
        a, b = np.take_along_axis(d, o[:, :2], 1).T
        return pd.DataFrame({"type": self.names[o[:, 0]], "near": np.where(a / b > NEAR, self.names[o[:, 1]], None), "clear": a / b}, index=x.index)


def classify(t: pd.DataFrame, kind: str) -> pd.DataFrame:
    """id, type, near, 네 항목의 값(배수, IPG는 이닝)과 백분위."""
    m = Model(t, kind)
    x = m.x[m.n >= MIN]
    val = np.exp(x).round(2)
    pct = (100 * x.rank(pct=True)).round(0).astype(int).add_suffix("_p")
    return pd.concat([m.label(x), val, pct, m.n[x.index].rename("n")], axis=1).reset_index()


def page(types: dict[str, pd.DataFrame], names: dict[str, str]) -> None:
    """지표 설명 페이지에 끼워 넣을 유형 목록."""
    info = pd.read_csv(ROOT / "content/types.csv").set_index("key")
    out = []
    for kind, title in (("batting", "타자"), ("pitching", "투수")):
        t = types[kind]
        out += [f'<h3 class="anchored">{title} 유형</h3>', '<div class="types">']
        for key, r in info[info.kind == kind].iterrows():
            mine = t[t.type == key]
            top = mine[mine.clear < 0.75].nlargest(5, "n")
            who = ", ".join(f'<a href="player.html?id={i}">{names[i]}</a>' for i in top.id)
            out.append(f'<div class="type"><img src="../assets/types/{key}.svg" alt="" width="84" height="84"><div><b>{r["name"]}</b> <small>{len(mine)}명</small><p>{r.desc}</p><p class="who">{who}</p></div></div>')
        out.append("</div>")
    (ROOT / "records/_types.md").write_text("```{=html}\n" + "\n".join(out) + "\n```\n", encoding="utf-8")


def check() -> None:
    for kind in COUNT:
        t = pd.read_csv(ROOT / f"data/{kind}.csv", dtype={"id": str})
        if kind == "pitching":
            t["outs"] = t.IP.astype(int) * 3 + (t.IP * 10).round().astype(int) % 10
        m = Model(t, kind)
        half = [m.t.season % 2 == r for r in (0, 1)]
        n = [m.t[h].groupby("id")[COUNT[kind]].sum() for h in half]
        ok = [i for i in m.x.index if all(v.get(i, 0) >= 500 for v in n)]
        x = [features(m.t, kind, h).loc[ok] for h in half]
        a, b = (m.label(v).type for v in x)
        chance = sum((a == k).mean() * (b == k).mean() for k in m.names)
        c = classify(t, kind)
        print(kind, "분류", len(c), c.type.value_counts().to_dict(), f"| 경계 {c.near.notna().mean():.2f} | 홀짝 {len(ok)}명 일치 {(a == b).mean():.2f}, 우연 {chance:.2f} |", "항목 상관", {k: round(np.corrcoef(x[0][k], x[1][k])[0, 1], 2) for k in COLS[kind]})


if __name__ == "__main__":
    check()
