import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import BB from './breadboard-core.cjs';
import adapter from './breadboard-spytial.cjs';
import {projectScenario} from './breadboard-spytial-scope.mjs';

// Local/offline review artifact. Bundled code is from the isolated pinned install;
// the canonical model is inert JSON, not executable script or HTML.
export async function makePreview(depsRoot,source,intent={},scenario=null){
  const deps=createRequire(resolve(depsRoot,'package.json'));
  const {build}=deps('esbuild');
  const graph=BB.parse(source);
  if(graph.err.length)throw Error(graph.err.join('; '));
  const projected=scenario?projectScenario(source,scenario):null;
  const view=adapter.exportSpytial(projected?.source??source,intent);
  const payload={scope:projected?.scope??null,gdl:view.gdl,nodes:graph.nodes.map(({id,kind,title,detail,system,parent})=>({id,kind,title,detail,system,parent})),edges:graph.edges.map(({from,to,kind})=>({from,to,kind}))};
  const sourceJs=`
import {mountGraph,renderSpytialGdl} from 'spytial-gdl';
const model=JSON.parse(document.getElementById('model').textContent);
const status=document.getElementById('status');
if(model.scope){document.getElementById('heading').textContent=model.scope.name;document.getElementById('scope').textContent=model.scope.summary+' This focused view omits '+model.scope.omittedNodes+' nodes and '+model.scope.omittedWires+' wires; the complete canonical model is below.';}
else document.getElementById('scope').textContent='Full model view. Dense flows may require a focused scenario.';
const table=document.querySelector('#details tbody');
for(const n of model.nodes){
 const tr=table.insertRow();tr.dataset.id=n.id;
 for(const v of [n.id,n.kind,n.title,n.detail,n.system,n.parent||'—'])tr.insertCell().textContent=v;
}
const wires=document.querySelector('#wires tbody');
for(const e of model.edges){const tr=wires.insertRow();for(const v of [e.from,e.kind,e.to])tr.insertCell().textContent=v;}
document.getElementById('filter').addEventListener('input',e=>{
 const q=e.target.value.toLowerCase();
 for(const r of table.rows)r.hidden=!r.textContent.toLowerCase().includes(q);
});
const graph=mountGraph(document.getElementById('diagram'),{theme:'light',ariaLabel:'Experimental breadboard spatial view'});
window.pilot={graph,renderSpytialGdl};
try{
 const complete=new Promise((res,rej)=>{
  const timer=setTimeout(()=>rej(Error('layout-complete timeout')),20000);
  graph.addEventListener('layout-complete',e=>{if(e.detail.nodePositions.length){clearTimeout(timer);res(e.detail.nodePositions);}});
  graph.addEventListener('layout-error',e=>{clearTimeout(timer);rej(Error(e.detail.message));},{once:true});
 });
 const r=await renderSpytialGdl(graph,model.gdl);
 if(!r.applied||r.error||r.diagnostics.length)throw Error(r.error?.message||JSON.stringify(r.diagnostics));
 await complete;await document.fonts.ready;
 graph.resetViewToFitContent();
 // The camera fits over 300ms. Do not mark the review surface ready mid-transition.
 await new Promise(resolve=>setTimeout(resolve,450));
 status.textContent='Experimental layout · zoom to inspect · canonical details below';
 status.dataset.state='ready';
}catch(e){status.textContent='Layout failed: '+e.message;status.dataset.state='error';}
`;
  const line=sourceJs.indexOf('\nconst model');
  const bundle=await build({stdin:{contents:sourceJs.slice(0,line)+'\n(async()=>{'+sourceJs.slice(line)+'\n})().catch(console.error);',resolveDir:depsRoot},bundle:true,format:'iife',write:false});
  const script=bytes=>'<script src="data:text/javascript;base64,'+Buffer.from(bytes).toString('base64')+'"></script>';
  return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Breadboard spatial review</title><style>body{font:15px system-ui,sans-serif;color:#17212c;margin:18px;background:#fff}h1{font-size:22px;margin:0 0 6px}h2{font-size:17px}p{margin:0 0 10px}#diagram{width:100%;height:max(740px,80vh)}webcola-cnd-graph{display:block;width:100%;height:100%}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid #ddd;padding:8px;text-align:left;overflow-wrap:anywhere}input{font:inherit;padding:6px;margin:4px 0 12px}#status[data-state=error]{color:#a12020}section{margin-top:24px;overflow-x:auto}</style><main><h1 id="heading">Breadboard spatial review</h1><p id="scope"></p><p id="status" role="status">Solving layout…</p><div id="diagram"></div><section aria-labelledby="details-title"><h2 id="details-title">Canonical node details</h2><label for="filter">Find an ID or detail </label><input id="filter" type="search"><table id="details"><thead><tr><th>ID</th><th>Kind</th><th>Title</th><th>Detail</th><th>System</th><th>Parent</th></tr></thead><tbody></tbody></table></section><section aria-labelledby="wire-title"><h2 id="wire-title">Canonical wires</h2><table id="wires"><thead><tr><th>From</th><th>Relationship</th><th>To</th></tr></thead><tbody></tbody></table></section></main><script type="application/json" id="model">'+JSON.stringify(payload).replaceAll('<','\\u003c')+'</script>'+script(readFileSync(deps.resolve('spytial-core/global')))+script(bundle.outputFiles[0].contents)+'</html>';
}
if(process.argv[1]&&resolve(process.argv[1])===new URL(import.meta.url).pathname){
 const [deps,model,intent,out]=process.argv.slice(2);
 if(!deps||!model||!intent||!out)throw Error('Usage: node breadboard-spytial-preview.mjs deps-dir model.dsl intent.json output.html');
 writeFileSync(out,await makePreview(deps,readFileSync(model,'utf8'),JSON.parse(readFileSync(intent,'utf8'))));
}
