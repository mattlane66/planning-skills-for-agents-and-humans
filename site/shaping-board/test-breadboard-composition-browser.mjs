import assert from "node:assert/strict";
import { readFileSync,writeFileSync,mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";
import BB from "./breadboard-core.cjs";
const plans=["composition-example.json","composition-queue-candidate.json","composition-import-lifecycle.json","composition-invite-interaction.json","composition-purchase-review.json","composition-search-chunk.json"].map(file=>JSON.parse(readFileSync(new URL("./"+file,import.meta.url),"utf8")));
const out=resolve(process.argv[2]);mkdirSync(out,{recursive:true});
const chrome=process.env.CHROME_BIN||"google-chrome";
const boardSource=readFileSync(new URL("./index.html",import.meta.url),"utf8");
const stepHandler=boardSource.slice(boardSource.indexOf("function playCompositionStep("),boardSource.indexOf('document.addEventListener("click",e=>{if(ignoreWireClick)'));
assert.ok(stepHandler.includes("function playCompositionStep("));
const style='body{margin:28px;background:#fff;color:#293544;font:14px system-ui,sans-serif;max-width:1260px}h3{font-size:24px;line-height:1.2;margin:0 0 8px}p{margin:6px 0 12px}.mu{color:#596474}summary{cursor:pointer;font-weight:650}button{font:inherit;margin:3px;padding:4px 8px}li{line-height:1.5}details{margin-top:12px}pre{white-space:pre-wrap}';
const esc=s=>s.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const report=[];
for(const plan of plans)for(const v of plan.views){
 const row={view:v.id,status:"FAIL"};report.push(row);
 try{
  const result=BB.renderView(plan.base_dsl,plan,v.id),c=result.composition;
  const source='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(v.title)+'</title><style>'+style+'</style>'+result.html+'<details><summary>Full canonical model</summary><pre>'+esc(plan.base_dsl)+'</pre></details><script>'+stepHandler+'document.addEventListener("click",e=>{const b=e.target.closest("[data-bb-step],[data-bb-reset]");if(b)playCompositionStep(b.closest(".bb-composition"),b.dataset.bbReset?null:b.dataset.bbStep);});</script></html>';
  const file=resolve(out,v.id+".html");writeFileSync(file,source);
  // Separate test copy reports the actual rendered DOM and SVG bounds.
  const oracle=String.raw`<script>
   (()=>{const svg=document.querySelector("svg"),all=[...svg.querySelectorAll("g[data-node]")],paths=[...svg.querySelectorAll("g[data-wire]")];
    const nodeBounds=all.map(g=>{const b=g.getBBox();return {id:g.dataset.node,x:b.x,y:b.y,w:b.width,h:b.height};});
    const labelBounds=[...svg.querySelectorAll("[data-wire-label]")].map(g=>{const b=g.getBBox();return {key:g.dataset.wireLabel,x:b.x,y:b.y,w:b.width,h:b.height};});
    const wirePaths=paths.map(g=>({key:g.dataset.wire,points:g.querySelector("path").getAttribute("d").match(/-?\d+(?:\.\d+)?/g).map(Number)}));
    const cards=[...svg.querySelectorAll("[data-canvas-card]")].map(g=>{const b=g.getBBox(),r=g.querySelector("rect").getBBox();return {kind:g.dataset.canvasCard,refId:g.dataset.referenceId||null,x:b.x,y:b.y,w:b.width,h:b.height,rx:r.x,ry:r.y,rw:r.width,rh:r.height};});
    const result={cards,partials:all.filter(g=>g.textContent.includes("_Back to queue")).length,sketch:!!document.querySelector("[data-focal-sketch=SK1]"),systemDisclosure:!!document.querySelector(".bb-system-language"),paths:wirePaths,labels:labelBounds,nodes:all.map(g=>g.dataset.node).sort(),wires:paths.map(g=>g.dataset.wire).sort(),nodeBounds,fonts:[...all.flatMap(g=>[...g.querySelectorAll("text")])].map(t=>parseFloat(getComputedStyle(t).fontSize)),viewport:svg.getBoundingClientRect().toJSON()};
    result.disclosure=!!document.querySelector("[data-bb-review-caveats]");result.representative=paths.filter(g=>g.querySelector("path").dataset.pathRole==="representative").map(g=>g.dataset.wire).sort();result.playOpen=document.querySelector("[data-bb-step]").closest("details").open;const b=document.querySelector("[data-bb-step]");b.click();result.step=b.getAttribute("aria-pressed")==="true"&&(paths.length===1||!!svg.querySelector("g[data-wire][opacity='.2']"));document.querySelector("[data-bb-reset]").click();result.reset=b.getAttribute("aria-pressed")==="false";const p=document.createElement("pre");p.id="browser-result";p.textContent=JSON.stringify(result);document.body.appendChild(p);})();
   </script>`;
  const testFile=resolve(out,v.id+"-check.html");writeFileSync(testFile,source.replace("</html>",oracle+"</html>"));
  const common=["--headless=new","--no-sandbox","--disable-gpu","--disable-background-networking","--disable-dev-shm-usage","--window-size=1280,900"];
  const dump=spawnSync(chrome,[...common,"--virtual-time-budget=4000","--dump-dom",pathToFileURL(testFile).href],{encoding:"utf8",maxBuffer:10*1024*1024,timeout:30000});
  assert.equal(dump.status,0,dump.stderr);
  const match=dump.stdout.match(/<pre id="browser-result">([^<]+)<\/pre>/);
  assert.ok(match,"browser oracle did not execute");
  const actual=JSON.parse(match[1].replace(/&quot;/g,'"').replace(/&amp;/g,"&"));
  assert.deepEqual(actual.nodes,c.nodes.map(n=>n.id).sort());
  assert.deepEqual(actual.wires,c.routes.map(r=>r.key).sort());
  assert.ok(actual.step&&actual.reset,"actual trace highlight or reset failed");
  if(v.mode==="interaction"){assert.ok(actual.disclosure&&actual.playOpen);assert.deepEqual(actual.representative,[...result.interaction.scenarios[0].steps].sort());assert.ok(actual.systemDisclosure);assert.ok(c.nodes.every(n=>["place","ui"].includes(n.kind)));const canonical=BB.parse(plan.base_dsl).edges.map(e=>e.from+" "+e.kind+" "+e.to).sort(),covered=result.interaction.covered,omitted=v.scope==="focused"?v.omissions.map(o=>o.wire):[];assert.equal(new Set([...covered,...omitted]).size,covered.length+omitted.length,"covered and omitted scopes must be disjoint");assert.deepEqual([...covered,...omitted].sort(),canonical,"view must account for exact canonical wires");if(omitted.length){assert.ok(result.html.includes("Scope exclusions"));for(const wire of omitted)assert.ok(result.html.includes(esc(wire)),"omission is not disclosed");}if(v.alternatives?.length)assert.ok(result.html.includes("data-alternative-separator"));}
  assert.deepEqual(actual.labels.map(l=>l.key).sort(),actual.wires,"each rendered wire needs a label or keyed effect");
  if(v.id==="search-chunk"){assert.equal(result.interaction.chunkDetails.length,1);assert.equal(actual.cards.length,1);assert.ok(result.html.includes("Query processing detail"));}
  if(v.id==="purchase-review"){assert.equal(actual.cards.filter(c=>c.kind==="system").length,1);assert.equal(actual.cards.filter(c=>c.kind==="reference").length,1);assert.equal(actual.partials,2);assert.ok(actual.sketch);for(const b of actual.cards)assert.ok(b.x>=b.rx-1&&b.y>=b.ry-1&&b.x+b.w<=b.rx+b.rw+1&&b.y+b.h<=b.ry+b.rh+1,"system card text overflows");}
  const overlaps=(a,b)=>a.x<b.x+b.w-1&&a.x+a.w>b.x+1&&a.y<b.y+b.h-1&&a.y+a.h>b.y+1;
  row.labelCollisions=actual.labels.flatMap((l,i)=>[...actual.nodeBounds,...actual.cards,...actual.labels.slice(i+1)].filter(b=>overlaps(l,b)).map(b=>[l.key,b.id||b.key]));
  assert.deepEqual(row.labelCollisions,[],"rendered labels collide");
  // Independently decode the actual orthogonal SVG wire paths, not the router's
  // own metrics. Compare endpoint attachment and shared segments.
  const segments=actual.paths.map(p=>({key:p.key,parts:Array.from({length:p.points.length/2-1},(_,i)=>p.points.slice(i*2,i*2+4))}));
  const between=(v,a,b)=>v>=Math.min(a,b)&&v<=Math.max(a,b);
  const boundary=(x,y,r)=>(Math.abs(x-r.x)<.01||Math.abs(x-r.x-r.w)<.01)&&between(y,r.y,r.y+r.h)||(Math.abs(y-r.y)<.01||Math.abs(y-r.y-r.h)<.01)&&between(x,r.x,r.x+r.w);
  for(const p of actual.paths){
    const [from,,to]=p.key.split(" "),xy=p.points;
    assert.ok(boundary(xy[0],xy[1],c.rects.get(from)),p.key+" source not attached");
    const route=c.routes.find(r=>r.key===p.key),target=route.reference?c.cards.find(card=>card.refId===route.reference):c.rects.get(to);
    assert.ok(boundary(xy.at(-2),xy.at(-1),target),p.key+" target not attached");
  }
  const span=(a,b,c,d)=>Math.min(Math.max(a,b),Math.max(c,d))-Math.max(Math.min(a,b),Math.min(c,d));
  const shared=(a,b)=>a[0]===a[2]&&b[0]===b[2]&&a[0]===b[0]&&span(a[1],a[3],b[1],b[3])>0||a[1]===a[3]&&b[1]===b[3]&&a[1]===b[1]&&span(a[0],a[2],b[0],b[2])>0;
  const perpendicularCross=(a,b)=>a[0]===a[2]&&b[1]===b[3]&&a[0]>Math.min(b[0],b[2])&&a[0]<Math.max(b[0],b[2])&&b[1]>Math.min(a[1],a[3])&&b[1]<Math.max(a[1],a[3])||a[1]===a[3]&&b[0]===b[2]&&b[0]>Math.min(a[0],a[2])&&b[0]<Math.max(a[0],a[2])&&a[1]>Math.min(b[1],b[3])&&a[1]<Math.max(b[1],b[3]);
  row.crossings=segments.flatMap((a,i)=>segments.slice(i+1).filter(b=>a.parts.some(x=>b.parts.some(y=>perpendicularCross(x,y)))).map(b=>[a.key,b.key]));
  if(["invite-interaction","purchase-review","search-chunk"].includes(v.id))assert.deepEqual(row.crossings,[],"interaction circuit should have no crossing wires in the invitation fixture");
  row.sharedSegments=segments.flatMap((a,i)=>segments.slice(i+1).filter(b=>a.parts.some(x=>b.parts.some(y=>shared(x,y)))).map(b=>[a.key,b.key]));
  assert.deepEqual(row.sharedSegments,[],"rendered wires share a segment");
  const intrudes=(s,r)=>s[0]===s[2]?s[0]>r.x&&s[0]<r.x+r.w&&span(s[1],s[3],r.y,r.y+r.h)>0:s[1]===s[3]&&s[1]>r.y&&s[1]<r.y+r.h&&span(s[0],s[2],r.x,r.x+r.w)>0;
  row.intrusions=segments.flatMap(a=>actual.nodeBounds.filter(r=>!a.key.startsWith(r.id+" ")&&!a.key.endsWith(" "+r.id)&&a.parts.some(s=>intrudes(s,r))).map(r=>[a.key,r.id]));
  assert.deepEqual(row.intrusions,[],"wire enters unrelated visible element");
  assert.ok(!segments.some(a=>a.parts.some(s=>actual.cards.some(r=>intrudes(s,r)))),"wire enters system card");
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
