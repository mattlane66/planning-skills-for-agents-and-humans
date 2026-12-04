"use strict";
// Experimental, derived projection. Never changes the canonical model.
const BB=require("./breadboard-core.cjs");
function exportSpytial(BB,source,intent={}) {
  const graph=BB.parse(source);
  if(graph.err.length) throw Error(graph.err.join("; "));
  if(!intent || typeof intent!=="object" || Array.isArray(intent) || Object.keys(intent).some(k=>!["journey","placements","systemRail"].includes(k))) throw Error("Invalid spatial intent");
  const journey=intent.journey??[], placements=intent.placements??[], rail=intent.systemRail??true;
  if(!Array.isArray(journey)||!Array.isArray(placements)||typeof rail!=="boolean"||journey.length>160||placements.length>400) throw Error("Invalid spatial intent fields");
  const by=new Map(graph.nodes.map(n=>[n.id,n]));
  const id=v=>v.replaceAll(".","_");
  const types={place:"BBPlace",ui:"BBUI",nonui:"BBSystem",decision:"BBDecision",store:"BBStore"};
  const labels=graph.nodes.map(n=>{
    // Conservative pilot: never let labels inject GDL syntax, HTML or a comment.
    if(/[\[\]{}<>"'\\\x00-\x1f\x7f]/u.test(n.title)||n.title.includes("%%")) throw Error("Unsupported Spytial display label: "+n.id);
    return `${id(n.id)}[${n.id} · ${n.title}]:::${types[n.kind]}`;
  });
  const wires=graph.edges.map(e=>`${id(e.from)} -> ${id(e.to)} : bb_${e.kind}`);
  const rules=[],seen=new Set();
  const orient=(from,to,direction)=>{
    const rule=`@orientation(selector='${id(from)} -> ${id(to)}', directions=[${direction}])`;
    if(!seen.has(rule)){seen.add(rule);rules.push(rule);}
  };
  if(new Set(journey).size!==journey.length||journey.some(p=>by.get(p)?.kind!=="place"))throw Error("Journey must contain distinct known place IDs");
  for(let i=1;i<journey.length;i++)orient(journey[i-1],journey[i],"directlyRight");
  // Containment is already in the canonical model; use selectors, not fabricated edges.
  for(const p of graph.nodes.filter(n=>n.kind==="place")){
    const stack=[p.id,...graph.nodes.filter(n=>n.kind==="ui"&&n.parent===p.id).map(n=>n.id)];
    for(let i=1;i<stack.length;i++)orient(stack[i-1],stack[i],"directlyBelow");
  }
  const visible=graph.nodes.filter(n=>n.kind==="place"||n.kind==="ui");
  const hidden=graph.nodes.filter(n=>!["place","ui"].includes(n.kind));
  if(rail&&visible.length&&hidden.length){
    const sel=ns=>[...new Set(ns.map(n=>types[n.kind]))].join(" + ");
    rules.push(`@orientation(selector='(${sel(visible)}) -> (${sel(hidden)})', directions=[below])`);
  }
  for(const p of placements){
    if(!p||typeof p!=="object"||Object.keys(p).some(k=>!["from","to","direction"].includes(k))||!by.has(p.from)||!by.has(p.to)||p.from===p.to||!["above","below","left","right","directlyAbove","directlyBelow","directlyLeft","directlyRight"].includes(p.direction))throw Error("Invalid spatial placement");
    orient(p.from,p.to,p.direction);
  }
  for(const kind of ["read","write","return","show"]){
    if(graph.edges.some(e=>e.kind===kind))rules.push(`@edgeStyle(field=bb_${kind}, lineStyle(pattern=dashed))`);
  }
  return {gdl:[...labels,...wires,...rules,""].join("\n"),idMap:Object.fromEntries(graph.nodes.map(n=>[n.id,id(n.id)])),layoutStatus:"UNSOLVED"};
}
module.exports={exportSpytial:(source,intent)=>exportSpytial(BB,source,intent)};
if(require.main===module){
  const fs=require("node:fs");
  try {
    if(process.argv.length<3||process.argv.length>4)throw Error("Usage: node breadboard-spytial.cjs model.dsl [intent.json]");
    const source=fs.readFileSync(process.argv[2],"utf8");
    const intent=process.argv[3]?JSON.parse(fs.readFileSync(process.argv[3],"utf8")):{};
    process.stdout.write(module.exports.exportSpytial(source,intent).gdl);
  } catch(error){console.error(error.message);process.exitCode=1;}
}
