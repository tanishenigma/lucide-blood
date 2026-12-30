#!/usr/bin/env python3
"""Generates the Blood icon data from a Lucide source tree.

usage: python3 -I tools/gen.py <lucide checkout> <tag> <commit>

The checkout is read as data only. Every SVG element is lowered to the ops
M x y / L x y / C x1 y1 x2 y2 x y / D x y r (filled disc) on the 24-unit grid.
"""
import math, pathlib, re, sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
NUM = re.compile(r"[\s,]*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")
FLAG = re.compile(r"[\s,]*([01])")
CMD = re.compile(r"[\s,]*([MmZzLlHhVvCcSsQqTtAa])")
ARITY = 0.5522847498  # cubic control length for a quarter circle


def arc(p0, rx, ry, degrees, large, sweep, p1):
    """SVG endpoint arc -> cubic segments (SVG 1.1 appendix F.6)."""
    if p0 == p1:
        return []
    rx, ry = abs(rx), abs(ry)
    if not rx or not ry:
        return [(p0, p1)]
    phi = math.radians(degrees)
    cos, sin = math.cos(phi), math.sin(phi)
    hx, hy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x, y = cos * hx + sin * hy, cos * hy - sin * hx
    grow = (x / rx) ** 2 + (y / ry) ** 2
    if grow > 1:
        rx, ry = rx * math.sqrt(grow), ry * math.sqrt(grow)
    den = (rx * y) ** 2 + (ry * x) ** 2
    k = math.sqrt(max(0.0, (rx * ry) ** 2 - den) / den)
    if large == sweep:
        k = -k
    ox, oy = k * rx * y / ry, -k * ry * x / rx
    cx = cos * ox - sin * oy + (p0[0] + p1[0]) / 2
    cy = sin * ox + cos * oy + (p0[1] + p1[1]) / 2
    start = math.atan2((y - oy) / ry, (x - ox) / rx)
    turn = math.atan2((-y - oy) / ry, (-x - ox) / rx) - start
    if sweep and turn < 0:
        turn += 2 * math.pi
    elif not sweep and turn > 0:
        turn -= 2 * math.pi
    count = max(1, math.ceil(abs(turn) / (math.pi / 2) - 1e-6))
    step = turn / count
    handle = 4 / 3 * math.tan(step / 4)

    def point(a, lean):
        ex = rx * (math.cos(a) - lean * math.sin(a))
        ey = ry * (math.sin(a) + lean * math.cos(a))
        return (cx + cos * ex - sin * ey, cy + sin * ex + cos * ey)

    out, at = [], p0
    for i in range(count):
        a, b = start + i * step, start + (i + 1) * step
        end = p1 if i == count - 1 else point(b, 0)
        out.append((at, point(a, handle), point(b, -handle), end))
        at = end
    return out


def path(d):
    """Path data -> segments: (p0, p1) lines and (p0, c1, c2, p1) cubics."""
    segs, i, cmd = [], 0, None
    at = start = (0.0, 0.0)
    cubic_handle = quad_handle = None

    def take(pattern):
        nonlocal i
        m = pattern.match(d, i)
        if not m:
            raise ValueError(f"bad path at {i}: {d}")
        i = m.end()
        return m.group(1)

    def num():
        return float(take(NUM))

    while d[i:].strip(" \t\r\n,"):
        if CMD.match(d, i):
            cmd = take(CMD)
        elif cmd is None or cmd in "Zz":
            raise ValueError(f"missing command: {d}")
        rel, op = cmd.islower(), cmd.upper()

        def pt():
            x, y = num(), num()
            return (at[0] + x, at[1] + y) if rel else (x, y)

        def reflect(h):
            return at if h is None else (2 * at[0] - h[0], 2 * at[1] - h[1])

        next_cubic = next_quad = None
        if op == "Z":
            if math.dist(at, start) > 1e-4:
                segs.append((at, start))
            at = start
        elif op == "M":
            at = start = pt()
            cmd = "l" if rel else "L"
        elif op in "LHV":
            if op == "L":
                end = pt()
            elif op == "H":
                end = (num() + (at[0] if rel else 0), at[1])
            else:
                end = (at[0], num() + (at[1] if rel else 0))
            segs.append((at, end))
            at = end
        elif op in "CS":
            c1 = pt() if op == "C" else reflect(cubic_handle)
            next_cubic, end = pt(), pt()
            segs.append((at, c1, next_cubic, end))
            at = end
        elif op in "QT":
            next_quad = pt() if op == "Q" else reflect(quad_handle)
            end = pt()
            third = lambda p: (p[0] + 2 / 3 * (next_quad[0] - p[0]), p[1] + 2 / 3 * (next_quad[1] - p[1]))
            segs.append((at, third(at), third(end), end))
            at = end
        else:  # A
            rx, ry, rot = num(), num(), num()
            large, sweep = int(take(FLAG)), int(take(FLAG))
            end = pt()
            segs += arc(at, rx, ry, rot, large, sweep, end)
            at = end
        cubic_handle, quad_handle = next_cubic, next_quad
    return segs


