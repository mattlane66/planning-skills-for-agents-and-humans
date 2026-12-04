import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { createRequire } from 'node:module';
import BB from './breadboard-core.cjs';
import adapter from './breadboard-spytial.cjs';
import {repositoryFixtures} from './breadboard-spytial-fixtures.mjs';

// Run from a temporary npm install, not from the production portal.
const deps = createRequire(resolve(process.argv[2], 'package.json'));
const {compileSpytialGdl,solveSpytialGdl,sourceDiagnostics} = await import(deps.resolve('spytial-gdl'));
// createRequire.resolve selects the require export (browser global bundle).
// Resolve the pinned package's documented ESM import target instead.
const core = await import(resolve(dirname(deps.resolve('spytial-core/global')), '../esm/index.mjs'));
const output=resolve(process.argv[3]);
mkdirSync(output,{recursive:true});
const fixture=readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.dsl',import.meta.url),'utf8');
const intent=JSON.parse(readFileSync(new URL('../../examples/visual-breadboard/spatial-pilot.intent.json',import.meta.url),'utf8'));
const cases=[
  {name:'retry-cycle', source:fixture, intent},
  {name:'reverse-declaration', source:fixture.split('\n').filter(Boolean).slice(1).reverse().reduce((s,l)=>s+l+'\n',BB.VERSION+'\n'),intent},
  {name:'rail-disabled',source:fixture,intent:{...intent,systemRail:false}},
  ...repositoryFixtures,
  {name:'contradictory-journey',source:fixture,intent:{...intent,placements:[...intent.placements,{from:'P2.1',to:'P1',direction:'right'}]},conflict:true},
];
const report={schema:1,engine:'spytial-gdl@0.7.2 / spytial-core@6.8.4',scope:'headless compile, solver diagnostics and parsed graph fidelity; no browser geometry or comprehension claims',cases:[]};
for(const item of cases){
  const row={name:item.name,status:'FAIL'};
  report.cases.push(row);
  try{
    const graph=BB.parse(item.source);
    assert.deepEqual(graph.err,[]);
    const view=adapter.exportSpytial(item.source,item.intent);
    writeFileSync(resolve(output,item.name+'.gdl'),view.gdl);
    const compiled=compileSpytialGdl(view.gdl);
    row.sourceDiagnostics=sourceDiagnostics(compiled.annotationErrors,compiled.parseErrors);
    assert.equal(compiled.ok,true,compiled.reason);
    assert.deepEqual(row.sourceDiagnostics,[]);
    assert.deepEqual([...compiled.parsed.nodes.keys()].sort(),Object.values(view.idMap).sort());
    for(const n of graph.nodes)assert.equal(compiled.parsed.nodes.get(view.idMap[n.id]).label,n.id+' · '+n.title,'display label fidelity');
    const expected=graph.edges.map(e=>[view.idMap[e.from],view.idMap[e.to],'bb_'+e.kind].join('|')).sort();
    assert.deepEqual(compiled.parsed.edges.map(e=>[e.source,e.target,e.label].join('|')).sort(),expected);
    row.nodes=graph.nodes.length;row.edges=graph.edges.length;
    const start=performance.now();
    const solved=solveSpytialGdl(core,compiled);
    row.elapsedMs=performance.now()-start;
    row.engineDiagnostics=solved.diagnostics;
    row.error=solved.error?.message??null;
    row.selectorErrors=solved.selectorErrors;
    row.hasLayout=!!solved.layout;
    assert.deepEqual(solved.selectorErrors,[]);
    if(item.conflict){
      // A genuine conflict, not a syntax error or empty selector, must be observable.
      assert.ok(solved.error,'contradiction was not diagnosed by the solver');
    }else{
      assert.equal(solved.error,null);
      assert.deepEqual(solved.diagnostics,[]);
      assert.ok(solved.layout,'missing layout');
      row.layoutNodeCount=solved.layout.nodes?.length;
      assert.equal(row.layoutNodeCount,graph.nodes.length);
    }
    row.status='PASS';
  }catch(error){row.failure=error.message;}
}
writeFileSync(resolve(output,'report.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));
assert.ok(report.cases.every(c=>c.status==='PASS'),'Spytial headless acceptance failed');
