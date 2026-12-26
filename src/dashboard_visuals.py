"""Visualisations interactives du dashboard VigieSAN."""
from collections import Counter
from datetime import datetime

import plotly.graph_objects as go
import streamlit as st

BURGUNDY = "#4A1025"
BURGUNDY_LIGHT = "#70283F"
SAGE = "#788B70"
SAGE_DARK = "#63785C"
CREAM = "#F7F4ED"
MUTED = "#85877D"
GRID = "#E7DFD2"


def _layout(fig, height=330):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=BURGUNDY),
        margin=dict(l=18, r=18, t=48, b=18),
        title=dict(font=dict(size=16, color=BURGUNDY), x=0.02),
        legend=dict(orientation="h", yanchor="bottom", y=1.02,
                    xanchor="right", x=1),
        hoverlabel=dict(bgcolor="#FFFEFA", font_color=BURGUNDY),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False)
    return fig


def render_overview_charts(history):
    """Affiche des graphiques basés sur l'historique réellement retourné par MCP."""
    rows = history or []
    left, right = st.columns(2)

    with left:
        st.markdown("#### Activité des interventions")
        if rows:
            counts = Counter(str(x.get("date", "Date inconnue")) for x in rows)
            dates = sorted(counts)
            values = [counts[d] for d in dates]
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=dates, y=values, mode="lines+markers",
                line=dict(color=BURGUNDY, width=3, shape="spline"),
                marker=dict(size=10, color=SAGE, line=dict(width=2, color="#FFFEFA")),
                fill="tozeroy", fillcolor="rgba(120,139,112,0.14)",
                name="Interventions",
                hovertemplate="%{x}<br>%{y} intervention(s)<extra></extra>",
            ))
            fig.update_layout(title="Interventions par date")
            fig.update_yaxes(title="Nombre", rangemode="tozero", dtick=1)
            st.plotly_chart(_layout(fig), width="stretch",
                            config={"displayModeBar": False, "responsive": True})
        else:
            st.info("Aucune donnée d'historique disponible.")

    with right:
        st.markdown("#### Interventions par équipement")
        if rows:
            assets = Counter(str(x.get("asset") or "Non précisé") for x in rows)
            names = list(assets.keys())
            vals = list(assets.values())
            fig = go.Figure(go.Bar(
                x=vals, y=names, orientation="h",
                marker=dict(color=[SAGE, BURGUNDY_LIGHT, SAGE_DARK, BURGUNDY][:len(names)],
                            line=dict(color="#FFFEFA", width=1)),
                text=vals, textposition="outside",
                hovertemplate="%{y}<br>%{x} intervention(s)<extra></extra>",
            ))
            fig.update_layout(title="Répartition par équipement")
            fig.update_xaxes(title="Nombre", rangemode="tozero", dtick=1)
            fig.update_yaxes(title="")
            st.plotly_chart(_layout(fig), width="stretch",
                            config={"displayModeBar": False, "responsive": True})
        else:
            st.info("Aucune donnée d'équipement disponible.")


