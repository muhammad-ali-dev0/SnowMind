import streamlit as st
import requests
import json


def render(api_url: str):
    st.markdown("""
    <div class='snow-hero'>
      <h1 style='font-size:1.8rem;'>📊 Data Lineage Graph</h1>
      <p>Interactive DAG showing data flow from RAW sources through STAGING to MARTS.
         Hover nodes for details, edges show transformation logic.</p>
    </div>
    """, unsafe_allow_html=True)

    try:
        r = requests.get(f"{api_url}/pipeline/lineage", timeout=5)
        lineage = r.json()
    except Exception:
        lineage = {
            "nodes": [
                {"id": "raw_orders", "label": "RAW.ORDERS", "type": "source", "schema": "RAW"},
                {"id": "raw_customers", "label": "RAW.CUSTOMERS", "type": "source", "schema": "RAW"},
                {"id": "raw_events", "label": "RAW.EVENTS", "type": "source", "schema": "RAW"},
                {"id": "stg_orders", "label": "STG_ORDERS", "type": "model", "schema": "STAGING"},
                {"id": "stg_customers", "label": "STG_CUSTOMERS", "type": "model", "schema": "STAGING"},
                {"id": "fct_orders", "label": "FCT_ORDERS", "type": "model", "schema": "MARTS"},
                {"id": "dim_customers", "label": "DIM_CUSTOMERS", "type": "model", "schema": "MARTS"},
                {"id": "agg_daily", "label": "AGG_DAILY_REVENUE", "type": "model", "schema": "MARTS"},
            ],
            "edges": [
                {"source": "raw_orders", "target": "stg_orders", "transformation": "dedupe + cast"},
                {"source": "raw_customers", "target": "stg_customers", "transformation": "PII hash"},
                {"source": "stg_orders", "target": "fct_orders", "transformation": "surrogate keys"},
                {"source": "stg_customers", "target": "dim_customers", "transformation": "SCD Type 2"},
                {"source": "fct_orders", "target": "agg_daily", "transformation": "GROUP BY date/segment"},
                {"source": "dim_customers", "target": "agg_daily", "transformation": "JOIN on customer_key"},
            ],
        }

    # Build the D3-based lineage visualization as HTML
    lineage_json = json.dumps(lineage)

    html = f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ background: #0A0E1A; font-family: 'DM Mono', monospace; color: #e2e8f0; overflow: hidden; }}

    #canvas {{ width: 100%; height: 500px; position: relative; }}
    svg {{ width: 100%; height: 100%; }}

    .node-group {{ cursor: pointer; }}
    .node-rect {{
      rx: 8; ry: 8;
      stroke-width: 1.5;
      transition: all 0.2s;
    }}
    .node-rect:hover {{ stroke-width: 2.5; }}
    .node-label {{
      fill: #e2e8f0;
      font-size: 11px;
      font-family: 'DM Mono', monospace;
      font-weight: 500;
      pointer-events: none;
    }}
    .node-sublabel {{
      fill: #64748b;
      font-size: 9px;
      font-family: 'DM Mono', monospace;
      pointer-events: none;
    }}
    .edge-line {{
      stroke-width: 1.5;
      fill: none;
      marker-end: url(#arrow);
    }}
    .edge-label {{
      fill: #4B5563;
      font-size: 9px;
      font-family: 'DM Mono', monospace;
    }}

    #tooltip {{
      position: absolute;
      background: #111827;
      border: 1px solid #1E2D40;
      border-radius: 8px;
      padding: 0.75rem;
      font-size: 0.75rem;
      pointer-events: none;
      opacity: 0;
      transition: opacity 0.2s;
      max-width: 220px;
      z-index: 100;
    }}
    .schema-tag {{
      display: inline-block;
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 9px;
      font-weight: 600;
      margin-top: 4px;
      text-transform: uppercase;
    }}
    .legend {{
      position: absolute;
      bottom: 16px;
      right: 16px;
      background: rgba(17,24,39,0.9);
      border: 1px solid #1E2D40;
      border-radius: 8px;
      padding: 10px 14px;
      font-size: 10px;
    }}
    .legend-item {{ display: flex; align-items: center; gap: 8px; margin: 4px 0; }}
    .legend-dot {{ width: 10px; height: 10px; border-radius: 2px; flex-shrink: 0; }}
  </style>
