"""Self-contained interactive SVG graph export (no CDN, no PyVis required)."""

from __future__ import annotations

import html
import math
from typing import Any, Dict, List

TYPE_COLORS = {
    "paper": "#2f7d5b",
    "method": "#d9792f",
    "dataset": "#3f6fb5",
    "metric": "#8e5bb7",
    "task": "#2b8a8a",
    "concept": "#b8860b",
}
WIDTH = 1080
HEIGHT = 720


def _escape(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _layout(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> Dict[str, tuple]:
    if not nodes:
        return {}
    n = len(nodes)
    pos: Dict[str, List[float]] = {}
    types = sorted({node.get("type", "concept") for node in nodes})
    type_index = {t: i for i, t in enumerate(types)}
    for i, node in enumerate(nodes):
        t = node.get("type", "concept")
        angle = 2 * math.pi * i / max(1, n)
        radius = 180 + 55 * type_index.get(t, 0)
        pos[node["id"]] = [
            WIDTH / 2 + radius * math.cos(angle) + (i % 5) * 2,
            HEIGHT / 2 + radius * math.sin(angle) + (i % 7) * 2,
        ]

    degrees = {node["id"]: 0 for node in nodes}
    for e in edges:
        degrees[e["source"]] = degrees.get(e["source"], 0) + 1
        degrees[e["target"]] = degrees.get(e["target"], 0) + 1

    for _ in range(160):
        forces = {node["id"]: [0.0, 0.0] for node in nodes}
        for i, a in enumerate(nodes):
            for b in nodes[i + 1:]:
                dx = pos[a["id"]][0] - pos[b["id"]][0]
                dy = pos[a["id"]][1] - pos[b["id"]][1]
                dist2 = max(25.0, dx * dx + dy * dy)
                force = 2600 / dist2
                dist = math.sqrt(dist2)
                fx, fy = force * dx / dist, force * dy / dist
                forces[a["id"]][0] += fx
                forces[a["id"]][1] += fy
                forces[b["id"]][0] -= fx
                forces[b["id"]][1] -= fy
        for e in edges:
            if e["source"] not in pos or e["target"] not in pos:
                continue
            dx = pos[e["target"]][0] - pos[e["source"]][0]
            dy = pos[e["target"]][1] - pos[e["source"]][1]
            dist = max(1.0, math.hypot(dx, dy))
            desired = 110
            force = (dist - desired) * 0.012
            fx, fy = force * dx / dist, force * dy / dist
            forces[e["source"]][0] += fx
            forces[e["source"]][1] += fy
            forces[e["target"]][0] -= fx
            forces[e["target"]][1] -= fy
        for node in nodes:
            nid = node["id"]
            forces[nid][0] += (WIDTH / 2 - pos[nid][0]) * 0.006
            forces[nid][1] += (HEIGHT / 2 - pos[nid][1]) * 0.006
            pos[nid][0] = max(80, min(WIDTH - 80, pos[nid][0] + max(-8, min(8, forces[nid][0]))))
            pos[nid][1] = max(60, min(HEIGHT - 60, pos[nid][1] + max(-8, min(8, forces[nid][1]))))

    return {k: (round(v[0], 1), round(v[1], 1)) for k, v in pos.items()}


def export_html(graph: Dict[str, Any], out_path: str, title: str = "PaperMind 科研知识图谱") -> str:
    nodes = graph.get("nodes", [])
    edges = graph.get("edges", [])
    pos = _layout(nodes, edges)

    edge_svg = []
    for e in edges:
        if e["source"] not in pos or e["target"] not in pos:
            continue
        x1, y1 = pos[e["source"]]
        x2, y2 = pos[e["target"]]
        type_label = _escape(e.get("type", "关联"))
        papers = "、".join(e.get("papers", []))
        edge_svg.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="#c9d6ce" stroke-width="1.6">'
            f'<title>{type_label}｜涉及论文：{_escape(papers)}</title></line>'
        )

    node_svg = []
    for node in nodes:
        nid = node["id"]
        if nid not in pos:
            continue
        x, y = pos[nid]
        color = TYPE_COLORS.get(node.get("type", "concept"), "#777777")
        label = _escape(node.get("label", nid))
        node_type = _escape(node.get("type", "concept"))
        papers = "、".join(node.get("papers", []))
        extra = _escape(node.get("year") or node.get("abstract") or "")
        radius = 16 + min(14, len(node.get("papers", [])) * 3)
        node_svg.append(
            f'<g class="node" data-label="{label}" data-type="{node_type}" '
            f'data-papers="{_escape(papers)}" data-extra="{extra}" '
            f'transform="translate({x},{y})" style="cursor:pointer">'
            f'<circle r="{radius}" fill="{color}" stroke="#fff" stroke-width="2.5"/>'
            f'<text y="{radius + 16}" text-anchor="middle" font-size="12" fill="#26332b">{label[:18]}</text>'
            f'</g>'
        )

    legend = "".join(
        f'<span><i style="background:{color}"></i>{_escape(t)}</span>'
        for t, color in TYPE_COLORS.items()
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{_escape(title)}</title>
<style>
body{{margin:0;font-family:"Microsoft YaHei",sans-serif;background:#f7f9f6;color:#1d2a22}}
header{{padding:18px 28px;border-bottom:1px solid #dce5dc;background:#fff}}
h1{{margin:0;font-size:21px;color:#2f7d5b}}
.legend{{display:flex;gap:16px;flex-wrap:wrap;margin-top:8px;font-size:12px;color:#66756c}}
.legend i{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}}
svg{{width:100%;height:calc(100vh - 92px);display:block}}
.node:hover circle{{stroke:#111;stroke-width:3}}
#tip{{position:fixed;display:none;max-width:320px;padding:10px 12px;background:#fff;border:1px solid #dce5dc;border-radius:10px;box-shadow:0 10px 28px rgba(0,0,0,.12);font-size:12px;line-height:1.6;pointer-events:none;z-index:9}}
</style>
</head>
<body>
<header>
  <h1>{_escape(title)}</h1>
  <div class="legend">{legend}</div>
</header>
<svg viewBox="0 0 {WIDTH} {HEIGHT}">
  {''.join(edge_svg)}
  {''.join(node_svg)}
</svg>
<div id="tip"></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('.node').forEach(n=>{{
  n.addEventListener('mousemove',e=>{{
    tip.style.display='block';
    tip.style.left=(e.clientX+14)+'px';
    tip.style.top=(e.clientY+14)+'px';
    tip.innerHTML='<b>'+n.dataset.label+'</b><br>类型：'+n.dataset.type+'<br>涉及论文：'+n.dataset.papers+(n.dataset.extra?'<br>'+n.dataset.extra.slice(0,120):'');
  }});
  n.addEventListener('mouseleave',()=>tip.style.display='none');
}});
</script>
</body>
</html>"""

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_doc)
    return out_path
