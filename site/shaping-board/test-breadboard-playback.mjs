import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {readFileSync} from "node:fs";
const require=createRequire(import.meta.url);
const {explore,choices}=require("./breadboard-playback.cjs");
const fixture={
  "kind": "BreadboardPlayback",
  "version": 1,
  "base_dsl": "version: breadboard/v1\nP1 | place | Job | job state | app\nU1 | ui | Start | start | app | in=P1\nU2 | ui | Cancel | cancel | app | in=P1\nN1 | nonui | Run | run | worker\nN2 | nonui | Stop | stop | worker\nS1 | store | Pending | pending | db\nS2 | store | Canceled | canceled | db\nS3 | store | Complete | complete | db\nU1 -> N1 : control\nN1 -> S1 : write\nU2 -> N2 : control\nN2 -> S2 : write\nN1 -> S3 : write\n",
  "initial": "idle",
  "states": [
    {
      "id": "idle",
      "source": [
        "P1"
      ],
      "meaning": "No job",
      "terminal": false,
      "events": [
        "U1"
      ]
    },
    {
      "id": "pending",
      "source": [
        "S1",
        "P1"
      ],
      "meaning": "Job pending",
      "terminal": false,
      "events": [
        "U2",
        "N1"
      ]
    },
    {
      "id": "cancelled",
      "source": [
        "S2"
      ],
      "meaning": "Canceled",
      "terminal": true,
      "events": []
    },
    {
      "id": "complete",
      "source": [
        "S3"
      ],
      "meaning": "Complete",
      "terminal": true,
      "events": []
    }
  ],
  "transitions": [
    {
      "from": "idle",
      "event": "U1",
      "to": "pending",
      "reason": "Start",
      "path": [
        "U1 control N1",
        "N1 write S1"
      ]
    },
    {
      "from": "pending",
      "event": "U2",
      "to": "cancelled",
      "reason": "Cancel",
      "path": [
        "U2 control N2",
        "N2 write S2"
      ]
    },
    {
      "from": "pending",
      "event": "N1",
      "to": "complete",
      "reason": "Worker finishes",
      "path": [
        "N1 write S3"
      ]
    }
  ],
  "gaps": [],
  "forbidden": []
};
const src=fixture.base_dsl;
const clone=x=>JSON.parse(JSON.stringify(x));
const run=(f=fixture,limit)=>explore(src,f,limit);
assert.equal(run().status,"NO_FINDINGS_IN_ABSTRACTION");
assert.equal(run().explored,4);
let f=clone(fixture);f.forbidden=[{state:"complete",requirement:"R1",reason:"Example forbidden outcome"}];
assert.equal(run(f).issues[0].trace.length,2);
assert.equal(run(f).issues[0].kind,"forbidden");
assert.equal(run(fixture,1).status,"INCOMPLETE");
assert.deepEqual(run(fixture,1).frontier,["pending"]);
f=clone(fixture);f.transitions=f.transitions.slice(0,1);assert.throws(()=>run(f),/Declared event/);f.states[1].events=[];assert.equal(run(f).issues[0].kind,"dead-end");
f=clone(fixture);f.gaps=[{state:"pending",question:"Timeout?",source:["S1"]}];assert.equal(run(f).issues[0].kind,"gap");
assert.throws(()=>run({...fixture,base_dsl:src+" "}),/Stale/);
f=clone(fixture);f.transitions[0].path=["U1 control S1"];assert.throws(()=>run(f),/Unbacked/);
f=clone(fixture);f.transitions[0].path=["U1 control N1","N2 write S2"];assert.throws(()=>run(f),/disconnected/);
f=clone(fixture);f.transitions[0].to="complete";assert.throws(()=>run(f),/endpoint/);
f=clone(fixture);f.states[1].terminal=true;assert.throws(()=>run(f),/Terminal/);
f=clone(fixture);f.transitions.push({from:"pending",event:"N1",to:"pending",reason:"Still pending",path:["N1 write S1"]});assert.equal(run(f).explored,4);
console.log("Derived playback: revision, canonical paths, bounded exploration, forbidden-state traces, gaps, dead ends, and cycles");

