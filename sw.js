self.addEventListener("push", e => {
  let d = {title: "New jobs", body: "Open to view"};
  try { d = e.data.json(); } catch (_) {}
  e.waitUntil(self.registration.showNotification(d.title, {body: d.body, icon: "icon-192.png"}));
});
self.addEventListener("notificationclick", e => {
  e.notification.close();
  e.waitUntil(clients.matchAll({type: "window"}).then(list =>
    list.length ? list[0].focus() : clients.openWindow("./")));
});
