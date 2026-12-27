// Offline view-model checks for the generated site. This is not a rendering engine.
const fs=require('fs'), vm=require('vm'),assert=require('node:assert/strict');
const scripts=Array.from(fs.readFileSync('index.html','utf8').matchAll(/<script>([\s\S]*?)<\/script>/g),m=>m[1]);
const fake=()=>({innerHTML:'',value:'',style:{},hidden:true,classList:{toggle(){},add(){}},addEventListener(){},querySelector(){return null},querySelectorAll(){return []},showModal(){this.open=true},close(){this.open=false},replaceChildren(){},focus(){},append(){},click(){}});
const elements={},events={},ls={};let file;
const env={console,Date,Intl,Object,Array,Set,Map,TextEncoder,TextDecoder,crypto:require('node:crypto').webcrypto,Blob,URL:{createObjectURL(o){file=o},revokeObjectURL(){}},btoa,atob,clearTimeout(){},setTimeout(){},confirm(){return true},FormData:function(f){return Object.entries(f.values)},document:{getElementById(id){return ['privateCvStatus','privateCvSave','privateCvText','privateCvClear'].includes(id)?null:(elements[id]||=fake())},querySelector:fake,addEventListener(k,cb){events[k]=cb},body:fake(),createElement:fake},localStorage:{getItem(k){return ls[k]||null},setItem(k,v){ls[k]=v}},location:{hash:'',reload(){}},history:{pushState(){}},addEventListener(){},scrollTo(){}};
env.window=env;vm.createContext(env);
const run=s=>vm.runInContext(s,env);
scripts.forEach(run);
assert.equal(run("submitted().length"),0,'fresh browser must have no preset applications');
assert.equal(run("track({title:'Financing Solutions & Restructuring – Long-term Internship'})"),'Debt advisory & restructuring');
assert.equal(run("track({title:'KYC Operations Analyst'})"),'Operations & risk');
assert.equal(run("track({title:'Real Estate Analyst'})"),'Real estate & development');
assert.equal(run("track({title:'Financial Analyst'})"),'Corporate finance');
assert.equal(run("track({title:'Investment Analyst'})"),'Investing & research');
assert.equal(run("canonical({company:'NAMAA',title:'Real Estate Analyst',mirrorKey:'shared:namaa'})"),run("canonical({company:'ATOMS',title:'Real Estate Analyst',mirrorKey:'shared:namaa'})"));
assert.equal(run("current({title:'Beauty Consultant',scopeExcluded:true,status:'active'})"),false);
assert.equal(run("(()=>{let old=saved.profile;saved.profile={bachelorField:'Business administration'};let r=evaluate({id:'test-namaa',title:'Real Estate Analyst',criteria:{degreeFields:['Real estate','Architecture','Engineering']},status:'active'}).result;saved.profile=old;return r})()"),'Ineligible');
assert.equal(run("track({title:'Asset Management - Sales Analyst'})"),'AM distribution');
assert.equal(run("track({title:'Sales, Trading and Structuring Off Cycle Internship'})"),'Markets');
assert.equal(run("isOnly({title:'Analyst',description:'UAE Nationals ONLY'})"),true);
assert.equal(run("isOnly({title:'Analyst',description:'UAE nationals preferred'})"),false);
assert.equal(run("current({title:'Test',status:'not_in_latest_feed'})"),false);
for(let k of run('Object.keys(pages)')){run("go('"+k+"')");assert(elements.root.innerHTML.length>100,k)}
run('jobs.forEach(j=>{role(j);editApp(j);prepare(j)});companies.forEach(company);healthPanel();backup();findAll();contact();editApp(null);hide()')
async function submit(form,values,id=''){await events.submit({target:{dataset:{form,id},values},preventDefault(){}})}
const click=(act,id='')=>events.click({target:{closest(){return {dataset:{act,id}}}}});
(async()=>{
let job='synthetic-fixture';
run("rawJobs.push({company:'Sample Bank',title:'Internship',id:'synthetic-fixture',startDate:'2027-02',duration:'6 months',status:'active',lastSeen:today()});build()");
click('save',job);assert(run('jobs.some(j=>app(j).saved)'));
await submit('application',{date:'2026-12-01',company:'Example Company',title:'Test internship',url:'',stage:'Applied',notes:'<u>Test</u>',followdate:'2026-12-30',cv:'CV Test'});
run("go('applications')");assert.equal(run("submitted().length"),1);
let id=run("submitted()[0].id");events.change({target:{dataset:{stage:id},value:'Round 1 completed'}});
assert(elements.root.innerHTML.includes('100%'));assert(run("app(submitted()[0]).stage==='Round 1 completed'"));
await submit('contact',{name:'Example',company:'Example',next:'2026-12-26'});assert(run('saved.contacts.length===1'));
await submit('profile',{available:'2027-06-01'});assert.equal(run("grade(byId('"+job+"'))"),'Ineligible');
await submit('profile',{available:''});
await run("download({password:'sample backup test',confirm:'sample backup test'})");let blob=await file.text();assert(!blob.includes('Test internship'));env.blob=file;
await run("preview({file:blob,password:'sample backup test'})");run("saved.entries={};saved.contacts=[];merge()");assert.equal(JSON.parse(ls.career_watch_live_v1).entries['job:'+id].stage,'Round 1 completed');
env.blob=new Blob([JSON.stringify({format:'career-watch-v1',state:{entries:{'job:legacy-role':{applied:true,stage:'PRVI completed',notes:'sample'}}}})]);
await run("preview({file:blob,password:''})");run("merge()");assert(JSON.parse(ls.career_watch_live_v1).entries['job:legacy-role']);
console.log('All views, drawers, stages, eligibility, networking, encrypted and legacy restore OK');
})().catch(e=>{console.log(e);process.exitCode=1})
assert.equal(run("date('2026-01-01T20:05:00Z')"),'2026-01-02');
assert.equal(run("date('2026-01-01')"),'2026-01-01');
run("go('companies')");
assert.equal(run("companies.filter(c=>firmClass(c)[1]===1).length"),40);
assert.equal((elements.root.innerHTML.match(/<article class="coCard"/g)||[]).length,run("companies.length"));
assert.equal((elements.root.innerHTML.match(/<details class="tierPanel/g)||[]).length,4);
click('tier','1');
assert.equal((elements.root.innerHTML.match(/<article class="coCard"/g)||[]).length,40);
run("go('companies')");
let targetCompany=run("companies.find(c=>firmClass(c)[1]===1).id");
events.change({target:{dataset:{changeTier:targetCompany},value:'4'}});
assert.equal(run("companies.filter(c=>firmClass(c)[1]===1).length"),39);
assert.equal(JSON.parse(ls.career_watch_live_v1).entries['firm:'+targetCompany].tier,'4');
assert.equal(run("companies.filter(c=>c.searchTier===1).length"),40);
run("go('dashboard')");
