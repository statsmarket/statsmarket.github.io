"""첫 화면과 스토브리그·구단 페이지에 끼워 넣을 조각(_*.md)을 만든다.

content/의 표를 고치고 이 스크립트를 돌린 뒤 quarto render를 하면 화면이 바뀐다.
시즌 중(마지막 경기가 열흘 안)에는 첫 화면 맨 위에 이번 주의 기록과 최근 경기 결과가, 비시즌에는 한국시리즈 결과가 나온다.
시즌 중 화면을 미리 보려면: python tools/build_pages.py --week 2026-10-12
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from html import escape

import pandas as pd

from build_records import ROOT, SOURCE, TEAM, batting, label, load, pitching, runs_by_player

MARK = {"LG": "lg", "두산": "doosan", "KIA": "kia", "SSG": "ssg", "삼성": "samsung", "한화": "hanwha", "롯데": "lotte", "NC": "nc", "KT": "kt", "키움": "kiwoom"}
COLOR = {"LG": "lg", "두산": "ob", "KIA": "ht", "SSG": "sk", "삼성": "ss", "한화": "hh", "롯데": "lt", "NC": "nc", "KT": "kt", "키움": "wo"}  # theme.scss의 .t-*
IN_SEASON_DAYS, WEEK_PA, WEEK_BF, WEEK_TOP = 10, 15, 15, 4


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / f"content/{name}.csv", dtype={"player_id": str})


def img(team: str, up: str, cls: str = "") -> str:
    return f'<img src="{up}assets/teams/{MARK[team]}.png" alt=""{f" class={cls!r}" if cls else ""}>'


def tag(team: str, up: str) -> str:
    return f'<span class="team">{img(team, up)}{team}</span>'


def player(name: str, pid: str, up: str) -> str:
    return f'<a href="{up}records/player.html?id={pid}">{escape(name)}</a>'


def ids() -> dict[tuple[str, str], str]:
    t = pd.concat(pd.read_csv(ROOT / f"data/{k}.csv", dtype={"id": str}, usecols=["season", "id", "name", "team"]) for k in ("batting", "pitching"))
    t = t[t.season == t.season.max()].drop_duplicates("id")
    assert not t[t.duplicated(["name", "team"], keep=False)].merge(pd.concat([read("fa_2027").rename(columns={"from": "team"}), read("extensions"), read("korean_series").rename(columns={"mvp": "name", "mvp_team": "team"})])[["name", "team"]]).size, "같은 팀에 이름이 같은 선수가 있다"
    return {(r.name_, r.team): r.id for r in t.rename(columns={"name": "name_"}).itertuples()}


def save(path: str, lines: list[str]) -> None:
    (ROOT / path).write_text("```{=html}\n" + "\n".join(lines) + "\n```\n", encoding="utf-8")


def day(s: str) -> str:
    d = date.fromisoformat(s)
    return f"{d.month}월 {d.day}일"


def table(head: list[str], rows: list[list[str]], text: int = 1) -> list[str]:
    """앞의 text개 열은 왼쪽 정렬."""
    cell = lambda tag_, v, i: f'<{tag_}{" class=text" if i < text else ""}>{v}</{tag_}>'  # noqa: E731
    return ['<div class="table-wrap"><table class="records" data-quarto-disable-processing="true"><thead><tr>' + "".join(cell("th", h, i) for i, h in enumerate(head)) + "</tr></thead><tbody>",
            *("<tr>" + "".join(cell("td", v, i) for i, v in enumerate(r)) + "</tr>" for r in rows), "</tbody></table></div>"]


# ── 첫 화면 ────────────────────────────────────────────

def series(who: dict) -> list[str]:
    g, up = read("korean_series"), ""
    wins = pd.Series([r.home if r.home_runs > r.away_runs else r.away for r in g.itertuples()]).value_counts()
    champ, other = wins.index[0], wins.index[1]
    assert wins.iloc[0] == 4 and champ == "삼성"
    out = ['<section class="ks">', '<div class="ks-top">',
           f'<div class="ks-score">{img(champ, up)}<div><b>{champ}</b><span>우승</span></div><strong>{wins.iloc[0]} : {wins.iloc[1]}</strong><div><b>{other}</b><span>준우승</span></div>{img(other, up)}</div>',
           f'<p>삼성이 12년 만에 통산 아홉 번째 우승을 했습니다. 시리즈 MVP는 {player("구자욱", who["구자욱", "삼성"], up)}으로 20타수 10안타(타율 .500), 1홈런 6타점을 기록했습니다.</p>', "</div>", '<ol class="ks-games">']
    for r in g.itertuples():
        line = lambda t, s, o: f'<div class="line{" win" if s > o else ""}">{img(t, up)}<span>{t}</span><b>{s}</b></div>'  # noqa: E731
        out.append(f'<li><div class="when">{r.game}차전 · {day(r.date)} {r.park}{f" · 연장 {r.innings}회" if r.innings > 9 else ""}</div>{line(r.away, r.away_runs, r.home_runs)}{line(r.home, r.home_runs, r.away_runs)}'
                   f'<div class="mvp">경기 MVP {player(r.mvp, who[r.mvp, r.mvp_team], up)}<br>{r.mvp_line}</div></li>')
    out += ["</ol>", f'<p class="ks-route">와일드카드 {tag("LG", up)} 1승 {tag("두산", up)} <i>›</i> 준플레이오프 {tag("KIA", up)} 3 : 0 {tag("LG", up)} <i>›</i> 플레이오프 {tag("삼성", up)} 3 : 2 {tag("KIA", up)}</p>',
            '<p class="note">자료: <a href="https://ko.wikipedia.org/wiki/2026년_한국시리즈">위키백과</a>, <a href="https://www.bntnews.co.kr/article/view/bnt202611090004">bnt뉴스</a></p>', "</section>"]
    return ["<h2>2026 한국시리즈</h2>", *out]


def week(last: pd.Timestamp) -> tuple[list[str], pd.DataFrame, pd.DataFrame]:
    """마지막 경기일까지 7일 동안의 좋은 기록과 마지막 날의 경기 결과.

    타자는 리그 평균 타자보다 더 만든 점수(wRAA), 투수는 리그 평균 투수보다 덜 내준 점수로 고른다. 둘 다 점수라서 많이 뛰고 잘한 선수가 앞에 온다.
    """
    p = load(last.year).sort_values(["game_date", "game_pk", "at_bat_number"])
    p["game_date"] = pd.to_datetime(p.game_date)
    p = p[p.game_date <= last]
    lg = pd.read_csv(ROOT / "data/league.csv", index_col="season").loc[last.year]
    run9 = 27 * (p.runs_mid + p.runs_end).sum() / p.outs_made.sum()
    w = p[p.game_date > last - timedelta(days=7)]
    runs, charged = runs_by_player(w)
    b, q = label(batting(w, runs), w, "batter", "bat_team"), label(pitching(w, charged), w, "pitcher", "pit_team")
    single = b.H - b["2B"] - b["3B"] - b.HR
    den = b.AB + b.BB + b.HBP + b.SF
    b["value"] = (lg.wBB * b.BB + lg.wHBP * b.HBP + lg.w1B * single + lg.w2B * b["2B"] + lg.w3B * b["3B"] + lg.wHR * b.HR - lg.wOBA * den) / lg.scale
    q["value"] = run9 * q.outs / 27 - q.R
    b, q = b[b.PA >= WEEK_PA].nlargest(WEEK_TOP, "value"), q[q.BF >= WEEK_BF].nlargest(WEEK_TOP, "value")
    no0 = lambda v: f"{v:.3f}".lstrip("0")  # noqa: E731

    def card(r, icon: str, props: str) -> str:
        t = r.team.split("·")[-1]
        return (f'<a class="card-n" href="records/player.html?id={r.id}"><div class="cover t-{COLOR[t]}"><b>{r.value:+.1f}점</b><span>평균 선수와의 차이</span></div>'
                f'<div class="body"><div class="title">{icon} {escape(r.name)}</div>{tag(t, "")}<div class="props">{props}</div></div></a>')

    out = ["<h2>이번 주의 기록</h2>", f'<p class="note">{day(str((last - timedelta(days=6)).date()))}~{day(str(last.date()))} · 타자는 평균보다 더 만든 점수, 투수는 평균보다 덜 내준 점수로 골랐습니다.</p>', '<div class="gallery">']
    out += [card(r, "🧢", f"타율 {no0(r.AVG)} · OPS {no0(r.OPS)} · 홈런 {r.HR}") for r in b.itertuples(index=False)]
    out += [card(r, "🎯", f"{f'{r.IP:.1f}'.removesuffix('.0')}이닝 · {r.R}실점 · 삼진 {r.SO}") for r in q.itertuples(index=False)]
    g = p[p.game_date == p.game_date.max()].groupby("game_pk").agg(home=("home_team", "first"), away=("away_team", "first"), hs=("post_home_score", "max"), as_=("post_away_score", "max"))
    out += ["</div>", "<h2>최근 경기 결과</h2>", '<ol class="ks-games">']
    for r in g.itertuples():
        line = lambda t, s, o: f'<div class="line{" win" if s > o else ""}">{img(TEAM[t], "")}<span>{TEAM[t]}</span><b>{int(s)}</b></div>'  # noqa: E731
        out.append(f'<li><div class="when">{day(str(p.game_date.max().date()))}</div>{line(r.away, r.as_, r.hs)}{line(r.home, r.hs, r.as_)}</li>')
    return [*out, "</ol>"], b, q


def news(top: int, up: str) -> list[str]:
    n, ph = read("news").sort_values("date", ascending=False, kind="stable").head(top), read("photos").set_index("photo")
    out = ['<div class="news">']
    for r in n.itertuples():
        team, has = (r.team if isinstance(r.team, str) else None), isinstance(r.photo, str)
        if has:
            p = ph.loc[r.photo]
            cover = f'<img class="photo" src="{up}assets/photos/{r.photo}.jpg" alt="{p["name"]} 선수" loading="lazy">'
        else:
            cover = f'<div class="blank t-{COLOR[team]}">{img(team, up)}</div>' if team else '<div class="blank t-kt"><span>KBO</span></div>'
        credit = f'<a class="credit" href="{p.page}">사진 {p.author} {p.year}, {p.license} (잘라 씀)</a>' if has else ""
        out.append(f'<article>{cover}<div class="body"><div class="when">{day(r.date)}{" · " + team if team else ""}</div><a class="go" href="{escape(r.url)}" target="_blank" rel="noopener">{escape(r.title)}</a><div class="from">{r.source} ↗</div>{credit}</div></article>')
    return [*out, "</div>"]


# ── 스토브리그·구단 ─────────────────────────────────────

LIMIT = {2024: 114.2638, 2025: 137.1165, 2026: 143.9723, 2027: 151.1709, 2028: 158.7294}
FLOOR = {2027: 60.6538}
FINE = 0.30  # 첫 위반 때 내는 비율(상한 초과, 하한 미달 모두)


def fa(who: dict) -> list[str]:
    t, up = read("fa_2027").rename(columns={"from": "old"}), "../"
    assert ((t.bonus + t.salary + t.option - t.total).abs().fillna(0) < 1e-9).all() and t.total.sum() == 998
    n = lambda v: "–" if pd.isna(v) else f"{v:g}"  # noqa: E731
    rows = [[player(r.name, who[r.name, r.old], up), tag(r.old, up) + (f' <i class="to">→</i> {tag(r.to, up)}' if r.to != r.old else ""), "이적" if r.to != r.old else "잔류", r.term, n(r.total), n(r.bonus), n(r.salary), n(r.option)] for r in t.itertuples(index=False)]
    return table(["선수", "팀", "구분", "기간", "최대 총액(억 원)", "계약금", "연봉 합계", "옵션"], rows, 3)


def hbar(rows: list[tuple[str, float, str]], top: float, lines: list[tuple[float, str]] = (), low: float = 0) -> list[str]:
    """가로 막대. low가 음수이면 0을 기준으로 양쪽으로 뻗는다."""
    x = lambda v: 100 * (v - low) / (top - low)  # noqa: E731
    out = ['<div class="hbars">']
    if lines:
        out.append('<div></div><div class="marks">' + "".join(f'<span style="left:{x(v):.2f}%">{t}</span>' for v, t in lines) + "</div><div></div>")
    for name, v, text in rows:
        a, b = sorted((x(0), x(v)))
        guide = "".join(f'<i style="left:{x(u):.2f}%"></i>' for u, _ in lines) + (f'<i class="zero" style="left:{x(0):.2f}%"></i>' if low < 0 else "")
        out.append(f'<div>{name}</div><div class="track">{guide}<div class="fill{" minus" if v < 0 else ""}" style="left:{a:.2f}%;width:{b - a:.2f}%"></div></div><div class="value">{text}</div>')
    return [*out, "</div>"]


def cap() -> None:
    c, up = read("clubs"), "../"
    lim = LIMIT[2026]
    s = c.sort_values("cap_2026", ascending=False)
    save("records/_cap.md", hbar([(tag(r.team, up), r.cap_2026, f"{r.cap_2026:.1f}억 <small>{100 * r.cap_2026 / lim:.0f}%</small>") for r in s.itertuples()], 155, [(FLOOR[2027], f"2027년 하한 {FLOOR[2027]:.1f}"), (lim, f"상한 {lim:.1f}")]))

    def cell(v: float, y: int) -> str:
        over = v - LIMIT[y]
        return f"{v:.1f}" + (f' <b class="over">+{over:.1f}</b>' if over > 0 else "")
    save("records/_cap_years.md", table(["구단", *(f"{y}년" for y in (2024, 2025, 2026)), "2026년 상한까지", "2027년 하한까지"],
         [[tag(r.team, up), *(cell(getattr(r, f"cap_{y}"), y) for y in (2024, 2025, 2026)), f"{lim - r.cap_2026:.1f}", f"{FLOOR[2027] - r.cap_2026:.1f} 부족" if r.cap_2026 < FLOOR[2027] else "넘음"] for r in s.itertuples()]
         + [["상한", *(f"{LIMIT[y]:.1f}" for y in (2024, 2025, 2026)), "", ""]]))
    p = c.sort_values("pay_avg", ascending=False)
    save("records/_pay.md", hbar([(tag(r.team, up), r.pay_avg, f"{r.pay_avg // 10000}억 {r.pay_avg % 10000:,}만" if r.pay_avg % 10000 else f"{r.pay_avg // 10000}억") for r in p.itertuples()], 22000))


def finance() -> None:
    c, up = read("clubs"), "../"
    assert abs(c.revenue.sum() - 7795.8) < 0.11 and ((c.revenue - c.cost - c.operating).abs() < 0.16).all()
    s = c.sort_values("operating", ascending=False)
    save("records/_profit.md", hbar([(tag(r.team, up), r.operating, f"{r.operating:+.1f}억".replace("-", "−")) for r in s.itertuples()], 175, low=-40))
    word = lambda v: "–" if pd.isna(v) else v if v in ("흑자", "적자") else f"{float(v):+g}".replace("-", "−")  # noqa: E731
    save("records/_finance.md", table(["구단", "법인", "매출(억 원)", "영업비용", "영업이익", "영업 흑자·적자", "당기순손익"],
         [[tag(r.team, up), r.company, f"{r.revenue:.1f}", f"{r.cost:.1f}", f"{r.operating:+.1f}".replace("-", "−"), "흑자" if r.operating > 0 else "적자", word(r.net)] for r in c.sort_values("revenue", ascending=False).itertuples()], 2))
    k = c.assign(share=100 * c.parent / c.revenue).sort_values("share", ascending=False)
    known = k[k.parent.notna()]
    rows = [(tag(r.team, up), r.share, f"{r.share:.0f}% <small>{r.parent:.0f}억</small>") for r in known.itertuples()]
    save("records/_parent.md", hbar(rows, 50))
    minus = lambda v: f"{v:+.0f}".replace("-", "−")  # noqa: E731
    save("records/_parent_table.md", table(["구단", "모기업 쪽 매출(억 원)", "매출에서 차지하는 비율", "이를 뺀 영업이익", "보도에 쓰인 기준"],
         [[tag(r.team, up), f"{r.parent:.0f}", f"{r.share:.1f}%", minus(r.operating - r.parent), r.parent_basis] for r in known.itertuples()]
         + [[tag(r.team, up), "찾지 못함", "–", "–", "–"] for r in c[c.parent.isna()].itertuples()]))
    rest = c[c.parent.isna()]
    print(f"모기업 매출: 확인 {known.parent.sum():.0f}억, 전체 25%라면 나머지 {'·'.join(rest.team)} 합계 약 {0.25 * c.revenue.sum() - known.parent.sum():.0f}억(매출의 {100 * (0.25 * c.revenue.sum() - known.parent.sum()) / rest.revenue.sum():.0f}%)")


def main() -> None:
    who = ids()
    files = sorted((SOURCE / "data").glob("kbo_pbp_*.parquet"))
    last = pd.to_datetime(pd.read_parquet(files[-1], columns=["game_date"]).game_date.max())
    if "--week" in sys.argv:
        out, b, q = week(pd.Timestamp(sys.argv[sys.argv.index("--week") + 1]))
        print(b[["name", "team", "PA", "H", "HR", "BB", "AVG", "OPS", "value"]].to_string(index=False), "\n", q[["name", "team", "G", "IP", "R", "SO", "value"]].to_string(index=False))
        save("work/_week_preview.md", out)
        return
    live = (date.today() - last.date()).days <= IN_SEASON_DAYS
    save("_home_top.md", week(last)[0] if live else series(who))
    save("_home_news.md", news(8, ""))
    save("records/_news.md", news(99, "../"))
    save("records/_fa.md", fa(who))
    save("records/_extensions.md", table(["선수", "팀", "내용"], [[player(r.name, who[r.name, r.team], "../"), tag(r.team, "../"), r.detail] for r in read("extensions").itertuples(index=False)], 3))
    cap()
    finance()
    print("첫 화면:", "시즌 중(이번 주의 기록)" if live else "비시즌(한국시리즈)", "· 마지막 경기", last.date())


if __name__ == "__main__":
    main()
