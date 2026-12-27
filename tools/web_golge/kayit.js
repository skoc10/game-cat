// Tur oynarken sayfada çalışır: motorun kurduğu her gölgelendirici programını ve onunla hangi koşullarda çizdiğini
// kaydeder (topla.mjs toplar, web/isit.js yineler). Koşullar ekran kartının ilk çizimde hazırladığı şeylerdir:
// çizilen görüntünün biçimi, köşe verilerinin dizilişi, saydamlık karışımı.
(() => {
	const P = WebGL2RenderingContext.prototype
	const FRAME = 0x8D40, READ = 0x8CA8, ARRAY = 0x8892, BLEND = 0x0BE2, COVER = 0x809E, FACE = 0x8515, CUBE = 0x8513
	/** İşlevin ardına kayıt ekler. Yalnızca oyunun çizdiği tuval dinlenir. */
	const after = (name, then) => {
		const old = P[name]
		P[name] = function (...a) { const got = old.apply(this, a); if (this.canvas.id === "canvas") then.call(this, a, got); return got }
	}
	const context = { attr: null, ext: [] }
	const programs = new Map(), draws = new Map()

	const take = HTMLCanvasElement.prototype.getContext
	HTMLCanvasElement.prototype.getContext = function (kind, attr) {
		if (kind === "webgl2" && this.id === "canvas") context.attr = { ...attr }
		return take.call(this, kind, attr)
	}
	after("getExtension", ([name], got) => { if (got && !context.ext.includes(name)) context.ext.push(name) })

	// --- Programlar ---
	const kind = new WeakMap(), text = new WeakMap(), parts = new WeakMap(), names = new WeakMap(), feeds = new WeakMap(), made = new WeakMap()
	const list = (map, key) => { if (!map.has(key)) map.set(key, []); return map.get(key) }
	after("createShader", ([type], got) => kind.set(got, type))
	after("shaderSource", ([shader, source]) => text.set(shader, source))
	after("attachShader", ([program, shader]) => list(parts, program).push(shader))
	after("bindAttribLocation", ([program, at, name]) => list(names, program).push([at, name]))
	after("transformFeedbackVaryings", ([program, out, mode]) => feeds.set(program, [[...out], mode]))
	after("linkProgram", function ([program]) {
		const source = (type) => text.get(parts.get(program).find((one) => kind.get(one) === type))
		const one = { v: source(this.VERTEX_SHADER), f: source(this.FRAGMENT_SHADER), a: names.get(program) ?? [], t: feeds.get(program) ?? null }
		const key = JSON.stringify(one)
		if (!programs.has(key)) programs.set(key, { id: programs.size, ...one })
		made.set(program, { id: programs.get(key).id, used: null })
	})

	// --- Koşullar ---
	const now = { program: null, frame: null, read: null, box: null, array: null, buffer: null, unit: 0, units: {}, on: {}, func: [1, 0, 1, 0], eq: [0x8006, 0x8006], mask: [true, true, true, true], feed: 0 }
	const shapes = new WeakMap(), frames = new Map(), arrays = new Map()
	const frame = (target) => { const key = target === READ ? now.read : now.frame; if (!frames.has(key)) frames.set(key, { parts: {}, out: null, said: null }); return frames.get(key) }
	const array = () => { if (!arrays.has(now.array)) arrays.set(now.array, {}); return arrays.get(now.array) }
	const bound = (target) => now.units[now.unit]?.[target >= FACE && target < FACE + 6 ? CUBE : target]

	after("useProgram", ([program]) => { now.program = program })
	after("bindFramebuffer", ([target, one]) => { if (target !== READ) now.frame = one; if (target === READ || target === FRAME) now.read = one })
	after("bindRenderbuffer", ([, one]) => { now.box = one })
	after("activeTexture", ([unit]) => { now.unit = unit })
	after("bindTexture", ([target, one]) => { (now.units[now.unit] ??= {})[target] = one })
	after("bindBuffer", ([target, one]) => { if (target === ARRAY) now.buffer = one })
	after("bindVertexArray", ([one]) => { now.array = one })
	for (const name of ["texImage2D", "texImage3D"]) {
		after(name, (a) => {
			const one = bound(a[0])
			if (a[1] === 0 && one) shapes.set(one, name === "texImage2D" ? ["resim", a[2], a[6], a[7]] : ["resim", a[2], a[7], a[8]])
		})
	}
	for (const name of ["texStorage2D", "texStorage3D"]) after(name, ([target, , format]) => { const one = bound(target); if (one) shapes.set(one, ["depo", format]) })
	after("renderbufferStorage", ([, format]) => shapes.set(now.box, ["kutu", format, 0]))
	after("renderbufferStorageMultisample", ([, samples, format]) => shapes.set(now.box, ["kutu", format, samples]))
	const attach = (target, place, one) => { const f = frame(target); f.said = null; one ? f.parts[place] = one : delete f.parts[place] }
	after("framebufferTexture2D", ([target, place, , one]) => attach(target, place, one))
	after("framebufferTextureLayer", ([target, place, one]) => attach(target, place, one))
	after("framebufferRenderbuffer", ([target, place, , one]) => attach(target, place, one))
	after("drawBuffers", ([out]) => { const f = frame(FRAME); f.out = [...out]; f.said = null })
	after("enableVertexAttribArray", ([i]) => { (array()[i] ??= {}).on = true })
	after("disableVertexAttribArray", ([i]) => { (array()[i] ??= {}).on = false })
	after("vertexAttribPointer", ([i, size, type, share, stride, offset]) => { Object.assign(array()[i] ??= {}, { p: [size, type, share ? 1 : 0, stride, offset], b: now.buffer }) })
	after("vertexAttribIPointer", ([i, size, type, stride, offset]) => { Object.assign(array()[i] ??= {}, { p: [size, type, 2, stride, offset], b: now.buffer }) })
	after("vertexAttribDivisor", ([i, step]) => { (array()[i] ??= {}).step = step })
	after("enable", ([what]) => { now.on[what] = true })
	after("disable", ([what]) => { now.on[what] = false })
	after("blendFunc", ([a, b]) => { now.func = [a, b, a, b] })
	after("blendFuncSeparate", (a) => { now.func = a })
	after("blendEquation", ([a]) => { now.eq = [a, a] })
	after("blendEquationSeparate", (a) => { now.eq = a })
	after("colorMask", (a) => { now.mask = a })
	after("beginTransformFeedback", ([mode]) => { now.feed = mode + 1 })
	after("endTransformFeedback", () => { now.feed = 0 })

	function target() {
		if (now.frame === null) return "[]"
		const one = frame(FRAME)
		return one.said ??= JSON.stringify([Object.entries(one.parts).map(([place, what]) => [Number(place), ...(shapes.get(what) ?? ["?"])]), one.out])
	}
	/** Programın okuduğu köşe verileri: [yeri, boyu, türü, 1: paylı 2: tam sayı, adımı, başlangıcı, örnek adımı, tamponu]. */
	function layout(gl, program) {
		if (!program.used) {
			program.used = []
			for (let i = 0; i < gl.getProgramParameter(now.program, gl.ACTIVE_ATTRIBUTES); i++) {
				const at = gl.getAttribLocation(now.program, gl.getActiveAttrib(now.program, i).name)
				if (at >= 0) program.used.push(at)
			}
			program.used.sort((a, b) => a - b)
		}
		const all = array(), buffers = []
		return program.used.filter((i) => all[i]?.on && all[i].p).map((i) => {
			if (!buffers.includes(all[i].b)) buffers.push(all[i].b)
			return [i, ...all[i].p, all[i].step ?? 0, buffers.indexOf(all[i].b)]
		})
	}
	const note = (many) => function ([mode]) {
		const program = made.get(now.program)
		if (!program) return
		const key = `${program.id}|${target()}|${JSON.stringify(layout(this, program))}|${JSON.stringify([now.on[BLEND] ? [...now.func, ...now.eq] : 0, now.mask.map(Number), now.on[COVER] ? 1 : 0, mode, many, now.feed])}`
		draws.set(key, (draws.get(key) ?? 0) + 1)
	}
	for (const name of ["drawArrays", "drawElements"]) {
		after(name, note(0))
		after(name + "Instanced", note(1))
	}

	/** Kayıt; satırlar bir kez yazılır, programlar satır numaralarıyla anlatılır. */
	window.kayit_dok = () => {
		const lines = new Map()
		const number = (source) => source.split("\n").map((line) => { if (!lines.has(line)) lines.set(line, lines.size); return lines.get(line) })
		const all = [...programs.values()].map(({ v, f, a, t }) => [number(v), number(f), a, t])
		return JSON.stringify({ ...context, lines: [...lines.keys()], programs: all, draws: [...draws.keys()] })
	}
})()
