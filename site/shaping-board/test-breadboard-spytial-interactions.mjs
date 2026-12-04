import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import BB from './breadboard-core.cjs';
import adapter from './breadboard-spytial.cjs';
import {makePreview} from './breadboard-spytial-preview.mjs';

const depsRoot=resolve(process.argv[2]),out=resolve(process.argv[3]);
const deps=createRequire(resolve(depsRoot,'package.json'));
const {chromium}=deps('playwright-core');
mkdirSync(out,{recursive:true});
const src=readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.dsl',import.meta.url),'utf8');
const intent=JSON.parse(readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.intent.json',import.meta.url),'utf8'));
const base=BB.parse(src),view=adapter.exportSpytial(src,intent);
const rev=BB.patch(src,{kind:'BreadboardPatch',schema_version:1,base_dsl:BB.canonical(src),operations:[
  {op:'add_node',node:{id:'N1',kind:'nonui',title:'Send receipt',detail:'Notify after save',system:'backend'}},
  {op:'add_edge',from:'S1',to:'N1',kind:'control'}
]});
const revisionIntent={...intent,placements:[...intent.placements,{from:'S1',to:'N1',direction:'right'}]};
const revised=adapter.exportSpytial(rev.dsl,revisionIntent);
const report={schema:1,scope:'Real Chromium interaction check; synthetic revision, not the Shaping Board patch-review UI',cases:[]};
const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||'/usr/bin/google-chrome',headless:true,args:['--no-sandbox']});
async function open(source,spatialIntent,name){
  const file=resolve(out,name+'.html');
  writeFileSync(file,await makePreview(depsRoot,source,spatialIntent));
  const page=await browser.newPage({viewport:{width:1400,height:1000}});
  await page.route(/^https?:\/\//,r=>r.abort());
  await page.goto(pathToFileURL(file).href);
  await page.waitForFunction(()=>['ready','error'].includes(document.querySelector('#status').dataset.state),{},{timeout:30000});
  assert.equal(await page.locator('#status').getAttribute('data-state'),'ready',await page.locator('#status').textContent());
  return page;
}
const positions=page=>page.evaluate(()=>window.pilot.graph.getNodePositions());
const keys=xs=>xs.map(n=>n.id).sort();
function displacement(before,after){
  const map=new Map(after.map(n=>[n.id,n]));
  const delta=before.map(n=>({x:map.get(n.id).x-n.x,y:map.get(n.id).y-n.y}));
  const mx=delta.reduce((a,b)=>a+b.x,0)/delta.length,my=delta.reduce((a,b)=>a+b.y,0)/delta.length;
  return Math.sqrt(delta.reduce((s,d)=>s+(d.x-mx)**2+(d.y-my)**2,0)/delta.length);
}
async function checkGeometry(page,graph,intent,idMap){
  const geom=await page.evaluate(map=>{
    const g=window.pilot.graph,root=g.shadowRoot;
    const ids=Object.fromEntries(Object.entries(map).map(([k,v])=>[v,k]));
    const nodes=[...root.querySelectorAll('g.node')].map(e=>{const r=e.querySelector('rect').getBoundingClientRect();return {id:ids[e.__data__.id],x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height};});
    const edges=[...root.querySelectorAll('g.link-group path.link')].map(e=>{const d=e.__data__;return [ids[d.source.id],ids[d.target.id],(d.relName||d.label||'').replace(/^bb_/,'')].join('|');});
    return {nodes,edges};
  },idMap);
  assert.deepEqual(geom.nodes.map(n=>n.id).sort(),graph.nodes.map(n=>n.id).sort());
  assert.deepEqual(geom.edges.sort(),graph.edges.map(e=>[e.from,e.to,e.kind].join('|')).sort());
  const by=new Map(geom.nodes.map(n=>[n.id,n]));
  const rule=(a,b,dir)=>{
    const p=by.get(a),q=by.get(b),dx=q.x-p.x,dy=q.y-p.y;
    const lx=(q.x-q.w/2)-(p.x-p.w/2),ty=(q.y-q.h/2)-(p.y-p.h/2);
    assert.ok({right:dx>1,left:dx< -1,below:dy>1,above:dy< -1,directlyRight:dx>1&&Math.abs(ty)<=2,directlyLeft:dx< -1&&Math.abs(ty)<=2,directlyBelow:dy>1&&Math.abs(lx)<=2,directlyAbove:dy< -1&&Math.abs(lx)<=2}[dir],a+' '+dir+' '+b);
  };
  for(let i=1;i<intent.journey.length;i++)rule(intent.journey[i-1],intent.journey[i],'directlyRight');
  for(const p of graph.nodes.filter(n=>n.kind==='place')){
    const stack=[p.id,...graph.nodes.filter(n=>n.kind==='ui'&&n.parent===p.id).map(n=>n.id)];
    for(let i=1;i<stack.length;i++)rule(stack[i-1],stack[i],'directlyBelow');
  }
  if(intent.systemRail!==false)for(const a of graph.nodes.filter(n=>['ui','place'].includes(n.kind)))for(const b of graph.nodes.filter(n=>!['ui','place'].includes(n.kind)))rule(a.id,b.id,'below');
  for(const p of intent.placements||[])rule(p.from,p.to,p.direction);
  for(let i=0;i<geom.nodes.length;i++)for(let j=i+1;j<geom.nodes.length;j++){
    const a=geom.nodes[i],b=geom.nodes[j];
    assert.ok(Math.min(a.x+a.w/2,b.x+b.w/2)-Math.max(a.x-a.w/2,b.x-b.w/2)<=1||Math.min(a.y+a.h/2,b.y+b.h/2)-Math.max(a.y-a.h/2,b.y-b.h/2)<=1,'node overlap '+a.id+' / '+b.id);
  }
  return geom;
}
async function run(name,fn){const row={name,status:'FAIL'};report.cases.push(row);try{await fn(row);row.status='PASS';}catch(e){row.failure=e.message;}}
try{
 await run('repeatability',async row=>{
  const a=await open(src,intent,'interaction-original'),b=await open(src,intent,'interaction-repeat');
  try{const x=await positions(a),y=await positions(b);assert.deepEqual(keys(x),keys(y));row.translationAdjustedRms=displacement(x,y);assert.ok(row.translationAdjustedRms<=2,'repeat drift exceeds 2 graph units');await checkGeometry(b,base,intent,view.idMap);}finally{await a.close();await b.close();}
 });
 await run('constrained-real-drag',async row=>{
  const page=await open(src,intent,'interaction-drag');
  try{
   const before=await positions(page);
   const target=await page.evaluate(()=>{const root=window.pilot.graph.shadowRoot;const el=[...root.querySelectorAll('g.node')].find(e=>e.__data__.id==='U1');const r=el.querySelector('rect').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};});
   await page.evaluate(()=>{window.dragEnd=null;window.pilot.graph.addEventListener('node-drag-end',e=>{window.dragEnd=e.detail;},{once:true});});
   await page.mouse.move(target.x,target.y);await page.mouse.down();await page.mouse.move(target.x+90,target.y+25,{steps:12});await page.mouse.up();
   await page.waitForFunction(()=>window.dragEnd?.id==='U1',{},{timeout:8000});
   await page.waitForTimeout(1000);
   row.event=await page.evaluate(()=>window.dragEnd);const after=await positions(page);assert.deepEqual(keys(before),keys(after));
   row.movement=Math.hypot(row.event.current.x-row.event.previous.x,row.event.current.y-row.event.previous.y);
   assert.ok(row.movement>1,'drag event but no movement');
   await checkGeometry(page,base,intent,view.idMap);
   await page.screenshot({path:resolve(out,'interaction-drag.png'),animations:'disabled'});
  }finally{await page.close();}
 });
 await run('revision-continuity',async row=>{
  const warm=await open(src,intent,'interaction-revision-before'),fresh=await open(rev.dsl,revisionIntent,'interaction-revision-fresh');
  try{
   const before=await positions(warm),cold=await positions(fresh);
   await warm.evaluate(async gdl=>{
    const {graph,renderSpytialGdl}=window.pilot;
    const done=new Promise((res,rej)=>{const timeout=setTimeout(()=>rej(Error('revision layout timeout')),20000);graph.addEventListener('layout-complete',e=>{if(e.detail.nodePositions.length===7){clearTimeout(timeout);res();}});});
    const r=await renderSpytialGdl(graph,gdl,{preservePositions:true});
    if(!r.applied||r.error||r.diagnostics.length)throw Error(r.error?.message||JSON.stringify(r.diagnostics));
    await done;await new Promise(r=>setTimeout(r,450));
   },revised.gdl);
   const after=await positions(warm);
   assert.deepEqual(keys(after),Object.values(revised.idMap).sort());
   row.warmRms=displacement(before,after);row.freshRms=displacement(before,cold);
   await checkGeometry(warm,BB.parse(rev.dsl),revisionIntent,revised.idMap);
   await warm.screenshot({path:resolve(out,'interaction-revision-after.png'),animations:'disabled'});
   assert.ok(row.warmRms<=row.freshRms+2,'warm layout moves existing nodes more than fresh layout');
  }finally{await warm.close();await fresh.close();}
 });
}finally{await browser.close();writeFileSync(resolve(out,'interaction-report.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));}
assert.ok(report.cases.every(c=>c.status==='PASS'),'Interaction acceptance failed');
