import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { createRequire } from 'node:module';
import BB from './breadboard-core.cjs';
import adapter from './breadboard-spytial.cjs';
import {repositoryFixtures,scenarioFixtures} from './breadboard-spytial-fixtures.mjs';
import {projectScenario} from './breadboard-spytial-scope.mjs';
import {makePreview} from './breadboard-spytial-preview.mjs';

const depsRoot=resolve(process.argv[2]),out=resolve(process.argv[3]);
const deps=createRequire(resolve(depsRoot,'package.json'));
const {chromium}=deps('playwright-core');
mkdirSync(out,{recursive:true});
const src=readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.dsl',import.meta.url),'utf8');
const intent=JSON.parse(readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.intent.json',import.meta.url),'utf8'));
const reverse=src.split('\n').filter(Boolean).slice(1).reverse().reduce((s,l)=>s+l+'\n',BB.VERSION+'\n');
const cases=[{name:'retry-cycle',src,intent},{name:'reverse-declaration',src:reverse,intent},{name:'rail-disabled',src,intent:{...intent,systemRail:false}},...repositoryFixtures.map(x=>({name:x.name,src:x.source,intent:x.intent})),...scenarioFixtures.map(x=>({name:x.name,src:x.source,intent:x.intent,scenario:x}))];
const board=readFileSync(new URL('./index.html',import.meta.url),'utf8');
const css=[...board.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/gi)].map(m=>m[1]).join('\n');
assert.ok(css.includes('.bx'),'baseline styling unavailable');
// Metrics on actual rendered screen geometry. Approximate path curves by
// sampling at most 3 screen pixels apart; strict proper intersections only.
// Collinear/tangent contacts are not counted as crossings. Exclude incident
// edges and count pairs, not individual intersection events.
function metrics(data,graph,intent){
  const nodes=new Map(data.nodes.map(n=>[n.id,n]));
  assert.equal(nodes.size,graph.nodes.length,'visible node count');
  assert.equal(data.edges.length,graph.edges.length,'visible edge count');
  const expected=graph.edges.map(e=>[e.from,e.to,e.kind].join('|')).sort();
  assert.deepEqual(data.edges.map(e=>[e.from,e.to,e.kind].join('|')).sort(),expected);
  for(const n of graph.nodes){const v=nodes.get(n.id);assert.ok(v&&[v.x,v.y,v.w,v.h].every(Number.isFinite)&&v.w>0&&v.h>0,'missing geometry '+n.id);}
  for(const e of data.edges)assert.ok(e.points.length>1&&e.points.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y)),'missing wire geometry');
  const overlaps=[],crossings=[],intrusions=[],violations=[];
  const overlap=(a,b)=>Math.min(a.x+a.w/2,b.x+b.w/2)-Math.max(a.x-a.w/2,b.x-b.w/2)>1&&Math.min(a.y+a.h/2,b.y+b.h/2)-Math.max(a.y-a.h/2,b.y-b.h/2)>1;
  for(let i=0;i<data.nodes.length;i++)for(let j=i+1;j<data.nodes.length;j++)if(overlap(data.nodes[i],data.nodes[j]))overlaps.push([data.nodes[i].id,data.nodes[j].id]);
  const cross=(a,b,c)=>(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
  const proper=(a,b,c,d)=>cross(a,b,c)*cross(a,b,d)<-1e-8&&cross(c,d,a)*cross(c,d,b)<-1e-8;
  const segments=p=>p.slice(1).map((b,i)=>[p[i],b]);
  const inside=(p,n)=>Math.abs(p.x-n.x)<n.w/2-1&&Math.abs(p.y-n.y)<n.h/2-1;
  const key=e=>e.from+'>'+e.to+':'+e.kind;
  for(let i=0;i<data.edges.length;i++){
    const a=data.edges[i];
    for(let j=i+1;j<data.edges.length;j++){
      const b=data.edges[j];if([a.from,a.to].some(id=>id===b.from||id===b.to))continue;
      if(segments(a.points).some(([p,q])=>segments(b.points).some(([r,s])=>proper(p,q,r,s))))crossings.push([key(a),key(b)]);
    }
    for(const n of data.nodes)if(n.id!==a.from&&n.id!==a.to&&a.points.some(p=>inside(p,n)))intrusions.push([key(a),n.id]);
  }
  // Check intent against actual geometry, independently of solver output.
  // Alignment tolerance is 2 screen px. Relative order must exceed 1 px.
  function rule(a,b,dir){
    const p=nodes.get(a),q=nodes.get(b),dx=q.x-p.x,dy=q.y-p.y;
    // Spytial 6.8.4 defines alignment as equal leading edges, not centers.
    // Verify that documented invariant at the original 2px tolerance.
    const leftDelta=(q.x-q.w/2)-(p.x-p.w/2),topDelta=(q.y-q.h/2)-(p.y-p.h/2);
    const pass={right:dx>1,left:dx< -1,below:dy>1,above:dy< -1,directlyRight:dx>1&&Math.abs(topDelta)<=2,directlyLeft:dx< -1&&Math.abs(topDelta)<=2,directlyBelow:dy>1&&Math.abs(leftDelta)<=2,directlyAbove:dy< -1&&Math.abs(leftDelta)<=2}[dir];
    if(!pass)violations.push({a,b,dir,dx,dy,leftDelta,topDelta});
  }
  for(let i=1;i<(intent.journey||[]).length;i++)rule(intent.journey[i-1],intent.journey[i],'directlyRight');
  for(const p of graph.nodes.filter(n=>n.kind==='place')){
    const stack=[p.id,...graph.nodes.filter(n=>n.kind==='ui'&&n.parent===p.id).map(n=>n.id)];
    for(let i=1;i<stack.length;i++)rule(stack[i-1],stack[i],'directlyBelow');
  }
  if(intent.systemRail!==false)for(const a of graph.nodes.filter(n=>['ui','place'].includes(n.kind)))for(const b of graph.nodes.filter(n=>!['ui','place'].includes(n.kind)))rule(a.id,b.id,'below');
  for(const p of intent.placements||[])rule(p.from,p.to,p.direction);
  return {overlaps,crossings,intrusions,violations};
}
function collectBaseline({nodes,edges}){
  const rect=(el,id)=>{const r=el.getBoundingClientRect();return {id,x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height};};
  const sample=el=>{const m=el.getScreenCTM(),length=el.getTotalLength(),scale=Math.max(Math.hypot(m.a,m.b),Math.hypot(m.c,m.d)),count=Math.max(2,Math.ceil(length*scale/3));return Array.from({length:count+1},(_,i)=>{const p=el.getPointAtLength(length*i/count).matrixTransform(m);return {x:p.x,y:p.y};});};
  return {nodes:[...document.querySelectorAll('.bx > .n')].map((el,i)=>rect(el,nodes[i].id)),edges:[...document.querySelectorAll('.bx > svg > path')].map((el,i)=>({...edges[i],points:sample(el)}))};
}
function collectSpytial(idMap){
  const graph=document.querySelector('webcola-cnd-graph'),root=graph.shadowRoot;
  const inverse=Object.fromEntries(Object.entries(idMap).map(([k,v])=>[v,k]));
  const rect=(el,id)=>{const r=el.getBoundingClientRect();return {id,x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height};};
  const sample=el=>{const m=el.getScreenCTM(),length=el.getTotalLength(),scale=Math.max(Math.hypot(m.a,m.b),Math.hypot(m.c,m.d)),count=Math.max(2,Math.ceil(length*scale/3));return Array.from({length:count+1},(_,i)=>{const p=el.getPointAtLength(length*i/count).matrixTransform(m);return {x:p.x,y:p.y};});};
  return {nodes:[...root.querySelectorAll('g.node')].map(el=>rect(el.querySelector('rect'),inverse[el.__data__.id])),edges:[...root.querySelectorAll('g.link-group path.link')].map(el=>{const d=el.__data__;return {from:inverse[d.source.id],to:inverse[d.target.id],kind:(d.relName||d.label||'').replace(/^bb_/,''),points:sample(el)};})};
}
const report={schema:1,scope:'Rendered-geometry pilot; approximate proper crossings and intrusion pairs, no human-study result',cases:[]};
const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||'/usr/bin/google-chrome',headless:true,args:['--no-sandbox']});
try{
  for(const item of cases){
    const row={name:item.name,status:'FAIL'};report.cases.push(row);
    let baseline,spatial;
    try{
      const full=BB.parse(item.src),projection=item.scenario?projectScenario(item.src,item.scenario):null;
      const model=projection?.source??item.src,graph=BB.parse(model),view=adapter.exportSpytial(model,item.intent);
      row.scope=projection?.scope??null;
      baseline=await browser.newPage({viewport:{width:1400,height:1000}});
      await baseline.setContent('<!doctype html><meta charset="utf-8"><style>'+css+'</style><main>'+BB.render(model).html+'</main>');
      await baseline.evaluate(()=>document.fonts.ready);
      const oldGeometry=await baseline.evaluate(collectBaseline,{nodes:graph.nodes,edges:graph.edges.map(({from,to,kind})=>({from,to,kind}))});
      row.baseline=metrics(oldGeometry,graph,item.intent);
      await baseline.screenshot({path:resolve(out,item.name+'-baseline.png'),fullPage:true});
      spatial=await browser.newPage({viewport:{width:1400,height:1000}});
      const html=await makePreview(depsRoot,item.src,item.intent,item.scenario??null);
      const htmlPath=resolve(out,item.name+'-preview.html');
      writeFileSync(htmlPath,html);
      await spatial.route(/^https?:\/\//,route=>route.abort());
      await spatial.goto(new URL('file://'+htmlPath).href);
      await spatial.waitForFunction(()=>['ready','error'].includes(document.querySelector('#status').dataset.state),{},{timeout:30000});
      assert.equal(await spatial.locator('#status').getAttribute('data-state'),'ready',await spatial.locator('#status').textContent());
      const viewport=await spatial.locator('#diagram').boundingBox();
      assert.ok(viewport.height>=740,'diagram canvas is too short');
      const detailRows=await spatial.locator('#details tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent)));
      assert.deepEqual(detailRows,full.nodes.map(n=>[n.id,n.kind,n.title,n.detail,n.system,n.parent||'—']));
      const wireRows=await spatial.locator('#wires tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent)));
      assert.deepEqual(wireRows,full.edges.map(e=>[e.from,e.kind,e.to]));
      row.detailRows=detailRows.length;row.wireRows=wireRows.length;
      if(projection)assert.ok((await spatial.locator('#scope').textContent()).includes('omits '+projection.scope.omittedNodes+' nodes and '+projection.scope.omittedWires+' wires'));
      await spatial.locator('#filter').fill(graph.nodes[0].id);
      assert.ok(await spatial.locator('#details tbody tr:visible').count()>=1);
      await spatial.locator('#filter').fill('');
      const result=await spatial.evaluate(()=>window.pilot.graph.getNodePositions());
      assert.equal(result.length,graph.nodes.length);
      row.viewport=viewport;
      const geom=await spatial.evaluate(collectSpytial,view.idMap);
      row.spytial=metrics(geom,graph,item.intent);
      writeFileSync(resolve(out,item.name+'-geometry.json'),JSON.stringify({baseline:oldGeometry,spytial:geom},null,2));
      await spatial.screenshot({path:resolve(out,item.name+'-spytial.png'),fullPage:false,animations:'disabled'});
      // A positive geometry result at tiny camera scale is not a readable view.
      const minText=await spatial.evaluate(()=>{const root=window.pilot.graph.shadowRoot;const sizes=[...root.querySelectorAll('g.node text')].filter(e=>e.textContent.trim()).map(e=>{const m=e.getScreenCTM();return parseFloat(getComputedStyle(e).fontSize)*Math.hypot(m.a,m.b);});return sizes.length?Math.min(...sizes):0;});
      row.minScreenTextPx=minText;
      assert.ok(minText>=7,'fitted view text below 7px; zoom or slice the diagram');
      assert.deepEqual(row.spytial.violations,[],'rendered spatial requirements violated');
      assert.deepEqual(row.spytial.overlaps,[],'rendered node overlaps');
      row.status='PASS';
    }catch(error){row.failure=error.message;}finally{await baseline?.close();await spatial?.close();}
  }
}finally{await browser.close();writeFileSync(resolve(out,'browser-report.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));}
assert.ok(report.cases.every(c=>c.status==='PASS'),'Browser geometry acceptance failed');
