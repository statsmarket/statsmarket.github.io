"""선수 유형을 나타내는 그림(assets/types/*.svg)을 만든다. 모두 직접 그린 것이다."""
from __future__ import annotations

from math import cos, pi, sin

from build_records import ROOT


def ball(x: float, y: float, r: float, turn: float = 0) -> str:
    """야구공. turn은 실밥의 각도."""
    k = r / 24
    seam = ""
    for s in (-1, 1):
        seam += f'<path d="M{s * 11} -21.4Q{s * 1.5} 0 {s * 11} 21.4" fill="none" stroke="#d5343a" stroke-width="1.7"/>'
        for t in (-.72, -.43, -.14, .14, .43, .72):
            px, py = s * (6.2 + 4.8 * t * t * 1.35), t * 21
            seam += f'<path d="M{px - 3} {py - 1.4 * (1 if t > 0 else -1)}L{px + 3} {py + 1.4 * (1 if t > 0 else -1)}" stroke="#d5343a" stroke-width="1.5" stroke-linecap="round"/>'
    return f'<g transform="translate({x} {y}) rotate({turn}) scale({k:.3f})"><circle r="24" fill="url(#ball)"/>{seam}<circle r="23.4" fill="none" stroke="#7d8a99" stroke-opacity=".45" stroke-width="1.2"/></g>'


def cannon() -> str:
    spokes = "".join(f'<path d="M0 0L{13 * cos(a * pi / 4):.1f} {13 * sin(a * pi / 4):.1f}" stroke="#8a5a2b" stroke-width="3"/>' for a in range(8))
    return (f'<path d="M71 45q8-2 9-10M79 52q9 0 14-7" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="3" stroke-linecap="round"/>{ball(91, 29, 13, 25)}'
            '<g transform="rotate(-38 50 72)"><circle cx="15" cy="72" r="4.5" fill="#1c2530"/><path d="M27 58Q18 60 18 72T27 86L74 81V63Z" fill="url(#iron)"/><rect x="71" y="59" width="9" height="26" rx="3.5" fill="#27323f"/><rect x="39" y="59.5" width="5" height="25" rx="2" fill="#1c2530"/><path d="M27 62L70 66" stroke="#fff" stroke-opacity=".4" stroke-width="3" stroke-linecap="round"/></g>'
            f'<g transform="translate(47 86)"><circle r="16" fill="#c98a4b"/><circle r="11" fill="#f3dfc3"/>{spokes}<circle r="16" fill="none" stroke="#7a4c20" stroke-width="3"/><circle r="4" fill="#5d3815"/></g>')


def bolt() -> str:
    return ('<path d="M18 44h18M12 58h20M20 72h12" stroke="#fff" stroke-opacity=".7" stroke-width="4" stroke-linecap="round"/>'
            '<path d="M73 13L36 65H56L45 107L91 49H67L83 13Z" fill="url(#gold)" stroke="#b36b00" stroke-width="2.5" stroke-linejoin="round"/><path d="M73 19L45 60" stroke="#fff" stroke-opacity=".85" stroke-width="3.5" stroke-linecap="round"/>')


def eye() -> str:
    lash = "".join(f'<path d="M{60 + 44 * cos(a):.1f} {62 - 36 * sin(a):.1f}L{60 + 52 * cos(a):.1f} {62 - 45 * sin(a):.1f}" stroke="#143b4a" stroke-width="4" stroke-linecap="round"/>' for a in (pi * .27, pi * .39, pi * .5, pi * .61, pi * .73))
    return (f'{lash}<path d="M11 62Q60 12 109 62Q60 106 11 62Z" fill="#fff" stroke="#143b4a" stroke-width="4" stroke-linejoin="round"/>{ball(60, 60, 23)}'
            '<circle cx="60" cy="60" r="5.5" fill="#143b4a"/><circle cx="62" cy="58" r="1.8" fill="#fff"/>')


