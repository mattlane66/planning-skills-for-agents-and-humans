import assert from "node:assert/strict";
import { readFileSync,writeFileSync,mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";
import BB from "./breadboard-core.cjs";
const plans=["composition-example.json","composition-queue-candidate.json","composition-import-lifecycle.json"].map(file=>JSON.parse(readFileSync(new URL("./"+file,import.meta.url),"utf8")));
const out=resolve(process.argv[2]);mkdirSync(out,{recursive:true});
const chrome=process.env.CHROME_BIN||"google-chrome";
const boardSource=readFileSync(new URL("./index.html",import.meta.url),"utf8");
const stepHandler=boardSource.slice(boardSource.indexOf("function playCompositionStep("),boardSource.indexOf('document.addEventListener("click",e=>{const step='));
assert.ok(stepHandler.includes("function playCompositionStep("));
const style='body{margin:28px;background:#fff;color:#293544;font:14px system-ui,sans-serif;max-width:1260px}h3{font-size:24px;line-height:1.2;margin:0 0 8px}p{margin:6px 0 12px}.mu{color:#596474}summary{cursor:pointer;font-weight:650}button{font:inherit;margin:3px;padding:4px 8px}li{line-height:1.5}details{margin-top:12px}pre{white-space:pre-wrap}';
const esc=s=>s.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const report=[];
for(const plan of plans)for(const v of plan.views){
 const row={view:v.id,status:"FAIL"};report.push(row);
 try{
  const result=BB.renderComposition(plan.base_dsl,plan,v.id),c=result.composition;
  const source='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(v.title)+'</title><style>'+style+'</style>'+result.html+'<details><summary>Full canonical model</summary><pre>'+esc(plan.base_dsl)+'</pre></details><script>'+stepHandler+'document.addEventListener("click",e=>{const b=e.target.closest("[data-bb-step],[data-bb-reset]");if(b)playCompositionStep(b.closest(".bb-composition"),b.dataset.bbReset?null:b.dataset.bbStep);});</script></html>';
  const file=resolve(out,v.id+".html");writeFileSync(file,source);
  // Separate test copy reports the actual rendered DOM and SVG bounds.
  const oracle=String.raw`<script>
   (async()=>{await document.fonts.ready;const svg=document.querySelector("svg"),all=[...svg.querySelectorAll("g[data-node]")],paths=[...svg.querySelectorAll("g[data-wire]")];
    const nodeBounds=all.map(g=>{const b=g.getBBox();return {id:g.dataset.node,x:b.x,y:b.y,w:b.width,h:b.height};});
    const labelBounds=[...svg.querySelectorAll("[data-wire-label]")].map(g=>{const b=g.getBBox();return {key:g.dataset.wireLabel,x:b.x,y:b.y,w:b.width,h:b.height};});
    const result={labels:labelBounds,nodes:all.map(g=>g.dataset.node).sort(),wires:paths.map(g=>g.dataset.wire).sort(),nodeBounds,fonts:[...all.flatMap(g=>[...g.querySelectorAll("text")])].map(t=>parseFloat(getComputedStyle(t).fontSize)),viewport:svg.getBoundingClientRect().toJSON()};
    const b=document.querySelector("[data-bb-step]");b.click();result.step=b.getAttribute("aria-pressed")==="true"&&!!svg.querySelector("g[data-wire][opacity='.2']");document.querySelector("[data-bb-reset]").click();result.reset=b.getAttribute("aria-pressed")==="false";const p=document.createElement("pre");p.id="browser-result";p.textContent=JSON.stringify(result);document.body.appendChild(p);})();
   </script>`;
  const testFile=resolve(out,v.id+"-check.html");writeFileSync(testFile,source.replace("</html>",oracle+"</html>"));
  const common=["--headless=new","--no-sandbox","--disable-gpu","--disable-background-networking","--disable-dev-shm-usage","--window-size=1280,900"];
  const dump=spawnSync(chrome,[...common,"--virtual-time-budget=2000","--dump-dom",pathToFileURL(testFile).href],{encoding:"utf8",maxBuffer:10*1024*1024,timeout:30000});
  assert.equal(dump.status,0,dump.stderr);
  const match=dump.stdout.match(/<pre id="browser-result">([^<]+)<\/pre>/);
  assert.ok(match,"browser oracle did not execute");
  const actual=JSON.parse(match[1].replace(/&quot;/g,'"').replace(/&amp;/g,"&"));
  assert.deepEqual(actual.nodes,c.nodes.map(n=>n.id).sort());
  assert.deepEqual(actual.wires,c.routes.map(r=>r.key).sort());
  assert.ok(actual.step&&actual.reset,"actual trace highlight or reset failed");
  assert.deepEqual(actual.labels.map(l=>l.key).sort(),actual.wires,"each rendered wire needs a label or keyed effect");
  const overlaps=(a,b)=>a.x<b.x+b.w-1&&a.x+a.w>b.x+1&&a.y<b.y+b.h-1&&a.y+a.h>b.y+1;
  row.labelCollisions=actual.labels.flatMap((l,i)=>[...actual.nodeBounds,...actual.labels.slice(i+1)].filter(b=>overlaps(l,b)).map(b=>[l.key,b.id||b.key]));
  assert.deepEqual(row.labelCollisions,[],"rendered labels collide");
  const textOverflow=actual.nodeBounds.filter(b=>{const r=c.rects.get(b.id);return b.x<r.x-2||b.y<r.y-2||b.x+b.w>r.x+r.w+2||b.y+b.h>r.y+r.h+2;});
  row.textOverflow=textOverflow;row.width=c.width;row.height=c.height;row.fonts=actual.fonts;
  row.nodes=actual.nodes.length;row.wires=actual.wires.length;
  assert.deepEqual(textOverflow,[],"rendered glyphs or shapes overflow reserved bounds");
  assert.ok(actual.viewport.width===c.width&&actual.viewport.height===c.height,"diagram scaled or clipped");
  assert.ok(c.width<=1224&&c.height<=650,"overview must fit without reducing type");
  const image=resolve(out,v.id+".png");
  const shot=spawnSync(chrome,[...common,"--virtual-time-budget=1000","--screenshot="+image,pathToFileURL(file).href],{encoding:"utf8",timeout:30000});
  assert.equal(shot.status,0,shot.stderr);
  row.status="PASS";
 }catch(e){row.failure=e.message;}
}
writeFileSync(resolve(out,"report.json"),JSON.stringify(report,null,2)+"\n");
console.log(JSON.stringify(report,null,2));
assert.ok(report.every(r=>r.status==="PASS"),"Browser composition gate failed");
