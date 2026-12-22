
// Encrypted upgrade recovery, scoped to the current browser's application records.
(()=>{
 'use strict';
 if(!window.indexedDB||!window.crypto?.subtle)return;
 const dbName='career_atlas_recovery_v1',storeName='backups',recordName='pre-upgrade';
 let db;
 const open=()=>new Promise((resolve,reject)=>{
   const req=indexedDB.open(dbName,1);
   req.onupgradeneeded=()=>req.result.createObjectStore(storeName);
   req.onsuccess=()=>resolve(req.result);
   req.onerror=()=>reject(req.error);
   req.onblocked=()=>reject(new Error('Browser database unavailable'));
 });
 const transaction=(op,value)=>new Promise((resolve,reject)=>{
   const tx=db.transaction(storeName,op==='get'?'readonly':'readwrite');
   const store=tx.objectStore(storeName);
   const request=op==='get'?store.get(recordName):store[op](value,recordName);
   tx.oncomplete=()=>resolve(request.result);
   tx.onabort=()=>reject(tx.error);
 });
 async function unlock(rec){
   const bytes=await crypto.subtle.decrypt({name:'AES-GCM',iv:rec.iv},rec.key,rec.sealed);
   return JSON.parse(new TextDecoder().decode(bytes))
 }
 async function capture(){
   const before=JSON.parse(localStorage.getItem('career_watch_live_v1')||'{}');
   const entries=Object.fromEntries(Object.entries(before.entries||{}).filter(([k,x])=>k.startsWith('job:')&&x?.applied));
   const custom=Object.fromEntries(Object.entries(before.custom||{}).filter(([id])=>Object.hasOwn(entries,'job:'+id)));
   db=await open();
   const previous=await transaction('get');
   if(previous||!Object.keys(entries).length)return previous;
   const key=await crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt']);
   const iv=crypto.getRandomValues(new Uint8Array(12));
   const state=JSON.stringify({entries,custom});
   const sealed=await crypto.subtle.encrypt({name:'AES-GCM',iv},key,new TextEncoder().encode(state));
   try{await transaction('add',{key,iv,sealed,created:new Date().toISOString()})}
   catch(err){if(err?.name!=='ConstraintError')throw err}
   const verified=await transaction('get');
   if(verified?.disabled)return verified;
   if(!Object.keys((await unlock(verified)).entries).length)throw Error('Empty recovery record');
   return verified
 }
 let snapshot=capture().catch(()=>({error:true}));
 async function draw(){
   const body=document.querySelector('#drawer .drawerBody');
   if(!body||!body.querySelector('[data-form="export"]'))return;
   const rec=await snapshot;
   if(!body.isConnected||!rec||rec.disabled)return;
   const panel=document.createElement('section');
   if(rec.error){panel.textContent='Local recovery unavailable. Download a password-protected file below.';body.prepend(panel);return}
   try{
     const state=await unlock(rec);
     const n=Object.keys(state.entries).length;
     panel.innerHTML=`<h3>Encrypted recovery copy</h3><p>${n} application${n===1?'':'s'} · ${when(rec.created,true)} · Verified on this device</p><p class="space">The recovery key stays in this browser. Clearing site data removes both the key and the copy. Use the password-protected download below to move devices.</p><div class="actions"><button type="button">Review recovery copy</button><button type="button" class="plain warnText">Forget copy</button></div>`;
     panel.querySelector('button').onclick=()=>{
       const missing=Object.entries(state.entries).filter(([k])=>!saved.entries[k]).length;
       pending={state};
       show('Review recovery copy',`<p>${n} saved applications. ${missing} missing here. Existing records take priority.</p>${btn('merge','Restore missing records','','primary')}${btn('close','Cancel')}`)
     };
     panel.querySelectorAll('button')[1].onclick=async()=>{
       if(!confirm('Forget this recovery copy? Your application list stays unchanged.'))return;
       try{await transaction('put',{disabled:true});snapshot=Promise.resolve(null);panel.remove();toast('Recovery copy removed.')}
       catch{toast('Unable to remove this copy.',true)}
     };
   }catch{panel.textContent='The recovery copy could not be opened. Download a new file below.'}
   body.prepend(panel)
 }
 document.addEventListener('click',e=>{
   if(e.target.closest('[data-act="backup"]'))queueMicrotask(draw)
 });
})();