</head>
<body>
<div id="canvas">
  <svg id="graph"></svg>
  <div id="tooltip"></div>
  <div class="legend">
    <div style="font-weight:700; color:#94a3b8; margin-bottom:6px; font-size:10px; text-transform:uppercase; letter-spacing:.05em;">Layers</div>
    <div class="legend-item"><div class="legend-dot" style="background:#1E3A5F; border:1px solid #60a5fa;"></div><span style="color:#60a5fa;">RAW</span></div>
    <div class="legend-item"><div class="legend-dot" style="background:#1E4030; border:1px solid #34d399;"></div><span style="color:#34d399;">STAGING</span></div>
    <div class="legend-item"><div class="legend-dot" style="background:#3A1E5F; border:1px solid #a78bfa;"></div><span style="color:#a78bfa;">MARTS</span></div>
  </div>
</div>

<script>
const data = {lineage_json};

const schema_config = {{
  RAW:     {{ fill: '#0D1B2A', stroke: '#60a5fa', tag_bg: '#1E3A5F', tag_color: '#60a5fa' }},
  STAGING: {{ fill: '#0D2A1A', stroke: '#34d399', tag_bg: '#1E4030', tag_color: '#34d399' }},
  MARTS:   {{ fill: '#1A0D2E', stroke: '#a78bfa', tag_bg: '#3A1E5F', tag_color: '#a78bfa' }},
}};

// Layout: 3 columns (RAW | STAGING | MARTS)
const layout = {{
  raw_orders:    {{ x: 80,  y: 80  }},
  raw_customers: {{ x: 80,  y: 200 }},
  raw_events:    {{ x: 80,  y: 320 }},
  stg_orders:    {{ x: 320, y: 80  }},
  stg_customers: {{ x: 320, y: 200 }},
  fct_orders:    {{ x: 560, y: 80  }},
  dim_customers: {{ x: 560, y: 200 }},
  agg_daily:     {{ x: 560, y: 340 }},
}};

const NODE_W = 170;
const NODE_H = 44;

const svg = document.getElementById('graph');
const tooltip = document.getElementById('tooltip');
const W = svg.parentElement.clientWidth;
const H = 500;

// Scale layout to container
const maxX = Math.max(...Object.values(layout).map(p => p.x)) + NODE_W + 40;
const scaleX = (W - 40) / maxX;
const positions = Object.fromEntries(
  Object.entries(layout).map(([id, pos]) => [id, {{ x: pos.x * scaleX + 20, y: pos.y + 40 }}])
);

// Arrow marker
const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
defs.innerHTML = `
  <marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
    <path d="M0,0 L0,6 L8,3 z" fill="#374151" />
  </marker>
`;
svg.appendChild(defs);

// Draw edges first (behind nodes)
data.edges.forEach(edge => {{
  const s = positions[edge.source];
  const t = positions[edge.target];
  if (!s || !t) return;

  const sx = s.x + NODE_W;
  const sy = s.y + NODE_H / 2;
  const tx = t.x;
  const ty = t.y + NODE_H / 2;
  const mx = (sx + tx) / 2;

  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('class', 'edge-line');
  path.setAttribute('d', `M${{sx}},${{sy}} C${{mx}},${{sy}} ${{mx}},${{ty}} ${{tx}},${{ty}}`);
  path.setAttribute('stroke', '#1E2D40');
  svg.appendChild(path);

  // Edge label
  const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  text.setAttribute('class', 'edge-label');
  text.setAttribute('x', mx);
  text.setAttribute('y', (sy + ty) / 2 - 4);
  text.setAttribute('text-anchor', 'middle');
  text.textContent = edge.transformation;
  svg.appendChild(text);
}});