def render_ticket_charts(tickets):
    """Les statuts affich?s proviennent directement des tickets MCP."""
    language = st.session_state.get("response_language", "Automatique")

    labels = {
        "status_heading": "Statut des tickets",
        "status_title": "R?partition des statuts",
        "all_open": "Tous les tickets retourn?s sont ouverts. Le syst?me ne g?re pas encore la cl?ture.",
        "no_mcp": "Aucun ticket retourn? par MCP.",
        "asset_heading": "Tickets par ?quipement",
        "asset_title": "Volume de tickets par ?quipement",
        "ticket_axis": "Tickets",
        "ticket_hover": "%{y} ticket(s)",
        "no_tickets": "Aucun ticket disponible.",
        "unspecified": "Non pr?cis?",
        "not_reported": "non renseign?",
    }

    if language == "English":
        labels.update({
            "status_heading": "Ticket status",
            "status_title": "Ticket status distribution",
            "all_open": "All returned tickets are open. The system does not yet support ticket closure.",
            "no_mcp": "No tickets returned by MCP.",
            "asset_heading": "Tickets by equipment",
            "asset_title": "Ticket volume by equipment",
            "ticket_axis": "Tickets",
            "ticket_hover": "%{y} ticket(s)",
            "no_tickets": "No tickets available.",
            "unspecified": "Not specified",
            "not_reported": "not reported",
        })

    elif language == "\u0627\u0644\u0639\u0631\u0628\u064a\u0629":
        labels.update({
            "status_heading": "\u062d\u0627\u0644\u0629 \u0627\u0644\u062a\u0630\u0627\u0643\u0631",
            "status_title": "\u062a\u0648\u0632\u064a\u0639 \u062d\u0627\u0644\u0627\u062a \u0627\u0644\u062a\u0630\u0627\u0643\u0631",
            "all_open": "\u062c\u0645\u064a\u0639 \u0627\u0644\u062a\u0630\u0627\u0643\u0631 \u0627\u0644\u0645\u0631\u062c\u0639\u0629 \u0645\u0641\u062a\u0648\u062d\u0629. \u0627\u0644\u0646\u0638\u0627\u0645 \u0644\u0627 \u064a\u062f\u0639\u0645 \u0625\u063a\u0644\u0627\u0642 \u0627\u0644\u062a\u0630\u0627\u0643\u0631 \u062d\u0627\u0644\u064a\u0627\u064b.",
            "no_mcp": "\u0644\u0645 \u064a\u064f\u0631\u062c\u0639 MCP \u0623\u064a \u062a\u0630\u0627\u0643\u0631.",
            "asset_heading": "\u0627\u0644\u062a\u0630\u0627\u0643\u0631 \u062d\u0633\u0628 \u0627\u0644\u0645\u0639\u062f\u0627\u062a",
            "asset_title": "\u062d\u062c\u0645 \u0627\u0644\u062a\u0630\u0627\u0643\u0631 \u062d\u0633\u0628 \u0627\u0644\u0645\u0639\u062f\u0627\u062a",
            "ticket_axis": "\u0627\u0644\u062a\u0630\u0627\u0643\u0631",
            "ticket_hover": "%{y} \u062a\u0630\u0643\u0631\u0629",
            "no_tickets": "\u0644\u0627 \u062a\u0648\u062c\u062f \u062a\u0630\u0627\u0643\u0631 \u0645\u062a\u0627\u062d\u0629.",
            "unspecified": "\u063a\u064a\u0631 \u0645\u062d\u062f\u062f",
            "not_reported": "\u063a\u064a\u0631 \u0645\u0630\u0643\u0648\u0631",
        })

    rows = tickets or []
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("#### " + labels["status_heading"])
        if rows:
            counts = Counter(str(t.get("status") or labels["not_reported"]) for t in rows)
            fig = go.Figure(go.Pie(
                labels=list(counts.keys()),
                values=list(counts.values()),
                hole=0.68,
                sort=False,
                marker=dict(colors=[SAGE, BURGUNDY, "#C8B9A8", BURGUNDY_LIGHT]),
                textinfo="label+value",
                hovertemplate="%{label}: %{value}<extra></extra>",
            ))
            fig.update_layout(title=labels["status_title"], showlegend=True)
            st.plotly_chart(
                _layout(fig),
                width="stretch",
                config={"displayModeBar": False, "responsive": True}
            )
            if len(counts) == 1 and "ouvert" in counts:
                st.caption(labels["all_open"])
        else:
            st.info(labels["no_mcp"])

    with c2:
        st.markdown("#### " + labels["asset_heading"])
        if rows:
            assets = Counter(str(t.get("asset") or labels["unspecified"]) for t in rows)
            fig = go.Figure(go.Bar(
                x=list(assets.keys()),
                y=list(assets.values()),
                marker=dict(color=SAGE, line=dict(color="#FFFEFA", width=1)),
                text=list(assets.values()),
                textposition="outside",
                hovertemplate="%{x}<br>" + labels["ticket_hover"] + "<extra></extra>",
            ))
            fig.update_layout(title=labels["asset_title"])
            fig.update_yaxes(title=labels["ticket_axis"], rangemode="tozero", dtick=1)
            st.plotly_chart(
                _layout(fig),
                width="stretch",
                config={"displayModeBar": False, "responsive": True}
            )
        else:
            st.info(labels["no_tickets"])
