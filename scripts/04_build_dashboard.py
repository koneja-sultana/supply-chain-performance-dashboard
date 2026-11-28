"""Build dashboard/dashboard.html (Plotly, self-contained), the Tableau extract
and PNG images from the DuckDB star schema. Cancelled/held orders are excluded."""
import sys
from pathlib import Path

import duckdb
import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs


def add_mobile(html):
    """Insert the shared mobile CSS/JS (scripts/mobile_snippet.html) before the closing </body>."""
    snip = (Path(__file__).resolve().parent / "mobile_snippet.html").read_text(encoding="utf-8")
    i = html.rfind("</body>")
    return html[:i] + snip + html[i:]

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "supply_chain.duckdb"
DASH = ROOT / "dashboard"
IMG = ROOT / "images"

BLUE, ORANGE, GREY, INK, INK2 = "#257de0", "#f47230", "#cfd3d8", "#191919", "#666666"
SEQ = [[0, "#e8f1fc"], [0.25, "#9dc8f7"], [0.5, "#519ced"], [0.75, "#1b64be"], [1, "#0e3d7e"]]
FONT = dict(family="Inter, Segoe UI, Helvetica, Arial, sans-serif", color=INK, size=13)
MODES = ["Same Day", "First Class", "Second Class", "Standard Class"]

EXTRACT_SQL = """
SELECT f.order_id, f.order_item_id, d.full_date AS order_date, f.order_month,
       s.shipping_mode, g.market, g.region, g.country,
       p.department_name AS department, p.category_name AS category,
       f.discount_rate, f.quantity, f.sales, f.profit,
       f.scheduled_days, f.real_days, f.delay_days, f.is_late
FROM fact_order_items f
JOIN dim_date d ON d.date_key = f.date_key
JOIN dim_shipping s ON s.shipping_key = f.shipping_key
JOIN dim_customer_geo g ON g.geo_key = f.geo_key
JOIN dim_product p ON p.product_key = f.product_key
WHERE f.is_excluded = 0
ORDER BY f.order_item_id
"""


def style(fig, title, sub, h=420):
    fig.update_layout(
        title=dict(text=f"<b>{title}</b><br><span style='font-size:12px;color:{INK2}'>{sub}</span>", x=0.0, xanchor="left"),
        font=FONT, paper_bgcolor="white", plot_bgcolor="white", height=h,
        margin=dict(l=70, r=30, t=80, b=80), hoverlabel=dict(font_size=12))
    fig.update_xaxes(showgrid=False, linecolor="#bbb", tickfont=dict(color=INK2), title_font=dict(color=INK2))
    fig.update_yaxes(gridcolor="#eceef0", zeroline=False, tickfont=dict(color=INK2), title_font=dict(color=INK2))
    return fig