// Draw nodes
data.nodes.forEach(node => {{
  const pos = positions[node.id];
  if (!pos) return;

  const schema = (node.schema || 'RAW').toUpperCase();
  const cfg = schema_config[schema] || schema_config.RAW;

  const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
  g.setAttribute('class', 'node-group');

  const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  rect.setAttribute('class', 'node-rect');
  rect.setAttribute('x', pos.x);
  rect.setAttribute('y', pos.y);
  rect.setAttribute('width', NODE_W);
  rect.setAttribute('height', NODE_H);
  rect.setAttribute('fill', cfg.fill);
  rect.setAttribute('stroke', cfg.stroke);
  rect.setAttribute('rx', 8);
  g.appendChild(rect);

  const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  label.setAttribute('class', 'node-label');
  label.setAttribute('x', pos.x + 10);
  label.setAttribute('y', pos.y + 17);
  label.setAttribute('fill', '#e2e8f0');
  label.textContent = node.label;
  g.appendChild(label);

  const sublabel = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  sublabel.setAttribute('class', 'node-sublabel');
  sublabel.setAttribute('x', pos.x + 10);
  sublabel.setAttribute('y', pos.y + 32);
  sublabel.setAttribute('fill', cfg.tag_color);
  sublabel.textContent = schema;
  g.appendChild(sublabel);

  // Hover events
  g.addEventListener('mouseenter', (e) => {{
    rect.setAttribute('stroke-width', '2.5');
    tooltip.style.opacity = '1';
    tooltip.innerHTML = `
      <div style="font-weight:700; color:#e2e8f0; margin-bottom:6px;">${{node.label}}</div>
      <div style="color:#64748b;">Type: <span style="color:#94a3b8;">${{node.type}}</span></div>
      <div style="color:#64748b;">Schema: <span style="color:${{cfg.tag_color}};">${{schema}}</span></div>
      <div style="color:#64748b;">DB: <span style="color:#94a3b8;">${{node.database || 'ANALYTICS_DB'}}</span></div>
    `;
    const svgRect = svg.getBoundingClientRect();
    const parentRect = svg.parentElement.getBoundingClientRect();
    tooltip.style.left = (pos.x + NODE_W + 10) + 'px';
    tooltip.style.top = pos.y + 'px';
  }});

  g.addEventListener('mouseleave', () => {{
    rect.setAttribute('stroke-width', '1.5');
    tooltip.style.opacity = '0';
  }});

  svg.appendChild(g);
}});
</script>
</body>
</html>
"""

    st.components.v1.html(html, height=560, scrolling=False)

    # Table stats below
    st.divider()
    st.markdown("**Pipeline Summary**")
    nodes = lineage.get("nodes", [])
    edges = lineage.get("edges", [])

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Tables/Models", len(nodes))
    c2.metric("Transformation Steps", len(edges))
    c3.metric("Pipeline Depth", 3)

    st.markdown("**Transformation Details**")
    for e in edges:
        src = next((n for n in nodes if n["id"] == e["source"]), {})
        tgt = next((n for n in nodes if n["id"] == e["target"]), {})
        st.markdown(f"""
        <div style='background:#111827; border:1px solid #1E2D40; border-radius:8px;
                    padding:0.6rem 1rem; margin:0.3rem 0; display:flex; align-items:center; gap:0.75rem; font-size:0.82rem;'>
          <span style='color:#60a5fa; font-family:DM Mono,monospace;'>{src.get("label","")}</span>
          <span style='color:#374151;'>──▶</span>
          <span style='color:#a78bfa; font-family:DM Mono,monospace;'>{tgt.get("label","")}</span>
          <span style='color:#4B5563; margin-left:auto;'>{e.get("transformation","")}</span>
        </div>
        """, unsafe_allow_html=True)
