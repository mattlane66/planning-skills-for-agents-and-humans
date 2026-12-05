import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import BB from "./breadboard-core.cjs";
const plan=JSON.parse(readFileSync(new URL("./composition-invite-interaction.json",import.meta.url),"utf8")),src=plan.base_dsl;
const r=BB.renderView(src,plan),g=BB.parse(src),clone=x=>JSON.parse(JSON.stringify(x));
assert.equal(r.interaction.graph.edges.length,g.edges.length);
assert.equal(r.composition.routes.length,3);
assert.ok(r.composition.nodes.every(n=>["place","ui"].includes(n.kind)));
assert.equal(r.interaction.covered.length,8);
assert.equal(r.interaction.omittedWires,0);
assert.match(r.html,/System language and canonical paths/);
assert.match(r.html,/Q1 yes N1/);
assert.match(r.html,/N1 write S1/);
assert.match(r.html,/SK1/);
assert.match(r.html,/alternatives, not sequential steps/);
assert.match(r.html,/data-alternative-separator="P1"/);
assert.match(r.html,/Can invite\? yes · Project members/);
assert.equal(r.composition.graph.edges.length,8);
assert.doesNotMatch(r.html,/<g data-node="Q1"/);
assert.equal(BB.canonical(src),src);
const fail=(fn,rx)=>{const p=clone(plan);fn(p.views[0]);assert.throws(()=>BB.renderView(src,p),rx);};
fail(v=>v.transitions[0].path=["U1 navigate P2"],/missing canonical wire/);
fail(v=>v.transitions[0].path=["U1 control Q1","N1 navigate P2"],/Disconnected/);
fail(v=>v.transitions[0].to="P3",/endpoints/);
fail(v=>delete v.transitions[0].condition,/condition/i);
fail(v=>v.transitions[0].condition="Q1 no",/Condition must match/);
fail(v=>v.transitions[0].effect="Payment sent",/canonical destination/);
fail(v=>v.transitions.splice(1,1),/Overview omits/);
fail(v=>{v.transitions[0].support=[];},/Overview omits/);
fail(v=>v.scenarios[0].outcomes=["P2"],/supporting visible/);
fail(v=>v.transitions[0].support=[["U4 navigate P2"]],/originate/);
fail(v=>v.transitions[0].support=[["Q1 no P3"]],/contradict/);
fail(v=>v.nodes.push({id:"N1",x:48,y:400,w:184}),/only places/);
fail(v=>v.annotations.push({at:"P1",kind:"reference",target:"P99",text:"Unknown"}),/actual destination/);
fail(v=>v.alternatives[0].actions.push("U3"),/same visible place/);
assert.throws(()=>BB.renderView(src.replace("Create pending invitation","Changed"),plan),/Stale/);
const patch=BB.wireProposal(src,"project-1","A","U4","P3","navigate");
assert.equal(BB.patch(src,patch).after.edges.length,g.edges.length+1);
assert.equal(BB.canonical(src),src);
assert.throws(()=>BB.wireProposal(src,"project-1","A","U4","P2","navigate"),/already exists/);
assert.throws(()=>BB.wireProposal(src,"project-1","A","P1","P2","navigate"),/source affordance/);
assert.throws(()=>BB.wireProposal(src,"project-1","A","U4","S1","navigate"),/visible/);
console.log("Interaction projection: path fidelity, conditions, system disclosure, annotations and reviewed wire proposals passed");