f=clone(fixture);f.states[1].source=["S1"];assert.throws(()=>run(f),/outside source place/);
f=clone(fixture);f.states[1].events=["U2"];assert.throws(()=>run(f),/Event unavailable/);
f=clone(fixture);f.transitions=f.transitions.filter(t=>t.event!=="N1");f.gaps=[{state:"pending",event:"N1",question:"Completion unspecified",source:["S1"]}];assert.equal(run(f).issues[0].kind,"gap");
assert.deepEqual(choices(src,fixture).choices.map(t=>t.action),["Start"]);
assert.deepEqual(choices(src,fixture,[0]).choices.map(t=>t.action),["Cancel","Run"]);
assert.equal(choices(src,fixture,[0,0]).state,"cancelled");
assert.equal(choices(src,fixture,[0,1]).state,"complete");
assert.throws(()=>choices(src,fixture,[0,0,0]),/Unavailable transition/);
console.log("Playback choices, unavailable events, explicit event gaps and state/place boundaries");

assert.equal(run(fixture,1).unreachable,null);
assert.deepEqual(run(fixture,1).notDiscovered,["cancelled","complete"]);
assert.deepEqual(run(fixture).unreachable,[]);
const lifecycle=JSON.parse(readFileSync(new URL("./playback-import-lifecycle.json",import.meta.url),"utf8"));
const imported=explore(lifecycle.base_dsl,lifecycle);
assert.equal(imported.explored,5);
assert.equal(imported.status,"FINDINGS");
assert.equal(imported.issues.filter(x=>x.kind==="gap").length,2);
assert.equal(choices(lifecycle.base_dsl,lifecycle,[1,3]).state,"canceled");
assert.equal(choices(lifecycle.base_dsl,lifecycle,[2,0]).state,"processing");
const race=clone(lifecycle);
race.states.find(s=>s.id==="canceled").terminal=false;
race.states.find(s=>s.id==="canceled").events=["N4"];
race.states.push({id:"late-success",source:["P3","U6","S2"],meaning:"Late success replaces canceled result (hypothesis)",terminal:true,events:[]});
race.transitions.push({from:"canceled",event:"N4",to:"late-success",reason:"Hypothetical unguarded late result",path:["N4 return U6"]});
race.forbidden=[{state:"late-success",requirement:"HYPOTHETICAL-R1",reason:"Confirmed cancellation must not be overwritten"}];
const found=explore(race.base_dsl,race).issues.find(x=>x.kind==="forbidden");
assert.deepEqual(found.trace.map(t=>t.event),["U2","U3","N4"]);
assert.equal(found.state,"late-success");
console.log("Source-backed import lifecycle and hypothetical late-completion counterexample");

 // A path may end at a visible destination, but must not consume the next
 // human action within the initiating event. This is especially important
 // when the second action is an explicit human approval.
{
 const dsl=["version: breadboard/v1","P1 | place | Review | Review decision | app","U1 | ui | Open | Open decision | app | in=P1","U2 | ui | Approve | Confirm approval | app | in=P1","N1 | nonui | Commit | Commit approval | backend","S1 | store | Approved | Approved state | db","U1 -> U2 : navigate","U2 -> N1 : control","N1 -> S1 : write",""].join("\n");
 const approvePath=["U2 control N1","N1 write S1"];
 const candidate={kind:"BreadboardPlayback",version:1,base_dsl:dsl,initial:"review",states:[
  {id:"review",source:["P1"],meaning:"Review",terminal:false,events:["U1"]},
  {id:"confirmation",source:["P1","U2"],meaning:"Await human confirmation",terminal:false,events:["U2"]},
  {id:"approved",source:["S1"],meaning:"Approved",terminal:true,events:[]}
 ],transitions:[
  {from:"review",event:"U1",to:"confirmation",reason:"Open",path:["U1 navigate U2"]},
  {from:"confirmation",event:"U2",to:"approved",reason:"Approve",path:approvePath}
 ],gaps:[],forbidden:[]};
 assert.equal(explore(dsl,candidate).explored,3);
 assert.equal(choices(dsl,candidate,[0]).state,"confirmation");
 assert.deepEqual(choices(dsl,candidate,[0]).choices.map(t=>t.event),["U2"]);
 const hidden=clone(candidate);
 hidden.transitions[0]={from:"review",event:"U1",to:"approved",reason:"Open and implicitly approve",path:["U1 navigate U2",...approvePath]};
 assert.throws(()=>explore(dsl,hidden),/hides intervening visible interaction/);
 assert.throws(()=>choices(dsl,hidden),/hides intervening visible interaction/);
 console.log("Explicit human confirmation cannot be consumed by a preceding event");
}