def wing() -> str:
    feather = "".join(f'<path d="{d}" fill="url(#wing)" stroke="#5f7d9c" stroke-width="2" stroke-linejoin="round"/>' for d in (
        "M62 78Q30 88 17 74Q38 74 58 64Z", "M60 70Q26 74 10 55Q34 60 58 54Z", "M60 62Q30 58 14 32Q40 46 66 46Z"))
    return f'{feather}<path d="M20 92h26M34 101h20" stroke="#fff" stroke-opacity=".75" stroke-width="4" stroke-linecap="round"/>{ball(76, 62, 25, 20)}'


def swing() -> str:
    pts = " ".join(f"{76 + r * cos(i * pi / 9):.1f},{42 + r * sin(i * pi / 9):.1f}" for i in range(18) for r in ((33 if i % 4 else 38) if i % 2 == 0 else 20,))
    return (f'<g transform="translate(5 -5)"><polygon points="{pts}" fill="url(#gold)" stroke="#d9480f" stroke-width="2.5" stroke-linejoin="round"/>{ball(79, 39, 15, -30)}'
            '<g transform="rotate(-45 44 76)"><path d="M-4 73.5H20L52 68.5Q82 65 84 76Q82 87 52 83.5L20 78.5H-4Z" fill="url(#wood)" stroke="#7a4517" stroke-width="2" stroke-linejoin="round"/><circle cx="-5" cy="76" r="5" fill="#8a5423"/><rect x="-2" y="73" width="20" height="6" rx="2" fill="#2b3440"/><path d="M34 74Q60 69 76 72" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="2.5" stroke-linecap="round"/></g></g>')


def flame() -> str:
    return ('<path d="M60 9Q64 27 80 39Q98 54 95 75Q91 104 60 106Q29 104 25 76Q23 58 37 45Q38 55 46 58Q44 30 60 9Z" fill="url(#fire)" stroke="#b3260a" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<path d="M62 37Q64 50 75 58Q86 68 82 82Q77 99 60 99Q42 98 38 82Q36 70 45 62Q48 69 54 69Q51 52 62 37Z" fill="url(#gold)"/>{ball(60, 80, 17, -20)}')


def target() -> str:
    rings = "".join(f'<circle cx="60" cy="60" r="{r}" fill="{c}"/>' for r, c in ((45, "#fff"), (40, "#d5343a"), (31, "#fff"), (22.5, "#d5343a")))
    return f'{rings}<circle cx="60" cy="60" r="45" fill="none" stroke="#8d1c22" stroke-opacity=".5" stroke-width="1.5"/><path d="M60 8v13M60 99v13M8 60h13M99 60h13" stroke="#fff" stroke-width="4" stroke-linecap="round"/>{ball(60, 60, 15, 30)}'


def glove() -> str:
    fingers = ((38, 64, 25, 40), (47, 58, 41, 24), (60, 56, 60, 18), (73, 60, 79, 25))
    lines = lambda w, c: "".join(f'<path d="M{a} {b}L{x} {y}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>' for a, b, x, y in fingers)  # noqa: E731
    thumb = lambda w, c: f'<path d="M78 82Q96 76 99 54" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>'  # noqa: E731
    return (lines(19, "#6b3512") + thumb(20, "#6b3512") + '<path d="M28 58Q26 104 60 105Q92 104 90 68Q80 50 58 50Q36 48 28 58Z" fill="#6b3512"/>' + lines(14, "#c67a3c") + thumb(15, "#c67a3c")
            + '<path d="M31 60Q29 101 60 102Q88 101 87 70Q78 53 58 53Q38 51 31 60Z" fill="url(#leather)"/><path d="M80 30Q93 32 97 48M77 42Q88 44 94 58" fill="none" stroke="#6b3512" stroke-width="3" stroke-linecap="round"/>'
            + f'<ellipse cx="60" cy="76" rx="22" ry="20" fill="#5a2b0d" fill-opacity=".45"/>{ball(60, 72, 18, 15)}<path d="M42 95Q60 101 78 95" fill="none" stroke="#f0c493" stroke-width="2" stroke-dasharray="4 4" stroke-linecap="round"/>')


def shield() -> str:
    return ('<path d="M60 11Q78 22 99 23Q102 84 60 109Q18 84 21 23Q42 22 60 11Z" fill="#eef4fa" stroke="#1f3550" stroke-width="3" stroke-linejoin="round"/><path d="M60 19Q76 28 92 30Q93 78 60 100Q27 78 28 30Q44 28 60 19Z" fill="url(#steel)"/>'
            f'<path d="M60 19Q44 28 28 30Q27 78 60 100Z" fill="#fff" fill-opacity=".2"/>{ball(60, 57, 20, -15)}')


