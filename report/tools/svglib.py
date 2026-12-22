# -*- coding: utf-8 -*-
"""极简 SVG 绘图工具：为结业报告生成结构图、DFD、UML 图等。

所有函数返回 SVG 片段字符串，坐标单位为像素（逻辑像素），最终由 render.py
以 2x 缩放截图输出 PNG。
"""
from html import escape

FONT = "'Microsoft YaHei','SimHei','Segoe UI',sans-serif"

DARK = "#16324f"
BLUE = "#2f6fd0"
BLUE_L = "#eaf1fb"
GREEN = "#0f8a5f"
GREEN_L = "#e8f6ef"
ORANGE = "#b26a00"
ORANGE_L = "#fff5e3"
GREY = "#5b6b84"
GREY_L = "#f2f5fa"
RED = "#c0392b"
RED_L = "#fdecea"
LINE = "#c9d6e8"


def _t(x, y, s, size=13, fill=DARK, anchor="middle", bold=False, italic=False):
    weight = ' font-weight="700"' if bold else ""
    style = ' font-style="italic"' if italic else ""
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}"{weight}{style}>{escape(str(s))}</text>')


def text(x, y, s, **kw):
    return _t(x, y, s, **kw)


def svg(w, h, body, bg="#ffffff"):
    defs = f'''<defs>
    <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="{BLUE}"/></marker>
    <marker id="ahg" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="{GREY}"/></marker>
    <marker id="ahr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="{RED}"/></marker>
    <marker id="tri" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" orient="auto-start-reverse">
      <path d="M 0 0 L 12 6 L 0 12 z" fill="#ffffff" stroke="{BLUE}" stroke-width="1.2"/></marker>
    <marker id="dot" viewBox="0 0 8 8" refX="4" refY="4" markerWidth="8" markerHeight="8">
      <circle cx="4" cy="4" r="3" fill="#ffffff" stroke="{BLUE}" stroke-width="1.2"/></marker>
  </defs>'''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="{bg}"/>{defs}{body}</svg>')


def box(x, y, w, h, lines, fill=BLUE_L, stroke=BLUE, rx=8, size=13, lh=19, bold=False,
        color=DARK, dash=None):
    if isinstance(lines, str):
        lines = [lines]
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
           f'stroke="{stroke}" stroke-width="1.4"{d}/>']
    total = len(lines)
    start = y + h / 2 - (total - 1) * lh / 2 + size * 0.36
    for i, ln in enumerate(lines):
        if isinstance(ln, tuple):
            s, opts = ln
            out.append(_t(x + w / 2, start + i * lh, s, size=opts.get("size", size),
                          fill=opts.get("fill", color), bold=opts.get("bold", bold),
                          italic=opts.get("italic", False)))
        else:
            out.append(_t(x + w / 2, start + i * lh, ln, size=size, fill=color, bold=bold))
    return "".join(out)


def rect(x, y, w, h, fill="none", stroke=LINE, rx=0, sw=1.4, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"{d}/>')


def title(x, y, s, size=15):
    return _t(x, y, s, size=size, fill=DARK, bold=True)


def _path(points, marker="ah", color=BLUE, dash=None, sw=1.6):
    d = " ".join(f"{x},{y}" for x, y in points)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    m = f' marker-end="url(#{marker})"' if marker else ""
    return (f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{sw}"'
            f'{da}{m} stroke-linejoin="round"/>')


def arrow(points, label="", color=BLUE, marker="ah", dash=None, sw=1.6,
          lx=None, ly=None, size=11.5, anchor="middle", lbg="#ffffff"):
    out = _path(points, marker, color, dash, sw)
    if label:
        if lx is None or ly is None:
            (x1, y1), (x2, y2) = points[0], points[-1]
            lx = (x1 + x2) / 2 if lx is None else lx
            ly = (y1 + y2) / 2 - 6 if ly is None else ly
        w = len(str(label)) * size * 0.95 + 8
        out += (f'<rect x="{lx - w / 2}" y="{ly - size + 1}" width="{w}" height="{size + 6}" '
                f'fill="{lbg}" opacity="0.92" rx="3"/>')
        out += _t(lx, ly + 2, label, size=size, fill=GREY, anchor=anchor)
    return out


def line(points, color=LINE, sw=1.2, dash=None):
    return _path(points, marker=None, color=color, dash=dash, sw=sw)


def circle_proc(cx, cy, r, num, name, sub=""):
    out = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{BLUE_L}" stroke="{BLUE}" stroke-width="1.6"/>']
    out.append(_t(cx, cy - (6 if sub else 0), f"{num} {name}", size=12.5, bold=True))
    if sub:
        out.append(_t(cx, cy + 14, sub, size=11, fill=GREY))
    return "".join(out)


def store(x, y, w, h, code, name, fill=GREY_L):
    """数据存储：左侧编号格 + 开口矩形。"""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{GREY}" stroke-width="1.4"/>',
           f'<line x1="{x + 42}" y1="{y}" x2="{x + 42}" y2="{y + h}" stroke="{GREY}" stroke-width="1.2"/>',
           _t(x + 21, y + h / 2 + 4, code, size=12, bold=True, fill=DARK),
           _t(x + 42 + (w - 42) / 2, y + h / 2 + 4, name, size=12, fill=DARK)]
    return "".join(out)


