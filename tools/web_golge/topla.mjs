// Turu (tur.gd) ayrı profilli, penceresiz Chrome'larda oynatır ve gölgelendirici listesini yazar.
// Kullanım: node tools/web_golge/topla.mjs <dışa aktarılan klasör> <çıktı.json.gz> <damga>
import { spawn } from "node:child_process"
import { createReadStream, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { createServer } from "node:http"
import { tmpdir } from "node:os"
import { extname, join } from "node:path"
import { gzipSync } from "node:zlib"

const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
const PARTS = 8
/** Aynı anda açık duran Chrome sayısı; fazlası ekran kartını boğar, hepsi yavaşlar. */
const TOGETHER = 4
const LIMIT = 240000
const KINDS = { ".html": "text/html", ".js": "text/javascript", ".wasm": "application/wasm" }
const [folder, out, stamp] = process.argv.slice(2)
const wait = (ms) => new Promise((done) => setTimeout(done, ms))

const server = createServer((ask, answer) => {
	const path = join(folder, new URL(ask.url, "http://x").pathname.replace(/\/$/, "/index.html"))
	if (path.includes("..") || !existsSync(path)) return answer.writeHead(404).end()
	answer.writeHead(200, { "Content-Type": KINDS[extname(path)] ?? "application/octet-stream", "Cross-Origin-Opener-Policy": "same-origin", "Cross-Origin-Embedder-Policy": "require-corp" })
	createReadStream(path).pipe(answer)
}).listen(0, "127.0.0.1")
await new Promise((done) => server.on("listening", done))

async function play(part) {
	const profile = mkdtempSync(join(tmpdir(), "web-golge-"))
	const chrome = spawn(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--mute-audio", "--disable-sync",
		"--disable-background-networking", "--disable-component-update", "--autoplay-policy=no-user-gesture-required", "--window-size=640,360", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] })
	const gone = new Promise((done) => chrome.on("exit", done))
	try {
		const port = await new Promise((done, fail) => {
			chrome.stderr.on("data", (text) => { const found = String(text).match(/ws:\/\/127\.0\.0\.1:(\d+)\//); if (found) done(found[1]) })
			setTimeout(() => fail(new Error("Chrome açılmadı")), 20000)
		})
		const page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((one) => one.type === "page")
		const socket = new WebSocket(page.webSocketDebuggerUrl)
		await new Promise((done) => socket.addEventListener("open", done))
		const asked = new Map()
		let refused = ""
		socket.addEventListener("message", ({ data }) => {
			const said = JSON.parse(data)
			if (said.method === "Log.entryAdded" && said.params.entry.text.includes("GL_INVALID")) refused ||= said.params.entry.text
			if (said.method === "Runtime.consoleAPICalled" && said.params.type === "error") console.log(`#${part}`, said.params.args.map((one) => one.value).join(" ").slice(0, 300))
			asked.get(said.id)?.(said)
		})
		let count = 0
		const send = (method, params = {}) => new Promise((done, fail) => { asked.set(++count, (said) => said.error ? fail(new Error(said.error.message)) : done(said.result)); socket.send(JSON.stringify({ id: count, method, params })) })
		const run = async (expression) => (await send("Runtime.evaluate", { expression, returnByValue: true })).result.value
		await send("Runtime.enable")
		await send("Log.enable")
		await send("Page.enable")
		await send("Page.addScriptToEvaluateOnNewDocument", { source: readFileSync(new URL("kayit.js", import.meta.url), "utf8") })
		await send("Page.navigate", { url: `http://127.0.0.1:${server.address().port}/#${part}` })
		const from = Date.now()
		while (!await run("window.tur_bitti")) {
			if (Date.now() - from > LIMIT) throw new Error(`#${part} bitmedi`)
			await wait(500)
		}
		// Reddedilen çizimin eşyası ekranda görünmez; oyun da bunu söylemez.
		if (refused) throw new Error(`#${part}: ekran kartı bir çizimi reddetti: ${refused.slice(0, 300)}`)
		const got = JSON.parse(await run("kayit_dok()"))
		console.log(`#${part}: ${got.programs.length} program, ${got.draws.length} çizim koşulu, ${((Date.now() - from) / 1000).toFixed(0)} sn`)
		return got
	} finally {
		chrome.kill()
		await gone
		rmSync(profile, { recursive: true, force: true, maxRetries: 5 })
	}
}

// Bir bölüm yarıda kalsa da ötekilerin bitmesi beklenir; yoksa Chrome'ları arkada açık kalır.
const all = [], failed = []
const queue = [...Array(PARTS).keys()]
await Promise.all(Array.from({ length: TOGETHER }, async () => {
	while (queue.length) {
		const part = queue.shift()
		await play(part).then((got) => { all[part] = got }, (error) => failed.push(error.message))
	}
}))
server.close()
if (failed.length) {
	console.error(failed.join("\n"))
	process.exit(1)
}

/** Değeri listeye bir kez koyar, sırasını verir. */
const shelf = () => { const seen = new Map(); return { put: (one, key = JSON.stringify(one)) => { if (!seen.has(key)) seen.set(key, [seen.size, one]); return seen.get(key)[0] }, list: () => [...seen.values()].map(([, one]) => one) } }
const lines = shelf(), programs = shelf(), frames = shelf(), arrays = shelf(), draws = shelf()
/** 5, 6, 7, 20, 21 → [5, 3, 20, 2] */
const runs = (numbers) => numbers.reduce((got, n) => { if (got.length && got.at(-2) + got.at(-1) === n) got[got.length - 1]++; else got.push(n, 1); return got }, [])
/** Verinin tamponda nereden başladığı modelden modele değişir ama ekran kartı için fark etmez; birlikte duranların arası kalır. */
function settle(array) {
	const near = (a, b) => a[4] === b[4] && a[6] === b[6] && a[7] === b[7]
	return array.map((one) => one.with(5, one[5] - Math.min(...array.filter((other) => near(one, other)).map((other) => other[5]))))
}
for (const part of all) {
	const line = part.lines.map((text) => lines.put(text, text))
	const program = part.programs.map(([v, f, a, t]) => programs.put([runs(v.map((n) => line[n])), runs(f.map((n) => line[n])), a, t]))
	for (const text of part.draws) {
		const [id, frame, array, rest] = text.split("|")
		if (frame.includes('"?"')) continue
		const [boxes, out = null] = JSON.parse(frame)
		draws.put([program[id], frames.put(boxes ? [boxes, out ?? [0x8CE0]] : null), arrays.put(settle(JSON.parse(array))), ...JSON.parse(rest)])
	}
}
const made = JSON.stringify({ stamp, attr: all[0].attr, ext: all[0].ext, lines: lines.list(), programs: programs.list(), frames: frames.list(), arrays: arrays.list(), draws: draws.list() })
writeFileSync(out, gzipSync(made, { level: 9 }))
console.log(`Toplam ${programs.list().length} program, ${draws.list().length} çizim koşulu; ${out} ${(readFileSync(out).length / 1000).toFixed(0)} KB`)
process.exit(0)
