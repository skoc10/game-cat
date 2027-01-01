"use strict"
/**
 * Oyunun gölgelendiricilerini oyuncu daha sayfadayken ve oyun inerken kurar. Tarayıcı kurduğu programı kaynağıyla
 * tanıyıp saklar; oyun aynısını isteyince hazır bulur. Yoksa her malzeme ilk göründüğünde oyun çeyrek saniye takılır,
 * açılış da üç kat sürer.
 *
 * Liste tools/web_golge.sh ile toplanır (web/golgeler.json.gz): programlar ve oyunun onlarla hangi koşullarda çizdiği.
 * Ekran kartı asıl hazırlığı ilk çizimde yapar; o yüzden her koşulda görünmeyen bir üçgen çizilir.
 *
 * address: liste. smooth: oyunun bu bilgisayarda seçeceği kenar yumuşatma (piksel başına örnek). tell(0-1): ilerleme.
 */
async function isit(address, smooth, tell) {
	const pause = (ms = 0) => new Promise((done) => setTimeout(done, ms))
	const got = await fetch(address)
	if (!got.ok) throw new Error(`${address}: ${got.status}`)
	const book = await new Response(got.body.pipeThrough(new DecompressionStream("gzip"))).json()
	const canvas = document.createElement("canvas")
	canvas.width = canvas.height = 4
	const gl = canvas.getContext("webgl2", book.attr)
	for (const name of book.ext) gl.getExtension(name)
	const ahead = gl.getExtension("KHR_parallel_shader_compile")

	// --- Programların hepsi sıraya verilir; tarayıcı birkaçını birden, arka planda kurar ---
	const source = (runs) => {
		const out = []
		for (let i = 0; i < runs.length; i += 2) for (let n = 0; n < runs[i + 1]; n++) out.push(book.lines[runs[i] + n])
		return out.join("\n")
	}
	const programs = []
	for (const [v, f, names, feed] of book.programs) {
		const program = gl.createProgram()
		for (const [type, runs] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) {
			const shader = gl.createShader(type)
			gl.shaderSource(shader, source(runs))
			gl.compileShader(shader)
			gl.attachShader(program, shader)
		}
		for (const [at, name] of names) gl.bindAttribLocation(program, at, name)
		if (feed) gl.transformFeedbackVaryings(program, ...feed)
		gl.linkProgram(program)
		programs.push(program)
		if (programs.length % 16 === 0) await pause()
	}

	// --- Çizimin istediği şeyler; her biri bir kez kurulur ---
	const once = (make) => {
		const made = new Map()
		return (key, ...more) => {
			const name = JSON.stringify([key, ...more])
			if (!made.has(name)) made.set(name, make(key, ...more))
			return made.get(name)
		}
	}
	const buffer = once((_, target, size) => {
		const one = gl.createBuffer()
		gl.bindBuffer(target, one)
		gl.bufferData(target, size, gl.DYNAMIC_COPY)
		return one
	})
	const frame = once((shape) => {
		const one = gl.createFramebuffer()
		// Kayıt en yüksek kalitede yapıldı. Evi çizen görüntüler (16 bitlik renk) seçilen kaliteye uyar, dolap uymaz.
		const house = shape[0].some(([, , format]) => format === gl.RGBA16F)
		gl.bindFramebuffer(gl.FRAMEBUFFER, one)
		for (const [place, kind, format, a, b] of shape[0]) {
			if (kind === "kutu") {
				const box = gl.createRenderbuffer()
				gl.bindRenderbuffer(gl.RENDERBUFFER, box)
				if (a) gl.renderbufferStorageMultisample(gl.RENDERBUFFER, house ? smooth : a, format, 4, 4)
				else gl.renderbufferStorage(gl.RENDERBUFFER, format, 4, 4)
				gl.framebufferRenderbuffer(gl.FRAMEBUFFER, place, gl.RENDERBUFFER, box)
			} else {
				const picture = gl.createTexture()
				gl.activeTexture(gl.TEXTURE0)
				gl.bindTexture(gl.TEXTURE_2D, picture)
				if (kind === "depo") gl.texStorage2D(gl.TEXTURE_2D, 1, format, 4, 4)
				else gl.texImage2D(gl.TEXTURE_2D, 0, format, 4, 4, 0, a, b, null)
				gl.framebufferTexture2D(gl.FRAMEBUFFER, place, gl.TEXTURE_2D, picture, 0)
			}
		}
		gl.drawBuffers(shape[1])
		return one
	})
	const array = once((shape) => {
		const one = gl.createVertexArray()
		gl.bindVertexArray(one)
		for (const [at, size, type, how, stride, offset, step, from] of shape) {
			gl.bindBuffer(gl.ARRAY_BUFFER, buffer(from, gl.ARRAY_BUFFER, 4096))
			gl.enableVertexAttribArray(at)
			if (how === 2) gl.vertexAttribIPointer(at, size, type, stride, offset)
			else gl.vertexAttribPointer(at, size, type, !!how, stride, offset)
			if (step) gl.vertexAttribDivisor(at, step)
		}
		return one
	})
	/** Her doku türü kendi yuvasında durur; ilk yuva çizilen görüntüler kurulurken kullanılır. */
	let slots = 0
	const picture = once((type) => {
		const [target, format] = {
			[gl.SAMPLER_3D]: [gl.TEXTURE_3D, gl.RGBA8],
			[gl.SAMPLER_CUBE]: [gl.TEXTURE_CUBE_MAP, gl.RGBA8],
			[gl.SAMPLER_2D_ARRAY]: [gl.TEXTURE_2D_ARRAY, gl.RGBA8],
			[gl.SAMPLER_2D_SHADOW]: [gl.TEXTURE_2D, gl.DEPTH_COMPONENT16],
			[gl.SAMPLER_2D_ARRAY_SHADOW]: [gl.TEXTURE_2D_ARRAY, gl.DEPTH_COMPONENT16],
			[gl.SAMPLER_CUBE_SHADOW]: [gl.TEXTURE_CUBE_MAP, gl.DEPTH_COMPONENT16],
			[gl.INT_SAMPLER_2D]: [gl.TEXTURE_2D, gl.RGBA8I],
			[gl.UNSIGNED_INT_SAMPLER_2D]: [gl.TEXTURE_2D, gl.RGBA8UI],
		}[type] ?? [gl.TEXTURE_2D, gl.RGBA8]
		gl.activeTexture(gl.TEXTURE0 + ++slots)
		gl.bindTexture(target, gl.createTexture())
		gl.texParameteri(target, gl.TEXTURE_MIN_FILTER, gl.NEAREST)
		gl.texParameteri(target, gl.TEXTURE_MAG_FILTER, gl.NEAREST)
		if (format === gl.DEPTH_COMPONENT16) gl.texParameteri(target, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE)
		if (target === gl.TEXTURE_3D || target === gl.TEXTURE_2D_ARRAY) gl.texStorage3D(target, 1, format, 1, 1, 1)
		else gl.texStorage2D(target, 1, format, 1, 1)
		return slots
	})
	/** Programı çizime hazırlar, köşelerden okuduklarını [yeri, tam sayı mı] diye döndürür; kurulamadıysa hiçbir şey. */
	function ready(program) {
		if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null
		gl.useProgram(program)
		for (let i = 0; i < gl.getProgramParameter(program, gl.ACTIVE_UNIFORMS); i++) {
			const { name, type, size } = gl.getActiveUniform(program, i)
			const place = gl.getUniformLocation(program, name)
			const sampler = type >= gl.SAMPLER_2D && type <= gl.SAMPLER_2D_SHADOW || type >= gl.SAMPLER_2D_ARRAY && type <= gl.SAMPLER_CUBE_SHADOW
					|| type >= gl.INT_SAMPLER_2D && type <= gl.UNSIGNED_INT_SAMPLER_2D_ARRAY
			if (place && sampler) gl.uniform1iv(place, new Int32Array(size).fill(picture(type)))
		}
		const inputs = []
		for (let i = 0; i < gl.getProgramParameter(program, gl.ACTIVE_ATTRIBUTES); i++) {
			const { name, type } = gl.getActiveAttrib(program, i)
			if (!name.startsWith("gl_")) inputs.push([gl.getAttribLocation(program, name), type === gl.UNSIGNED_INT || type >= gl.UNSIGNED_INT_VEC2 && type <= gl.UNSIGNED_INT_VEC4])
		}
		return inputs
	}
	function draw([id, at, form, blend, mask, cover, mode, many, feed], inputs) {
		const shape = book.frames[at]
		gl.bindFramebuffer(gl.FRAMEBUFFER, shape && frame(shape))
		gl.bindVertexArray(array(book.arrays[form]))
		// Modelde bulunmayan veri sabit bir değerden okunur; onun da türü tutmalı.
		for (const [place, whole] of inputs) {
			if (book.arrays[form].some(([one]) => one === place)) continue
			if (whole) gl.vertexAttribI4ui(place, 0, 0, 0, 0)
			else gl.vertexAttrib4f(place, 0, 0, 0, 0)
		}
		if (blend) {
			gl.enable(gl.BLEND)
			gl.blendFuncSeparate(...blend.slice(0, 4))
			gl.blendEquationSeparate(...blend.slice(4))
		} else gl.disable(gl.BLEND)
		gl.colorMask(...mask.map(Boolean))
		if (cover) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE)
		else gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE)
		if (feed) {
			const [names, how] = book.programs[id][3]
			const count = how === gl.SEPARATE_ATTRIBS ? names.length : 1
			for (let i = 0; i < count; i++) gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER, i, buffer(`sonuç ${i}`, gl.TRANSFORM_FEEDBACK_BUFFER, 4096))
			gl.enable(gl.RASTERIZER_DISCARD)
			gl.beginTransformFeedback(feed - 1)
		}
		if (many) gl.drawArraysInstanced(mode, 0, 3, 1)
		else gl.drawArrays(mode, 0, 3)
		if (feed) {
			gl.endTransformFeedback()
			gl.disable(gl.RASTERIZER_DISCARD)
		}
	}
	/** Ekran kartı yetişene kadar bekler; sayfa bu arada donmaz. */
	async function caught_up() {
		const sign = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0)
		gl.flush()
		while (sign && gl.getSyncParameter(sign, gl.SYNC_STATUS) !== gl.SIGNALED && !gl.isContextLost()) await pause(4)
	}

	// --- Kurulan her program hemen çizilir; ötekiler bu sırada kurulmayı sürdürür ---
	gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, buffer("ortak", gl.UNIFORM_BUFFER, 65536))
	gl.viewport(0, 0, 4, 4)
	const uses = programs.map(() => [])
	for (const one of book.draws) uses[one[0]].push(one)
	for (const [i, program] of programs.entries()) {
		while (ahead && !gl.getProgramParameter(program, ahead.COMPLETION_STATUS_KHR) && !gl.isContextLost()) await pause(10)
		const inputs = uses[i].length ? ready(program) : null
		if (inputs) for (const one of uses[i]) draw(one, inputs)
		if (inputs || !ahead) await caught_up()
		tell((i + 1) / programs.length)
	}
	const wrong = gl.getError()
	gl.getExtension("WEBGL_lose_context")?.loseContext()
	if (wrong) console.warn("isit.js: çizim hatası", wrong)
}