{
 const p=JSON.parse(readFileSync(new URL("./composition-purchase-review.json",import.meta.url),"utf8"));
 const source=p.base_dsl,res=BB.renderView(source,p);
 assert.equal(res.interaction.covered.length,11);
 assert.equal(res.composition.routes.length,6);
 assert.equal(res.composition.cards.filter(c=>c.kind==="system").length,1);
 assert.equal(res.composition.cards.filter(c=>c.kind==="reference").length,1);
 assert.equal(res.composition.routes.find(r=>r.key==="U7 navigate P2").reference,"_requestDetails");
 assert.match(res.html,/data-reference-id="_requestDetails"/);
 assert.equal((res.html.match(/>_Back to queue</g)||[]).length,2);
 assert.match(res.html,/data-focal-sketch="SK1"/);
 assert.match(res.html,/data-alternative-separator="P2"/);
 assert.equal(BB.canonical(source),source);
 const reject=(edit,expected)=>{const copy=JSON.parse(JSON.stringify(p));edit(copy.views[0]);assert.throws(()=>BB.renderView(source,copy),expected);};
 reject(v=>v.partials[0].instances[1].actions=["U4"],/same ordered/);
 reject(v=>v.systemCards[0].nodes.push("P3"),/unrelated or non-system/);
 reject(v=>{v.systemCards[0].y=260;},/Overlapping/);
 reject(v=>v.annotations[0].comparison[1].rows=["[ Paid ]"],/Invalid focal/);
 reject(v=>v.annotations[1].target="P4",/actual destination/);
 reject(v=>v.references[0].target="P4",/canonical place/);
 assert.equal(res.interaction.scenarios[0].steps.length,3);
 assert.ok(res.interaction.reverse.find(x=>x.id==="U4").roots.includes("U3"));
 assert.match(BB.renderView(source,p,null,new Set(["S1"]), "audit","requirement").html,/data-wire="U3 navigate P3" opacity="1"/);
 assert.match(BB.renderView(source,p,null,new Set(["S1"]), "audit","story").html,/data-wire="U3 navigate P3" opacity="0.18"/);
 const missing=clone(p);missing.review.entries=missing.review.entries.filter(id=>id!=="U1");assert.throws(()=>BB.renderView(source,missing),/Classify every/);
 const sourceLess=clone(p);sourceLess.base_dsl=source.replace("P2 | place","U8 | ui | Pending rows | Display | app | in=P1\nP2 | place");sourceLess.review.displays.push("U8");assert.throws(()=>BB.renderView(sourceLess.base_dsl,sourceLess),/Source-less display/);
 console.log("Comprehensive interaction fixture: shared partials, visible system card, alternate actions and focal comparison sketch passed");
}

{
 const dsl=["version: breadboard/v1","P1 | place | Search | Query | app","U1 | ui | Search | Submit query | app | in=P1","U2 | ui | Results | Returned rows | app | in=P1","N1 | nonui | Search rows | Query | proposed","U1 -> N1 : control","N1 -> U2 : return",""].join("\n");
 const p={kind:"BreadboardComposition",version:1,base_dsl:dsl,review:{mode:"candidate-shape",source:"Synthetic",candidate:"Search candidate",question:"Can results be returned locally?",requirements:"Working",appetite:"Unset",entries:["U1"],displays:["U2"],gaps:[],system:[{id:"N1",status:"proposed"}]},views:[{id:"search",mode:"interaction",scope:"overview",title:"Search",purpose:"A local consequence, not navigation.",nodes:[{id:"P1",x:48,y:40,w:220},{id:"U1",x:48,y:124,w:220},{id:"U2",x:48,y:260,w:220}],transitions:[{from:"U1",to:"U2",path:["U1 control N1","N1 return U2"],fromPort:"B",toPort:"T"}],scenarios:[{title:"Search",steps:["U1 return U2"],outcomes:["U2"]}]}]};
 const r=BB.renderView(dsl,p);
 assert.equal(r.composition.routes[0].edge.kind,"return");
 assert.match(r.html,/stroke-dasharray="5 4"/);
 const q=clone(p);
 q.base_dsl=dsl.replace("N1 | nonui","N2 | nonui | Hidden cycle A | No entry | unknown\nN3 | nonui | Hidden cycle B | No entry | unknown\nN1 | nonui").replace("N1 -> U2 : return\n","N1 -> U2 : return\nN2 -> N3 : control\nN3 -> N2 : control\nN3 -> U2 : return\n");
 q.review.system.push({id:"N2",status:"proposed"},{id:"N3",status:"proposed"});
 q.views[0].scope="focused";q.views[0].omissions=["N2 control N3","N3 control N2","N3 return U2"].map(wire=>({wire,reason:"Outside focused forward route; must still reverse scan"}));
 assert.throws(()=>BB.renderView(q.base_dsl,q),/rootless cycle/);
 q.review.gaps.push({id:"N2",question:"Source of cycle unknown"});
 assert.ok(BB.renderView(q.base_dsl,q).interaction.reverse[0].gaps.includes("N2"));
 console.log("Typed local consequences and independent upstream cycle checks passed");
}

