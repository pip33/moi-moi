const V="moi-moi-v14";
const SHELL=["./","index.html","config.js","foods.js","manifest.webmanifest","branch.png","flower.png","scenes/day.webp","scenes/week.webp","scenes/food.webp","scenes/diary.webp","scenes/rain.webp","scenes/orchid.webp","scenes/orchid-wine.webp","icon-192.png","fb/firebase-app.js","fb/firebase-auth.js","fb/firebase-firestore.js"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
// network first for our own files, so updates arrive; cache as fallback offline
self.addEventListener("fetch",e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin)return;
  e.respondWith(fetch(e.request,{cache:"no-cache"}).then(r=>{const c=r.clone();caches.open(V).then(x=>x.put(e.request,c));return r}).catch(()=>caches.match(e.request).then(r=>r||caches.match("index.html"))));
});
// reminders
self.addEventListener("push",e=>{let d={};try{d=e.data.json()}catch(_){d={body:e.data&&e.data.text()}}
  e.waitUntil(self.registration.showNotification(d.title||"moi moi",{body:d.body||"",icon:"icon-192.png",badge:"icon-192.png",tag:d.tag,data:{url:"./"}}))});
self.addEventListener("notificationclick",e=>{e.notification.close();e.waitUntil(clients.matchAll({type:"window",includeUncontrolled:true}).then(cs=>{for(const c of cs){if("focus"in c)return c.focus()}return clients.openWindow("./")}))});
