"use strict";
function gradeStudy(study,rows){
 const bad=m=>{throw Error(m)};
 if(!study||!study.arms||!Array.isArray(study.cases)||!Number.isInteger(study.trials)||study.trials<1||!["model","human"].includes(study.reviewerType))bad("Invalid study");
 const arms=["A","B","C"];
 if(Object.keys(study.arms).length!==3||arms.some(a=>!/^[0-9a-f]{40}$/.test(study.arms[a]))||new Set(Object.values(study.arms)).size!==3)bad("Freeze three distinct revisions");
 const cases=new Map();
 for(const c of study.cases){
  if(!c||typeof c.id!=="string"||!c.id||cases.has(c.id)||!Array.isArray(c.facts)||!c.facts.length)bad("Invalid case");
  const f=new Map();for(const x of c.facts){if(!x||typeof x.id!=="string"||!x.id||f.has(x.id)||typeof x.expected!=="string"||!x.expected.trim()||typeof x.source!=="string"||!x.source.trim()||typeof x.critical!=="boolean")bad("Invalid key");f.set(x.id,x)}cases.set(c.id,f);
 }
 if(!cases.size||!Array.isArray(rows))bad("No cases or results");
 const seen=new Map(),reviewerExposure=new Set(),reviewerType=study.reviewerType;
 const finite=x=>typeof x==="number"&&Number.isFinite(x)&&x>=0;
 for(const x of rows){
  if(!x||!cases.has(x.case)||!arms.includes(x.arm)||!Number.isInteger(x.trial)||x.trial<1||x.trial>study.trials||x.reviewerType!==reviewerType||x.blind!==true||typeof x.reviewer!=="string"||!x.reviewer.trim()||!/^[0-9a-f]{64}$/.test(x.outputHash)||!finite(x.seconds)||!(x.tokens===null||Number.isInteger(x.tokens)&&x.tokens>=0)||!Number.isInteger(x.invented)||x.invented<0||!Number.isInteger(x.criticalViolations)||x.criticalViolations<0||!Array.isArray(x.facts))bad("Invalid or unblinded result");
  const id=JSON.stringify([x.case,x.trial,x.arm]);if(seen.has(id))bad("Duplicate trial");
  const exposure=JSON.stringify([x.case,x.reviewer]);if(reviewerExposure.has(exposure))bad("Reviewer repeated case exposure");reviewerExposure.add(exposure);
  const key=cases.get(x.case), used=new Set();let correct=0,contradictory=0,criticalMisses=0;
  for(const fact of x.facts){if(!fact||!key.has(fact.id)||used.has(fact.id)||!["correct","missing","contradictory"].includes(fact.status)||typeof fact.evidence!=="string"||!fact.evidence.trim())bad("Invalid adjudication");used.add(fact.id);if(fact.status==="correct")correct++;else if(key.get(fact.id).critical)criticalMisses++;if(fact.status==="contradictory")contradictory++}
  if(used.size!==key.size)bad("Incomplete fact adjudication");
  seen.set(id,{...x,correct,total:key.size,contradictory,critical:criticalMisses+x.criticalViolations,coverage:correct/key.size});
 }
 const pairs=[];
 for(const c of cases.keys())for(let trial=1;trial<=study.trials;trial++){
  const group=arms.map(a=>seen.get(JSON.stringify([c,trial,a])));if(group.some(x=>!x))bad("Missing paired trial");pairs.push(group);
 }
 const perArm=Object.fromEntries(arms.map((a,i)=>{const xs=pairs.map(g=>g[i]),sum=k=>xs.reduce((s,x)=>s+x[k],0);return[a,{attempts:xs.length,correct:sum("correct"),total:sum("total"),coverage:sum("correct")/sum("total"),contradictory:sum("contradictory"),invented:sum("invented"),critical:sum("critical"),seconds:sum("seconds"),tokens:xs.every(x=>x.tokens!==null)?sum("tokens"):null}]}));
 const deltas={};for(const [a,i] of [["B",1],["C",2]]){const xs=pairs.map(g=>({case:g[0].case,trial:g[0].trial,coverage:g[i].coverage-g[0].coverage,critical:g[i].critical-g[0].critical,invented:g[i].invented-g[0].invented,contradictory:g[i].contradictory-g[0].contradictory,seconds:g[i].seconds-g[0].seconds}));deltas[a+"-A"]={meanCoverage:xs.reduce((s,x)=>s+x.coverage,0)/xs.length,pairs:xs}}
 return {reviewerType,perArm,deltas,limitations:"Adjudicated input only; no verification of actual blinding, source truth, or general effectiveness."};
}
module.exports={gradeStudy};
if(require.main===module){try{const fs=require("node:fs");const [a,b]=process.argv.slice(2);if(!a||!b)throw Error("Usage: node evals/breadboard-study.cjs study.json adjudicated.json");console.log(JSON.stringify(gradeStudy(JSON.parse(fs.readFileSync(a,"utf8")),JSON.parse(fs.readFileSync(b,"utf8"))),null,2))}catch(e){console.error(e.message);process.exitCode=2}}
