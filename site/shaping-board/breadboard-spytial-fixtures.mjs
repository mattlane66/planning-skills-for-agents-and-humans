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
