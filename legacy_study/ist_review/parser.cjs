// Compare positions at parser insertion time in an inert DOM. No user-supplied scripts.
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const pkg=require('node:module').createRequire(path.resolve(__dirname,'../../analysis/cache/legacy/evidence/node/package.json'));
const {JSDOM}=pkg('jsdom');
const result={jsdom:pkg('jsdom/package.json').version};
for(const where of ['before','after','wrong_id']){
 const target='<main id="stage"></main>';
 const marker='<script>document.title=String(Boolean(document.getElementById("stage")))</script>';
 const fixture=where==='before'?marker+target:where==='after'?target+marker:'<main id="elsewhere"></main>'+marker;
 // Only these locally authored constant strings are accepted.
 const dom=new JSDOM(fixture,{runScripts:'dangerously'});
 result[where]=[dom.window.document.title==='true',!!dom.window.document.getElementById('stage')];
 dom.window.close();
}
assert.deepEqual(result.before,[false,true]);assert.deepEqual(result.after,[true,true]);assert.deepEqual(result.wrong_id,[false,false]);
console.log(result);fs.writeFileSync(path.join(__dirname,'results/parser.json'),JSON.stringify(result,null,2)+'\n');