def main():
    con = duckdb.connect(str(DB), read_only=True)
    ex = con.execute(EXTRACT_SQL).df()
    ex["order_date"] = pd.to_datetime(ex["order_date"]).dt.strftime("%Y-%m-%d")
    ex["order_month"] = pd.to_datetime(ex["order_month"]).dt.strftime("%Y-%m-01")
    DASH.mkdir(exist_ok=True)
    IMG.mkdir(exist_ok=True)
    ex.to_csv(DASH / "tableau_extract.csv", index=False)
    print(f"tableau_extract.csv: {len(ex)} rows, {(DASH/'tableau_extract.csv').stat().st_size/1e6:.1f} MB")

    k = dict(orders=ex.order_id.nunique(), sales=ex.sales.sum(), profit=ex.profit.sum(),
             ontime=100 * (1 - ex.is_late.mean()), delay=ex.delay_days.mean())
    k["margin"] = 100 * k["profit"] / k["sales"]

    # 1. delay heatmap mode x region
    h = ex.groupby(["shipping_mode", "region"]).agg(delay=("delay_days", "mean"), n=("order_id", "size")).reset_index()
    order = (ex.groupby("region").delay_days.mean().sort_values(ascending=False).index.tolist())
    z = h.pivot(index="shipping_mode", columns="region", values="delay").loc[MODES, order]
    n = h.pivot(index="shipping_mode", columns="region", values="n").loc[MODES, order]
    fig_heat = go.Figure(go.Heatmap(
        z=z.values, x=order, y=MODES, colorscale=SEQ, xgap=2, ygap=2,
        text=[[f"{v + 0.0:.1f}".replace("-0.0", "0.0") for v in r] for r in z.values], texttemplate="%{text}", textfont=dict(size=10),
        customdata=n.values, colorbar=dict(title="Avg delay (days)", thickness=12),
        hovertemplate="%{y} | %{x}<br>Avg delay %{z:.2f} days<br>%{customdata:,} order items<extra></extra>"))
    style(fig_heat, "Shipping mode drives delay; region barely matters",
          "Average delay in days (real minus scheduled), by mode and order region", 360)
    fig_heat.update_xaxes(tickangle=-40, showgrid=False)
    fig_heat.update_yaxes(autorange="reversed", showgrid=False)

    # 2. monthly late % trend
    m = ex.groupby("order_month").agg(late=("is_late", "mean"), n=("order_id", "size")).reset_index()
    m["late"] *= 100
    m["ma3"] = m["late"].rolling(3, min_periods=1).mean()
    fig_trend = go.Figure()
    fig_trend.add_trace(go.Scatter(x=m.order_month, y=m.late, mode="lines+markers", name="Monthly late %",
                                   line=dict(color=BLUE, width=2), marker=dict(size=6),
                                   hovertemplate="%{x|%b %Y}<br>Late %{y:.1f}%<extra></extra>"))
    fig_trend.add_trace(go.Scatter(x=m.order_month, y=m.ma3, mode="lines", name="3-month average",
                                   line=dict(color=ORANGE, width=2, dash="dot"),
                                   hovertemplate="%{x|%b %Y}<br>3-mo avg %{y:.1f}%<extra></extra>"))
    style(fig_trend, "Late rate is flat at about 57%, with no sign of improvement",
          "Share of order items delivered late by order month (y-axis starts at 50%)", 420)
    fig_trend.update_yaxes(range=[50, 65], ticksuffix="%")
    fig_trend.update_layout(legend=dict(orientation="h", y=-0.14, x=0, xanchor="left", yanchor="top"))

    # 3. category profit bars (top 15)
    c = ex.groupby("category").agg(profit=("profit", "sum"), sales=("sales", "sum")).reset_index()
    c["margin"] = 100 * c.profit / c.sales
    c = c.sort_values("profit", ascending=False).head(15).sort_values("profit")
    fig_cat = go.Figure(go.Bar(
        y=c.category, x=c.profit, orientation="h", marker_color=BLUE, customdata=c.margin,
        text=[f"${v/1e3:,.0f}k" for v in c.profit], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>Profit $%{x:,.0f}<br>Margin %{customdata:.1f}%<extra></extra>"))
    style(fig_cat, "Fishing alone earns about a fifth of all profit; no category loses money",
          "Profit by category, top 15 of 50", 460)
    fig_cat.update_xaxes(tickprefix="$", tickformat="~s", range=[0, c.profit.max() * 1.18])
    fig_cat.update_yaxes(showgrid=False)

    # 4. scheduled vs real
    s = ex.groupby("shipping_mode").agg(sch=("scheduled_days", "mean"), real=("real_days", "mean"),
                                        late=("is_late", "mean")).loc[MODES].reset_index()
    fig_mode = go.Figure()
    fig_mode.add_trace(go.Bar(x=s.shipping_mode, y=s.sch, name="Scheduled days", marker_color=GREY,
                              text=[f"{v:.1f}" for v in s.sch], textposition="outside",
                              hovertemplate="%{x}<br>Scheduled %{y:.2f} days<extra></extra>"))
    fig_mode.add_trace(go.Bar(x=s.shipping_mode, y=s.real, name="Real days", marker_color=BLUE,
                              text=[f"{v:.1f}" for v in s.real], textposition="outside",
                              customdata=100 * s.late,
                              hovertemplate="%{x}<br>Real %{y:.2f} days<br>Late %{customdata:.0f}% of items<extra></extra>"))
    style(fig_mode, "Faster modes are faster, but they miss their promise far more often",
          "Average scheduled vs real shipping days by mode", 420)
    fig_mode.update_layout(barmode="group", bargap=0.35,
                           legend=dict(orientation="h", y=-0.14, x=0, xanchor="left", yanchor="top"))
    fig_mode.update_yaxes(title="Days", range=[0, 5])

    figs = {"heatmap": fig_heat, "trend": fig_trend, "category_profit": fig_cat, "scheduled_vs_real": fig_mode}
    names = {"heatmap": "delay_heatmap", "trend": "late_trend", "category_profit": "category_profit",
             "scheduled_vs_real": "scheduled_vs_real"}
    for key, fg in figs.items():
        fg.write_image(str(IMG / f"{names[key]}.png"), width=1000, height=fg.layout.height, scale=2)

    cards = [("Orders", f"{k['orders']:,}"), ("Sales", f"${k['sales']/1e6:,.1f}M"), ("Profit", f"${k['profit']/1e6:,.2f}M"),
             ("Margin", f"{k['margin']:.1f}%"), ("On-time", f"{k['ontime']:.1f}%"), ("Avg delay", f"{k['delay']:.2f} days")]
    card_html = "".join(f'<div class="card"><div class="lab">{a}</div><div class="val">{b}</div></div>' for a, b in cards)
    div = lambda f, i: f.to_html(full_html=False, include_plotlyjs=False, div_id=i, config={"displaylogo": False, "responsive": True, "scrollZoom": False})
    table = s.assign(late=(100 * s.late).round(1)).rename(columns={
        "shipping_mode": "Mode", "sch": "Scheduled days", "real": "Real days", "late": "Late %"}).round(2).to_html(index=False)
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Supply Chain Performance Dashboard</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{margin:0;background:#f9f9f9;color:{INK};font-family:Inter,'Segoe UI',Helvetica,Arial,sans-serif}}
main{{max-width:1240px;margin:0 auto;padding:24px 20px 40px}}
h1{{font-size:24px;margin:0 0 4px}} .sub{{color:{INK2};font-size:13px;margin-bottom:18px}}
.cards{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-bottom:16px}}
.card{{background:#fff;border-radius:8px;padding:14px 16px}}
.lab{{color:{INK2};font-size:12px;text-transform:uppercase;letter-spacing:.04em}} .val{{font-size:26px;font-weight:600;margin-top:4px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}} .panel{{background:#fff;border-radius:8px;padding:6px}} .wide{{grid-column:1/3}}
details{{margin-top:16px;background:#fff;border-radius:8px;padding:10px 16px;font-size:13px}} table{{border-collapse:collapse}} td,th{{padding:4px 12px;text-align:right;border-bottom:1px solid #eee}}
.note{{color:{INK2};font-size:12px;margin-top:16px}}
@media(max-width:900px){{.cards{{grid-template-columns:repeat(2,1fr)}}.grid{{grid-template-columns:1fr}}.wide{{grid-column:1}}}}
</style><script>{get_plotlyjs()}</script></head><body><main>
<h1>Supply Chain Performance Dashboard</h1>
<div class="sub">DataCo Smart Supply Chain, orders Jan 2015 to Jan 2018. Cancelled/held orders excluded. On-time = not late (on time or early).</div>
<div class="cards">{card_html}</div>
<div class="grid">
<div class="panel wide">{div(fig_heat,'heat')}</div>
<div class="panel">{div(fig_trend,'trend')}</div>
<div class="panel">{div(fig_mode,'mode')}</div>
<div class="panel wide">{div(fig_cat,'cat')}</div>
</div>
<details><summary>Table view: scheduled vs real by mode</summary>{table}</details>
<div class="note">Data: Constante, Silva and Pereira (2019), DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS, Mendeley Data V5, DOI 10.17632/8gx2fvg2k6.5, CC BY 4.0. Personal portfolio project using public data.</div>
</main></body></html>"""
    (DASH / "dashboard.html").write_text(add_mobile(html), encoding="utf-8")
    print(f"dashboard.html {(DASH/'dashboard.html').stat().st_size/1e6:.1f} MB", k)

    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
            pg = b.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=1.5)
            pg.goto((DASH / "dashboard.html").as_uri())
            pg.wait_for_timeout(2500)
            pg.screenshot(path=str(IMG / "dashboard.png"), full_page=True)
            b.close()
    except Exception as e:
        print("Dashboard screenshot skipped:", e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
