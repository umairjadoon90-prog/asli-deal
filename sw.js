// Always the newest app and prices when online; the last copy when offline.
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',(e)=>e.waitUntil(clients.claim()));
self.addEventListener('fetch',(e)=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
  e.respondWith((async()=>{const c=await caches.open('asli');try{const r=await fetch(e.request);if(r.ok)await c.put(u.pathname,r.clone());return r}catch(x){const r=await c.match(u.pathname);if(r)return r;throw x}})())});
