/* Shaping Board breadboard/v1: a portable, deterministic, dependency-free compiler.
   Legacy diagrams remain supported by the Board's original renderer. */
"use strict";
const BreadboardCore = (() => {
  const VERSION = "version: breadboard/v1";
  const KINDS = Object.freeze({P:"place",U:"ui",N:"nonui",Q:"decision",S:"store"});
  const WIRES = new Set(["control","navigate","read","write","return","yes","no","show"]);
  const idPattern = /^[PUNQS][1-9]\d*(?:\.[1-9]\d*)?$/;
  const safeText = value => typeof value === "string" && value.length <= 500 && !/[\r\n|]/.test(value);
  const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const asNode = value => {
    const n = {id:value.id,kind:value.kind,title:value.title,detail:value.detail,system:value.system};
    if(value.kind === "ui") n.parent=value.parent;
    return n;
  };
  const asEdge = value => ({from:value.from,to:value.to,kind:value.kind});
  function isV1(src) { return typeof src === "string" && /^\s*(?:#.*\n\s*)*version:\s*breadboard\/v1\s*(?:\r?\n|$)/.test(src); }
  function validate(graph) {
    const errors=[],seen=new Set(),by=new Map(),wires=new Set();
    if(graph.nodes.length > 160 || graph.edges.length > 400) errors.push("Breadboard exceeds supported size");
    for(const n of graph.nodes){
      if(!idPattern.test(n.id||"") || KINDS[n.id?.[0]] !== n.kind) errors.push("Invalid kind or stable ID: "+String(n.id));
      if(seen.has(n.id)) errors.push("Duplicate node ID: "+n.id);
      seen.add(n.id);by.set(n.id,n);
      for(const key of ["title","detail","system"])if(!safeText(n[key]) || (key!=="detail"&&!n[key].trim()))errors.push(n.id+" has invalid "+key);
      if(n.kind==="ui"&&(!/^P[1-9]\d*(?:\.[1-9]\d*)?$/.test(n.parent||"")))errors.push(n.id+" needs an in=P# parent");
      if(n.kind!=="ui"&&n.parent!==undefined)errors.push(n.id+" cannot have a parent");
    }
    for(const n of graph.nodes)if(n.kind==="ui"&&by.get(n.parent)?.kind!=="place")errors.push(n.id+" references missing place "+n.parent);
    for(const e of graph.edges){
      const key=[e.from,e.to,e.kind].join("\u0000");
      if(!by.has(e.from)||!by.has(e.to))errors.push("Unknown node in wire "+e.from+" -> "+e.to);
      if(!WIRES.has(e.kind))errors.push("Unsupported wire type "+e.kind);
      if((e.kind==="yes"||e.kind==="no")&&by.get(e.from)?.kind!=="decision")errors.push(e.kind+" must originate at a decision: "+e.from);
      if(wires.has(key))errors.push("Duplicate wire "+e.from+" -> "+e.to+" : "+e.kind);
      wires.add(key);
    }
    return errors;
  }
  function parse(src){
    const graph={version:1,nodes:[],edges:[],groups:[],err:[]};
    if(typeof src!=="string"||src.length>100000)return {...graph,err:["Invalid or oversized breadboard source"]};
    const lines=src.split(/\r?\n/);let header=false;
    for(let i=0;i<lines.length;i++){
      const line=lines[i].trim();if(!line||line.startsWith("#"))continue;
      if(!header){header=true;if(line!==VERSION)graph.err.push("Line "+(i+1)+": expected "+VERSION);continue;}
      const edge=line.match(/^([PUNQS][1-9]\d*(?:\.[1-9]\d*)?)\s*->\s*([PUNQS][1-9]\d*(?:\.[1-9]\d*)?)\s*:\s*([a-z]+)$/);
      if(edge){graph.edges.push({from:edge[1],to:edge[2],kind:edge[3],a:edge[1],b:edge[2],l:edge[3]});continue;}
      const fields=line.split("|").map(s=>s.trim());
      if(fields.length===5||(fields.length===6&&fields[1]==="ui")){
        const [id,kind,title,detail,system,extra]=fields;
        const node={id,kind,title,detail,system};
        if(kind==="ui"){
          if(!extra||!/^in=P[1-9]\d*(?:\.[1-9]\d*)?$/.test(extra))graph.err.push("Line "+(i+1)+": UI needs in=P#");
          else node.parent=extra.slice(3);
        }else if(fields.length===6)graph.err.push("Line "+(i+1)+": only UI can specify a parent");
        graph.nodes.push({...node,i:id,k:kind,t:title,r:detail.split(";").map(s=>s.trim()).filter(Boolean),s:system,pos:[]});
      }else graph.err.push("Line "+(i+1)+": unsupported breadboard statement");
    }
    if(!header)graph.err.push("Missing "+VERSION);
    graph.err.push(...validate(graph));
    return graph;
  }
  function serialize(graph){
    return [VERSION,...graph.nodes.map(value=>{const n=asNode(value);return [n.id,n.kind,n.title,n.detail,n.system,...(n.kind==="ui"?["in="+n.parent]:[])].join(" | ");}),
      ...graph.edges.map(value=>{const e=asEdge(value);return e.from+" -> "+e.to+" : "+e.kind;})].join("\n")+"\n";
  }
  function assertValid(graph){const problems=validate(graph);if(problems.length)throw Error(problems.join("; "));return graph;}
  function canonical(src){const graph=parse(src);if(graph.err.length)throw Error(graph.err.join("; "));return serialize(graph);}
  function layout(graph){
    const rects=new Map(),places=graph.nodes.filter(n=>n.kind==="place"),inside=graph.nodes.filter(n=>n.kind==="ui");
    const others=graph.nodes.filter(n=>n.kind!=="place"&&n.kind!=="ui");
    const columns=Math.max(places.length,1);
    places.forEach((p,i)=>{
      const x=30+i*255;rects.set(p.id,{x,y:35,w:215,h:65});
      inside.filter(n=>n.parent===p.id).forEach((n,j)=>rects.set(n.id,{x:x+8,y:125+j*86,w:199,h:64}));
    });
    const userBottom=Math.max(150,...[...rects.values()].map(p=>p.y+p.h));
    const railTop=userBottom+85;
    others.forEach((n,i)=>rects.set(n.id,{x:30+(i%columns)*255,y:railTop+Math.floor(i/columns)*112,w:215,h:72}));
    const width=Math.max(300,...[...rects.values()].map(p=>p.x+p.w+35));
    const height=Math.max(240,...[...rects.values()].map(p=>p.y+p.h+65));
    return {rects,width,height};
  }
  function render(src,highlight=null,uid="breadboard"){
    const graph=parse(src);
    if(graph.err.length)return {err:graph.err,html:'<div class="wn" role="alert">'+graph.err.map(esc).join("<div></div>")+"</div>"};
    const {rects,width,height}=layout(graph),validUID=/^[a-zA-Z0-9_-]{1,40}$/.test(uid)?uid:"breadboard";
    const h=highlight instanceof Set?highlight:null;
    const nodes=graph.nodes.map(n=>{
      const p=rects.get(n.id),dim=h&&!h.has(n.id)?" dim":"",hit=h&&h.has(n.id)?" hit":"";
      const cls=n.kind==="decision"?"n q":n.kind==="store"?"n st":n.kind==="ui"?"n ui":n.kind==="nonui"?"n o":"n";
      const label=n.kind==="ui"?"UI · "+n.id:n.kind==="nonui"?"System · "+n.id:n.kind+" · "+n.id;
      return '<div class="'+cls+dim+hit+'" style="left:'+p.x+'px;top:'+p.y+'px;width:'+p.w+'px;height:'+p.h+'px"><div class="tp">'+esc(label)+'</div><div class="ti">'+esc(n.title)+'</div><div class="sub">'+esc(n.detail)+'</div></div>';
    }).join("");
    const edges=graph.edges.map(e=>{
      const a=rects.get(e.from),b=rects.get(e.to);let d,x,y;
      if(b.x>a.x+a.w/2){const mx=(a.x+a.w+b.x)/2;d='M'+(a.x+a.w)+' '+(a.y+a.h/2)+' H'+mx+' V'+(b.y+b.h/2)+' H'+b.x;x=mx;y=(a.y+a.h/2+b.y+b.h/2)/2;}
      else{const mx=a.x+a.w/2,tx=b.x+b.w/2,dy=Math.max(a.y+a.h,b.y+b.h)+22;d='M'+mx+' '+(a.y+a.h)+' V'+dy+' H'+tx+' V'+b.y;x=(mx+tx)/2;y=dy-6;}
      const active=!h||(h.has(e.from)&&h.has(e.to));
      return '<path d="'+d+'" fill="none" stroke="var(--mu)" stroke-width="1.5" opacity="'+(active?1:.15)+'" marker-end="url(#'+validUID+')"/>'+
        '<text x="'+x+'" y="'+y+'" font-size="10" fill="var(--ac)" text-anchor="middle">'+esc(e.kind)+'</text>';
    }).join("");
    const html='<div class="fb" data-w="'+width+'" data-h="'+height+'"'+(uid==="m"?' data-zm="1"':"")+'><div class="bx" style="width:'+width+'px;height:'+height+'px">'+
      '<svg width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'" xmlns="http://www.w3.org/2000/svg"><defs><marker id="'+validUID+'" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8z" fill="var(--mu)"/></marker></defs>'+edges+'</svg>'+nodes+'</div></div>';
    return {err:[],html};
  }
  function patch(src,proposal){
    if(!proposal||proposal.kind!=="BreadboardPatch"||proposal.schema_version!==1||!Array.isArray(proposal.operations)||proposal.operations.length<1||proposal.operations.length>50)throw Error("Invalid breadboard patch envelope");
    const current=canonical(src);
    if(proposal.base_dsl!==current)throw Error("Stale breadboard revision: rebase against the current model");
    const original=parse(current);
    const nodes=original.nodes.map(asNode),edges=original.edges.map(asEdge);
    for(const [index,op] of proposal.operations.entries()){
      if(!op||typeof op!=="object")throw Error("Invalid operation "+index);
      const i=nodes.findIndex(n=>n.id===op.id);
      if(op.op==="add_node"){
        const n=asNode(op.node||{});
        if(nodes.some(x=>x.id===n.id))throw Error("Node already exists: "+n.id);
        nodes.push(n);
      }else if(op.op==="update_node"){
        if(i<0)throw Error("Missing node: "+op.id);
        if(!op.set||typeof op.set!=="object"||Array.isArray(op.set)||!Object.keys(op.set).length||
           Object.keys(op.set).some(k=>!["title","detail","system","parent"].includes(k)))throw Error("Invalid update fields");
        Object.assign(nodes[i],op.set);
      }else if(op.op==="remove_node"){
        if(i<0)throw Error("Missing node: "+op.id);
        if(edges.some(e=>e.from===op.id||e.to===op.id)||nodes.some(n=>n.parent===op.id))throw Error("Remove connected wires/children before deleting "+op.id);
        nodes.splice(i,1);
      }else if(op.op==="add_edge"||op.op==="remove_edge"){
        const e=asEdge(op),j=edges.findIndex(x=>x.from===e.from&&x.to===e.to&&x.kind===e.kind);
        if(op.op==="add_edge"){if(j>=0)throw Error("Wire already exists");edges.push(e);}
        else{if(j<0)throw Error("Wire does not exist");edges.splice(j,1);}
      }else throw Error("Unsupported patch operation "+String(op.op));
    }
    const updated=assertValid({nodes,edges});
    return {dsl:serialize(updated),before:original,after:parse(serialize(updated)),changes:diff(original,updated)};
  }
  function diff(before,after){
    const items=[],map=(values,key)=>new Map(values.map(v=>[key(v),v]));
    for(const [type,keyFn,a,b] of [["node",v=>v.id,before.nodes,after.nodes],["wire",v=>[v.from,v.to,v.kind].join(" -> "),before.edges,after.edges]]){
      const x=map(a,keyFn),y=map(b,keyFn);
      for(const id of new Set([...x.keys(),...y.keys()])){
        const l=x.get(id),r=y.get(id),left=l?(type==="node"?asNode(l):asEdge(l)):null,right=r?(type==="node"?asNode(r):asEdge(r)):null;
        if(JSON.stringify(left)!==JSON.stringify(right))items.push({type,id,before:left,after:right});
      }
    }
    return items;
  }

  // Composition is a disposable, revision-bound visual interpretation, not a second model.
  const wireKey=e=>e.from+" "+e.kind+" "+e.to;
  const dataWire=k=>["read","write","return","show"].includes(k);
  function composition(src,plan,viewID){
    const graph=parse(src);
    if(graph.err.length)throw Error(graph.err.join("; "));
    if(!plan||plan.kind!=="BreadboardComposition"||plan.version!==1||plan.base_dsl!==serialize(graph))throw Error("Stale or invalid composition; use the complete current canonical DSL");
    if(!Array.isArray(plan.views)||!plan.views.length||plan.views.length>12)throw Error("Expected 1–12 named views");
    const names=plan.views.map(v=>v?.id);
    if(names.some(v=>typeof v!=="string"||!/^[a-zA-Z0-9_-]{1,48}$/.test(v))||new Set(names).size!==names.length)throw Error("Invalid or duplicate view ID");
    const view=plan.views.find(v=>v.id===(viewID||names[0]));
    if(!view||typeof view.title!=="string"||!view.title.trim()||view.title.length>140||typeof view.purpose!=="string"||!view.purpose.trim()||view.purpose.length>500)throw Error("View requires a title and an explanatory purpose");
    const allNodes=new Map(graph.nodes.map(n=>[n.id,n])),allWires=new Map(graph.edges.map(e=>[wireKey(e),e]));
    if(!Array.isArray(view.nodes)||!view.nodes.length||view.nodes.length>32||!Array.isArray(view.wires)||view.wires.length>80)throw Error("Use a focused view (maximum 32 elements and 80 wires)");
    const rects=new Map();
    const lines=(s,max)=>{const a=[];let row="";for(const word of s.split(/\s+/)){for(let i=0;i<word.length;i+=max){const w=word.slice(i,i+max);if(row&&(row+" "+w).length>max){a.push(row);row="";}row+=(row?" ":"")+w;}}if(row)a.push(row);return a;};
    for(const n of view.nodes){
      if(!n||!allNodes.has(n.id)||rects.has(n.id)||!Number.isInteger(n.x)||!Number.isInteger(n.y)||n.x<28||n.y<28||n.x>2400||n.y>1600||n.x%4||n.y%4)throw Error("Unknown, duplicate or invalid position: "+n?.id);
      const source=allNodes.get(n.id),w=n.w??184;
      if(!Number.isInteger(w)||w<128||w>300||w%4)throw Error("Invalid reserved width: "+n.id);
      // Reserve readable text; wrap instead of scale-to-fit.
      const font=source.kind==="place"?19:source.kind==="ui"?16:14;
      const title=lines(source.title,Math.floor((w-20)/(font*.65)));
      const detail=["nonui","decision","store"].includes(source.kind)?lines(source.detail,Math.floor((w-20)/8)):[];
      const h=source.kind==="place"?Math.max(46,27+title.length*23):Math.max(44,23+title.length*19+detail.length*16);
      rects.set(n.id,{x:n.x,y:n.y,w,h,title,detail,font,source});
    }
    const nodes=graph.nodes.filter(n=>rects.has(n.id));
    const cards=[];
    const cardSpecs=view.cards??[];
    if(!Array.isArray(cardSpecs)||cardSpecs.length>24)throw Error("Invalid canvas cards");
    for(const card of cardSpecs){
      if(!card||!rects.has(card.at)||!["system","reference"].includes(card.kind)||typeof card.title!=="string"||!card.title.trim()||card.title.length>140||!Array.isArray(card.body)||!card.body.length||card.body.length>16||card.body.some(t=>typeof t!=="string"||!t.trim()||t.length>500)||![card.x,card.y,card.w].every(Number.isInteger)||card.x<28||card.y<28||card.x>2400||card.y>1600||card.w<128||card.w>300)throw Error("Invalid attached canvas card");
      const titleLines=lines(card.title,Math.floor((card.w-20)/8)),bodyLines=card.body.flatMap(t=>lines(t,Math.floor((card.w-20)/7)));
      cards.push({...card,titleLines,bodyLines,h:24+titleLines.length*17+bodyLines.length*16,source:{id:"card "+card.at}});
    }
    const referenceCards=new Map();
    for(const card of cards.filter(c=>c.kind==="reference")){if(!/^_[a-zA-Z0-9_-]{1,48}$/.test(card.refId||"")||referenceCards.has(card.refId)||allNodes.get(card.at)?.kind!=="place")throw Error("Invalid detached place reference");referenceCards.set(card.refId,card);}
    const list=[...rects.values(),...cards];
    const overlap=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
    for(let i=0;i<list.length;i++)for(let j=i+1;j<list.length;j++)if(overlap(list[i],list[j]))throw Error("Overlapping elements: "+list[i].source.id+" and "+list[j].source.id);
    for(const n of nodes.filter(n=>n.kind==="ui")){
      const a=rects.get(n.id),p=rects.get(n.parent);
      if(!p)throw Error("Include place context: "+n.parent);
      if(a.y<p.y+p.h||a.x<p.x-12||a.x+a.w>p.x+p.w+12)throw Error("Affordance must sit beneath its place: "+n.id);
    }
    const used=new Set(),routes=[];
    const width=Math.max(...list.map(r=>r.x+r.w))+32,height=Math.max(...list.map(r=>r.y+r.h))+32;
    const point=(x,y)=>({x,y});
    const same=(a,b)=>a.x===b.x&&a.y===b.y;
    const segment=(a,b)=>a.x===b.x||a.y===b.y;
    const pathClean=p=>{
      const out=[];
      for(const q of p){if(out.length&&same(q,out[out.length-1]))continue;while(out.length>=2){const a=out[out.length-2],b=out[out.length-1];const collinear=a.x===b.x&&b.x===q.x||a.y===b.y&&b.y===q.y;
        if(!collinear)break;
        const forward=(b.x-a.x)*(q.x-b.x)+(b.y-a.y)*(q.y-b.y);
        if(forward<0)return [];out.pop();}
        out.push(q);}
      return out;
    };
    const hit=(a,b,r)=>{
      // Boundary contacts are allowed, interior crossings are not.
      if(a.x===b.x)return a.x>r.x&&a.x<r.x+r.w&&Math.max(a.y,b.y)>r.y&&Math.min(a.y,b.y)<r.y+r.h;
      if(a.y===b.y)return a.y>r.y&&a.y<r.y+r.h&&Math.max(a.x,b.x)>r.x&&Math.min(a.x,b.x)<r.x+r.w;
      return true;
    };
    const port=(r,p)=>{
      const row=r.source.kind==="place"?r.y+r.h-1:r.y+r.h/2;
      if(p==="L")return [point(r.x,row),point(r.x-12,row)];
      if(p==="R")return [point(r.x+r.w,row),point(r.x+r.w+12,row)];
      if(p==="T")return [point(r.x+r.w/2,r.y),point(r.x+r.w/2,r.y-12)];
      if(p==="B")return [point(r.x+r.w/2,r.y+r.h),point(r.x+r.w/2,r.y+r.h+12)];
      throw Error("Unknown port: "+p);
    };
    const valid=p=>p.length>1&&p.every(q=>Number.isFinite(q.x)&&Number.isFinite(q.y)&&q.x>=8&&q.y>=8&&q.x<=width-8&&q.y<=height-8)&&p.slice(1).every((b,i)=>segment(p[i],b)&&!list.some(r=>hit(p[i],b,r)));
    const crosses=(a,b,c,d)=>{
      if(a.x===b.x&&c.y===d.y)return Math.min(a.y,b.y)<c.y&&c.y<Math.max(a.y,b.y)&&Math.min(c.x,d.x)<a.x&&a.x<Math.max(c.x,d.x);
      if(a.y===b.y&&c.x===d.x)return Math.min(a.x,b.x)<c.x&&c.x<Math.max(a.x,b.x)&&Math.min(c.y,d.y)<a.y&&a.y<Math.max(c.y,d.y);
      return false;
    };
    const sharedLength=(a,b,c,d)=>{
      if(a.x===b.x&&c.x===d.x&&a.x===c.x)return Math.max(0,Math.min(Math.max(a.y,b.y),Math.max(c.y,d.y))-Math.max(Math.min(a.y,b.y),Math.min(c.y,d.y)));
      if(a.y===b.y&&c.y===d.y&&a.y===c.y)return Math.max(0,Math.min(Math.max(a.x,b.x),Math.max(c.x,d.x))-Math.max(Math.min(a.x,b.x),Math.min(c.x,d.x)));
      return 0;
    };
    const shares=p=>p.slice(1).some((b,i)=>routes.some(r=>r.points.slice(1).some((d,j)=>sharedLength(p[i],b,r.points[j],d)>0)));
    const score=p=>{let distance=0,cross=0;for(let i=1;i<p.length;i++){distance+=Math.abs(p[i].x-p[i-1].x)+Math.abs(p[i].y-p[i-1].y);for(const r of routes)for(let j=1;j<r.points.length;j++)if(crosses(p[i-1],p[i],r.points[j-1],r.points[j]))cross++;}return distance+18*(p.length-2)+120*cross;};
    const tracksX=[...new Set(list.flatMap(r=>[r.x-16,r.x+r.w+16]).concat([12,width-12]))],tracksY=[...new Set(list.flatMap(r=>[r.y-16,r.y+r.h+16]).concat([12,height-12]))];
    for(const w of view.wires){
      const e=allWires.get(w?.key);
      if(!e||used.has(w.key)||!rects.has(e.from)||!rects.has(e.to))throw Error("Unknown, duplicate or out-of-view wire: "+w?.key);
      used.add(w.key);
      if(typeof w.effect!=="string"||!w.effect.trim()||w.effect.length>90||/[\r\n]/.test(w.effect))throw Error("Write a concise effect label for "+w.key);
      if(w.effect.trim().toLowerCase()===allNodes.get(e.from).title.trim().toLowerCase())throw Error("Effect label repeats trigger: "+w.key);
      const a=rects.get(e.from),b=w.reference?referenceCards.get(w.reference):rects.get(e.to);
      if(!b||w.reference&&(e.kind!=="navigate"||b.at!==e.to))throw Error("Detached wire must end at a reference to its canonical destination");
      let best=null,bestScore=Infinity;
      const consider=p=>{p=pathClean(p);if(!valid(p)||shares(p))return;const s=score(p);if(s<bestScore){best=p;bestScore=s;}};
      const allowed=["L","R","T","B"];
      const fromPorts=w.fromPort?[w.fromPort]:a.source.kind==="place"?["L","R","B"]:allowed,toPorts=w.toPort?[w.toPort]:b.source.kind==="place"?["L","R","B"]:allowed;
      if(w.via!==undefined&&(!Array.isArray(w.via)||w.via.length>8||!w.fromPort||!w.toPort||w.via.some(p=>!Array.isArray(p)||p.length!==2||!p.every(Number.isInteger))))throw Error("Invalid explicit waypoints for "+w.key);
      for(const fp of fromPorts)for(const tp of toPorts){
        if(!allowed.includes(fp)||!allowed.includes(tp))throw Error("Invalid port for "+w.key);
        const [start,s]=port(a,fp),[end,t]=port(b,tp);
        // The aligned, face-to-face case needs no 12px doglegs, especially in short gaps.
        if(!w.via&&segment(start,end)&&(s.x-start.x)*(end.x-start.x)+(s.y-start.y)*(end.y-start.y)>0&&(t.x-end.x)*(start.x-end.x)+(t.y-end.y)*(start.y-end.y)>0)consider([start,end]);
        if(w.via){consider([start,s,...w.via.map(p=>point(...p)),t,end]);continue;}
        consider([start,s,point(t.x,s.y),t,end]);consider([start,s,point(s.x,t.y),t,end]);
        for(const x of tracksX)consider([start,s,point(x,s.y),point(x,t.y),t,end]);
        for(const y of tracksY)consider([start,s,point(s.x,y),point(t.x,y),t,end]);
      }
      if(!best)throw Error("No obstacle-free route for "+w.key+"; move elements or author orthogonal waypoints");
      routes.push({edge:e,key:w.key,effect:w.effect,points:best,reference:w.reference||null});
    }
    if(!Array.isArray(view.traces)||!view.traces.length||view.traces.length>12)throw Error("Record at least one named trace");
    const traces=view.traces.map(t=>{
      if(!t||typeof t.title!=="string"||!t.title.trim()||t.title.length>140||!Array.isArray(t.steps)||!t.steps.length||t.steps.length>80||t.steps.some(k=>!used.has(k)))throw Error("Trace references absent wires");
      for(let i=1;i<t.steps.length;i++){const prev=allWires.get(t.steps[i-1]).to,next=allWires.get(t.steps[i]).from;if(prev!==next&&!(allNodes.get(prev)?.kind==="place"&&allNodes.get(next)?.parent===prev))throw Error("Disconnected trace: "+t.title);}
      return {title:t.title,steps:t.steps};
    });
    const traceWires=new Set(traces.flatMap(t=>t.steps));
    if(routes.some(r=>!traceWires.has(r.key)))throw Error("Every displayed wire needs a trace (parallel data paths may be separate traces)");
    return {graph,view,nodes,rects,cards,routes,traces,width,height,omittedNodes:graph.nodes.length-nodes.length,omittedWires:graph.edges.length-routes.length};
  }
  function renderComposition(src,plan,viewID=null,highlight=null,uid="composition"){
    const c=composition(src,plan,viewID),id=/^[a-zA-Z0-9_-]{1,40}$/.test(uid)?uid:"composition";
    const h=highlight instanceof Set?highlight:null;
    const labelRects=[];
    const primary=new Set(c.view.primaryTrace===true?(c.traces[0]?.steps??[]):[]);
    const markup=c.routes.map((r,index)=>{
      const e=r.edge,d=r.points.map((p,i)=>(i?"L":"M")+p.x+" "+p.y).join(" ");
      const data=dataWire(e.kind),color=data?"#8b4b42":"#364152",opacity=!h||h.has(e.from)&&h.has(e.to)?1:.18;

      // Try actual text first, in a free region beside the routed segment.
      // No label or key may sit on an element or another wire.
      const segments=r.points.slice(1).map((b,i)=>({a:r.points[i],b,len:Math.abs(b.x-r.points[i].x)+Math.abs(b.y-r.points[i].y)})).sort((a,b)=>b.len-a.len);
      const collision=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
      const lineHits=(a,b,r)=>a.x===b.x?a.x>=r.x&&a.x<=r.x+r.w&&Math.max(a.y,b.y)>r.y&&Math.min(a.y,b.y)<r.y+r.h:a.y>=r.y&&a.y<=r.y+r.h&&Math.max(a.x,b.x)>r.x&&Math.min(a.x,b.x)<r.x+r.w;
      const free=rect=>rect.x>=2&&rect.y>=2&&rect.x+rect.w<=c.width-2&&rect.y+rect.h<=c.height-2&&![...c.rects.values(),...c.cards,...labelRects].some(a=>collision(a,rect))&&!c.routes.some(route=>route.points.slice(1).some((b,i)=>lineHits(route.points[i],b,rect)));
      let annotation=null;
      function choose(w,h,mode){
        for(const s of segments)for(const frac of [.5,.3,.7,.15,.85]){
          const x=s.a.x+(s.b.x-s.a.x)*frac,y=s.a.y+(s.b.y-s.a.y)*frac;
          const horizontal=s.a.y===s.b.y;
          const candidates=horizontal?[{x:x-w/2,y:y-h-5,w,h},{x:x-w/2,y:y+5,w,h}]:[{x:x+5,y:y-h/2,w,h},{x:x-w-5,y:y-h/2,w,h}];
          for(const rect of candidates)if(free(rect)){annotation={rect,mode,point:{x,y}};labelRects.push(rect);return true;}
        }
        return false;
      }
      if(!choose(r.effect.length*7+12,17,"text")&&!choose(20,20,"index"))throw Error("No unobstructed effect label for "+r.key+"; allow more whitespace");
      const q=annotation.rect,cx=q.x+q.w/2,cy=q.y+q.h/2;
      const label=annotation.mode==="text"?'<text data-wire-label="'+esc(r.key)+'" data-effect-mode="text" x="'+cx+'" y="'+(cy+4.1)+'" text-anchor="middle" font-size="12" fill="'+color+'" paint-order="stroke" stroke="white" stroke-width="4">'+esc(r.effect)+'</text>':'<g data-wire-label="'+esc(r.key)+'" data-effect-mode="index"><circle cx="'+cx+'" cy="'+cy+'" r="9" fill="#fff" stroke="'+color+'" stroke-width="1"/><text x="'+cx+'" y="'+(cy+3.4)+'" text-anchor="middle" font-size="10" font-weight="650" fill="'+color+'">'+(index+1)+'</text></g>';
      return '<g data-wire="'+esc(r.key)+'"'+(r.reference?' data-wire-reference="'+esc(r.reference)+'"':"")+' opacity="'+opacity+'"><title>'+esc(r.effect+" ("+r.key+")")+'</title><path d="'+d+'" stroke="'+color+'" stroke-width="'+(primary.has(r.key)?"2.5":"1.7")+'" data-path-role="'+(primary.has(r.key)?"representative":"other")+'" fill="none" '+(data?'stroke-dasharray="5 4" ':'')+'marker-end="url(#'+id+(data?"-data":"-control")+')"/>'+label+'</g>';
    }).join("");
    const nodes=c.nodes.map(n=>{
      const r=c.rects.get(n.id),place=n.kind==="place",ui=n.kind==="ui",store=n.kind==="store",opacity=!h||h.has(n.id)?1:.25;
      const bg=place?"#fbe4cf":ui?"#fff1c7":store?"#f6f7f9":"#fbe8e5",fg=place?"#793b15":ui?"#433a21":"#8b3e34";
      const shape=place?'<rect x="'+r.x+'" y="'+r.y+'" width="'+r.w+'" height="'+r.h+'" fill="transparent" pointer-events="all"/><path d="M'+r.x+' '+(r.y+r.h-1)+' H'+(r.x+r.w)+'" stroke="#b65c24" stroke-width="2.5"/>':'<rect x="'+r.x+'" y="'+r.y+'" width="'+r.w+'" height="'+r.h+'" rx="3" fill="'+bg+'" '+(store?'stroke="#8b4b42" stroke-dasharray="3 3"':'')+'/>';
      const label='<text x="'+(r.x+10)+'" y="'+(r.y+13)+'" fill="'+fg+'" font-size="10" font-weight="600">'+esc(n.id+(n.kind==="decision"?" · decision":n.kind==="store"?" · store":""))+'</text>';
      const title=r.title.map((line,i)=>'<text x="'+(r.x+10)+'" y="'+(r.y+32+i*(place?23:19))+'" font-size="'+r.font+'" font-weight="'+(place?"700":ui?"550":"450")+'" fill="'+fg+'">'+esc(line)+'</text>').join("");
      const detail=r.detail.map((line,i)=>'<text x="'+(r.x+10)+'" y="'+(r.y+32+(r.title.length-1)*19+17+i*16)+'" fill="'+fg+'" font-size="12">'+esc(line)+'</text>').join("");
      return '<g data-node="'+esc(n.id)+'" data-kind="'+n.kind+'" data-parent="'+esc(n.parent||"")+'" opacity="'+opacity+'"><title>'+esc(n.id+" — "+n.title+": "+n.detail+" ("+n.system+")")+'</title>'+shape+label+title+detail+'</g>';
    }).join("");
    const cardMarkup=c.cards.map(card=>{
      const system=card.kind==="system",bg=system?"#fbe8e5":"#f1f5f9",fg=system?"#8b3e34":"#465466";
      return '<g data-canvas-card="'+esc(card.kind)+'" data-at="'+esc(card.at)+'"'+(card.refId?' data-reference-id="'+esc(card.refId)+'"':"")+'><title>'+esc(card.title+" — "+card.body.join("; "))+'</title><rect x="'+card.x+'" y="'+card.y+'" width="'+card.w+'" height="'+card.h+'" rx="3" fill="'+bg+'" stroke="'+fg+'" stroke-opacity=".35" stroke-dasharray="'+(system?"none":"4 3")+'"/>'+card.titleLines.map((s,i)=>'<text x="'+(card.x+10)+'" y="'+(card.y+19+i*17)+'" font-size="12" font-weight="650" fill="'+fg+'">'+esc(s)+'</text>').join("")+card.bodyLines.map((s,i)=>'<text x="'+(card.x+10)+'" y="'+(card.y+19+card.titleLines.length*17+i*16)+'" font-size="12" fill="'+fg+'">'+esc(s)+'</text>').join("")+'</g>';
    }).join("");
    const markers=[["control","#364152"],["data","#8b4b42"]].map(([k,color])=>'<marker id="'+id+'-'+k+'" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6 Z" fill="'+color+'"/></marker>').join("");
    const effectList=c.routes.map((r,i)=>'<li><b>'+(i+1)+'. '+esc(r.edge.from+" → "+r.edge.to)+'</b>: '+esc(r.effect)+' <small>('+esc(r.edge.kind)+')</small></li>').join("");
    const traces=c.traces.map((t,i)=>'<li><b>'+esc(t.title)+'</b><ol>'+t.steps.map((k,j)=>{const e=c.routes.find(r=>r.key===k);return '<li><button type="button" data-bb-step="'+esc(k)+'" aria-pressed="false">'+esc(e.edge.from+" → "+e.edge.to+" · "+e.effect)+'</button></li>';}).join("")+'</ol></li>').join("");
    const html='<section class="bb-composition" style="min-width:0"><h3>'+esc(c.view.title)+'</h3><p class="mu">'+esc(c.view.purpose)+'</p><p class="mu">Projection only · '+c.omittedNodes+' nodes and '+c.omittedWires+' wires omitted. Canonical model unchanged.</p><div tabindex="0" aria-label="Scrollable interaction schematic" style="overflow:auto;max-height:75vh;background:white;border:1px solid #e1e4e9;border-radius:4px"><svg xmlns="http://www.w3.org/2000/svg" width="'+c.width+'" height="'+c.height+'" viewBox="0 0 '+c.width+' '+c.height+'" style="display:block;max-width:none;font-family:system-ui,sans-serif" role="img" aria-label="'+esc(c.view.title)+'"><defs>'+markers+'</defs>'+markup+nodes+cardMarkup+'</svg></div><p class="mu">Orange underline: place · yellow: user affordance · red: system · dashed wire: data / consequence</p><details open><summary>Wire effects</summary><ol style="list-style:none;padding-left:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:5px 16px;font-size:12px">'+effectList+'</ol></details><details><summary>Play through a behavior</summary><button type="button" data-bb-reset="1">Show whole view</button><ol>'+traces+'</ol></details></section>';
    return {err:[],html,composition:c};
  }


  // An interaction circuit is a projection, never a set of new canonical wires.
  // Route the projected arrows with the existing native renderer, retaining a
  // separate mapping to exact canonical paths and their supporting system paths.
  function interactionView(src,plan,viewID,highlight=null,uid="composition",highlightMode="story"){
    const graph=parse(src);
    if(graph.err.length)throw Error(graph.err.join("; "));
    if(!plan||plan.kind!=="BreadboardComposition"||plan.version!==1||plan.base_dsl!==serialize(graph))throw Error("Stale or invalid composition; use the complete current canonical DSL");
    if(!Array.isArray(plan.views)||!plan.views.length||plan.views.length>12)throw Error("Expected 1–12 named views");
    const names=plan.views.map(v=>v?.id);
    if(names.some(v=>typeof v!=="string"||!/^[a-zA-Z0-9_-]{1,48}$/.test(v))||new Set(names).size!==names.length)throw Error("Invalid or duplicate view ID");
    const view=plan.views.find(v=>v.id===(viewID||names[0]));
    if(view?.mode!=="interaction")throw Error("Not an interaction view");
    const by=new Map(graph.nodes.map(n=>[n.id,n])),edges=new Map(graph.edges.map(e=>[wireKey(e),e]));
    if(!Array.isArray(view.nodes)||!view.nodes.length||view.nodes.length>32||!Array.isArray(view.transitions)||!view.transitions.length||view.transitions.length>40)throw Error("Expected visible elements and 1–40 transitions");
    const visible=new Set(view.nodes.map(n=>n?.id));
    if(visible.size!==view.nodes.length||[...visible].some(id=>!["place","ui"].includes(by.get(id)?.kind)))throw Error("Interaction view contains only places and visible affordances");
    const path=(steps)=>{
      if(!Array.isArray(steps)||!steps.length||steps.length>80||steps.some(k=>!edges.has(k)))throw Error("Transition references missing canonical wire");
      const es=steps.map(k=>edges.get(k));
      if(es.some((e,i)=>i>0&&es[i-1].to!==e.from))throw Error("Disconnected canonical path");
      return es;
    };
    const seen=new Set(),mapped=[];
    for(const t of view.transitions){
      if(!t||by.get(t.from)?.kind!=="ui"||!["place","ui"].includes(by.get(t.to)?.kind)||!visible.has(t.from)||!visible.has(t.to))throw Error("Transition must connect a visible affordance to a visible place or affordance");
      const es=path(t.path),ids=[es[0].from,...es.map(e=>e.to)];
      if(ids[0]!==t.from||ids.at(-1)!==t.to)throw Error("Transition endpoints do not match canonical path");
      if(ids.slice(1,-1).some(id=>["place","ui"].includes(by.get(id)?.kind)))throw Error("Cannot hide an intervening visible interaction");
      if(es.some(e=>["read","write"].includes(e.kind)))throw Error("State reads/writes belong in supporting paths, not a navigation summary");
      const last=es.at(-1),target=by.get(t.to);
      if(target.kind==="place"&&!["navigate","yes","no"].includes(last.kind))throw Error("Place transition needs a canonical navigation or decision outcome");
      if(target.kind==="ui"&&!["control","return","show","yes","no"].includes(last.kind))throw Error("Affordance transition needs a canonical control or visible consequence");
      const relation=target.kind==="place"?"navigate":["return","show"].includes(last.kind)?last.kind:"control";
      const key=t.from+" "+relation+" "+t.to;
      if(seen.has(key))throw Error("Duplicate projected relation; combine the explanation or use separate scenario views");
      seen.add(key);
      const effect=t.effect??target.title;
      if(![target.title,target.detail].includes(effect)||!effect.trim()||effect.length>90)throw Error("Effect must quote the canonical destination title or detail; revise canonical behavior first");
      const branches=es.filter(e=>e.kind==="yes"||e.kind==="no");
      if(branches.length&& (typeof t.condition!=="string"||!t.condition.trim()||t.condition.length>120))throw Error("Name the condition for a projected decision branch");
      const condition=branches.map(e=>e.from+" "+e.kind).join("; ");
      if((branches.length&&t.condition!==condition)||(!branches.length&&t.condition))throw Error("Condition must match the canonical decision ID and polarity: "+condition);
      const readable=branches.map(e=>by.get(e.from).title+" "+e.kind).join("; ");
      const label=condition?((readable+" · "+effect).length<=90?readable:condition)+" · "+effect:effect;
      const support=t.support??[];
      if(!Array.isArray(support)||support.length>12)throw Error("Invalid supporting paths");
      const extra=support.map(s=>{
        const ss=path(s);
        if(!ids.includes(ss[0].from))throw Error("Supporting path must originate on the transition path");
        return ss;
      });
      const branchByDecision=new Map();
      for(const e of [...es,...extra.flat()].filter(e=>e.kind==="yes"||e.kind==="no")){
        if(branchByDecision.has(e.from)&&branchByDecision.get(e.from)!==e.kind)throw Error("Supporting paths contradict the selected decision branch: "+e.from);
        branchByDecision.set(e.from,e.kind);
      }
      // Conditions are human-authored language; the canonical branch IDs and
      // yes/no polarity are always displayed for review.
      mapped.push({key,from:t.from,to:t.to,relation,condition,effect,es,ids,extra,route:{key,effect:label,...(t.fromPort?{fromPort:t.fromPort}:{}),...(t.toPort?{toPort:t.toPort}:{}),...(t.via!==undefined?{via:t.via}:{})}});
    }
    // The audit envelope is an author declaration, not a grant of authority.
    // The renderer checks structural correspondence, not the truth of prose.
    const review=plan.review;
    const phrase=s=>typeof s==="string"&&s.trim()&&s.length<=1000;
    if(!review||!["current-state","candidate-shape","selected-design"].includes(review.mode)||!phrase(review.source)||!phrase(review.question)||!["Working","Accepted","Not applicable","Unset"].includes(review.requirements)||!["Working","Accepted","Not applicable","Unset"].includes(review.appetite))throw Error("Declare breadboard mode, source, question, requirements and appetite authority");
    if(review.mode==="selected-design"&&(review.requirements!=="Accepted"||review.appetite!=="Accepted"||!phrase(review.selection)||!phrase(review.cutLine)))throw Error("Selected-design review needs declared accepted judging inputs, selection and cut line");
    if(review.mode==="candidate-shape"&&!phrase(review.candidate))throw Error("Name the exploratory candidate");
    const gaps=new Map();
    if(!Array.isArray(review.gaps)||review.gaps.length>80)throw Error("Declare unresolved gaps explicitly");
    for(const g of review.gaps){if(!g||!by.has(g.id)||gaps.has(g.id)||!phrase(g.question))throw Error("Invalid or duplicate unresolved gap");gaps.set(g.id,g.question);}
    const entrySet=new Set(review.entries),displaySet=new Set(review.displays);
    if(!Array.isArray(review.entries)||!Array.isArray(review.displays)||entrySet.size!==review.entries.length||displaySet.size!==review.displays.length||[...entrySet,...displaySet].some(id=>by.get(id)?.kind!=="ui")||[...entrySet].some(id=>displaySet.has(id))||graph.nodes.some(n=>n.kind==="ui"&&!entrySet.has(n.id)&&!displaySet.has(n.id)))throw Error("Classify every UI affordance as entry/action or display");
    if([...entrySet].some(id=>!graph.edges.some(e=>e.from===id)&&!gaps.has(id)))throw Error("Action has no outgoing path or unresolved gap");
    if([...displaySet].some(id=>!graph.edges.some(e=>e.to===id)&&!gaps.has(id)))throw Error("Source-less display needs an explicit gap");
    if(mapped.some(t=>!entrySet.has(t.from)))throw Error("Only an action may originate an interaction transition");
    const provenance=new Map();
    if(!Array.isArray(review.system))throw Error("Declare system-language provenance");
    for(const p of review.system){
      if(!p||provenance.has(p.id)||!["nonui","decision","store"].includes(by.get(p.id)?.kind)||!["existing","proposed","unknown"].includes(p.status)||p.status==="existing"&&!phrase(p.evidence)||p.status==="unknown"&&!gaps.has(p.id)||review.mode==="current-state"&&p.status==="proposed")throw Error("Invalid system-language provenance or missing evidence/gap");
      provenance.set(p.id,p);
    }
    if(graph.nodes.some(n=>["nonui","decision","store"].includes(n.kind)&&!provenance.has(n.id)))throw Error("Every system element requires provenance");
    const covered=new Set(mapped.flatMap(t=>[...t.es,...t.extra.flat()].map(wireKey)));
    const omitted=graph.edges.map(wireKey).filter(k=>!covered.has(k));
    if(!["overview","focused"].includes(view.scope))throw Error("Declare overview or focused scope");
    if(view.scope==="overview"&&(omitted.length||graph.nodes.some(n=>["place","ui"].includes(n.kind)&&!visible.has(n.id))))throw Error("Overview omits canonical wires or visible elements; compose a complete overview or declare a focused view");
    if(view.scope==="focused"){
      const entries=view.omissions;
      if(!Array.isArray(entries)||entries.length!==omitted.length||new Set(entries.map(o=>o?.wire)).size!==entries.length||entries.some(o=>!o||!omitted.includes(o.wire)||!phrase(o.reason)))throw Error("Focused omissions must enumerate every omitted canonical wire with a reason");
    }
    const routeMap=new Map(mapped.map(t=>[t.key,t]));
    if(!Array.isArray(view.scenarios)||!view.scenarios.length||view.scenarios.length>24)throw Error("Name complete scenario walkthroughs");
    const usedSteps=new Set(),outcomes=new Set(displaySet);
    const scenarios=view.scenarios.map(s=>{
      if(!s||!phrase(s.title)||s.title.length>140||!Array.isArray(s.steps)||!s.steps.length||s.steps.length>80||s.steps.some(k=>!routeMap.has(k))||!Array.isArray(s.outcomes)||!s.outcomes.length||new Set(s.outcomes).size!==s.outcomes.length)throw Error("Invalid scenario walkthrough");
      const ts=s.steps.map(k=>routeMap.get(k));
      for(let i=1;i<ts.length;i++){const a=ts[i-1],b=ts[i];if(a.to!==b.from&&a.to!==by.get(b.from)?.parent)throw Error("Disconnected scenario walkthrough: "+s.title);}
      const reached=new Set(ts.flatMap(t=>[...t.ids,...t.extra.flat().flatMap(e=>[e.from,e.to])]));
      if(s.outcomes.some(id=>!reached.has(id)||!["place","ui"].includes(by.get(id)?.kind))||!s.outcomes.some(id=>id===ts.at(-1).to||by.get(id)?.parent===ts.at(-1).to))throw Error("Scenario outcomes must be reached, including the final visible result");
      const expected=ts.flatMap(t=>t.extra.flat().filter(e=>["return","show"].includes(e.kind)&&by.get(e.to)?.kind==="ui").map(e=>e.to));
      if(expected.some(id=>!s.outcomes.includes(id)))throw Error("Scenario must name supporting visible consequences");
      for(const k of s.steps)usedSteps.add(k);
      for(const id of s.outcomes)outcomes.add(id);
      return {title:s.title,steps:s.steps,outcomes:s.outcomes,systemWires:[...new Set(ts.flatMap(t=>[...t.es,...t.extra.flat()].filter(e=>["read","write","return","show","yes","no"].includes(e.kind)).map(wireKey)))]};
    });
    if(mapped.some(t=>!usedSteps.has(t.key)))throw Error("Every transition must belong to a scenario");
    // Reverse scan all canonical incoming relations, not just projected paths.
    const incoming=new Map(graph.nodes.map(n=>[n.id,[]]));
    for(const e of graph.edges)incoming.get(e.to).push(e);
    const reverse=[...outcomes].map(id=>{
      const visited=new Set(),roots=new Set(),unresolved=new Set(),wires=new Set(),todo=[id];
      while(todo.length){const n=todo.pop();if(visited.has(n))continue;visited.add(n);
        const ins=incoming.get(n);if(entrySet.has(n))roots.add(n);if(gaps.has(n))unresolved.add(n);
        if(!ins.length&&!entrySet.has(n)&&!gaps.has(n))unresolved.add(n);
        for(const e of ins){wires.add(wireKey(e));todo.push(e.from);}
      }
      const explained=new Set([...roots,...[...unresolved].filter(n=>gaps.has(n))]);
      let changed=true;
      while(changed){changed=false;for(const e of graph.edges)if(visited.has(e.to)&&explained.has(e.from)&&!explained.has(e.to)){explained.add(e.to);changed=true;}}
      const unexplained=[...visited].filter(n=>!explained.has(n));
      if(unexplained.length||(!roots.size&&!unresolved.size))throw Error("Reverse trace has unexplained predecessors or rootless cycle: "+id+" "+unexplained.join(", "));
      return {id,direct:incoming.get(id).map(wireKey),roots:[...roots],gaps:[...unresolved],wires:[...wires]};
    });
    const partials=view.partials??[],partialOf=new Map();
    if(!Array.isArray(partials)||partials.length>12)throw Error("Invalid partials");
    const partialNames=new Set();
    for(const p of partials){
      if(!p||!/^_[a-zA-Z0-9_-]{1,48}$/.test(p.name||"")||partialNames.has(p.name)||!Array.isArray(p.instances)||p.instances.length<2||p.instances.length>12)throw Error("Partial requires a unique underscore name and repeated instances");
      partialNames.add(p.name);let pattern=null;const places=new Set();
      for(const instance of p.instances){
        if(!instance||!visible.has(instance.place)||by.get(instance.place)?.kind!=="place"||places.has(instance.place)||!Array.isArray(instance.actions)||!instance.actions.length||instance.actions.length>12||instance.actions.some(id=>!visible.has(id)||by.get(id)?.kind!=="ui"||by.get(id)?.parent!==instance.place||partialOf.has(id))||new Set(instance.actions).size!==instance.actions.length)throw Error("Partial instance must reference unique affordances in its own place");
        places.add(instance.place);
        const titles=instance.actions.map(id=>by.get(id).title);
        if(pattern&&JSON.stringify(pattern)!==JSON.stringify(titles))throw Error("Partial instances must share the same ordered affordance pattern");
        pattern=titles;
        for(const id of instance.actions)partialOf.set(id,p.name);
      }
    }
    const cardSpecs=view.systemCards??[],cards=[];
    if(!Array.isArray(cardSpecs)||cardSpecs.length>12)throw Error("Invalid system cards");
    for(const card of cardSpecs){
      if(!card||by.get(card.at)?.kind!=="ui"||!visible.has(card.at)||!Array.isArray(card.nodes)||!card.nodes.length||new Set(card.nodes).size!==card.nodes.length)throw Error("System card must attach to a visible affordance and cite system nodes");
      const associated=new Set(mapped.filter(t=>t.from===card.at).flatMap(t=>[...t.ids,...t.extra.flat().flatMap(e=>[e.from,e.to])]));
      if(card.nodes.some(id=>!associated.has(id)||!["nonui","decision","store"].includes(by.get(id)?.kind)))throw Error("System card contains unrelated or non-system node");
      cards.push({kind:"system",at:card.at,x:card.x,y:card.y,w:card.w,title:card.at+" · System language",body:card.nodes.map(id=>{const n=by.get(id);return id+" · "+provenance.get(id).status.toUpperCase()+" · "+n.title+": "+n.detail+" ["+n.system+"]";})});
    }
    const references=view.references??[],refNames=new Set(),refTransitions=new Set();
    if(!Array.isArray(references)||references.length>12)throw Error("Invalid detached references");
    for(const ref of references){
      const t=routeMap.get(ref?.transition);
      if(!ref||!/^_[a-zA-Z0-9_-]{1,48}$/.test(ref.name||"")||refNames.has(ref.name)||refTransitions.has(ref.transition)||!t||t.relation!=="navigate"||t.to!==ref.target||by.get(ref.target)?.kind!=="place")throw Error("Detached reference must cite one real transition and its canonical place");
      refNames.add(ref.name);refTransitions.add(ref.transition);
      cards.push({kind:"reference",at:ref.target,refId:ref.name,x:ref.x,y:ref.y,w:ref.w,title:"_"+by.get(ref.target).title,body:[ref.target+" · same place"]});
      t.route.reference=ref.name;
    }
    const chunks=view.chunks??[],chunkNames=new Set();
    if(!Array.isArray(chunks)||chunks.length>8)throw Error("Invalid chunks");
    const chunkDetails=chunks.map(ch=>{
      if(!ch||!phrase(ch.name)||ch.name.length>80||chunkNames.has(ch.name)||!Array.isArray(ch.ids)||ch.ids.length<2||new Set(ch.ids).size!==ch.ids.length||ch.ids.some(id=>!["nonui","decision","store"].includes(by.get(id)?.kind)))throw Error("Chunk must contain distinct canonical system elements");
      chunkNames.add(ch.name);
      const inside=new Set(ch.ids),enter=graph.edges.filter(e=>!inside.has(e.from)&&inside.has(e.to)),leave=graph.edges.filter(e=>inside.has(e.from)&&!inside.has(e.to));
      if(enter.length!==1||leave.length!==1||wireKey(enter[0])!==ch.entry||wireKey(leave[0])!==ch.exit||enter[0].from!==ch.at||!entrySet.has(ch.at))throw Error("Chunk needs exactly one canonical entry and one output");
      const internals=graph.edges.filter(e=>inside.has(e.from)&&inside.has(e.to));
      const reach=(start,reverse=false)=>{const seen=new Set([start]),todo=[start];while(todo.length){const n=todo.pop();for(const e of internals){const a=reverse?e.to:e.from,b=reverse?e.from:e.to;if(a===n&&!seen.has(b)){seen.add(b);todo.push(b);}}}return seen;};
      if(reach(enter[0].to).size!==inside.size||reach(leave[0].from,true).size!==inside.size)throw Error("Chunk contains an unexplained internal component");
      const required=[ch.entry,...internals.map(wireKey),ch.exit];
      const backed=mapped.some(t=>t.from===ch.at&&required.every(k=>[...t.es,...t.extra.flat()].map(wireKey).includes(k)));
      if(!backed)throw Error("Chunk boundary is not explained by a transition");
      const detail=plan.views.find(v=>v.id===ch.detailView);
      if(!detail||detail.id===view.id||detail.mode==="interaction")throw Error("Chunk needs a separate expanded canonical detail view");
      const detailResult=composition(src,plan,detail.id);
      if(ch.ids.some(id=>!detailResult.rects.has(id))||required.some(k=>!detailResult.routes.some(r=>r.key===k)))throw Error("Chunk detail must retain all internal and boundary wires");
      cards.push({kind:"system",at:ch.at,x:ch.x,y:ch.y,w:ch.w,title:"Chunk · "+ch.name,body:[ch.ids.join(", "),enter[0].from+" → "+leave[0].to,"Detail: "+detail.title]});
      return {name:ch.name,ids:ch.ids,entry:ch.entry,exit:ch.exit,detailView:detail.id,title:detail.title,wires:required};
    });
    const projected={nodes:graph.nodes.filter(n=>visible.has(n.id)).map(n=>partialOf.has(n.id)?{...n,title:"_"+n.title}:n),edges:mapped.map(t=>({from:t.from,to:t.to,kind:t.relation}))};
    const display=serialize(projected);
    const derived={kind:"BreadboardComposition",version:1,base_dsl:display,views:[{id:view.id,title:view.title,purpose:view.purpose,nodes:view.nodes,cards,primaryTrace:true,wires:mapped.map(t=>t.route),traces:scenarios.map(t=>({title:t.title,steps:t.steps}))}]};
    const selected=t=>highlight instanceof Set&&(highlightMode==="requirement"?[...t.ids,...t.extra.flat().flatMap(e=>[e.from,e.to])].some(id=>highlight.has(id)):t.ids.every(id=>highlight.has(id)));
    const projectedHighlight=highlight instanceof Set?new Set([...highlight,...mapped.filter(selected).flatMap(t=>[t.from,t.to])]):highlight;
    const result=renderComposition(display,derived,view.id,projectedHighlight,uid);
    const disclosed=new Set(mapped.flatMap(t=>[...t.ids,...t.extra.flat().flatMap(e=>[e.from,e.to])]));
    const detail=mapped.map(t=>{
      const all=[...new Set([...t.ids,...t.extra.flat().flatMap(e=>[e.from,e.to])])].map(id=>by.get(id));
      const system=all.filter(n=>!["place","ui"].includes(n.kind));
      const main=t.es.map(e=>esc(wireKey(e))).join(" → ");
      const extra=t.extra.map(es=>'<li>'+es.map(e=>esc(wireKey(e))).join(" → ")+'</li>').join("");
      return '<details data-transition-detail="'+esc(t.key)+'"><summary>'+esc(by.get(t.from).title+" → "+by.get(t.to).title+" · "+t.effect)+(t.condition?' · '+esc(t.condition):'')+'</summary><p><strong>Canonical path</strong>: '+main+'</p>'+ (system.length?'<dl>'+system.map(n=>'<dt><strong>'+esc(n.id+' · '+n.title)+'</strong></dt><dd>'+esc(n.detail)+' <small>('+esc(provenance.get(n.id).status+" · "+n.system+(provenance.get(n.id).evidence?" · "+provenance.get(n.id).evidence:""))+')</small></dd>').join("")+'</dl>':'')+(extra?'<p>Related system paths</p><ul>'+extra+'</ul>':'')+'</details>';
    }).join("");
    // No synthetic navigate relation is presented as canonical. The interaction
    // arrows are explanatory summaries, with real canonical path keys below.
    let html=result.html.replace(/Projection only · \d+ nodes and \d+ wires omitted\. Canonical model unchanged\./,"Interaction circuit · "+visible.size+" visible elements · "+covered.size+" of "+graph.edges.length+" canonical wires explained. "+(graph.edges.length-covered.size)+" wires outside this view. Canonical model unchanged.")
      .replace("Orange underline: place · yellow: user affordance · red: system · dashed wire: data / consequence","Orange underline: place · yellow: affordance · underscore: shared partial · red: system language · arrows: explained transitions.")
      .replace("<details open><summary>Wire effects</summary>","<details><summary>Transition effects</summary>")
      .replace("<details><summary>Play through a behavior</summary>","<details open><summary>Play through a behavior</summary>")
      .replace("Orange underline: place · yellow: affordance · underscore: shared partial · red: system language · arrows: explained transitions.","Orange underline: place · yellow: affordance · underscore: shared partial · red: system language · thicker arrows: representative scenario.")
      .replaceAll("<small>(navigate)</small>","<small>(projected transition)</small>");
    for(const t of mapped){
      // A selected story must contain the entire backing path, not merely
      // the two visible endpoints.
      if(highlight instanceof Set&&!selected(t)){
        const token='data-wire="'+esc(t.key)+'" opacity="1"';
        html=html.replace(token,'data-wire="'+esc(t.key)+'" opacity="0.18"');
      }
    }
    const annotations=(view.annotations??[]);
    if(!Array.isArray(annotations)||annotations.length>24)throw Error("Invalid interaction annotations");
    const notes=annotations.map(a=>{
      if(!a||!visible.has(a.at)||!["note","partial","focal-sketch","reference"].includes(a.kind)||typeof a.text!=="string"||!a.text.trim()||a.text.length>1500)throw Error("Invalid attached annotation");
      if(a.kind==="reference"&&(by.get(a.target)?.kind!=="place"||!mapped.some(t=>t.from===a.at&&t.to===a.target)))throw Error("Detached reference must name the actual destination of a backed transition");
      if(a.kind==="partial"&&!/^_[a-zA-Z0-9_-]{1,48}$/.test(a.name||""))throw Error("Partial annotation requires underscore name");
      if(a.kind==="focal-sketch"&&(!/^SK[1-9]\d*$/.test(a.name||"")||!Array.isArray(a.refs)||!a.refs.includes(a.at)||a.refs.some(id=>!by.has(id))||new Set(a.refs).size!==a.refs.length))throw Error("Focal sketch needs a stable SK ID and exact canonical references");
      let sketch="";
      if(a.comparison!==undefined){
        if(a.kind!=="focal-sketch"||!Array.isArray(a.comparison)||a.comparison.length!==2||a.comparison.some(p=>!p||typeof p.title!=="string"||p.title.length>32||!Array.isArray(p.rows)||p.rows.length<1||p.rows.length>3||p.rows.some(s=>!s||!a.refs.includes(s.id)||!["title","detail"].includes(s.field)||typeof by.get(s.id)?.[s.field]!=="string"||by.get(s.id)[s.field].length>40)))throw Error("Invalid focal comparison sketch");
        // Stable rows retain their vertical positions; a border distinguishes
        // elements shown on only one side, not inferred persistence or effects.
        const rowKey=r=>r.id+"."+r.field;
        const slots=[...new Set(a.comparison.flatMap(p=>p.rows.map(rowKey)))];
        if(a.comparison.some(p=>new Set(p.rows.map(rowKey)).size!==p.rows.length))throw Error("Invalid focal comparison sketch: duplicate row");
        const height=58+slots.length*34;
        sketch='<svg data-focal-sketch="'+esc(a.name)+'" viewBox="0 0 640 '+height+'" width="640" height="'+height+'" style="position:static;max-width:100%;height:auto;display:block;background:white" role="img" aria-label="'+esc(a.name+" — "+a.comparison.map(p=>p.title+": "+p.rows.map(r=>by.get(r.id)[r.field]).join(", ")).join(" to "))+'">'+a.comparison.map((p,i)=>{
          const x=i?350:10,other=new Set(a.comparison[1-i].rows.map(rowKey));
          return '<rect x="'+x+'" y="24" width="280" height="'+(height-34)+'" rx="3" fill="none" stroke="#64748b"/><text x="'+x+'" y="15" font-size="12" font-weight="600" fill="#334155">'+esc(p.title)+'</text>'+p.rows.map(s=>{
            const key=rowKey(s),y=32+slots.indexOf(key)*34,shared=other.has(key),value=by.get(s.id)[s.field];
            return '<g data-sketch-row="'+esc(key)+'" data-sketch-panel="'+i+'" data-sketch-presence="'+(shared?"both":"one")+'"><rect x="'+(x+6)+'" y="'+y+'" width="268" height="30" rx="2" fill="'+(shared?"#f8fafc":"#fff1c7")+'" stroke="'+(shared?"#cbd5e1":"#b65c24")+'"/><text x="'+(x+12)+'" y="'+(y+10)+'" font-size="9" fill="#64748b">'+esc(s.id)+'</text><text x="'+(x+12)+'" y="'+(y+24)+'" font-size="11" fill="#334155">'+esc(value)+'</text></g>';
          }).join("");
        }).join("")+'<path d="M302 '+(height/2)+' H338 l-6 -5 M338 '+(height/2)+' l-6 5" stroke="#64748b" fill="none"/></svg><p class="mu">Aligned rows show the same canonical field. Highlighted rows appear in one panel only; absence is not evidence of deletion or persistence.</p>';

      }
      return '<details'+(sketch?' open':'')+'><summary>'+esc(a.at+" · "+(a.name||a.kind)+(a.target?" → "+a.target:"")+(a.refs?" · "+a.refs.join(", "):""))+'</summary>'+sketch+ (a.kind==="focal-sketch"?'<p>'+esc(a.text)+'</p>':'<p>'+esc(a.text)+'</p>')+'</details>';
    }).join("");
    const alternatives=view.alternatives??[];
    if(!Array.isArray(alternatives)||alternatives.length>16)throw Error("Invalid alternative actions");
    const separators=[];
    const groups=alternatives.map(a=>{
      if(!a||!visible.has(a.place)||by.get(a.place)?.kind!=="place"||!Array.isArray(a.actions)||a.actions.length<2||new Set(a.actions).size!==a.actions.length||a.actions.some(id=>!visible.has(id)||by.get(id)?.parent!==a.place))throw Error("Alternatives must be distinct affordances in the same visible place");
      const rows=a.actions.map(id=>result.composition.rects.get(id)).sort((a,b)=>a.y-b.y);
      for(let i=1;i<rows.length;i++){
        const upper=rows[i-1],lower=rows[i],y=(upper.y+upper.h+lower.y)/2,x1=Math.max(upper.x,lower.x)+8,x2=Math.min(upper.x+upper.w,lower.x+lower.w)-8;
        const blocked=[...result.composition.rects.values(),...result.composition.cards].some(r=>r.x<x2&&r.x+r.w>x1&&r.y<y+8&&r.y+r.h>y-8)||result.composition.routes.some(r=>r.points.slice(1).some((b,j)=>{const a=r.points[j];return a.x===b.x&&a.x>x1&&a.x<x2&&Math.min(a.y,b.y)<y+8&&Math.max(a.y,b.y)>y-8||a.y===b.y&&Math.abs(a.y-y)<8&&Math.min(a.x,b.x)<x2&&Math.max(a.x,b.x)>x1;}));
        if(lower.y-upper.y-upper.h>=28&&x2-x1>=70&&!blocked)separators.push('<g data-alternative-separator="'+esc(a.place)+'"><path d="M'+x1+' '+y+' H'+x2+'" stroke="#8b8064" stroke-width="1"/><text x="'+((x1+x2)/2)+'" y="'+(y+3)+'" font-size="10" text-anchor="middle" fill="#655b45" paint-order="stroke" stroke="white" stroke-width="6">OR</text></g>');
      }
      return '<li>'+esc(by.get(a.place).title)+': '+a.actions.map(id=>esc(by.get(id).title)).join(' <strong> / </strong> ')+' (alternatives, not sequential steps)</li>';
    }).join("");
    if(separators.length)html=html.replace("</svg>",separators.join("")+"</svg>");
    const partialDetails=partials.map(p=>'<li><strong>'+esc(p.name)+'</strong>: '+p.instances.map(i=>esc(i.place+" ("+i.actions.join(", ")+")")).join(" · ")+'</li>').join("");
    if(partialDetails)html=html.replace("</section>",'<details><summary>Shared partials</summary><ul>'+partialDetails+'</ul><p class="mu">Underscore-marked instances retain independent canonical IDs and connections.</p></details></section>');
    const verification='<details><summary>Scenario and reverse-trace review</summary><p><strong>Declared mode:</strong> '+esc(review.mode)+' · '+esc(review.source)+' · requirements '+esc(review.requirements)+' · Appetite '+esc(review.appetite)+'. This is a declared review context, not acceptance.</p><p>'+esc(review.question)+'</p><ul>'+scenarios.map(s=>'<li><strong>'+esc(s.title)+'</strong>: '+esc(s.steps.join(" → "))+' · outcomes '+esc(s.outcomes.join(", "))+(s.systemWires.length?' · effects '+esc(s.systemWires.join("; ")):'')+'</li>').join("")+'</ul><details><summary>Reverse scan of canonical predecessors</summary><ul>'+reverse.map(r=>'<li>'+esc(r.id+': direct '+(r.direct.join("; ")||"none")+" · entries "+(r.roots.join(", ")||"none")+" · gaps "+(r.gaps.join(", ")||"none"))+'</li>').join("")+'</ul></details>'+(gaps.size?'<p><strong>Unresolved questions</strong></p><ul>'+[...gaps].map(([id,q])=>'<li>'+esc(id+" — "+q)+'</li>').join("")+'</ul>':'')+(omitted.length?'<p><strong>Scope exclusions</strong></p><ul>'+view.omissions.map(o=>'<li>'+esc(o.wire+" — "+o.reason)+'</li>').join("")+'</ul>':'')+'<p class="mu">Structural checks only. Source fidelity, causal order, effect interpretation and independent finger-trace review remain human review obligations.</p></details>';
    // Keep scope and unresolved questions discoverable without opening the audit ledger.
    const caveats='<div data-bb-review-caveats><p class="mu"><strong>Review context:</strong> '+esc(review.mode)+' · '+esc(review.requirements)+' requirements · Appetite '+esc(review.appetite)+'. Not acceptance.</p>'+(gaps.size?'<details><summary>'+gaps.size+' unresolved question'+(gaps.size===1?'':'s')+'</summary><ul>'+[...gaps].map(([id,q])=>'<li>'+esc(id+" — "+q)+'</li>').join("")+'</ul></details>':'')+(omitted.length?'<details><summary>'+omitted.length+' canonical wires outside this view</summary><ul>'+view.omissions.map(o=>'<li>'+esc(o.wire+" — "+o.reason)+'</li>').join("")+'</ul></details>':'')+'</div>';
    html=html.replace('<details open><summary>Play through a behavior</summary>',caveats+'<details open><summary>Play through a behavior</summary>');
    html=html.replace("</section>",verification+"</section>");
    if(references.length)html=html.replace("</section>",'<details><summary>Detached place references</summary><ul>'+references.map(r=>'<li>'+esc(r.name+" → "+r.target+" · "+by.get(r.target).title+" ("+r.transition+")")+'</li>').join("")+'</ul><p class="mu">These are repeated destination markers, not additional canonical places.</p></details></section>');
    if(chunkDetails.length)html=html.replace("</section>",'<details><summary>Chunks and detailed views</summary><ul>'+chunkDetails.map(ch=>'<li>'+esc(ch.name+" · "+ch.ids.join(", ")+" · "+ch.entry+" / "+ch.exit+" · expand view: "+ch.title)+'</li>').join("")+'</ul></details></section>');
    html=html.replace("</section>",(groups?'<p><strong>Alternative actions</strong></p><ul>'+groups+'</ul>':'')+'<details class="bb-system-language"><summary>System language and canonical paths</summary>'+detail+'</details>'+(notes?'<details><summary>Attached notes and focal sketches</summary>'+notes+'</details>':'')+'</section>');
    return {...result,html,composition:{...result.composition,projectionGraph:result.composition.graph,graph},interaction:{graph,view,transitions:mapped,covered:[...covered],disclosed:[...disclosed],omittedWires:graph.edges.length-covered.size,scenarios,reverse,review,references,chunkDetails}};
  }
  function renderView(src,plan,viewID=null,highlight=null,uid="composition",highlightMode="story"){
    const selected=Array.isArray(plan?.views)?plan.views.find(v=>v?.id===(viewID||plan.views[0]?.id)):null;
    return selected?.mode==="interaction"?interactionView(src,plan,viewID,highlight,uid,highlightMode):renderComposition(src,plan,viewID,highlight,uid);
  }
  // Creating a direct transition is a proposal, not a graph mutation.
  function wireProposal(src,projectID,optionID,from,to,kind){
    const graph=parse(src);
    if(graph.err.length)throw Error(graph.err.join("; "));
    const by=new Map(graph.nodes.map(n=>[n.id,n]));
    if(by.get(from)?.kind!=="ui"||!["place","ui","nonui","decision","store"].includes(by.get(to)?.kind)||from===to)throw Error("Choose a source affordance and a different destination");
    if(kind==="navigate"&&!["place","ui"].includes(by.get(to)?.kind))throw Error("Navigation must target a visible place or affordance");
    if(!["navigate","control","read","write","show","return"].includes(kind))throw Error("Unsupported proposed wire");
    const proposal={kind:"BreadboardPatch",schema_version:1,project_id:projectID,option_id:optionID,base_dsl:serialize(graph),operations:[{op:"add_edge",from,to,kind}]};
    patch(src,proposal); // validate against exact current revision, including duplicate rejection
    return proposal;
  }

  return Object.freeze({VERSION,KINDS,isV1,parse,serialize,canonical,validate,render,patch,diff,composition,renderComposition,renderView,interactionView,wireProposal});
})();
if(typeof module!=="undefined"&&module.exports)module.exports=BreadboardCore;
