const C='friday-santhai-v3';
const CORE=['./','./index.html','./catalog.js','./manifest.json','./icon-192.png','./icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(CORE)));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))));self.clients.claim()});
const put=(req,res)=>{if(res&&(res.ok||res.type==='opaque')){const cp=res.clone();caches.open(C).then(c=>c.put(req,cp))}return res};
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  // fresh first for the page, prices and photo list; fall back to the saved copy offline
  if(r.mode==='navigate'||u.pathname.endsWith('.json')||u.pathname.endsWith('.html')){
    e.respondWith(fetch(r).then(res=>put(r,res)).catch(()=>caches.match(r).then(h=>h||caches.match('./index.html'))));return;
  }
  e.respondWith(caches.match(r).then(h=>h||fetch(r).then(res=>put(r,res))));
});
