// Optional: NODE_PATH set to a local installation of gltf-validator@2.0.0-dev.3.10.
const fs = require('node:fs');
const validator = require('gltf-validator');
(async () => {
  const reports = {};
  for (const id of ['canal-court', 'chart', 'cards', 'pole']) {
    const file = `assets/generated/${id}.glb`;
    const r = await validator.validateBytes(new Uint8Array(fs.readFileSync(file)), { uri: file, maxIssues: 2000 });
    const { numErrors, numWarnings, numInfos, numHints, messages } = r.issues;
    const codes = {};
    for (const issue of messages) codes[issue.code] = (codes[issue.code] || 0) + 1;
    reports[id] = { version: r.validatorVersion, numErrors, numWarnings, numInfos, numHints, codes };
    console.log(id, reports[id], messages.filter(v=>v.severity < 2).slice(0,2));
    if (numErrors) process.exitCode = 1;
  }
  fs.writeFileSync('evidence/visual/gltf-validation.json', JSON.stringify(reports, null, 2)+'\n');
})();