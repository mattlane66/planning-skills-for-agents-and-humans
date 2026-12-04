import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { createRequire } from 'node:module';
import BB from './breadboard-core.cjs';
import adapter from './breadboard-spytial.cjs';
import {repositoryFixtures} from './breadboard-spytial-fixtures.mjs';

const depsRoot=resolve(process.argv[2]),out=resolve(process.argv[3]);
const deps=createRequire(resolve(depsRoot,'package.json'));
const {chromium}=deps('playwright-core');
const {build}=deps('esbuild');
mkdirSync(out,{recursive:true});
const bundle=await build({stdin:{contents:"import {mountGraph,renderSpytialGdl} from 'spytial-gdl'; window.pilot={mountGraph,renderSpytialGdl};",resolveDir:depsRoot},bundle:true,format:'iife',write:false});
const src=readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.dsl',import.meta.url),'utf8');
const intent=JSON.parse(readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.intent.json',import.meta.url),'utf8'));
const reverse=src.split('\n').filter(Boolean).slice(1).reverse().reduce((s,l)=>s+l+'\n',BB.VERSION+'\n');
const cases=[{name:'retry-cycle',src,intent},{name:'reverse-declaration',src:reverse,intent},{name:'rail-disabled',src,intent:{...intent,systemRail:false}},...repositoryFixtures.map(x=>({name:x.name,src:x.source,intent:x.intent}))];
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
    const pass={right:dx>1,left:dx< -1,below:dy>1,above:dy< -1,directlyRight:dx>1&&Math.abs(dy)<=2,directlyLeft:dx< -1&&Math.abs(dy)<=2,directlyBelow:dy>1&&Math.abs(dx)<=2,directlyAbove:dy< -1&&Math.abs(dx)<=2}[dir];
    if(!pass)violations.push({a,b,dir,dx,dy});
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
      const graph=BB.parse(item.src),view=adapter.exportSpytial(item.src,item.intent);
      baseline=await browser.newPage({viewport:{width:1400,height:1000}});
      await baseline.setContent('<!doctype html><meta charset="utf-8"><style>'+css+'</style><main>'+BB.render(item.src).html+'</main>');
      await baseline.evaluate(()=>document.fonts.ready);
      const oldGeometry=await baseline.evaluate(collectBaseline,{nodes:graph.nodes,edges:graph.edges.map(({from,to,kind})=>({from,to,kind}))});
      row.baseline=metrics(oldGeometry,graph,item.intent);
      await baseline.screenshot({path:resolve(out,item.name+'-baseline.png'),fullPage:true});
      spatial=await browser.newPage({viewport:{width:1400,height:1000}});
      await spatial.setContent('<!doctype html><meta charset="utf-8"><div id="diagram"></div>');
      await spatial.addScriptTag({path:deps.resolve('spytial-core/global')});
      await spatial.addScriptTag({content:bundle.outputFiles[0].text});
      const result=await spatial.evaluate(async gdl=>{
        const graph=window.pilot.mountGraph(document.querySelector('#diagram'),{width:1280,height:900,theme:'light'});
        const done=new Promise((res,rej)=>{
          const timeout=setTimeout(()=>rej(Error('layout-complete timeout')),20000);
          graph.addEventListener('layout-complete',e=>{if(e.detail.nodePositions.length){clearTimeout(timeout);res(e.detail.nodePositions);}});
          graph.addEventListener('layout-error',e=>{clearTimeout(timeout);rej(Error(e.detail.message));},{once:true});
        });
        const r=await window.pilot.renderSpytialGdl(graph,gdl);
        if(!r.applied||r.error||r.diagnostics.length)throw Error(r.error?.message||JSON.stringify(r.diagnostics));
        await done;await document.fonts.ready;
        return graph.getNodePositions();
      },view.gdl);
      assert.equal(result.length,graph.nodes.length);
      const geom=await spatial.evaluate(collectSpytial,view.idMap);
      row.spytial=metrics(geom,graph,item.intent);
      writeFileSync(resolve(out,item.name+'-geometry.json'),JSON.stringify({baseline:oldGeometry,spytial:geom},null,2));
      await spatial.screenshot({path:resolve(out,item.name+'-spytial.png'),fullPage:true});
      assert.deepEqual(row.spytial.violations,[],'rendered spatial requirements violated');
      assert.deepEqual(row.spytial.overlaps,[],'rendered node overlaps');
      row.status='PASS';
    }catch(error){row.failure=error.message;}finally{await baseline?.close();await spatial?.close();}
  }
}finally{await browser.close();writeFileSync(resolve(out,'browser-report.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));}
assert.ok(report.cases.every(c=>c.status==='PASS'),'Browser geometry acceptance failed');