def ellipse(cx, cy, rx, ry):
    kx, ky = rx * ARITY, ry * ARITY
    e, s, w, n = (cx + rx, cy), (cx, cy + ry), (cx - rx, cy), (cx, cy - ry)
    return [
        (e, (cx + rx, cy + ky), (cx + kx, cy + ry), s),
        (s, (cx - kx, cy + ry), (cx - rx, cy + ky), w),
        (w, (cx - rx, cy - ky), (cx - kx, cy - ry), n),
        (n, (cx + kx, cy - ry), (cx + rx, cy - ky), e),
    ]


def element(tag, a):
    f = lambda k, default=0.0: float(a.get(k, default))
    if tag == "path":
        return path(a["d"])
    if tag == "line":
        return [((f("x1"), f("y1")), (f("x2"), f("y2")))]
    if tag in ("circle", "ellipse"):
        rx = f("r") if tag == "circle" else f("rx")
        ry = f("r") if tag == "circle" else f("ry")
        return ellipse(f("cx"), f("cy"), rx, ry)
    if tag in ("polyline", "polygon"):
        n = [float(v) for v in NUM.findall(a["points"])]
        p = list(zip(n[::2], n[1::2]))
        if tag == "polygon":
            p.append(p[0])
        return list(zip(p, p[1:]))
    if tag == "rect":
        x, y, w, h = f("x"), f("y"), f("width"), f("height")
        rx = f("rx", a.get("ry", 0))
        ry = f("ry", rx)
        rx, ry = min(rx, w / 2), min(ry, h / 2)
        if not rx or not ry:
            p = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
            return list(zip(p, p[1:]))
        k = f"M{x+rx} {y}H{x+w-rx}A{rx} {ry} 0 0 1 {x+w} {y+ry}V{y+h-ry}A{rx} {ry} 0 0 1 {x+w-rx} {y+h}"
        k += f"H{x+rx}A{rx} {ry} 0 0 1 {x} {y+h-ry}V{y+ry}A{rx} {ry} 0 0 1 {x+rx} {y}"
        return [s for s in path(k) if math.dist(s[0], s[-1]) > 1e-6]
    raise ValueError(f"unsupported element <{tag}>")


def num(v):
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def encode(svg):
    root = ET.parse(svg).getroot()
    assert root.get("viewBox") == "0 0 24 24", svg
    ops, pen = [], None
    for el in root:
        tag, a = el.tag.split("}")[-1], el.attrib
        unknown = set(a) - {"d", "cx", "cy", "r", "rx", "ry", "x", "y", "width", "height", "x1", "y1", "x2", "y2", "points", "fill"}
        assert not unknown and len(el) == 0, (svg, unknown)
        if a.get("fill") not in (None, "none"):
            assert tag == "circle" and a["fill"] == "currentColor", svg
            # disc under the stroked ring, so thin strokes leave no hole
            ops.append(f"D {num(float(a['cx']))} {num(float(a['cy']))} {num(float(a['r']))}")
        for seg in element(tag, a):
            p = [f"{num(x)} {num(y)}" for x, y in seg]
            if p[0] != pen:
                ops.append("M " + p[0])
            ops.append(("L " if len(seg) == 2 else "C ") + " ".join(p[1:]))
            pen = p[-1]
    return " ".join(ops)


def main():
    src, tag, commit = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    names = sorted(p.stem for p in (src / "icons").glob("*.svg"))
    assert names and all(re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", n) for n in names)
    const = {n: n.upper().replace("-", "_") for n in names}
    head = f"/// GENERATED by tools/gen.py from lucide {tag} ({commit}). Do not edit.\n/// ISC and MIT (Feather) licensed: see LICENSE.\n"
    for d in ("icons", "all"):
        for old in (ROOT / "lucide" / d).glob("*.blood"):
            old.unlink()
    for letter in sorted({n[0] for n in names}):
        body = [head, "namespace lucide.icon\n\n"]
        body += [f'pub const {const[n]}: lucide.Icon = lucide.Icon {{ data: "{encode(src / "icons" / (n + ".svg"))}" }}\n'
                 for n in names if n[0] == letter]
        (ROOT / "lucide" / "icons" / f"{letter}.blood").write_text("".join(body))
    o = [head, "/// Lookup by index or name. Referencing anything here links the whole set.\nnamespace lucide.all\n\n",
         f'pub const VERSION: str = "{tag}"\n', f"pub const COUNT: u64 = {len(names)}u64\n\n",
         "/// The icon at `i < COUNT`, in name order.\npub fn get(i: u64) -> lucide.Icon {\n    match i {\n"]
    o += [f"        {i} => lucide.icon.{const[n]},\n" for i, n in enumerate(names[:-1])]
    o += [f"        _ => lucide.icon.{const[names[-1]]},\n    }}\n}}\n\n",
          "/// The upstream name (`arrow-up-right`) of the icon at `i < COUNT`.\npub fn name(i: u64) -> str {\n    match i {\n"]
    o += [f'        {i} => "{n}",\n' for i, n in enumerate(names[:-1])]
    o += [f'        _ => "{names[-1]}",\n    }}\n}}\n']
    (ROOT / "lucide" / "all" / "all.blood").write_text("".join(o))
    print(len(names), "icons")


main()