// A gap-only declared human event still belongs to its actual place.
// This collaborative approval example is synthetic, not an accepted product policy.
{
 const dsl=["version: breadboard/v1","P1 | place | Author | Draft revision | app","P2 | place | Reviewer | Approval queue | app","U1 | ui | Submit | Send revision | app | in=P1","U2 | ui | Approve | Approve revision | app | in=P2","N1 | nonui | Save | Persist submission | server","S1 | store | Pending | Pending revision | db","U1 -> N1 : control","N1 -> S1 : write","N1 -> P2 : navigate","U2 -> S1 : write",""].join("\n");
 const candidate={kind:"BreadboardPlayback",version:1,base_dsl:dsl,initial:"author",states:[
  {id:"author",source:["P1"],meaning:"Author edits",terminal:false,events:["U1"]},
  {id:"reviewer",source:["P2","S1"],meaning:"Reviewer decision pending",terminal:false,events:["U2"]}
 ],transitions:[{from:"author",event:"U1",to:"reviewer",reason:"Submit for review",path:["U1 control N1","N1 navigate P2"]}],
 gaps:[{state:"reviewer",event:"U2",question:"Which submitted revision is approved?",source:["P2","U2","S1"]}],forbidden:[]};
 assert.equal(explore(dsl,candidate).status,"FINDINGS");
 assert.equal(choices(dsl,candidate,[0]).gaps[0].event,"U2");
 const wrong=clone(candidate);
 wrong.states[0].events=["U1","U2"];
 wrong.gaps.push({state:"author",event:"U2",question:"Can author approve?",source:["P2","U2"]});
 assert.throws(()=>explore(dsl,wrong),/outside source place/);
 assert.throws(()=>choices(dsl,wrong),/outside source place/);
 console.log("Gap-only approval events must belong to their interaction place");
}

// A synthetic agent release approval: authorization can be denied, or can
// succeed and publish. Opposite outcomes of one decision are not one event.
// A later authorization check can occur as a separate, declared event.
{
 const dsl=["version: breadboard/v1","P1 | place | Review | Decision | app","U1 | ui | Approve | Request approval | app | in=P1","Q1 | decision | Authorized | Check current role | server","N1 | nonui | Reject | Deny request | server","N2 | nonui | Publish | Publish revision | server","S1 | store | Published | Published revision | db","U1 -> Q1 : control","Q1 -> N1 : no","N1 -> Q1 : control","Q1 -> N2 : yes","N2 -> S1 : write",""].join("\n");
 const candidate={kind:"BreadboardPlayback",version:1,base_dsl:dsl,initial:"review",states:[
  {id:"review",source:["P1"],meaning:"Review",terminal:false,events:["U1"]},
  {id:"denied",source:["N1"],meaning:"Denied",terminal:false,events:["N1"]},
  {id:"published",source:["S1"],meaning:"Published",terminal:true,events:[]}
 ],transitions:[
  {from:"review",event:"U1",to:"denied",reason:"Deny",path:["U1 control Q1","Q1 no N1"]},
  {from:"review",event:"U1",to:"published",reason:"Authorized",path:["U1 control Q1","Q1 yes N2","N2 write S1"]},
  {from:"denied",event:"N1",to:"published",reason:"Hypothetical later reevaluation after changed role",path:["N1 control Q1","Q1 yes N2","N2 write S1"]}
 ],gaps:[],forbidden:[{state:"published",requirement:"HYPOTHETICAL-R1",reason:"Publication forbidden in this test scenario"}]};
 const result=explore(dsl,candidate);
 assert.equal(result.explored,3);
 assert.deepEqual(result.issues[0].trace.map(t=>t.event),["U1"]);
 assert.equal(choices(dsl,candidate,[0,0]).state,"published");
 assert.deepEqual(explore(dsl,candidate,1).frontier,["denied","published"]);
 const bad=clone(candidate);
 bad.transitions[0]={from:"review",event:"U1",to:"published",reason:"Collapse denial and later approval",path:["U1 control Q1","Q1 no N1","N1 control Q1","Q1 yes N2","N2 write S1"]};
 assert.throws(()=>explore(dsl,bad),/contradicts decision branch/);
 assert.throws(()=>choices(dsl,bad),/contradicts decision branch/);
 console.log("Agent approval: separate branch outcomes and explicit later re-evaluation");
}
