import BB from "./breadboard-core.cjs";
import adapter from "./breadboard-spytial.cjs";
function testExport(BB, exportFn) {
  let passed=0;
  const check=(v,desc)=>{if(!v)throw Error(desc);passed++;};
  const rejects=(fn,rx)=>{try{fn();}catch(e){check(rx.test(e.message),"Unexpected diagnostic: "+e.message);return;}throw Error("Expected rejection: "+rx);};
  const source=[
    "version: breadboard/v1",
    "P2.1 | place | Receipt | Result | app",
    "P1 | place | Form | Entry | app",
    "U1 | ui | Send | Submit | app | in=P1",
    "U2 | ui | Error | Retry | app | in=P1",
    "Q1 | decision | Valid? | Decision | app",
    "S1 | store | Orders | Saved | db",
    "U1 -> Q1 : control",
    "Q1 -> P2.1 : yes",
    "Q1 -> U2 : no",
    "U2 -> U1 : control",
    "Q1 -> S1 : write",
    "S1 -> P2.1 : return",
    "P2.1 -> P1 : navigate",
    ""
  ].join("\n");
  const before=BB.canonical(source),intent={journey:["P1","P2.1"],placements:[{from:"Q1",to:"S1",direction:"right"}]};
  const result=exportFn(BB,source,intent);
  check(result.gdl===exportFn(BB,source,intent).gdl,"deterministic output");
  check(BB.canonical(source)===before,"canonical model unchanged");
  check(result.layoutStatus==="UNSOLVED","no false solver success");
  const lines=result.gdl.split("\n");
  const nodes=lines.filter(x=>/^[A-Z][\w]*\[/.test(x));
  const edges=lines.filter(x=>/^[A-Z][\w]* -> [A-Z][\w]* : bb_/.test(x));
  const parsed=BB.parse(source);
  check(nodes.length===parsed.nodes.length,"node count preserved");
  check(edges.length===parsed.edges.length,"edge count preserved; no synthetic wires");
  for(const n of parsed.nodes)check(nodes.some(x=>x.startsWith(`${result.idMap[n.id]}[${n.id} · ${n.title}]`)),`missing node ${n.id}`);
  for(const e of parsed.edges)check(edges.includes(`${result.idMap[e.from]} -> ${result.idMap[e.to]} : bb_${e.kind}`),"edge missing");
  check(result.idMap["P2.1"]==="P2_1","nested stable ID mapped");
  check(lines.includes("@orientation(selector='P1 -> P2_1', directions=[directlyRight])"),"explicit journey not declaration order");
  check(lines.includes("@orientation(selector='P1 -> U1', directions=[directlyBelow])"),"place stack");
  check(lines.includes("@orientation(selector='U1 -> U2', directions=[directlyBelow])"),"affordance order");
  check(!lines.some(x=>x.startsWith("@orientation(selector=bb_")),"no global edge orientation");
  check(lines.includes("@orientation(selector='Q1 -> S1', directions=[right])"),"local placement");
  check(lines.includes("@edgeStyle(field=bb_return, lineStyle(pattern=dashed))"),"data flow styling");
  check(!exportFn(BB,source,{systemRail:false}).gdl.includes("BBDecision + BBStore"),"rail can be disabled");
  check(!exportFn(BB,source).gdl.includes("directlyRight"),"no invented primary journey");
  rejects(()=>exportFn(BB,source,{journey:["P1","P1"]}),/distinct/);
  rejects(()=>exportFn(BB,source,{journey:["P1","Q1"]}),/distinct/);
  rejects(()=>exportFn(BB,source,{placements:[{from:"Q1",to:"N99",direction:"right"}]}),/Invalid spatial placement/);
  rejects(()=>exportFn(BB,source,{placements:[{from:"Q1",to:"S1",direction:"right])\n@hideAtom"}]}),/Invalid spatial placement/);
  rejects(()=>exportFn(BB,source.replace("Receipt","Receipt] -> X[")),/Unsupported Spytial display label/);
  rejects(()=>exportFn(BB,source.replace("in=P1","in=P99")),/missing place/);
  rejects(()=>exportFn(BB,source,{unknown:true}),/Invalid spatial intent/);
  return {passed,source,intent,gdl:result.gdl};
}
const result=testExport(BB,(_core,source,intent)=>adapter.exportSpytial(source,intent));
console.log("Spytial projection: "+result.passed+" checks passed (solver not invoked)");
