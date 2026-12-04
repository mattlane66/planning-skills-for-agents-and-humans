import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import BB from './breadboard-core.cjs';
import adapter from './breadboard-spytial.cjs';
import { makePreview } from './breadboard-spytial-preview.mjs';
import { nativePage,nativeBreadboard } from './breadboard-native-spatial.mjs';
import { scenarioFixtures,repositoryFixtures } from './breadboard-spytial-fixtures.mjs';
import { projectScenario } from './breadboard-spytial-scope.mjs';
const depsRoot=resolve(process.argv[2]),out=resolve(process.argv[3]);
const deps=createRequire(resolve(depsRoot,'package.json'));
const {chromium}=deps('playwright-core');
mkdirSync(out,{recursive:true});
const src=readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.dsl',import.meta.url),'utf8');
const intent=JSON.parse(readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.intent.json',import.meta.url),'utf8'));
const cases=[{name:'retry-cycle',source:src,intent},...scenarioFixtures,...repositoryFixtures];
const report={schema:1,scope:'Native visual grammar pilot, not production Shaping Board integration. Browser-native screen check at natural scale; geometry comes from actual Spytial engine.',cases:[]};
const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||'/usr/bin/google-chrome',headless:true,args:['--no-sandbox']});
try{
 for(const item of cases){
  let staging,page;const row={name:item.name,status:'FAIL'};report.cases.push(row);
  try{
   const scenario=item.wires?item:null,projection=scenario?projectScenario(item.source,scenario):null;
   const source=projection?.source??item.source,graph=BB.parse(source),view=adapter.exportSpytial(source,item.intent);
   const full=BB.canonical(item.source);
   const pilot=resolve(out,'native-staging.html');
   writeFileSync(pilot,await makePreview(depsRoot,item.source,item.intent,scenario));
   staging=await browser.newPage({viewport:{width:1400,height:1000}});
   await staging.route(/^https?:\/\//,r=>r.abort());
   await staging.goto(pathToFileURL(pilot).href);
   await staging.waitForFunction(()=>['ready','error'].includes(document.querySelector('#status').dataset.state),{},{timeout:30000});
   assert.equal(await staging.locator('#status').getAttribute('data-state'),'ready',await staging.locator('#status').textContent());
   const geometry=await staging.evaluate(map=>{
    const graph=window.pilot.graph,root=graph.shadowRoot;
    const ids=Object.fromEntries(Object.entries(map).map(([k,v])=>[v,k]));
    const sample=el=>{const m=el.getScreenCTM(),length=el.getTotalLength(),count=Math.max(2,Math.ceil(length/2));return Array.from({length:count+1},(_,i)=>{const p=el.getPointAtLength(length*i/count).matrixTransform(m);return {x:p.x,y:p.y};});};
    // Undo the viewport camera scale. All rendered elements share the same scale.
    const rects=[...root.querySelectorAll('g.node')];
    const m=rects[0].getScreenCTM(),k=Math.hypot(m.a,m.b);
    if(!(k>0))throw Error('Invalid camera scale');
    return {nodes:rects.map(el=>{const r=el.querySelector('rect').getBoundingClientRect();return {id:ids[el.__data__.id],x:(r.x+r.width/2)/k,y:(r.y+r.height/2)/k,w:r.width/k,h:r.height/k};}),edges:[...root.querySelectorAll('g.link-group path.link')].map(el=>{const d=el.__data__;return {from:ids[d.source.id],to:ids[d.target.id],kind:(d.relName||d.label||'').replace(/^bb_/,''),points:sample(el).map(p=>({x:p.x/k,y:p.y/k}))};})};
   },view.idMap);
   const file=resolve(out,item.name+'-native.html');
   writeFileSync(file,nativePage(graph,geometry,projection?.scope));
   assert.throws(()=>nativeBreadboard(graph,{...geometry,edges:geometry.edges.slice(1)}),/does not match/);
   assert.equal(BB.canonical(item.source),full);
   page=await browser.newPage({viewport:{width:1400,height:1000}});
   await page.route(/^https?:\/\//,r=>r.abort());
   await page.goto(pathToFileURL(file).href);
   await page.evaluate(()=>document.fonts.ready);
   const rendered=await page.evaluate(()=>{
    const svg=document.querySelector('svg.native-breadboard');
    const ns=[...svg.querySelectorAll('g.element')];
    return {nodes:ns.map(g=>({id:g.dataset.id,kind:g.dataset.kind,parent:g.dataset.parent,title:g.querySelector('.title').textContent,boxed:g.querySelectorAll('rect').length,underlined:g.querySelectorAll('.place-rule').length,actualWidth:g.querySelector('.title').getComputedTextLength(),availableWidth:Number(g.querySelector('.title').dataset.width),font:parseFloat(getComputedStyle(g.querySelector('.title')).fontSize)})),edges:[...svg.querySelectorAll('g.wire')].map(g=>({from:g.dataset.from,to:g.dataset.to,kind:g.dataset.kind,dashed:g.querySelector('path').hasAttribute('stroke-dasharray')})),width:svg.width.baseVal.value,height:svg.height.baseVal.value,generic:document.querySelectorAll('webcola-cnd-graph').length};
   });
   assert.equal(rendered.generic,0,'generic graph must not be visible or present');
   assert.deepEqual(rendered.nodes.map(n=>n.id),graph.nodes.map(n=>n.id));
   for(const n of rendered.nodes){const original=graph.nodes.find(x=>x.id===n.id);assert.equal(n.title,original.title);assert.equal(n.parent,original.parent||'');assert.equal(n.boxed,n.kind==='store'?1:0);assert.equal(n.underlined,n.kind==='place'?1:0);assert.ok(n.font>=14);}
   const key=e=>[e.from,e.to,e.kind].join('|');
   assert.deepEqual(rendered.edges.map(key).sort(),graph.edges.map(key).sort());
   for(const e of rendered.edges)assert.equal(e.dashed,['read','write','return','show'].includes(e.kind));
   row.width=rendered.width;row.height=rendered.height;row.nodes=rendered.nodes.length;row.wires=rendered.edges.length;
   row.labelOverflows=rendered.nodes.filter(n=>n.actualWidth>n.availableWidth+1).map(n=>({id:n.id,actual:n.actualWidth,available:n.availableWidth}));
   row.fitsViewport=rendered.width<=1352&&rendered.height<=820;
   await page.screenshot({path:resolve(out,item.name+'-native.png'),fullPage:false,animations:'disabled'});
   writeFileSync(resolve(out,item.name+'-native-geometry.json'),JSON.stringify(geometry,null,2));
   assert.deepEqual(row.labelOverflows,[],'native text exceeds reserved geometry');
   assert.ok(row.fitsViewport,'native overview requires scrolling; composition gate remains open');
   row.status='PASS';
  }catch(e){row.failure=e.message;}finally{await staging?.close();await page?.close();}
 }
}finally{await browser.close();writeFileSync(resolve(out,'native-report.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));}
assert.ok(report.cases.every(c=>c.status==='PASS'),'Native visual acceptance failed');
