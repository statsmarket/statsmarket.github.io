// 유리 디자인의 움직이는 부분: 가장자리 굴절, 마우스를 따라가는 빛과 기울기, 첫 화면의 야구공.
// 이 파일이 없어도 글과 표는 그대로 보인다.
(() => {
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const plain = matchMedia("(prefers-reduced-transparency: reduce), (prefers-contrast: more)").matches;
  const mouse = matchMedia("(hover: hover) and (pointer: fine)").matches;
  // backdrop-filter에 SVG 필터를 쓸 수 있는 것은 크로미움뿐이다. 다른 브라우저는 스타일 파일의 흐림만 쓴다.
  const canBend = !!window.chrome && CSS.supports("backdrop-filter", "url(#x)");

  // ── 굴절 ──
  // 판의 가장자리에서 뒤의 그림을 얼마나 당겨 올지 색으로 적은 지도. 빨강이 가로, 초록이 세로이고 128이 0이다.
  function lensMap(w, h, radius, edge) {
    const c = document.createElement("canvas"), g = c.getContext("2d");
    c.width = w; c.height = h;
    const img = g.createImageData(w, h), d = img.data, r = Math.min(radius, w / 2, h / 2);
    for (let y = 0, i = 0; y < h; y++) {
      for (let x = 0; x < w; x++, i += 4) {
        const px = x + 0.5 - w / 2, py = y + 0.5 - h / 2, qx = Math.abs(px) - (w / 2 - r), qy = Math.abs(py) - (h / 2 - r);
        let nx = 0, ny = 0, inside; // 가장 가까운 가장자리 쪽 방향과 거기까지의 거리
        if (qx > 0 && qy > 0) { const l = Math.hypot(qx, qy); nx = qx / l; ny = qy / l; inside = r - l; }
        else if (qx > qy) { nx = 1; inside = r - qx; }
        else { ny = 1; inside = r - qy; }
        const t = Math.min(1, Math.max(0, 1 - inside / edge)), bend = 1 - Math.sqrt(1 - t * t); // 볼록한 유리의 단면
        d[i] = 128 - Math.sign(px) * nx * bend * 127;
        d[i + 1] = 128 - Math.sign(py) * ny * bend * 127;
        d[i + 2] = 128;
        d[i + 3] = 255;
      }
    }
    g.putImageData(img, 0, 0);
    return c.toDataURL();
  }

  let count = 0;
  function lens(box, { edge, bend, blur }) {
    const id = `lens-${count++}`, holder = document.createElement("div");
    holder.style.cssText = "position:absolute;width:0;height:0;overflow:hidden";
    holder.setAttribute("aria-hidden", "true");
    document.body.append(holder);
    let size = "", timer;
    const make = () => {
      const w = Math.round(box.offsetWidth), h = Math.round(box.offsetHeight);
      if (!w || !h || size === `${w}x${h}`) return;
      size = `${w}x${h}`;
      const map = lensMap(w, h, parseFloat(getComputedStyle(box).borderTopLeftRadius) || 0, edge);
      holder.innerHTML = `<svg width="0" height="0"><filter id="${id}" filterUnits="userSpaceOnUse" x="0" y="0" width="${w}" height="${h}" color-interpolation-filters="sRGB"><feImage href="${map}" x="0" y="0" width="${w}" height="${h}" preserveAspectRatio="none" result="map"/><feGaussianBlur in="SourceGraphic" stdDeviation="${blur}" result="soft"/><feDisplacementMap in="soft" in2="map" scale="${bend}" xChannelSelector="R" yChannelSelector="G"/></filter></svg>`;
      box.style.backdropFilter = `url(#${id}) saturate(1.6)`;
    };
    make();
    new ResizeObserver(() => { clearTimeout(timer); timer = setTimeout(make, 150); }).observe(box);
  }

  // ── 카드: 마우스 쪽으로 기울고, 닿은 곳이 밝아진다 ──
  function tilt() {
    let on = null, frame = 0;
    const clear = (c) => c && ["--rx", "--ry", "--mx", "--my"].forEach((v) => c.style.removeProperty(v));
    document.addEventListener("pointermove", (e) => {
      const c = e.target.closest?.(".gallery .card-n, .news article, .ks-games li") ?? null;
      if (c !== on) { clear(on); on = c; }
      if (!c || frame) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        if (on !== c) return;
        const b = c.getBoundingClientRect(), x = Math.min(1, Math.max(0, (e.clientX - b.left) / b.width)), y = Math.min(1, Math.max(0, (e.clientY - b.top) / b.height));
        c.style.setProperty("--mx", `${x * 100}%`);
        c.style.setProperty("--my", `${y * 100}%`);
        c.style.setProperty("--rx", `${(0.5 - y) * 7}deg`);
        c.style.setProperty("--ry", `${(x - 0.5) * 9}deg`);
      });
    }, { passive: true });
    document.documentElement.addEventListener("pointerleave", () => { clear(on); on = null; });
  }

  // ── 야구공 ──
  // 실밥은 공 위의 닫힌 곡선 하나를 따라 108땀이다. 곡선을 3차원으로 돌려 앞쪽 반만 그린다.
  function ball(main) {
    const c = document.createElement("canvas"), g = c.getContext("2d");
    c.className = "ball";
    c.setAttribute("aria-hidden", "true");
    main.prepend(c);

    const A = 0.44, at = (T) => {
      const phi = Math.PI / 2 - (Math.PI / 2 - A) * Math.cos(T), th = T / 2 + A * Math.sin(2 * T);
      return [Math.sin(phi) * Math.cos(th), Math.sin(phi) * Math.sin(th), Math.cos(phi)];
    };
    const minus = (a, b) => a.map((v, i) => v - b[i]), unit = (a) => { const l = Math.hypot(...a); return a.map((v) => v / l); };
    const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const N = 4000, fine = Array.from({ length: N + 1 }, (_, i) => at((i / N) * 4 * Math.PI)), run = [0];
    for (let i = 1; i <= N; i++) run.push(run[i - 1] + Math.hypot(...minus(fine[i], fine[i - 1])));
    const stitches = [];
    for (let k = 0, i = 0; k < 108; k++) { // 땀 사이의 거리를 같게
      while (run[i] < (k / 108) * run[N]) i++;
      const p = fine[i], t = unit(minus(fine[(i + 1) % N], fine[(i - 1 + N) % N])), s = cross(p, t);
      stitches.push([p, ...[1, -1].map((side) => unit(p.map((v, j) => v + side * s[j] * 0.105 + t[j] * 0.055)))]);
    }
    const seam = fine.filter((_, i) => i % 16 === 0);

    let turn = 0, lean = 0, frame = 0;
    function draw() {
      frame = 0;
      const w = c.clientWidth, dpr = Math.min(devicePixelRatio || 1, 2);
      if (!w) return;
      if (c.width !== Math.round(w * dpr)) c.width = c.height = Math.round(w * dpr);
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.clearRect(0, 0, w, w);
      const R = w * 0.46, o = w / 2, a = 0.5 + turn, b = 0.55 + lean, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b);
      const spin = ([x, y, z]) => { const y1 = y * ca - z * sa, z1 = y * sa + z * ca; return [x * cb + z1 * sb, y1, -x * sb + z1 * cb]; };
      const disc = (fill) => { g.beginPath(); g.arc(o, o, R, 0, 2 * Math.PI); g.fillStyle = fill; g.fill(); };
      const shade = (x, y, r, stops) => { const q = g.createRadialGradient(o + x * R, o + y * R, 0, o + x * R, o + y * R, r * R); stops.forEach(([at, col]) => q.addColorStop(at, col)); return q; };
      disc("#fbf8f2");
      g.lineCap = "round";
      const line = (p, q, width, col) => { g.beginPath(); g.moveTo(o + p[0] * R, o + p[1] * R); g.lineTo(o + q[0] * R, o + q[1] * R); g.lineWidth = width * R; g.strokeStyle = col; g.stroke(); };
      const pts = seam.map(spin);
      pts.forEach((p, i) => { const q = pts[(i + 1) % pts.length]; if (p[2] > 0.02 && q[2] > 0.02) line(p, q, 0.014, "rgba(120,104,86,.55)"); });
      for (const [p, ...ends] of stitches) {
        const m = spin(p);
        for (const e of ends.map(spin)) if (m[2] > 0.03 && e[2] > 0.03) {
          line([m[0], m[1] + 0.008], [e[0], e[1] + 0.012], 0.026, "rgba(70,20,16,.28)");
          line(m, e, 0.024, "#c9302c");
        }
      }
      // 실밥 위에 명암을 덮어 공이 둥글게 보이게 한다. 빛은 왼쪽 위에서 온다.
      disc(shade(-0.38, -0.45, 1.75, [[0, "rgba(255,255,255,0)"], [0.42, "rgba(120,128,146,.06)"], [0.72, "rgba(70,84,112,.3)"], [1, "rgba(28,42,70,.68)"]]));
      disc(shade(-0.42, -0.5, 0.62, [[0, "rgba(255,255,255,.85)"], [0.35, "rgba(255,255,255,.3)"], [1, "rgba(255,255,255,0)"]]));
      disc(shade(0, 0, 1, [[0, "rgba(255,255,255,0)"], [0.93, "rgba(255,255,255,0)"], [1, "rgba(214,234,255,.5)"]]));
    }
    const ask = () => { frame ||= requestAnimationFrame(draw); };
    draw();
    new ResizeObserver(ask).observe(c);
    if (still) return;
    // 내리면 구르고, 마우스 쪽으로 고개를 돌린다. 가만히 있을 때는 그리지 않는다.
    addEventListener("scroll", () => { if (scrollY < 900) { turn = scrollY / 170; ask(); } }, { passive: true });
    if (mouse) addEventListener("pointermove", (e) => { if (scrollY < 900) { lean = (e.clientX / innerWidth - 0.5) * 0.9; ask(); } }, { passive: true });
  }

  const start = () => {
    const main = document.querySelector("main.content");
    if (main && document.body.classList.contains("icon-home")) ball(main);
    if (mouse && !still) tilt();
    if (plain || !canBend || !mouse) return;
    document.querySelectorAll(".ks").forEach((b) => lens(b, { edge: 34, bend: 90, blur: 5 }));
    // 도구 줄은 기록을 불러온 뒤에 생긴다.
    document.addEventListener("records:tools", (e) => lens(e.target, { edge: 20, bend: 46, blur: 9 }));
    document.querySelectorAll(".db-tools").forEach((b) => lens(b, { edge: 20, bend: 46, blur: 9 }));
  };
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", start) : start();
})();
