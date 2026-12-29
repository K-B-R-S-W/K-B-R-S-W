"""Green glow-stick dancers: each one cycles through dab, wave, jump, disco and spin."""
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "dist"
GREENS = ["#8dffc0", "#39ff88", "#b6ff6b", "#2ee6a6", "#eafff3"]

# Joint offsets from the hips: head, neck, left elbow, left hand, right elbow,
# right hand, left knee, left foot, right knee, right foot.
STAND = [(0, -92), (0, -68), (-24, -48), (-36, -22), (24, -48), (36, -22), (-16, 34), (-26, 72), (16, 34), (26, 72)]


def pose(lift=0, **changes):
    names = ["head", "neck", "le", "lh", "re", "rh", "lk", "lf", "rk", "rf"]
    points = dict(zip(names, STAND))
    points.update(changes)
    return [(points[n][0], points[n][1] - lift) for n in names] + [(0, -lift)]


MOVES = [
    pose(),
    # dab
    pose(head=(14, -84), le=(-30, -88), lh=(-60, -106), re=(32, -74), rh=(2, -82)),
    pose(),
    # wave
    pose(re=(34, -74), rh=(26, -112)),
    pose(re=(34, -74), rh=(58, -104)),
    pose(re=(34, -74), rh=(26, -112)),
    # crouch and jump
    pose(lift=-14, lk=(-30, 28), lf=(-26, 58), rk=(30, 28), rf=(26, 58), lh=(-42, -30), rh=(42, -30)),
    pose(lift=42, le=(-28, -88), lh=(-42, -118), re=(28, -88), rh=(42, -118), lk=(-28, 24), lf=(-48, 50), rk=(28, 24), rf=(48, 50)),
    pose(),
    # disco point, both sides
    pose(re=(30, -82), rh=(52, -112), le=(-28, -44), lh=(-6, -24)),
    pose(le=(-30, -82), lh=(-52, -112), re=(28, -44), rh=(6, -24)),
    pose(),
]


def path(p):
    head, neck, le, lh, re_, rh, lk, lf, rk, rf, hip = p
    def line(*points):
        return "M" + " L".join(f"{x},{y}" for x, y in points)
    hx, hy = head
    circle = f"M{hx - 15},{hy} a15,15 0 1,0 30,0 a15,15 0 1,0 -30,0"
    return " ".join([circle, line(neck, hip), line(neck, le, lh), line(neck, re_, rh),
                     line(hip, lk, lf), line(hip, rk, rf)])


def dancer(x, color, offset):
    order = MOVES[offset:] + MOVES[:offset]
    frames = ";".join(path(p) for p in order + order[:1])
    # A spin is a horizontal flip and back, in the last tenth of the loop.
    spin = ('<animateTransform attributeName="transform" type="scale" dur="9s" repeatCount="indefinite" '
            'values="1 1;1 1;-1 1;1 1;1 1" keyTimes="0;0.88;0.92;0.96;1"/>')
    return (f'<g transform="translate({x} 250)"><g>{spin}'
            f'<path d="{path(order[0])}" fill="none" stroke="{color}" stroke-width="7" stroke-linecap="round" '
            f'stroke-linejoin="round" filter="url(#glow)"><animate attributeName="d" dur="9s" '
            f'repeatCount="indefinite" values="{frames}"/></path></g></g>')


def main():
    OUT.mkdir(exist_ok=True)
    figures = "".join(dancer(120 + i * 190, color, (i * 3) % len(MOVES)) for i, color in enumerate(GREENS))
    floor = "".join(
        f'<rect x="{20 + i * 40}" y="336" width="34" height="8" fill="{GREENS[i % 5]}" opacity=".2">'
        f'<animate attributeName="opacity" values=".15;.9;.15" dur="1.5s" begin="{(i % 5) * 0.3}s" repeatCount="indefinite"/></rect>'
        for i in range(24))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="370" viewBox="0 0 1000 370" role="img" '
           'aria-label="Five green glow-stick figures dancing">'
           '<defs><filter id="glow" filterUnits="userSpaceOnUse" x="-150" y="-200" width="300" height="340">'
           '<feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/>'
           '</feMerge></filter></defs><rect width="1000" height="370" rx="14" fill="#04110b"/>'
           f'{floor}{figures}<rect x="1" y="1" width="998" height="368" rx="13" fill="none" stroke="#17442f" stroke-width="2"/></svg>\n')
    (OUT / "github-glow-dance.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
