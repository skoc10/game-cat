// Oyunun iş parçacıkları için tarayıcı her yanıtta iki başlık ister; GitHub Pages bunları gönderemez, burada eklenir.
self.addEventListener("install", () => self.skipWaiting())
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()))
self.addEventListener("fetch", (event) => {
	const asked = event.request
	const where = new URL(asked.url)
	if (asked.method !== "GET" || where.origin !== location.origin) return
	// Oyunun büyük dosyaları başlık istemez. Yavaş bağlantıda tarayıcı bu betiği indirme bitmeden kapatabilir.
	if (where.pathname.endsWith(".gz")) return
	event.respondWith(fetch(asked).then((got) => {
		const heads = new Headers(got.headers)
		heads.set("Cross-Origin-Opener-Policy", "same-origin")
		heads.set("Cross-Origin-Embedder-Policy", "require-corp")
		heads.set("Cross-Origin-Resource-Policy", "same-origin")
		return new Response(got.body, { status: got.status, statusText: got.statusText, headers: heads })
	}))
})