def entity(x, y, w, h, *lines, fill="#ffffff"):
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{DARK}" stroke-width="1.8"/>']
    out.append(_t(x + w / 2, y + 22, lines[0], size=13, bold=True))
    for i, ln in enumerate(lines[1:], 1):
        out.append(_t(x + w / 2, y + 22 + i * 17, ln, size=10.5, fill=GREY))
    return "".join(out)


def actor(cx, cy, label, color=DARK):
    out = [f'<circle cx="{cx}" cy="{cy - 26}" r="9" fill="none" stroke="{color}" stroke-width="1.8"/>',
           f'<line x1="{cx}" y1="{cy - 17}" x2="{cx}" y2="{cy + 8}" stroke="{color}" stroke-width="1.8"/>',
           f'<line x1="{cx - 13}" y1="{cy - 7}" x2="{cx + 13}" y2="{cy - 7}" stroke="{color}" stroke-width="1.8"/>',
           f'<line x1="{cx}" y1="{cy + 8}" x2="{cx - 11}" y2="{cy + 26}" stroke="{color}" stroke-width="1.8"/>',
           f'<line x1="{cx}" y1="{cy + 8}" x2="{cx + 11}" y2="{cy + 26}" stroke="{color}" stroke-width="1.8"/>',
           _t(cx, cy + 44, label, size=12.5, bold=True)]
    return "".join(out)


def usecase(cx, cy, rx, ry, label):
    out = [f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{GREEN_L}" stroke="{GREEN}" stroke-width="1.4"/>']
    if isinstance(label, str):
        label = [label]
    start = cy - (len(label) - 1) * 8
    for i, ln in enumerate(label):
        out.append(_t(cx, start + i * 16 + 4, ln, size=11.5))
    return "".join(out)


def diamond(cx, cy, w, h, label, fill=ORANGE_L, stroke=ORANGE):
    pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    out = [f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>']
    if isinstance(label, str):
        label = [label]
    start = cy - (len(label) - 1) * 8
    for i, ln in enumerate(label):
        out.append(_t(cx, start + i * 15 + 4, ln, size=11.5, fill=DARK))
    return "".join(out)


def state_r(x, y, w, h, lines, fill=BLUE_L, stroke=BLUE, rx=18):
    return box(x, y, w, h, lines, fill=fill, stroke=stroke, rx=rx, size=12)


def cls_box(x, y, w, name, attrs, methods, stereo="", fill="#ffffff", head=BLUE_L):
    """UML 类框：名称 / 属性 / 方法。"""
    hh = 34 if not stereo else 48
    ah = 16 * len(attrs) + 12
    mh = 16 * len(methods) + 12
    h = hh + ah + mh
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{DARK}" stroke-width="1.6"/>',
           f'<rect x="{x}" y="{y}" width="{w}" height="{hh}" fill="{head}" stroke="{DARK}" stroke-width="1.6"/>']
    ty = y + 21
    if stereo:
        out.append(_t(x + w / 2, y + 17, stereo, size=10.5, fill=GREY, italic=True))
        ty = y + 35
    out.append(_t(x + w / 2, ty, name, size=13, bold=True))
    out.append(f'<line x1="{x}" y1="{y + hh}" x2="{x + w}" y2="{y + hh}" stroke="{DARK}" stroke-width="1.2"/>')
    for i, a in enumerate(attrs):
        out.append(_t(x + 8, y + hh + 18 + i * 16, a, size=10.5, fill=DARK, anchor="start"))
    yb = y + hh + ah
    out.append(f'<line x1="{x}" y1="{yb}" x2="{x + w}" y2="{yb}" stroke="{DARK}" stroke-width="1.2"/>')
    for i, m in enumerate(methods):
        out.append(_t(x + 8, yb + 18 + i * 16, m, size=10.5, fill="#334c66", anchor="start"))
    return "".join(out), h


def frame(x, y, w, h, label, dash="6 4"):
    out = [rect(x, y, w, h, "none", GREY, 0, 1.3, dash)]
    out.append(f'<rect x="{x}" y="{y}" width="{max(90, len(label) * 11 + 16)}" height="22" fill="{GREY_L}" stroke="{GREY}" stroke-width="1"/>')
    out.append(_t(x + 8, y + 16, label, size=11.5, fill=DARK, anchor="start", bold=True))
    return "".join(out)


def legend(x, y, items):
    out = [rect(x, y, 250, 20 * len(items) + 16, "#ffffff", LINE, 6, 1.1)]
    for i, (kind, label) in enumerate(items):
        cy = y + 24 + i * 20
        if kind == "proc":
            out.append(f'<circle cx="{x + 18}" cy="{cy - 4}" r="7" fill="{BLUE_L}" stroke="{BLUE}" stroke-width="1.3"/>')
        elif kind == "store":
            out.append(f'<rect x="{x + 10}" y="{cy - 10}" width="17" height="12" fill="{GREY_L}" stroke="{GREY}" stroke-width="1.2"/>')
        elif kind == "entity":
            out.append(f'<rect x="{x + 10}" y="{cy - 10}" width="17" height="12" fill="#fff" stroke="{DARK}" stroke-width="1.4"/>')
        elif kind == "agent":
            out.append(f'<rect x="{x + 10}" y="{cy - 10}" width="17" height="12" fill="{GREEN_L}" stroke="{GREEN}" stroke-width="1.3" rx="7"/>')
        out.append(_t(x + 34, cy - 1, label, size=11, fill=GREY, anchor="start"))
    return "".join(out)
