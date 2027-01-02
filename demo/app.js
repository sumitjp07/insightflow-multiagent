"use strict";
const el=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString("en-US");
const text=(tag,value)=>{const node=document.createElement(tag);node.textContent=value;return node};
for(const region of [...new Set(DATA.rows.map(row=>row.Region))].sort()){
  el("region").add(new Option(region,region));
}
function redraw(){
  const group=el("group").value, metric=el("metric").value, region=el("region").value;
  const rows=DATA.rows.filter(row=>!region || row.Region===region);
  const sums=new Map();
  for(const row of rows)sums.set(row[group],(sums.get(row[group])||0)+row[metric]);
  const groups=[...sums].sort((a,b)=>b[1]-a[1]);
  const total=rows.reduce((sum,row)=>sum+row[metric],0);
  const top=groups[0];
  el("total").textContent=fmt(total);
  el("caption").textContent=metric.replace("_"," ")+" by "+group;
  el("context").textContent=rows.length+" orders · "+(region || "All regions")+" · Sample values";
  el("lead").textContent=top[0]+" accounts for "+(top[1]*100/total).toFixed(1)+"% of the selected total.";
  el("bars").replaceChildren(...groups.map(([key,value])=>{
    const bar=document.createElement("div"),fill=document.createElement("i");
    bar.className="bar";fill.style.width=value/top[1]*100+"%";
    bar.append(text("span",key),fill,text("b",fmt(value)));return bar;
  }));
  document.querySelector("tbody").replaceChildren(...rows.map(row=>{
    const tr=document.createElement("tr");
    for(const field of ["Date","Region","Product","Units_Sold","Revenue"]) tr.append(text("td",fmt(row[field])));
    return tr;
  }));
}
function choose(i){
  const example=DATA.runs[i];
  el("verdict").textContent=example.count+" checked · "+example.label;
  el("findings").textContent=example.findings.join(" ");
  el("pdf").href="analysis-"+i+".pdf";
  [...el("examples").children].forEach((btn,n)=>btn.setAttribute("aria-pressed",String(n===i)));
}
DATA.runs.forEach((r,i)=>{const b=text("button",r.label);b.onclick=()=>choose(i);el("examples").append(b)});
document.querySelectorAll("select").forEach(select=>select.onchange=redraw);
redraw();choose(0);