def _architecture_figure(title, nodes, edges, height=390):
    """Diagramme vectoriel Plotly : interactif au survol et redimensionnable."""
    xs = [n[1] for n in nodes]
    ys = [n[2] for n in nodes]
    labels = [n[0] for n in nodes]
    descriptions = [n[3] for n in nodes]
    colors = [n[4] for n in nodes]

    fig = go.Figure()
    for source, target, label in edges:
        x0, y0 = nodes[source][1], nodes[source][2]
        x1, y1 = nodes[target][1], nodes[target][2]
        fig.add_annotation(
            x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y",
            axref="x", ayref="y", text=label, showarrow=True,
            arrowhead=3, arrowsize=1.1, arrowwidth=2,
            arrowcolor=BURGUNDY_LIGHT, font=dict(size=10, color=BURGUNDY),
            bgcolor="#FFFEFA", bordercolor=GRID, borderpad=3,
        )

    fig.add_trace(go.Scatter(
        x=xs, y=ys, mode="markers+text",
        text=labels, textposition="middle center",
        textfont=dict(size=11, color="#FFFEFA", family="Inter, sans-serif"),
        marker=dict(size=72, color=colors, line=dict(color="#FFFEFA", width=3),
                    symbol="circle"),
        customdata=descriptions,
        hovertemplate="<b>%{text}</b><br>%{customdata}<extra></extra>",
    ))
    fig.update_layout(
        title=title, showlegend=False, xaxis=dict(visible=False, range=[-0.2, 3.2]),
        yaxis=dict(visible=False, range=[-0.65, 1.65], scaleanchor="x",
                   scaleratio=0.65),
    )
    return _layout(fig, height)


def render_architecture_diagrams():
    st.markdown("### Architecture de VigieSAN")
    st.caption("Diagrammes interactifs : survolez les composants pour afficher leur rôle.")

    agents = [
        ("Question", 0, 1, "Question du technicien", BURGUNDY),
        ("Agent 1", 1, 1, "Qwen : orchestration, recherche RAG, MCP et réponse sourcée", BURGUNDY_LIGHT),
        ("Agent 2", 2, 1, "Gemma : analyse complémentaire à partir des preuves", SAGE_DARK),
        ("Réponse", 3, 1, "Réponse documentaire, citations et incertitudes", BURGUNDY),
        ("Agent 3", 1, 0, "Qwen2.5-VL : analyse facultative d'une photo avant le graphe", SAGE),
    ]
    f1 = _architecture_figure(
        "Les trois agents IA",
        agents,
        [(0, 1, "texte"), (1, 2, "preuves"), (2, 3, "validation"),
         (4, 1, "photo facultative")],
        390,
    )
    st.plotly_chart(f1, width="stretch",
                    config={"displayModeBar": False, "responsive": True})

    rag = [
        ("Manuels", 0, 1, "PDF, fiches et schémas de maintenance", BURGUNDY),
        ("Extraction", 1, 1, "Texte, tableaux et images extraits des documents", BURGUNDY_LIGHT),
        ("Embeddings", 2, 1, "Représentations vectorielles des contenus", SAGE_DARK),
        ("Qdrant", 3, 1, "Stockage et recherche des vecteurs documentaires", BURGUNDY),
        ("Reranking", 2, 0, "Classement des passages les plus pertinents", SAGE),
        ("Citations", 3, 0, "Références documentaires retournées à l'assistant", BURGUNDY_LIGHT),
    ]
    f2 = _architecture_figure(
        "Pipeline RAG documentaire",
        rag,
        [(0, 1, "documents"), (1, 2, "contenus"), (2, 3, "vecteurs"),
         (3, 4, "résultats"), (4, 5, "sources")],
        390,
    )
    st.plotly_chart(f2, width="stretch",
                    config={"displayModeBar": False, "responsive": True})

    mcp = [
        ("Agent 1", 0, 1, "Demande une consultation ou prépare une proposition", BURGUNDY),
        ("MCP", 1, 1, "Interface normalisée vers les outils de maintenance", BURGUNDY_LIGHT),
        ("Historique", 2, 1, "Lecture seule de l'historique", SAGE_DARK),
        ("Tickets", 2, 0, "Lecture des tickets ouverts", SAGE),
        ("Humain", 1, 0, "Vérifie et approuve explicitement le contenu", BURGUNDY),
        ("Création", 3, 0.5, "Création uniquement avec jeton d'approbation valide", BURGUNDY_LIGHT),
    ]
    f3 = _architecture_figure(
        "Communication MCP et approbation humaine",
        mcp,
        [(0, 1, "outil"), (1, 2, "lecture"), (1, 3, "lecture"),
         (0, 4, "brouillon"), (4, 5, "approbation")],
        390,
    )
    st.plotly_chart(f3, width="stretch",
                    config={"displayModeBar": False, "responsive": True})


