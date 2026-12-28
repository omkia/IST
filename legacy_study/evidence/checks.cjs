// Run from the project root after npm ci as documented. No outside code from posts.
'use strict';
const fs=require('node:fs'),path=require('node:path'),A=require('node:assert/strict');
const root=path.resolve(__dirname,'../../analysis/cache/legacy/evidence/node');
const pkg=require('node:module').createRequire(path.join(root,'package.json'));
const {JSDOM}=pkg('jsdom');
const out=[];
function add(id, observed, control){out.push({id, observed, control});}
async function run(){
 const cost=38, list=80;
 const written=(cost/list).toFixed(2), expected=(100*(list-cost)/list).toFixed(2);
 A.equal(written,'0.47'); A.equal(expected,'52.50'); A.notEqual(written,expected);
 add('R020',written+' (price fraction)',expected+'% off');
 const dom=new JSDOM('<main></main>'); // inert, no script or resource loading
 const win=dom.window;
 Object.assign(globalThis,{window:win, document:win.document, HTMLElement:win.HTMLElement, HTMLButtonElement:win.HTMLButtonElement, IS_REACT_ACT_ENVIRONMENT:true});
 const React=pkg('react'),{createRoot}=pkg('react-dom/client'),{act}=pkg('react-dom/test-utils');
 const {Formik,Form}=pkg('formik'),h=React.createElement;
 let resets=0, submits=0;
 const app=createRoot(document.querySelector('main'));
 await act(async()=>{app.render(h(Formik,{initialValues:{a:42},onReset:()=>{resets++},onSubmit:async()=>{submits++}},h(Form,null,h('button',{type:'reset'},'Reset'),h('button',{type:'submit'},'Submit'))))});
 const [reset,submit]=document.querySelectorAll('button');
 await act(async()=>reset.click());
 A.deepEqual([resets,submits],[1,0]);
 await act(async()=>submit.click());
 A.deepEqual([resets,submits],[1,1]);
 add('R038','Reset clicked: 1 reset, 0 submits','Submit clicked: 1 submit');
 await act(async()=>app.unmount());win.close();
 const rows=['azure','sand'].map(kind=>({kind}));
 const keep=key=>rows.filter(r=>r[key]!=='azure').map(r=>r.kind);
 A.deepEqual(keep('Kind'),['azure','sand']);A.deepEqual(keep('kind'),['sand']);
 add('R057',keep('Kind').length+' records retained',keep('kind').length+' retained with matching case');
 const fixed=Date.parse('2023-12-20T18:24:11Z'), input=Date.parse('2011-07-14T12:15:00Z');
 const local=(ts,off)=>new Date(ts-60000*off).toISOString().slice(0,19);
 for(const offset of [-210,0,300]){
   A.equal(local(fixed,offset).slice(0,4),'2023');A.equal(local(input,offset).slice(0,4),'2011');
 }
 add('R073','Clock year 2023 for three offsets','Input year 2011 for each offset');
 const record={code:'pear',weight:5},records=[record];
 const build=project=>records.reduce((dict,r)=>{dict[r.code]=project(r);return dict;},Object.create(null));
 const wrong=build(r=>r.weight),whole=build(r=>r);
 A.equal(wrong.pear,5); A.equal(whole.pear,record);A.notEqual(wrong.pear,record);
 add('R166','Number stored under pear','Whole record retrieved by identity');
 const versions=Object.fromEntries(['jsdom','react','react-dom','formik'].map(k=>[k,pkg(k+'/package.json').version]));
 fs.mkdirSync(path.join(__dirname,'results'),{recursive:true});
 fs.writeFileSync(path.join(__dirname,'results/node.json'),JSON.stringify({node:process.version,versions,out},null,2)+'\n');
 console.log(versions,out);
}
run().catch(e=>{console.error(e);process.exitCode=1;});
