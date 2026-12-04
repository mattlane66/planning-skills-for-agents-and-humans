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
   if(!s||!str(s.id)||states.has(s.id)||!sourceIds(s.source)||!str(s.meaning)||typeof s.terminal!=="boolean")fail("Invalid state");
   states.set(s.id,s); transitions.set(s.id,[]);gaps.set(s.id,[]);
 }
 if(!states.size||states.size>300||!states.has(spec.initial))fail("Invalid initial state or state count");
 const ts=arr(spec.transitions,"Transitions required");if(ts.length>1500)fail("Too many transitions");
 const seen=new Set();
 for(const t of ts){
   if(!t||!states.has(t.from)||!states.has(t.to)||!by.has(t.event)||!str(t.reason)||!Array.isArray(t.path)||!t.path.length)fail("Invalid transition");
   const p=t.path.map(k=>wires.get(k));
   if(p.some(e=>!e)||p[0].from!==t.event||p.some((e,i)=>i>0&&p[i-1].to!==e.from))fail("Unbacked or disconnected transition");
   const end=p[p.length-1].to;
   if(!states.get(t.to).source.includes(end))fail("Transition endpoint must support destination");
   const key=JSON.stringify([t.from,t.event,t.to,t.path]);if(seen.has(key))fail("Duplicate transition");seen.add(key);
   if(states.get(t.from).terminal)fail("Terminal state has outgoing transition");
   transitions.get(t.from).push(t);
 }
 for(const x of arr(spec.gaps,"Explicit gap list required")){
   if(!x||!states.has(x.state)||!str(x.question)||!sourceIds(x.source))fail("Invalid gap");
   gaps.get(x.state).push(x);
 }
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
 return {status:issues.length?"FINDINGS":frontier.length?"INCOMPLETE":"NO_FINDINGS_IN_ABSTRACTION",explored:cursor,frontier,unreachable:[...states.keys()].filter(x=>!visited.has(x)),issues,authority:"derived-only",limitations:"Finite declared state abstraction; no proof of semantic completeness or implementation."};
}
module.exports={explore:(src,spec,limit)=>buildPlayback(BB,src,spec,limit)};
