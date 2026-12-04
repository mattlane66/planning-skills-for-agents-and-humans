import BB from './breadboard-core.cjs';

// A named review view of existing wires. Parent place context is included
// automatically. The complete model remains authoritative and untouched.
export function projectScenario(source,scenario){
  const graph=BB.parse(source);
  if(graph.err.length)throw Error(graph.err.join('; '));
  if(!scenario||typeof scenario.name!=='string'||!scenario.name.trim()||typeof scenario.summary!=='string'||!scenario.summary.trim()||!Array.isArray(scenario.wires)||!scenario.wires.length)throw Error('Named scenario and explicit wires required');
  const edgeKey=e=>[e.from,e.to,e.kind].join('|');
  const known=new Map(graph.edges.map(e=>[edgeKey(e),e]));
  const keys=scenario.wires.map(e=>{if(typeof e!=='string'||!known.has(e))throw Error('Scenario refers to a nonexistent canonical wire: '+e);return e;});
  if(new Set(keys).size!==keys.length)throw Error('Duplicate scenario wire');
  const ids=new Set(keys.flatMap(k=>{const e=known.get(k);return [e.from,e.to];}));
  for(const n of graph.nodes)if(ids.has(n.id)&&n.parent)ids.add(n.parent);
  const nodes=graph.nodes.filter(n=>ids.has(n.id));
  const edges=graph.edges.filter(e=>keys.includes(edgeKey(e)));
  const derived=BB.serialize({nodes,edges});
  const projected=BB.parse(derived);
  if(projected.err.length)throw Error(projected.err.join('; '));
  return {source:derived,graph:projected,scope:{name:scenario.name,summary:scenario.summary,omittedNodes:graph.nodes.length-nodes.length,omittedWires:graph.edges.length-edges.length}};
}
