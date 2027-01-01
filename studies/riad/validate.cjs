// Khronos glTF validation for the single optional studio scene.
const fs = require('node:fs');
const validator = require('gltf-validator');
(async () => {
  const uri = 'assets/generated/riad.glb';
  const r = await validator.validateBytes(new Uint8Array(fs.readFileSync(uri)), {uri, maxIssues: 10000});
  const {numErrors,numWarnings,numInfos,numHints,messages} = r.issues;
  const counts = {};
  for(const issue of messages) counts[issue.code]=(counts[issue.code]||0)+1;
  const result = {validator:r.validatorVersion,uri,numErrors,numWarnings,numInfos,numHints,counts};
  console.log(result,messages.filter(x=>x.severity<2).slice(0,4));
  fs.writeFileSync('evidence/riad/validation.json', JSON.stringify(result,null,2)+'\n');
  if(numErrors||numWarnings)process.exitCode=1;
})();
