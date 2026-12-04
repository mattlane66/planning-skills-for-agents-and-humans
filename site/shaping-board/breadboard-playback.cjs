"use strict";
// Optional finite abstraction; never changes breadboard/v1 or grants authority.
const BB=require("./breadboard-core.cjs");
function buildPlayback(BB,src,spec,limit=1000){
 const fail=m=>{throw Error(m)};
 const arr=(x,m)=>{if(!Array.isArray(x))fail(m);return x};
 const canon=BB.canonical(src),g=BB.parse(canon);
 if(!spec||spec.kind!=="BreadboardPlayback"||spec.version!==1||spec.base_dsl!==canon)fail("Stale or invalid playback");
 if(!Number.isInteger(limit)||limit<1||limit>10000)fail("Invalid exploration bound");
 const by=new Map(g.nodes.map(n=>[n.id,n])), wires=new Map(g.edges.map(e=>[e.from+" "+e.kind+" "+e.to,e]));
 const states=new Map(), transitions=new Map(), gaps=new Map();
 const str=x=>typeof x==="string"&&x.trim().length>0;
 const sourceIds=ids=>arr(ids,"Source IDs required").length>0&&ids.every(id=>by.has(id));
 for(const s of arr(spec.states,"States required")){
   if(!s||!str(s.id)||states.has(s.id)||!sourceIds(s.source)||!str(s.meaning)||typeof s.terminal!=="boolean"||!Array.isArray(s.events)||new Set(s.events).size!==s.events.length||s.events.some(e=>!by.has(e)))fail("Invalid state");
   if(s.terminal&&s.events.length)fail("Terminal state declares available events");
   for(const id of s.events){const event=by.get(id);if(event.kind==="ui"&&!s.source.includes(event.parent))fail("User action outside source place");}
   states.set(s.id,s); transitions.set(s.id,[]);gaps.set(s.id,[]);
 }
 if(!states.size||states.size>300||!states.has(spec.initial))fail("Invalid initial state or state count");
 const ts=arr(spec.transitions,"Transitions required");if(ts.length>1500)fail("Too many transitions");
 const seen=new Set();
 for(const t of ts){
   if(!t||!states.has(t.from)||!states.has(t.to)||!by.has(t.event)||!str(t.reason)||!Array.isArray(t.path)||!t.path.length)fail("Invalid transition");
   if(!states.get(t.from).events.includes(t.event))fail("Event unavailable in source state");
   const event=by.get(t.event);if(event.kind==="ui"&&!states.get(t.from).source.includes(event.parent))fail("User action outside source place");
   const p=t.path.map(k=>wires.get(k));
   if(p.some(e=>!e)||p[0].from!==t.event||p.some((e,i)=>i>0&&p[i-1].to!==e.from))fail("Unbacked or disconnected transition");
   // A playback transition is a single explicit event, not an instruction
   // to perform the next human action. Keep intervening visible steps as
   // separate states/events, consistent with the interaction projection.
   if(p.slice(0,-1).some(e=>["place","ui"].includes(by.get(e.to).kind)))fail("Playback path hides intervening visible interaction");
   // As in the visual projection, one event cannot select opposite branches
   // of the same decision. Model a later re-evaluation as a separate event
   // and state, rather than silently collapsing contradictory outcomes.
   const branches=new Map();
   for(const e of p)if(e.kind==="yes"||e.kind==="no"){
     if(branches.has(e.from)&&branches.get(e.from)!==e.kind)fail("Playback path contradicts decision branch: "+e.from);
     branches.set(e.from,e.kind);
   }
   const end=p[p.length-1].to;
   if(!states.get(t.to).source.includes(end))fail("Transition endpoint must support destination");
   const key=JSON.stringify([t.from,t.event,t.to,t.path]);if(seen.has(key))fail("Duplicate transition");seen.add(key);
   if(states.get(t.from).terminal)fail("Terminal state has outgoing transition");
   transitions.get(t.from).push(t);
 }
 for(const x of arr(spec.gaps,"Explicit gap list required")){
   if(!x||!states.has(x.state)||!str(x.question)||!sourceIds(x.source)||(x.event!==undefined&&!states.get(x.state).events.includes(x.event)))fail("Invalid gap");
   gaps.get(x.state).push(x);
 }
 for(const s of states.values())for(const event of s.events)if(!transitions.get(s.id).some(t=>t.event===event)&&!gaps.get(s.id).some(gap=>gap.event===event))fail("Declared event has no transition or explicit gap: "+s.id+" / "+event);
 const properties=arr(spec.forbidden,"Forbidden-state property list required");
 for(const p of properties)if(!p||!states.has(p.state)||!str(p.requirement)||!str(p.reason))fail("Invalid forbidden-state property");
 const queue=[{state:spec.initial,trace:[]}], visited=new Set([spec.initial]), issues=[]; let cursor=0;
 while(cursor<queue.length&&cursor<limit){
   const {state,trace}=queue[cursor++],s=states.get(state),out=transitions.get(state);
   for(const p of properties.filter(x=>x.state===state))issues.push({kind:"forbidden",state,requirement:p.requirement,trace});
   for(const gap of gaps.get(state))issues.push({kind:"gap",state,question:gap.question,trace});
   if(!s.terminal&&!out.length&&!gaps.get(state).length)issues.push({kind:"dead-end",state,trace});
   for(const t of out)if(!visited.has(t.to)){visited.add(t.to);queue.push({state:t.to,trace:[...trace,{from:t.from,event:t.event,to:t.to,path:[...t.path]}]});}
 }
 const frontier=queue.slice(cursor).map(x=>x.state);
 return {status:issues.length?"FINDINGS":frontier.length?"INCOMPLETE":"NO_FINDINGS_IN_ABSTRACTION",explored:cursor,frontier,unreachable:frontier.length?null:[...states.keys()].filter(x=>!visited.has(x)),notDiscovered:[...states.keys()].filter(x=>!visited.has(x)),issues,authority:"derived-only",limitations:"Finite declared state abstraction; no proof of semantic completeness or implementation."};
}
function choices(BB,src,spec,history=[]){
 buildPlayback(BB,src,spec);
 if(!Array.isArray(history)||history.length>1000)throw Error("Invalid playback history");
 let state=spec.initial;
 const trace=[];
 for(const index of history){
   const next=spec.transitions.filter(t=>t.from===state);
   if(!Number.isInteger(index)||index<0||index>=next.length)throw Error("Unavailable transition at "+state);
   const t=next[index];trace.push({...t,path:[...t.path]});state=t.to;
 }
 const by=new Map(BB.parse(src).nodes.map(n=>[n.id,n]));
 const s=spec.states.find(s=>s.id===state);
 return {state,meaning:s.meaning,terminal:s.terminal,trace,choices:spec.transitions.filter(t=>t.from===state).map((t,index)=>({index,event:t.event,action:by.get(t.event).title,to:t.to,reason:t.reason,path:[...t.path]})),gaps:spec.gaps.filter(g=>g.state===state),authority:"derived-only"};
}
module.exports={explore:(src,spec,limit)=>buildPlayback(BB,src,spec,limit),choices:(src,spec,history)=>choices(BB,src,spec,history)};
if(require.main===module){
 try{
   const fs=require("node:fs"),[model,abstraction,mode,...rest]=process.argv.slice(2);
   if(!model||!abstraction||!["explore","play"].includes(mode)||rest.length>1)throw Error("Usage: node breadboard-playback.cjs MODEL.dsl ABSTRACTION.json explore [bound] | play [JSON history]");
   const src=fs.readFileSync(model,"utf8"),spec=JSON.parse(fs.readFileSync(abstraction,"utf8"));
   const result=mode==="explore"?module.exports.explore(src,spec,rest.length?Number(rest[0]):undefined):module.exports.choices(src,spec,rest.length?JSON.parse(rest[0]):[]);
   console.log(JSON.stringify(result,null,2));
 }catch(e){console.error(e.message);process.exitCode=2;}
}

