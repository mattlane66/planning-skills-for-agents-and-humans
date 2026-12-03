const step1 = {
  HLU: [[.683, 1.801], [.659, 1.339]],
  LU_SC: [[.638, 1.452], [.537, .723]],
  LU_YE: [[.584, 1.132], [.490, .565]],
  LU_FR: [[.627, 1.378], [.520, .662]],
  LU_JA: [[.379, .428], [.548, .767]],
  LU_KR: [[.446, .602], [.569, .851]],
  LU_FA: [[.595, 1.192], [.502, .601]],
  LU_HA: [[.657, 1.587], [.515, .646]],
};
const step2 = {
  LU_SC: [.718, .645], LU_YE: [.707, .665], LU_FR: [.710, .663],
  LU_JA: [.660, .701], LU_KR: [.671, .706], LU_FA: [.686, .660],
  LU_HA: [.728, .666],
};
const rounding = .0005;
const outcomeNames = ["innovation_experience", "innovation_intention"];

function reducedR2(full, effect) {
  return full - effect * (1 - full);
}

const modelChecks = outcomeNames.map((outcome, outcomeIndex) => {
  const values = Object.entries(step1).map(([scale, rows]) => {
    const [fullR2, fSquared] = rows[outcomeIndex];
    const interval = [
      reducedR2(fullR2 - rounding, fSquared + rounding),
      reducedR2(fullR2 + rounding, fSquared - rounding),
    ];
    return { scale, fullR2, fSquared, impliedReducedR2: reducedR2(fullR2, fSquared), roundingInterval: interval };
  });
  const sharedReducedR2 = [
    Math.max(...values.map(row => row.roundingInterval[0])),
    Math.min(...values.map(row => row.roundingInterval[1])),
  ];
  const hluR2 = step1.HLU[outcomeIndex][0];
  const incompatibleFixedScoreComparisons = Object.entries(step2)
    .filter(([, pair]) => pair[outcomeIndex] + rounding < hluR2 - rounding)
    .map(([scale, pair]) => ({ scale, hluR2, pairedR2: pair[outcomeIndex] }));
  return { outcome, values, sharedReducedR2, incompatibleFixedScoreComparisons };
});

function simpson(fn, end, panels) {
  const width = end / panels;
  let sum = fn(0) + fn(end);
  for (let index = 1; index < panels; index++) {
    sum += (index % 2 ? 4 : 2) * fn(index * width);
  }
  return sum * width / 3;
}

function fTail(f, numeratorDf, denominatorDf, panels) {
  const x = denominatorDf / (denominatorDf + numeratorDf * f);
  const a = denominatorDf / 2;
  const b = numeratorDf / 2;
  // Beta(a,b) kernel. Transform t=1−u² to give smooth Simpson endpoints.
  const transformed = u => 2 * u ** (2 * b - 1) * (1 - u * u) ** (a - 1);
  const integrateFrom = start => simpson(offset => transformed(start + offset), 1 - start, panels);
  return integrateFrom(Math.sqrt(1 - x)) / integrateFrom(0);
}

const marketInputs = [
  ["smartphone", 151, 149, 620.60, 508.13, 9.99, .01],
  ["ebike", 141, 159, 1851.99, 1406.40, 8.72, .01],
  ["refrigerator", 156, 144, 927.79, 749.99, 6.61, .05],
];
const marketChecks = marketInputs.map(([category, leadN, regularN, leadMeanEur, regularMeanEur, f, printedCutoff]) => {
  const p = fTail(f, 5, 294, 16384);
  const convergenceDelta = Math.abs(p - fTail(f, 5, 294, 8192));
  if (leadN + regularN !== 300 || !(p < printedCutoff && convergenceDelta < 1e-14)) {
    throw new Error(`Printed quantities failed check in ${category}`);
  }
  return {
    category, leadN, regularN, leadMeanEur, regularMeanEur,
    meanDifferenceEur: Math.round(100 * (leadMeanEur - regularMeanEur)) / 100,
    f, numeratorDf: 5, denominatorDf: 294, p, convergenceDelta, printedCutoff,
    impliedOmnibusR2: 5 * f / (5 * f + 294),
  };
});

export const receipt = {
  source: "https://doi.org/10.1111/caim.70006",
  edition: "2025 version of record",
  inputsScope: "Published rounded aggregates only. No respondent rows or project output.",
  table2: modelChecks,
  section7: marketChecks,
};
if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("paulus-published-aggregate-oracle.mjs")) {
  console.log(JSON.stringify(receipt, null, 2));
}
