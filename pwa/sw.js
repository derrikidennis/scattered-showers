/* Spare key (added 1.4.3). The app asks the internet for a fresh page first. Only if that fails, or takes more than
   WAIT_MS, does it open the last saved copy, so a sleeping iPad can't leave a blank screen. Nothing else is saved:
   readings, radar and alerts always come from the internet. */
const CACHE="ss-page-v1", WAIT_MS=6000;
const HOME=self.registration.scope;
const isHome=u=>{ const p=new URL(u).pathname, h=new URL(HOME).pathname; return p===h||p===h+"index.html"; };

self.addEventListener("install",e=>{ self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c=>c.add(new Request(HOME,{cache:"reload"}))).catch(()=>{})); });
self.addEventListener("activate",e=>{ e.waitUntil(caches.keys()
  .then(ks=>Promise.all(ks.filter(k=>k.startsWith("ss-page-")&&k!==CACHE).map(k=>caches.delete(k))))
  .then(()=>self.clients.claim())); });

self.addEventListener("fetch",e=>{
  const req=e.request;
  if(req.mode!=="navigate"||!isHome(req.url)) return;
  const net=fetch(req).then(async res=>{ if(res.ok){ const c=await caches.open(CACHE); await c.put(HOME,res.clone()); } return res; });
  const saved=()=>caches.open(CACHE).then(c=>c.match(HOME));
  e.waitUntil(net.catch(()=>{}));
  e.respondWith(new Promise((done,fail)=>{
    let over=false; const give=r=>{ if(!over){ over=true; clearTimeout(t); done(r); } };
    const t=setTimeout(()=>saved().then(s=>{ if(s) give(s); }),WAIT_MS);
    net.then(res=>{ if(res.ok) give(res); else saved().then(s=>give(s||res)); },
             err=>saved().then(s=>{ if(s) give(s); else if(!over){ over=true; clearTimeout(t); fail(err); } }));
  }));
});
