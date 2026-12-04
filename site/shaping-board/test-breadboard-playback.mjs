import assert from "node:assert/strict";
import {createRequire} from "node:module";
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
