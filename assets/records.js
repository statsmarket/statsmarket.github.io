// 기록 데이터베이스(표·갤러리·팀별), 주요 선수, 선수 페이지를 그린다.
// data/site.json에 유형 설명과 시즌 목록이 있고, 기록은 고른 해(data/seasons)나 선수 묶음(data/players)만 읽는다.
(() => {
  const root = new URL("../", document.currentScript.src);
  const LABEL = {
    season: "시즌", name: "선수", team: "팀", PA: "타석", AB: "타수", H: "안타", "2B": "2루타", "3B": "3루타", HR: "홈런", TB: "루타", BB: "볼넷", HBP: "사구", SO: "삼진",
    AVG: "타율", OBP: "출루율", SLG: "장타율", OPS: "OPS", K_pct: "K%", BB_pct: "BB%", G: "경기", GS: "선발", IP: "이닝", BF: "상대 타자", WHIP: "WHIP", K9: "K/9", BB9: "BB/9", HR9: "HR/9",
   
    R: "득점", RBI: "타점", SB: "도루", CS: "도루실패", GDP: "병살타", W: "승", L: "패", SV: "세이브", HLD: "홀드", CG: "완투", SHO: "완봉", ER: "자책점", ERA: "평균자책점", span: "기간", check: "확인",
    wOBA: "wOBA", wRC: "wRC", "wRC+": "wRC+", "OPS+": "OPS+", ISO: "순장타율", BABIP: "BABIP", BB_K: "BB/K", SB_pct: "도루성공률", FIP: "FIP", "ERA+": "ERA+", LOB_pct: "잔루율", K_BB: "K/BB", KBB_pct: "K-BB%",
  };
  // 제목 칸에 마우스를 올리면 나오는 설명. 계산식은 records/glossary.qmd에 있다.
  const HELP = {
    wOBA: "안타, 볼넷, 홈런에 득점 가치만큼 무게를 준 출루율. 리그 평균은 출루율과 비슷합니다.", wRC: "타자가 만들어 낸 득점의 추정값.", "wRC+": "리그 평균을 100으로 놓은 타석당 득점 생산. 150이면 평균보다 50% 높습니다. 2001년부터 구장도 보정합니다.", "OPS+": "리그 평균을 100으로 놓은 OPS. 2001년부터 구장도 보정합니다.",
    ISO: "장타율에서 타율을 뺀 값. 순수한 장타력을 봅니다.", BABIP: "인플레이 타구가 안타가 된 비율. 홈런과 삼진은 뺍니다.", BB_K: "삼진 하나당 볼넷 수.", SB_pct: "도루 시도 가운데 성공한 비율.",
    FIP: "홈런, 볼넷, 사구, 삼진만으로 계산한 평균자책점. 낮을수록 좋습니다.", "ERA+": "리그 평균을 100으로 놓은 평균자책점. 높을수록 좋습니다. 2001년부터 구장도 보정합니다.", LOB_pct: "내보낸 주자 가운데 점수를 주지 않은 비율.", K_BB: "볼넷 하나당 삼진 수.", KBB_pct: "삼진 비율에서 볼넷 비율을 뺀 값.",
  };
  const DIGITS = { AVG: 3, OBP: 3, SLG: 3, OPS: 3, ERA: 2, WHIP: 2, K9: 2, BB9: 2, HR9: 2, K_pct: 1, BB_pct: 1, IP: 1,
    wOBA: 3, wRC: 1, ISO: 3, BABIP: 3, BB_K: 2, SB_pct: 1, FIP: 2, LOB_pct: 1, K_BB: 2, KBB_pct: 1 };
  const LOW_FIRST = new Set(["name", "team", "span", "ERA", "FIP", "WHIP", "BB9", "HR9"]); // 처음 누를 때 작은 값(가나다순)부터 보일 항목
  // 구단 이름과 색. 이름을 바꾸거나 인수된 구단은 이어받은 구단과 같은 색을 쓴다.
  const TEAM = { LG: "lg", MBC: "lg", 두산: "ob", OB: "ob", KIA: "ht", 해태: "ht", SSG: "sk", SK: "sk", 삼성: "ss", 한화: "hh", 빙그레: "hh", 롯데: "lt", NC: "nc", KT: "kt", 키움: "wo", 넥센: "wo", 히어로즈: "wo", 우리: "wo", 현대: "hd", 태평양: "hd", 청보: "hd", 삼미: "hd", 쌍방울: "sb" };
  const CAREER = "통산";
  const CHECK = {
    "타석·위키": "타석 자료로 다시 계산한 값, 위키백과와 모두 같습니다.", 타석: "타석 자료로 다시 계산한 값과 같습니다.", 위키: "위키백과의 선수 기록표와 같습니다.", 합계: "선수 하나가 아니라 팀 전체나 이름이 같은 두 선수를 합친 값만 맞춰 봤습니다.",
    일부: "타석 자료에 빠진 경기가 있어 일부만 맞춰 봤습니다.", 미대조: "맞춰 볼 다른 자료를 찾지 못했습니다.", 차이: "다른 자료와 다른 항목이 있습니다. 시즌 자료의 값을 싣고 차이를 적어 둡니다.",
  };
  const KIND = {
    batting: { icon: "🧢", role: "타자", page: "records/index.html", cols: ["name", "team", "G", "PA", "AVG", "OBP", "SLG", "OPS", "wRC+", "H", "2B", "3B", "HR", "TB", "R", "RBI", "SB", "CS", "BB", "HBP", "SO", "GDP"], card: ["AVG", "OPS", "HR", "RBI"], sort: "OPS",
      adv: { cols: ["name", "team", "PA", "OPS", "wRC+", "OPS+", "wOBA", "wRC", "ISO", "BABIP", "K_pct", "BB_pct", "BB_K", "SB_pct"], card: ["wRC+", "wOBA", "OPS", "BABIP"], sort: "wRC+" },
      qual: (s) => `규정타석 ${s.pa} 이상`, qualCareer: (c) => `통산 ${c.pa.toLocaleString()}타석 이상`,
      style: { K: "삼진", BB: "볼넷", POW: "장타", RUN: "도루 시도" } },
    pitching: { icon: "🎯", role: "투수", page: "records/pitchers.html", cols: ["name", "team", "ERA", "FIP", "G", "GS", "W", "L", "SV", "HLD", "CG", "SHO", "IP", "BF", "SO", "BB", "HBP", "H", "HR", "R", "ER", "AVG", "WHIP"], card: ["ERA", "IP", "SO", "W"], sort: "ERA",
      adv: { cols: ["name", "team", "IP", "ERA", "ERA+", "FIP", "WHIP", "BABIP", "LOB_pct", "K_pct", "BB_pct", "KBB_pct", "K_BB", "K9", "BB9", "HR9"], card: ["FIP", "ERA+", "WHIP", "K_BB"], sort: "FIP" },
      qual: (s) => `규정이닝 ${s.ip} 이상`, qualCareer: (c) => `통산 ${c.ip.toLocaleString()}이닝 이상`,
      style: { K: "삼진", BB: "볼넷", HR: "피홈런", IPG: "경기당 이닝" } },
  };
  const PAGE = { table: 50, gallery: 24 }, BOARD_MAX = 8;

  const el = (tag, props = {}, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) k.startsWith("aria-") || k === "role" ? e.setAttribute(k, v) : (e[k] = v);
    e.append(...kids.flat().filter((k) => k !== null && k !== undefined));
    return e;
  };
  const fmt = (c, v) => {
    if (v === null || v === undefined || v === "") return "–";
    if (typeof v !== "number") return String(v);
    let s = v.toFixed(DIGITS[c] ?? 0);
    if (["AVG", "OBP", "SLG", "OPS", "wOBA", "ISO", "BABIP"].includes(c)) s = s.replace(/^0\./, ".");
    return s.replace(/^-0?(?=\.\d{3}$)/, "-").replace("-", "−");
  };
  const unpack = (t) => t.rows.map((r) => Object.fromEntries(t.cols.map((c, i) => [c, r[i]]))).map((r) => ("first" in r ? { ...r, span: r.first === r.last ? String(r.first) : `${r.first}–${r.last}` } : r));
  const cache = new Map();
  const load = (path) => {
    if (!cache.has(path)) cache.set(path, fetch(new URL(`data/${path}.json`, root)).then((r) => { if (!r.ok) throw new Error(`${path} ${r.status}`); return r.json(); }).catch((e) => { cache.delete(path); throw e; }));
    return cache.get(path);
  };
  const playerUrl = (id) => new URL(`records/player.html?id=${encodeURIComponent(id)}`, root).href;
  const ALLOWED = { AVG: "피안타율", H: "피안타", HR: "피홈런", R: "실점" }; // 투수에게는 내준 기록이다
  const label = (kind, c) => (kind === "pitching" && ALLOWED[c]) || LABEL[c];
  const teams = (t) => t.split("·");
  const current = (t) => teams(t).at(-1); // 시즌 중 옮긴 선수는 마지막 팀
  const color = (t) => `t-${TEAM[t] ?? "kt"}`;
  // 구단 마크(assets/teams). 자유롭게 쓸 수 있는 마크가 없는 옛 구단은 색 글자로 보여 준다.
  const MARK = { LG: "lg", 두산: "doosan", KIA: "kia", SSG: "ssg", SK: "sk", 삼성: "samsung", 한화: "hanwha", 롯데: "lotte", NC: "nc", KT: "kt", 키움: "kiwoom", 넥센: "nexen" };
  const mark = (x) => new URL(`assets/teams/${MARK[x]}.png`, root).href;
  const tags = (t) => teams(t).map((x) => MARK[x] ? el("span", { className: "team" }, el("img", { src: mark(x), alt: "" }), x) : el("span", { className: `tag ${color(x)}`, textContent: x }));
  const checked = (r) => el("span", { className: `tag check${r.check === "차이" ? " differs" : ""}`, textContent: r.check, title: [CHECK[r.check], r.note].filter(Boolean).join(" ") });

  function card(kind, r, big, bigText, note, list = KIND[kind].card) {
    const props = note || list.filter((c) => c !== big).slice(0, 3).map((c) => `${label(kind, c)}\u00a0${fmt(c, r[c])}`).join("\u00a0· ");
    return el("a", { className: "card-n", href: playerUrl(r.id) },
      el("div", { className: `cover ${color(current(r.team))}` }, el("b", { textContent: bigText }), el("span", { textContent: label(kind, big) })),
      el("div", { className: "body" }, el("div", { className: "title", textContent: `${KIND[kind].icon} ${r.name}` }), tags(r.team), el("div", { className: "props", textContent: props })));
  }

  function database(box, data) {
    const kind = box.dataset.table, K = KIND[kind], seasons = data.seasons.map((x) => x.season).reverse(), limits = Object.fromEntries(data.seasons.map((x) => [x.season, x]));
    const SETS = { basic: K, adv: K.adv }, V = () => SETS[st.set];
    const sortable = [...new Set([...K.cols, ...K.adv.cols, "span"])];
    // 주소에 보기 상태를 남겨, 선수 페이지에서 돌아오거나 주소를 공유해도 같은 화면이 나오게 한다.
    const u = new URLSearchParams(location.search), pick = (k, ok, or) => (ok.includes(u.get(k)) ? u.get(k) : or);
    const asSeason = (v) => (v === CAREER ? v : Number(v));
    const st = { view: pick("view", ["table", "gallery", "board"], "table"), season: asSeason(pick("season", [CAREER, ...seasons.map(String)], String(seasons[0]))), team: pick("team", Object.keys(TEAM), ""), q: u.get("name") ?? "", qual: u.get("all") !== "1", set: pick("set", ["basic", "adv"], "basic"), sort: "" };
    st.sort = pick("sort", sortable, V().sort);
    if (st.sort !== "span" && !V().cols.includes(st.sort)) st.set = st.set === "adv" ? "basic" : "adv"; // 정렬한 항목이 있는 쪽을 연다
    st.asc = u.has("dir") ? u.get("dir") === "asc" : LOW_FIRST.has(st.sort);
    let shown = 0, all = [], loaded = null;
    const cols = () => (st.season === CAREER ? ["name", "team", "span", ...V().cols.slice(2)] : [...V().cols, "check"]);

    const opt = (v, t) => el("option", { value: v, textContent: t });
    const tabs = [["table", "▦ 표"], ["gallery", "▤ 갤러리"], ["board", "▥ 팀별"]].map(([v, t]) => el("button", { type: "button", textContent: t, onclick: () => set({ view: v }) }));
    const season = el("select", { className: "pill on", "aria-label": "시즌", onchange: (e) => set({ season: asSeason(e.target.value) }) }, opt(CAREER, "시즌: 통산"), seasons.map((s) => opt(s, `시즌: ${s}`)));
    const team = el("select", { className: "pill", "aria-label": "팀", onchange: (e) => set({ team: e.target.value }) });
    const qual = el("button", { type: "button", className: "pill", onclick: () => set({ qual: !st.qual }) });
    const sort = el("select", { className: "pill", "aria-label": "정렬 기준", onchange: (e) => set({ sort: e.target.value, asc: LOW_FIRST.has(e.target.value) }) });
    const sets = [["basic", "기본 기록"], ["adv", "세이버 지표"]].map(([v, t]) => el("button", { type: "button", textContent: t, onclick: () => set({ set: v, sort: SETS[v].sort, asc: LOW_FIRST.has(SETS[v].sort) }) }));
    const dir = el("button", { type: "button", className: "pill", onclick: () => set({ asc: !st.asc }) });
    const q = el("input", { type: "search", placeholder: "선수 이름 찾기", "aria-label": "선수 이름 찾기", value: st.q, oninput: (e) => set({ q: e.target.value.trim() }) });
    const body = el("div"), count = el("span", { role: "status" }), more = el("button", { type: "button", textContent: "↓ 더 보기", onclick: () => { shown += PAGE[st.view]; draw(); } });
    const group = (name, buttons) => el("div", { className: "seg", role: "group", "aria-label": name }, buttons);
    const tools = el("div", { className: "db-tools" }, el("div", { className: "db-tabs" }, group("보기", tabs), group("보일 항목", sets)), el("div", { className: "db-bar" }, season, team, qual, sort, dir, q));
    box.replaceChildren(el("div", { className: "db" }, tools, body, el("div", { className: "db-foot" }, count, more)));
    tools.dispatchEvent(new Event("records:tools", { bubbles: true })); // assets/glass.js가 유리 굴절을 입힌다

    const table = (rows) => el("div", { className: "table-wrap" }, el("table", { className: "records" },
      el("thead", {}, el("tr", {}, cols().map((c) => {
        if (c === "check") return el("th", { scope: "col", className: "text", textContent: label(kind, c) });
        const on = c === st.sort, th = el("th", { scope: "col", className: c === "name" ? "text name" : c === "team" ? "text" : "" }, el("button", { type: "button", title: HELP[c] ?? "", textContent: label(kind, c) + (on ? (st.asc ? " ↑" : " ↓") : ""), onclick: () => set({ sort: c, asc: on ? !st.asc : LOW_FIRST.has(c) }) }));
        if (on) th.setAttribute("aria-sort", st.asc ? "ascending" : "descending");
        return th;
      }))),
      el("tbody", {}, rows.map((r) => el("tr", {}, cols().map((c) => c === "check" ? el("td", { className: "text" }, checked(r)) : c === "name" ? el("td", { className: "text name" }, el("a", { href: playerUrl(r.id), textContent: r.name })) : c === "team" ? el("td", { className: "text" }, tags(r.team)) : el("td", { textContent: fmt(c, r[c]) })))))));
    const stat = () => (V().cols.indexOf(st.sort) > 1 ? st.sort : V().sort); // 이름이나 팀으로 정렬했을 때 카드에 보일 값
    const gallery = (rows) => el("div", { className: "gallery" }, rows.map((r) => card(kind, r, stat(), fmt(stat(), r[stat()]), "", V().card)));
    const board = (rows) => {
      const by = Map.groupBy ? Map.groupBy(rows, (r) => current(r.team)) : rows.reduce((m, r) => m.set(current(r.team), [...(m.get(current(r.team)) ?? []), r]), new Map());
      return el("div", { className: "board" }, [...by.keys()].sort((a, b) => a.localeCompare(b, "ko")).map((t) => {
        const list = by.get(t);
        return el("div", { className: "col-n" }, el("div", { className: "head" }, tags(t), String(list.length)),
          list.slice(0, BOARD_MAX).map((r) => el("a", { className: "card-n", href: playerUrl(r.id) }, el("b", { textContent: r.name }), el("span", { textContent: fmt(stat(), r[stat()]) }))),
          list.length > BOARD_MAX ? el("div", { className: "rest", textContent: `외 ${list.length - BOARD_MAX}명` }) : null);
      }));
    };

    function draw() {
      const c = st.sort, sign = st.asc ? 1 : -1;
      const rows = all.filter((r) => (!st.team || teams(r.team).includes(st.team)) && (!st.q || r.name.includes(st.q)) && (!st.qual || r.qualified))
        .sort((a, b) => ((a[c] ?? null) === null || (b[c] ?? null) === null ? ((a[c] ?? null) === null) - ((b[c] ?? null) === null) : typeof a[c] === "string" ? sign * a[c].localeCompare(b[c], "ko") : sign * (a[c] - b[c])));
      tabs.forEach((b, i) => b.setAttribute("aria-pressed", ["table", "gallery", "board"][i] === st.view));
      sets.forEach((b, i) => b.setAttribute("aria-pressed", ["basic", "adv"][i] === st.set));
      sort.replaceChildren(...V().cols.map((c) => opt(c, `정렬: ${label(kind, c)}`)));
      season.value = st.season;
      const names = [...new Set(all.flatMap((r) => teams(r.team)))].sort((a, b) => a.localeCompare(b, "ko"));
      team.replaceChildren(opt("", "팀: 전체"), ...names.map((t) => opt(t, `팀: ${t}`)));
      team.value = st.team;
      team.classList.toggle("on", !!st.team);
      qual.setAttribute("aria-pressed", st.qual);
      qual.textContent = st.season === CAREER ? K.qualCareer(data.career) : K.qual(limits[st.season]);
      sort.value = c;
      const text = ["name", "team", "span"].includes(c);
      dir.textContent = st.asc ? (text ? "가나다순 ↑" : "낮은 순 ↑") : (text ? "역순 ↓" : "높은 순 ↓");
      count.textContent = `${rows.length}명`;
      more.hidden = st.view === "board" || rows.length <= shown;
      const make = { table, gallery, board }[st.view], part = st.view === "board" ? rows : rows.slice(0, shown);
      body.replaceChildren(rows.length ? make(part) : el("div", { className: "db-empty" }, "조건에 맞는 선수가 없습니다. ", st.q && (st.season !== CAREER || st.qual || st.team) ? el("button", { type: "button", className: "find", textContent: `1982년부터 전체에서 '${st.q}' 찾기`, onclick: () => set({ season: CAREER, qual: false, team: "" }) }) : "규정 조건을 끄거나 다른 이름으로 찾아보세요."));
    }
    async function set(change) {
      Object.assign(st, change);
      if (st.season !== CAREER && st.sort === "span") Object.assign(st, { sort: V().sort, asc: LOW_FIRST.has(V().sort) });
      const want = st.season;
      if (loaded !== want) {
        season.value = want;
        body.setAttribute("aria-busy", "true");
        try {
          const rows = unpack((await load(`seasons/${want === CAREER ? "career" : want}`))[kind]);
          if (st.season !== want) return; // 기다리는 사이 다른 해를 골랐다
          all = rows;
          loaded = want;
        } catch (e) {
          console.error(e);
          if (st.season === want) body.replaceChildren(el("div", { className: "db-empty", textContent: "기록을 불러오지 못했습니다. 잠시 뒤 다시 골라 주세요." }));
          return;
        } finally {
          body.removeAttribute("aria-busy");
        }
      }
      if (st.team && !all.some((r) => teams(r.team).includes(st.team))) st.team = ""; // 그해에 없던 팀
      shown = PAGE[st.view] ?? 0;
      const p = new URLSearchParams();
      if (st.view !== "table") p.set("view", st.view);
      if (st.season !== seasons[0]) p.set("season", st.season);
      if (st.team) p.set("team", st.team);
      if (st.q) p.set("name", st.q); // q는 Quarto의 사이트 검색이 가져간다
      if (!st.qual) p.set("all", "1");
      if (st.set !== "basic") p.set("set", st.set);
      if (st.sort !== V().sort) p.set("sort", st.sort);
      if (st.asc !== LOW_FIRST.has(st.sort)) p.set("dir", st.asc ? "asc" : "desc");
      history.replaceState(null, "", p.size ? `?${p}` : location.pathname);
      draw();
    }
    set({});
  }

  function featured(box, data) {
    const T = Object.fromEntries(["batting", "pitching"].map((k) => [k, unpack(data.featured_records[k])]));
    box.replaceChildren(el("div", { className: "gallery" }, data.featured.map(({ id, note }) => {
      const mine = (k) => T[k].filter((r) => r.id === id).sort((a, b) => b.season - a.season), bat = mine("batting"), pit = mine("pitching");
      const kind = pit.length && (pit[0].BF ?? 0) > (bat[0]?.PA ?? 0) ? "pitching" : "batting", r = (kind === "pitching" ? pit : bat)[0], big = kind === "pitching" ? "ERA+" : "wRC+";
      return card(kind, r, big, fmt(big, r[big]), note);
    })));
  }

  // 선수 유형: 그림, 설명, 왜 그 유형인지 보여 주는 막대 네 개. 유형은 통산 기록으로 정한다(tools/player_types.py).
  function style(kind, r, types) {
    if (!r) return [];
    const K = KIND[kind], t = types[r.type], near = types[r.near];
    return [el("h2", { textContent: `${K.role} 유형` }), el("div", { className: "p-type" },
      el("img", { src: new URL(`assets/types/${r.type}.svg`, root).href, alt: "", width: 168, height: 168 }),
      el("div", { className: "what" }, el("b", { textContent: t.name }), el("p", { textContent: t.desc }), near ? el("p", { className: "near", textContent: `경계에 있어 ${near.name}에도 가깝습니다.` }) : null),
      el("div", { className: "bars" }, Object.entries(K.style).flatMap(([c, name]) => {
        const p = r[`${c}_p`], fill = el("div", { className: "fill" }), v = c === "IPG" ? `${r[c].toFixed(1)}이닝` : `${r[c].toFixed(1)}배`;
        fill.style.width = `${Math.max(p, 2)}%`; // 맨 끝에 있어도 막대가 보이게
        return [el("span", { textContent: name }), el("div", { className: "track", role: "img", "aria-label": `${name} 백분위 ${p}` }, fill), el("span", { className: "value", textContent: v })];
      }))),
      el("p", { className: "note" }, `몇 배인지는 통산 기록을 뛰던 해의 리그 평균과 견준 값입니다. 막대는 유형을 정한 ${K.role} 가운데 어디쯤인지를 나타내며, 길다고 잘한다는 뜻은 아닙니다. 설명은 유형 전체의 특징이라 선수마다 조금 다를 수 있습니다. `, el("a", { href: new URL("records/glossary.html#선수-유형", root).href, textContent: "유형을 나눈 방법" }))];
  }

  async function player(box, data) {
    const id = new URLSearchParams(location.search).get("id") ?? "", none = { batting: null, pitching: null, career: {} };
    const file = /^\d+$/.test(id) ? await load(`players/${id.slice(-2).padStart(2, "0")}`) : none;
    const rowsOf = (t) => (t ? unpack(t).filter((r) => r.id === id) : []).sort((a, b) => a.season - b.season);
    const sum = (rows, c) => rows.reduce((a, r) => a + r[c], 0), bat = rowsOf(file.batting), pit = rowsOf(file.pitching);
    const crumb = (...x) => el("nav", { className: "p-crumb", "aria-label": "현재 위치" }, ...x);
    if (!bat.length && !pit.length) {
      box.replaceChildren(crumb("선수 기록"), el("h1", { className: "p-title", textContent: "선수를 찾을 수 없습니다" }), el("p", {}, el("a", { href: new URL("records/index.html", root).href, textContent: "타자 기록" }), "이나 ", el("a", { href: new URL("records/pitchers.html", root).href, textContent: "투수 기록" }), "에서 이름을 눌러 주세요."));
      return;
    }
    const kind = sum(pit, "BF") > sum(bat, "PA") ? "pitching" : "batting", K = KIND[kind], rows = kind === "pitching" ? pit : bat, last = rows.at(-1);
    document.title = `${last.name} 기록`;

    const both = [...bat, ...pit].sort((a, b) => a.season - b.season), years = [...new Set(both.map((r) => r.season))];
    const props = [["팀", tags([...new Set(both.flatMap((r) => teams(r.team)))].join("·"))], ["구분", el("span", { className: "tag", textContent: K.role })], ["기록 시즌", `${years.length > 1 ? `${years[0]}–${years.at(-1)}` : years[0]} (${years.length}시즌)`]];
    const out = [crumb(el("a", { href: new URL(K.page, root).href, textContent: `${K.icon} ${K.role} 기록` }), ` / ${last.name}`), el("div", { className: `p-cover ${color(current(last.team))}` }, MARK[current(last.team)] ? el("div", { className: "disc" }, el("img", { src: mark(current(last.team)), alt: "" })) : null), el("div", { className: "p-icon", textContent: K.icon, "aria-hidden": "true" }), el("h1", { className: "p-title", textContent: last.name }),
      el("dl", { className: "p-props" }, props.flatMap(([k, v]) => [el("dt", { textContent: k }), el("dd", {}, v)]))];
    const grid = (kind, rows, use, end) => {
      const cols = ["season", ...use.filter((c) => c !== "name"), ...end], total = rowsOf(file.career[kind])[0];
      const line = (r, end) => el("tr", {}, cols.map((c) => c === "team" ? el("td", { className: "text" }, end ? "" : tags(r.team)) : c === "check" ? el("td", { className: "text" }, end ? "" : checked(r)) : el("td", { textContent: c === "season" ? r.season : fmt(c, r[c]) })));
      return el("div", { className: "table-wrap" }, el("table", { className: "records" },
        el("thead", {}, el("tr", {}, cols.map((c) => el("th", { scope: "col", className: c === "team" || c === "check" ? "text" : "", title: HELP[c] ?? "", textContent: label(kind, c) })))),
        el("tbody", {}, rows.map((r) => line(r))), rows.length > 1 && total ? el("tfoot", {}, line(total, true)) : null));
    };
    const section = (kind, rows) => {
      const K = KIND[kind], notes = rows.filter((r) => r.note);
      return [el("h2", { textContent: `${K.role} 기록` }), grid(kind, rows, K.cols, ["check"]),
        el("h3", { textContent: "세이버 지표" }), grid(kind, rows, K.adv.cols, []),
        notes.length ? el("details", { className: "n-toggle" }, el("summary", { textContent: "다른 자료와 다른 값" }), el("dl", {}, notes.flatMap((r) => [el("dt", { textContent: `${r.season}년` }), el("dd", { textContent: r.note })]))) : null];
    };

    for (const k of [kind, kind === "pitching" ? "batting" : "pitching"]) out.push(...style(k, unpack(file.types[k]).find((r) => r.id === id), data.types));
    const other = kind === "pitching" ? ["batting", bat] : ["pitching", pit];
    out.push(...section(kind, rows), ...(other[1].length ? section(...other) : []));
    out.push(el("p", { className: "note" }, Object.values(file.types).some((t) => unpack(t).some((r) => r.id === id)) ? "" : "유형은 통산 300타석(투수는 상대 타자 300명)부터 정합니다. ", "세이버 지표의 뜻과 계산식은 ", el("a", { href: new URL("records/glossary.html", root).href, textContent: "지표 설명" }), "에, '확인' 칸의 뜻은 ", el("a", { href: new URL("records/verification.html", root).href, textContent: "기록 검증" }), "에 있습니다."));
    box.replaceChildren(...out.filter(Boolean));
  }

  const start = async () => {
    const boxes = document.querySelectorAll("[data-table],[data-featured],[data-player]");
    if (!boxes.length) return;
    try {
      const data = await load("site");
      await Promise.all([...boxes].map((b) => ("table" in b.dataset ? database : "featured" in b.dataset ? featured : player)(b, data)));
    } catch (e) {
      boxes.forEach((b) => b.replaceChildren(el("p", { textContent: "기록을 불러오지 못했습니다. 잠시 뒤 새로 고쳐 주세요." })));
      console.error(e);
    }
  };
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", start) : start();
})();