{
 const p=JSON.parse(readFileSync(new URL("./composition-search-chunk.json",import.meta.url),"utf8")),r=BB.renderView(p.base_dsl,p);
 assert.equal(r.interaction.chunkDetails.length,1);
 assert.equal(r.interaction.chunkDetails[0].wires.length,3);
 assert.equal(r.composition.routes[0].edge.kind,"return");
 assert.equal(BB.renderView(p.base_dsl,p,"search-detail").composition.routes.length,3);
 const q=clone(p);q.views[0].chunks[0].exit="N1 control N2";assert.throws(()=>BB.renderView(q.base_dsl,q),/exactly one canonical entry/);
 const z=clone(p);z.views[0].chunks[0].detailView="missing";assert.throws(()=>BB.renderView(z.base_dsl,z),/separate expanded/);
 console.log("Detached references preserve canonical endpoints; chunks preserve exact boundary and expanded details");
}

// Focused interaction views must disclose the exact complement, not merely
// reduce the geometry. The overview remains complete and the DSL unchanged.
{
 const p=JSON.parse(readFileSync(new URL("./composition-purchase-review.json",import.meta.url),"utf8"));
 const v=p.views.find(v=>v.id==="purchase-denial-focused");
 const r=BB.renderView(p.base_dsl,p,v.id);
 const all=BB.parse(p.base_dsl).edges.map(e=>e.from+" "+e.kind+" "+e.to).sort();
 assert.equal(r.interaction.covered.length,4);
 assert.equal(r.interaction.omittedWires,7);
 assert.deepEqual([...r.interaction.covered,...v.omissions.map(x=>x.wire)].sort(),all);
 assert.match(r.html,/Scope exclusions/);
 assert.equal(BB.renderView(p.base_dsl,p,"purchase-review").interaction.omittedWires,0);
 const bad=clone(p);bad.views.find(v=>v.id==="purchase-denial-focused").omissions.pop();
 assert.throws(()=>BB.renderView(bad.base_dsl,bad,v.id),/Focused omissions/);
}

// Presentation is derived from scenario order; never reinterpret it as permission.
{
 const p=JSON.parse(readFileSync(new URL("./composition-purchase-review.json",import.meta.url),"utf8")), r=BB.renderView(p.base_dsl,p);
 const representative=r.html.match(/<g data-wire="[^"]+"[^>]*><title>[^<]+<\/title><path[^>]+data-path-role="representative"/g)||[];
 assert.equal(representative.length,r.interaction.scenarios[0].steps.length);
 assert.match(r.html,/<details><summary>Transition effects<\/summary>/);
 assert.match(r.html,/<details open><summary>Play through a behavior<\/summary>/);
 assert.match(r.html,/<div data-bb-review-caveats>/);
 assert.match(r.html,/2 unresolved questions/);
 assert.match(r.html,/data-sketch-presence="one"/);
 const q=clone(p), a=q.views[0].annotations[0]; a.refs.push("P1");a.comparison.forEach(panel=>panel.rows.push({id:"P1",field:"title"}));
 const h=BB.renderView(q.base_dsl,q).html;
 assert.equal((h.match(/data-sketch-row="P1.title" data-sketch-panel="[01]" data-sketch-presence="both"/g)||[]).length,2);
 a.comparison[0].rows[1]=a.comparison[0].rows[0];assert.throws(()=>BB.renderView(q.base_dsl,q),/duplicate row/);
 const focused=BB.renderView(p.base_dsl,p,"purchase-denial-focused");
 assert.ok(focused.composition.width<r.composition.width&&focused.composition.height<r.composition.height);
 assert.match(focused.html,/7 canonical wires outside this view/);
 assert.equal(BB.canonical(p.base_dsl),p.base_dsl);
}
