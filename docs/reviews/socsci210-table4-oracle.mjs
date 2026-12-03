// Appendix F Table 4. Distances are integer multiples of 0.0001, in source row order.
const table = {
  "age": [[2353,1679],[2284,1571],[2340,1599],[2190,1484],[2196,1510]],
  "gender": [[1910,1342],[1814,1165]],
  "education": [[2381,1838],[2358,1612],[2339,1745],[2356,1527],[2602,1676],[2578,1861]],
  "employment": [[1984,1506],[1876,1380],[2070,1565],[2006,1450],[1925,1437],[1950,1424],[2122,1740]],
  "marital status": [[2412,1769],[2342,1652],[2227,1528],[2244,1581],[2441,1882],[2507,2047]],
  "housing ownership": [[1909,1343],[1860,1300],[2116,1670]],
  "housing type": [[1906,1329],[1847,1354],[2092,1564],[2151,1795],[1695,824]],
  "metro status": [[1876,1299],[1963,1451]],
  "income": [[2282,1560],[2340,1645],[2349,1482],[2016,1648],[2373,1708],[2328,1671],[2341,1584],[2393,1761],[2536,1962],[2484,1936],[1677,563],[2158,892],[1914,857],[1306,395]],
  "internet access": [[1888,1316],[1932,1386]],
  "household size": [[2310,1574],[2266,1536],[2311,1644],[2851,2190]],
  "phone service": [[1863,1312],[1977,1377],[1965,1447],[2130,1607],[2232,1889]],
  "party id": [[1784,1400],[1822,1391],[1776,1554],[1914,1456],[1705,1557],[1855,1505],[1858,1466]],
  "ideology": [[1804,1514],[1878,1414],[1877,1357],[2063,1568],[2093,1591],[2002,1494],[2379,1592],[2342,1949],[1888,1649],[1809,1613]],
  "ethnicity": [[2642,1792],[2679,1808],[2849,2044],[2652,1895],[2749,1850]],
};

function mean(values) {
  return values.reduce((total, x) => total + x, 0) / values.length;
}

function gap(values) {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted.at(-1) - sorted[0];
}

function pairwiseGap(values) {
  return Math.max(...values.flatMap(a => values.map(b => Math.abs(a - b))));
}

const attributes = Object.entries(table).map(([attribute, pairs]) => {
  const baseline = pairs.map(([base]) => base);
  const finetuned = pairs.map(([, tuned]) => tuned);
  const baselineGap = gap(baseline);
  const finetunedGap = gap(finetuned);
  if (baselineGap !== pairwiseGap(baseline) || finetunedGap !== pairwiseGap(finetuned)) {
    throw new Error(`Range oracle failed for ${attribute}`);
  }
  return {
    attribute, subgroupCount: pairs.length, baselineGap, finetunedGap,
    change: finetunedGap - baselineGap,
    relativeReduction: 1 - finetunedGap / baselineGap,
  };
});

export const receipt = {
  source: "https://aclanthology.org/2025.emnlp-main.1530.pdf",
  sourceLocator: "EMNLP 2025 §5.6 pp. 30103–30104 and Appendix F p. 30111, Table 4",
  crossCheckedVersion: "https://arxiv.org/pdf/2509.05830v2",
  unit: "0.0001 normalized Wasserstein distance",
  attributeCount: attributes.length,
  subgroupCount: Object.values(table).flat().length,
  subgroupW1Improved: Object.values(table).flat().filter(([base, tuned]) => tuned < base).length,
  meanSubgroupRelativeW1Reduction: mean(Object.values(table).flat().map(([base, tuned]) => 1 - tuned / base)),
  parityWidened: attributes.filter(row => row.change > 2).length,
  parityNarrowed: attributes.filter(row => row.change < -2).length,
  roundingUncertainSign: attributes.filter(row => Math.abs(row.change) <= 2).length,
  meanAttributeRelativeParityReduction: mean(attributes.map(row => row.relativeReduction)),
  relativeReductionOfMeanAttributeParityGap:
    1 - mean(attributes.map(row => row.finetunedGap)) / mean(attributes.map(row => row.baselineGap)),
  attributes,
};
if (receipt.attributeCount !== 15 || receipt.subgroupCount !== 83 || receipt.parityWidened !== 14
    || receipt.parityNarrowed !== 1 || receipt.roundingUncertainSign !== 0) {
  throw new Error("Source table count or rounding-robust sign check failed");
}
if (typeof process !== "undefined" && process.argv?.[1]?.endsWith("socsci210-table4-oracle.mjs")) {
  console.log(JSON.stringify(receipt, null, 2));
}
