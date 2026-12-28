// 前のアドレスの通知は使わない。新しいアドレス（/gamepricechecker/）を開くと登録し直される
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.registration.unregister()));
