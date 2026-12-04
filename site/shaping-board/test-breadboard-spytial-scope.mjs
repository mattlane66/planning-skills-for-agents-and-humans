import assert from 'node:assert/strict';
import BB from './breadboard-core.cjs';
import {projectScenario} from './breadboard-spytial-scope.mjs';
import {scenarioFixtures} from './breadboard-spytial-fixtures.mjs';
for(const f of scenarioFixtures){
 const full=BB.parse(f.source),p=projectScenario(f.source,f);
 assert.equal(p.graph.edges.length,f.wires.length);
 assert.ok(p.graph.nodes.every(n=>full.nodes.some(x=>x.id===n.id)));
 assert.ok(p.graph.edges.every(e=>f.wires.includes([e.from,e.to,e.kind].join('|'))));
 assert.ok(p.graph.nodes.filter(n=>n.kind==='ui').every(n=>p.graph.nodes.some(x=>x.id===n.parent)));
 assert.equal(p.scope.omittedNodes,full.nodes.length-p.graph.nodes.length);
 assert.equal(p.scope.omittedWires,full.edges.length-p.graph.edges.length);
 assert.throws(()=>projectScenario(f.source,{...f,wires:['U99|N99|control']}),/nonexistent/);
 assert.throws(()=>projectScenario(f.source,{...f,wires:[f.wires[0],f.wires[0]]}),/Duplicate/);
}
console.log('Scenario projections: explicit wire subset, parent inclusion, omission disclosure and negative controls passed');