def storm() -> str:
    band = "".join(f'<path d="M{60 + dx - w} {y}Q{60 + dx} {y + h} {60 + dx + w} {y}Q{60 + dx} {y - h} {60 + dx - w} {y}Z" fill="{c}" stroke="#33455c" stroke-width="2"/>' for dx, y, w, h, c in (
        (4, 101, 6, 9, "#7590ab"), (-2, 90, 12, 14, "#8ba5be"), (-6, 77, 20, 19, "#a5bbd0"), (-1, 62, 28, 23, "#c0d1e2"), (3, 46, 36, 26, "#dbe6f1"), (0, 29, 44, 28, "#f4f8fc")))
    return f'{band}<ellipse cx="60" cy="28" rx="27" ry="6" fill="#33455c" fill-opacity=".3"/>{ball(91, 68, 14, 40)}<path d="M100 82q-9 7-20 6M22 70q4 8 13 10" fill="none" stroke="#fff" stroke-opacity=".8" stroke-width="3.5" stroke-linecap="round"/>'


ICONS = {  # 유형: (그림, 바탕의 밝은 색, 어두운 색)
    "slugger": (cannon, "#ff9d8a", "#b3263a"), "dynamo": (bolt, "#8f8bff", "#3b2fa8"), "precise": (eye, "#8fe3e0", "#14808f"), "speedster": (wing, "#8fc7ff", "#1c62bf"), "aggressive": (swing, "#ffc07a", "#c2500a"),
    "fireman": (flame, "#54627a", "#161d2b"), "ace": (target, "#7fd39b", "#17713f"), "finesse": (glove, "#c9e08a", "#5c8416"), "shield": (shield, "#a9bfe0", "#3b5a8f"), "storm": (storm, "#9aa8c9", "#3d3f73"),
}
DEFS = '''<radialGradient id="ball" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#fff"/><stop offset=".6" stop-color="#f3f1ea"/><stop offset="1" stop-color="#c3c4c6"/></radialGradient>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3a6"/><stop offset=".5" stop-color="#ffc928"/><stop offset="1" stop-color="#f59a00"/></linearGradient>
<linearGradient id="fire" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff9a3d"/><stop offset="1" stop-color="#e2330f"/></linearGradient>
<linearGradient id="iron" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7d8da0"/><stop offset=".5" stop-color="#434f5e"/><stop offset="1" stop-color="#1e2732"/></linearGradient>
<linearGradient id="wood" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f0c48a"/><stop offset="1" stop-color="#b8733a"/></linearGradient>
<linearGradient id="leather" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#dc9656"/><stop offset="1" stop-color="#a65a22"/></linearGradient>
<linearGradient id="steel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5f8fd0"/><stop offset="1" stop-color="#234a86"/></linearGradient>
<linearGradient id="wing" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#cfe2f5"/><stop offset="1" stop-color="#fff"/></linearGradient>
<linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<filter id="drop" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="3" stdDeviation="2.4" flood-color="#0b1a2c" flood-opacity=".38"/></filter>'''


def main() -> None:
    out = ROOT / "assets/types"
    out.mkdir(exist_ok=True)
    for key, (draw, hi, lo) in ICONS.items():
        (out / f"{key}.svg").write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
<defs><radialGradient id="disc" cx=".32" cy=".2" r="1"><stop offset="0" stop-color="{hi}"/><stop offset="1" stop-color="{lo}"/></radialGradient>
{DEFS}</defs>
<rect x="2" y="2" width="116" height="116" rx="32" fill="url(#disc)"/>
<rect x="6" y="5" width="108" height="50" rx="27" fill="url(#gloss)"/>
<rect x="3" y="3" width="114" height="114" rx="31" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.6"/>
<g filter="url(#drop)" transform="translate(60 60) scale(.84) translate(-60 -60)">{draw()}</g>
</svg>
''', encoding="utf-8")


if __name__ == "__main__":
    main()
