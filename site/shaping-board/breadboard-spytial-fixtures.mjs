import { readFileSync } from 'node:fs';
export const repositoryFixtures = [
  {
    "name": "grocery-list",
    "intent": {
      "journey": [
        "P1",
        "P2"
      ],
      "systemRail": false,
      "placements": [
        {
          "from": "P1",
          "to": "P3",
          "direction": "below"
        }
      ]
    }
  },
  {
    "name": "background-import",
    "intent": {
      "journey": [
        "P1",
        "P2",
        "P3"
      ],
      "systemRail": true,
      "placements": [
        {
          "from": "N1",
          "to": "N2",
          "direction": "right"
        }
      ]
    }
  }
].map(item=>({...item,source:readFileSync(new URL('../../examples/visual-breadboard/'+item.name+'.dsl',import.meta.url),'utf8')}));

export const scenarioFixtures = [
  {
    "name": "grocery-reject-duplicate",
    "fixture": "grocery-list",
    "summary": "Duplicate item: draft reaches the submit handler; the duplicate check rejects it; the duplicate message is shown, without writing the item store. Source: accepted grocery-list behavior trace.",
    "wires": [
      "U1|S3|write",
      "S3|N1|return",
      "U2|N1|control",
      "N1|N2|control",
      "N2|P2|navigate",
      "P2|U6|show"
    ],
    "intent": {
      "journey": [
        "P1",
        "P2"
      ],
      "systemRail": true,
      "placements": [
        {
          "from": "N1",
          "to": "N2",
          "direction": "right"
        }
      ]
    }
  },
  {
    "name": "grocery-mark-bought",
    "fixture": "grocery-list",
    "summary": "Mark bought or undo: the bought checkbox toggles item state; the current list is updated and saved; the visible list is filtered and redrawn. Source: accepted grocery-list behavior trace.",
    "wires": [
      "U3|N4|control",
      "N4|N7|control",
      "N7|S1|write",
      "N7|N9|control",
      "N7|N5|control",
      "N5|N8|control",
      "N8|U5|return",
      "S1|N8|return",
      "S2|N8|return",
      "S1|N9|return",
      "S2|N9|return"
    ],
    "intent": {
      "journey": [
        "P1"
      ],
      "systemRail": true,
      "placements": [
        {
          "from": "N4",
          "to": "N7",
          "direction": "right"
        },
        {
          "from": "N7",
          "to": "N5",
          "direction": "right"
        },
        {
          "from": "N5",
          "to": "N8",
          "direction": "right"
        }
      ]
    }
  },
  {
    "name": "import-cancel",
    "fixture": "background-import",
    "summary": "Cancel import: an active import is canceled; cancellation is stored in the job state and the result is shown. Source: accepted background-import behavior trace.",
    "wires": [
      "U3|N5|control",
      "N5|S2|write",
      "N5|P3|navigate",
      "N5|U6|return"
    ],
    "intent": {
      "journey": [
        "P2",
        "P3"
      ],
      "systemRail": true
    }
  },
  {
    "name": "import-timeout",
    "fixture": "background-import",
    "summary": "Timeout: the active-job timer detects expiry; failure is stored and the result is shown. Source: accepted background-import behavior trace.",
    "wires": [
      "N6|S2|write",
      "N6|P3|navigate",
      "N6|U6|return"
    ],
    "intent": {
      "journey": [
        "P3"
      ],
      "systemRail": true
    }
  }
].map(item=>({...item,source:repositoryFixtures.find(f=>f.name===item.fixture).source}));
