"""Generate a self-contained, offline interactive forecast report."""
import json
from html import escape

def render(actual, future, summary, path):
    columns = ["date","sku","units","forecast","seasonal_naive","lower","upper"]
    data = actual[columns].to_json(orient="records", date_format="iso")
    future_data = future.to_json(orient="records", date_format="iso")
    safe_data = data.replace("<", "\\u003c")
    safe_future = future_data.replace("<", "\\u003c")
    model, base = summary["model"], summary["seasonal_naive"]
    body = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>Demand planning | Forecast report</title><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{{font:16px system-ui;background:#f5f7fb;color:#152a40;margin:0}}main{{max-width:1060px;margin:auto;padding:32px}}h1{{font-size:34px;margin:0}}small,p{{color:#50637c}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin:24px 0}}.card,section{{background:white;border:1px solid #dbe3ee;border-radius:14px;padding:20px}}b{{font-size:28px;display:block;margin-top:8px}}canvas{{width:100%;height:auto}}select{{padding:8px;border:1px solid #b7c2d0;border-radius:6px}}.legend{{display:flex;gap:22px;flex-wrap:wrap;font-size:14px}}</style>
<main><small>DEMAND PLANNING / BACKTEST</small><h1>Retail demand forecast</h1><p>{escape(summary['dataset'])} · {summary['test_rows']} held-out observations · 28-day recursive horizon</p>
<div class="grid"><div class="card">Model MAE<b>{model['mae']:.2f}</b></div><div class="card">Baseline MAE<b>{base['mae']:.2f}</b></div><div class="card">Model RMSE<b>{model['rmse']:.2f}</b></div><div class="card">Interval coverage<b>{summary['interval_empirical_coverage']:.1%}</b></div></div>
<section><label>Product <select id="sku"></select></label> <label>View <select id="view"><option value="test">Held-out forecast</option><option value="future">Next 28 days</option></select></label><p class="legend">● Actual (navy) · ● Model (teal) · ● Seasonal naive (orange)</p><canvas id="chart" width="950" height="360" aria-label="Daily unit forecast"></canvas><p id="range"></p></section>
<p>Future scenario assumes no promotions. The empirical interval uses earlier backtests; it is not a guaranteed confidence interval.</p></main>
<script>const test={safe_data}, future={safe_future};
const sku=document.querySelector('#sku'),view=document.querySelector('#view'),canvas=document.querySelector('#chart'),ctx=canvas.getContext('2d');
for(const value of [...new Set(test.map(r=>r.sku))]){{const opt=document.createElement('option');opt.value=value;opt.textContent=value;sku.append(opt)}}
function draw(){{const actual=view.value==='test';const rows=(actual?test:future).filter(r=>r.sku===sku.value);const W=canvas.width,H=canvas.height, pad=48, top=Math.max(1,...rows.flatMap(r=>[r.forecast,r.seasonal_naive,r.units||0,r.upper||0]))*1.1;
ctx.clearRect(0,0,W,H);ctx.font='13px system-ui';const x=i=>pad+i*(W-2*pad)/Math.max(1,rows.length-1),y=v=>H-pad-v*(H-2*pad)/top;
for(let i=0;i<=5;i++){{const v=top*i/5;ctx.strokeStyle='#e3e9f0';ctx.beginPath();ctx.moveTo(pad,y(v));ctx.lineTo(W-pad,y(v));ctx.stroke();ctx.fillStyle='#51637b';ctx.fillText(v.toFixed(0),4,y(v)+4)}}
if(actual){{ctx.fillStyle='#ccede9';ctx.beginPath();rows.forEach((r,i)=>i?ctx.lineTo(x(i),y(r.upper)):ctx.moveTo(x(i),y(r.upper)));[...rows].reverse().forEach((r,j)=>ctx.lineTo(x(rows.length-1-j),y(r.lower)));ctx.closePath();ctx.fill()}}
for(const [col,color] of [['units','#173958'],['forecast','#058579'],['seasonal_naive','#d47a37']]){{if(rows[0][col]===undefined)continue;ctx.strokeStyle=color;ctx.lineWidth=2.6;ctx.beginPath();rows.forEach((r,i)=>i?ctx.lineTo(x(i),y(r[col])):ctx.moveTo(x(i),y(r[col])));ctx.stroke()}}
document.querySelector('#range').textContent=rows[0].date.slice(0,10)+' → '+rows.at(-1).date.slice(0,10)+' | daily units';}}
sku.onchange=view.onchange=draw;draw();</script></html>"""
    path.write_text(body, encoding="utf-8")