def render_motion_banner():
    """Animation r\u00e9seau d\u00e9corative, isol\u00e9e dans un iframe local."""
    import base64

    document = """<!doctype html>
<html><head><meta charset="utf-8"><style>
html,body{margin:0;background:transparent}.vs-motion-wrap{height:120px;width:100%;overflow:hidden;border-radius:16px;background:linear-gradient(110deg,#4A1025,#70283F)}#vs-network{width:100%;height:120px;display:block}
</style></head><body><div class="vs-motion-wrap"><canvas id="vs-network" aria-label="Animation d\u00e9corative du r\u00e9seau VigieSAN"></canvas></div>
<script>
(() => {
  const canvas = document.getElementById("vs-network");
  const ctx = canvas.getContext("2d");
  let w = 0, h = 0, pts = [];
  const resize = () => {
    const r = canvas.getBoundingClientRect();
    const d = Math.min(window.devicePixelRatio || 1, 2);
    w = r.width; h = r.height; canvas.width = w*d; canvas.height = h*d;
    ctx.setTransform(d,0,0,d,0,0);
    pts = Array.from({length:22}, () => ({
      x:Math.random()*w, y:Math.random()*h,
      vx:(Math.random()-.5)*.22, vy:(Math.random()-.5)*.18
    }));
  };
  let lastFrame = 0;
  let running = !document.hidden;
  const draw = (now) => {
    if (!running) return;
    if (now - lastFrame < 1000/30) { requestAnimationFrame(draw); return; }
    lastFrame = now;
    ctx.clearRect(0,0,w,h);
    for (let i=0;i<pts.length;i++) {
      const p=pts[i]; p.x+=p.vx; p.y+=p.vy;
      if(p.x<0||p.x>w)p.vx*=-1; if(p.y<0||p.y>h)p.vy*=-1;
      for(let j=i+1;j<pts.length;j++){
        const q=pts[j], dx=p.x-q.x, dy=p.y-q.y, d=Math.hypot(dx,dy);
        if(d<115){ctx.strokeStyle="rgba(239,229,213,"+(1-d/115)*.25+")";
          ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.stroke();}
      }
      ctx.fillStyle="rgba(226,213,190,.72)";
      ctx.beginPath();ctx.arc(p.x,p.y,2,0,Math.PI*2);ctx.fill();
    }
    requestAnimationFrame(draw);
  };
  document.addEventListener("visibilitychange", () => {
    running = !document.hidden;
    if (running) { lastFrame = 0; requestAnimationFrame(draw); }
  });
  resize(); window.addEventListener("resize",resize); requestAnimationFrame(draw);
})();
</script></body></html>"""
    source = "data:text/html;base64," + base64.b64encode(document.encode("utf-8")).decode("ascii")
    st.iframe(source, height=120)
