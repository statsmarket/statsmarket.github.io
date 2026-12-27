"""기록 검증 페이지에 끼워 넣을 표(records/_verification.md)를 대조 결과에서 만든다."""
from __future__ import annotations

import pandas as pd

from common import ROOT, WORK, base
from merge import BOX, PITCH, games_seen, teams

ERA = ["1982~2000", "2001~2022", "2023~2026"]
def main() -> None:
    t = {k: pd.read_csv(WORK / f"{k}.csv", dtype={"id": str}, keep_default_na=False, na_values=[""]) for k in ("batting", "pitching")}
    ko = {"batting": "타자", "pitching": "투수"}
    era = {k: pd.cut(x.season, [1981, 2000, 2022, 2026], labels=ERA) for k, x in t.items()}
    seen, total = games_seen()
    full = set(seen.index[seen == total])
    n = lambda a, b: f"{int(a):,} / {int(b):,}"  # noqa: E731
    out = ["## 결과", "", "숫자는 '모든 항목이 같은 선수-시즌 / 맞춰 본 선수-시즌'입니다.", "", "| 맞춰 본 자료 | 기간 | 타자 | 투수 |", "|---|---|---:|---:|"]
    line = lambda name, when, f: out.append(f"| {name} | {when} | {f('batting')} | {f('pitching')} |")  # noqa: E731

    def plays(mask):
        def f(k):
            x = t[k][mask(t[k]) & ~t[k].plays.isin(["none", "sum"])]
            return n((x.plays == "same").sum(), len(x))
        return f
    line("타석 결과를 다시 계산", f"2001~2022년 가운데 모든 경기가 있는 {len(full)}시즌", plays(lambda x: x.season.isin(full)))
    line("투구 자료를 다시 계산", "2023~2026년", plays(lambda x: x.season >= 2023))
    for e in ERA:
        line("위키백과 선수 기록표", f"{e}년", lambda k: n((t[k][era[k] == e].wiki == "same").sum(), (t[k][era[k] == e].wiki != "none").sum()))
    b, p = base()
    own = {"batting": b, "pitching": p}
    sr = {k: teams(k, own[k]) for k in own}
    old = {k: v[v.index.get_level_values(0) <= 2000] for k, v in sr.items()}
    code = {k: teams(k, pd.read_csv(WORK / f"box_{k}_teams.csv").query("season in @full")) for k in own}
    out += ["", "팀 기록은 Sports Reference의 자료(1982~2021년)와도 맞춰 봤습니다. 그 자료의 2000년까지 팀 기록에는 시즌 중에 팀을 옮긴 선수가 빠져 있어, 그 선수를 빼고 비교한 결과도 함께 적습니다.", "",
            "| 모든 항목이 같은 팀-시즌 | 타자 | 투수 |", "|---|---:|---:|", *(f"| {name} | {n(x['batting'].sum(), len(x['batting']))} | {n(x['pitching'].sum(), len(x['pitching']))} |" for name, x in (
                ("시즌 자료의 팀 합(1982~2000년)", {k: v.same for k, v in old.items()}), ("같은 기간, 옮긴 선수를 빼고 비교", {k: v.ok for k, v in old.items()}), ("타석 자료를 팀별로 더한 값(2001년부터 모든 경기가 있는 해)", {k: v.same for k, v in code.items()})))]
    names = {"batting": "타석, 타수, 득점, 안타, 2루타, 3루타, 홈런, 타점, 도루, 도루실패, 볼넷, 사구, 삼진, 병살타, 희생번트, 희생플라이, 경기", "pitching": "경기, 승, 패, 세이브, 홀드, 상대 타자, 이닝, 안타, 홈런, 볼넷과 사구의 합, 삼진, 실점, 자책점"}
    out += ["", "### 맞춰 본 항목", ""] + [f"- **{ko[k]}, 2001~2022년({len(BOX[k])}개):** {v}" for k, v in names.items()]
    out += [f"- **2023~2026년:** 타자 {len(PITCH['batting'])}개(타석, 타수, 안타, 2루타, 3루타, 홈런, 루타, 볼넷, 사구, 삼진, 희생번트, 희생플라이), 투수 {len(PITCH['pitching'])}개(상대 타자, 이닝, 안타, 홈런, 볼넷, 사구, 삼진)",
            "- **위키백과:** 표에 있는 항목 전부. 문서마다 항목 수가 다릅니다."]
    data = {k: pd.read_csv(ROOT / f"data/{k}.csv", dtype={"id": str}, keep_default_na=False) for k in own}
    order = ["타석·위키", "타석", "위키", "합계", "일부", "차이", "미대조"]
    out += ["", "## '확인' 칸의 뜻", "", "| 표시 | 뜻 | 1982~2000 | 2001~2022 | 2023~2026 |", "|---|---|---:|---:|---:|"]
    mean = {"타석·위키": "다시 계산한 값, 위키백과와 모두 같음", "타석": "다시 계산한 값과 같음. 위키백과에 표가 없거나 위키백과의 값만 다름", "위키": "위키백과와 같음", "합계": "선수 하나가 아니라 합친 값만 같음. 팀 전체(옮긴 선수는 뺌)의 합이 Sports Reference의 팀 기록과 같거나, 이름과 팀이 같은 두 선수의 합이 타석 자료와 같은 경우", "일부": "빠진 경기가 있어 일부만 맞춰 봄", "차이": "다른 자료와 다른 항목이 있음. 시즌 자료의 값을 싣고 차이를 적음", "미대조": "맞춰 볼 다른 자료가 없음"}
    every = pd.concat(data.values())
    c = pd.crosstab(every.check, pd.cut(every.season, [1981, 2000, 2022, 2026], labels=ERA)).reindex(order, fill_value=0)
    out += [f"| {k} | {mean[k]} | {' | '.join(f'{int(v):,}' for v in c.loc[k])} |" for k in order]
    big = every[(every.season <= 2000) & (every.qualified.astype(str) == "True")]
    out += ["", f"미대조 기록은 대부분 1982~2000년의 출장이 적은 선수입니다. 같은 기간에 규정타석이나 규정이닝을 채운 {len(big):,}건 가운데 미대조는 {int((big.check == '미대조').sum()):,}건입니다."]
    lost = {int(s): int(total[s] - seen[s]) for s in seen.index if seen[s] < total[s]}
    out += ["", f"타석 자료에 빠진 경기는 {len(seen)}시즌 {int(total.sum()):,}경기 가운데 {sum(lost.values())}경기입니다({', '.join(f'{s}년 {v}' for s, v in lost.items())}). 2018년 8월 1일 SK와 넥센의 경기는 타석 결과가 적혀 있지 않습니다. 이런 해에도 기록은 시즌 자료의 값을 그대로 싣습니다."]
    (ROOT / "records/_verification.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    for k in own:
        x = old[k][~old[k].same]
        print(k, "옮긴 선수", {f"{y} {t}": v for (y, t), v in x.names.items()}, "| 설명되지 않은 팀", x.index[~x.ok].tolist())


if __name__ == "__main__":
    main()
