// The thin layer over WebGL2: programs, buffers, pictures. Knows nothing about the game.
export class Gfx {
  constructor(canvas, smoothEdges) {
    const want = { antialias: smoothEdges, alpha: false, depth: true, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false, desynchronized: false };
    const gl = canvas.getContext('webgl2', want); if (!gl) throw new Error('webgl2'); this.gl = gl; this.canvas = canvas; this.smooth = !!smoothEdges; this.aniso = gl.getExtension('EXT_texture_filter_anisotropic'); this.half = gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
    const x = gl.getExtension('WEBGL_debug_renderer_info'), full = String((x && gl.getParameter(x.UNMASKED_RENDERER_WEBGL)) || gl.getParameter(gl.RENDERER) || ''); this.soft = /swiftshader|llvmpipe|softpipe|software|basic render|microsoft basic/i.test(full);
    this.card = this.soft ? '' : (/^ANGLE \([^,]*, (?:ANGLE Metal Renderer: )?(.*?)(?: \(0x[0-9a-f]+\))?(?: Direct3D.*| \(.*|, .*|\))$/i.exec(full)?.[1] ?? full).replace(/\(R\)|\(TM\)|Mesa |, or similar/gi, '').replace(/\s+/g, ' ').trim().slice(0, 48);
    this.programs = []; this.draws = 0; this.tris = 0; this.now = null; this.cull = this.blend = this.write = null; gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
  }
  /** All programs are asked for first and looked at only when they are used, so that the browser can compile them side by side. */
  program(name, vs, fs, defs = '') {
    const gl = this.gl, head = `#version 300 es\n${defs}\nprecision highp float; precision highp int; precision highp sampler2DArray; precision highp sampler2DShadow; precision highp sampler3D;\n`, make = (kind, src) => { const s = gl.createShader(kind); gl.shaderSource(s, head + src); gl.compileShader(s); return s; };
    const p = gl.createProgram(), v = make(gl.VERTEX_SHADER, vs), f = make(gl.FRAGMENT_SHADER, fs); gl.attachShader(p, v); gl.attachShader(p, f); gl.linkProgram(p); const o = { name, p, v, f, ready: false, at: {}, units: 0 }; this.programs.push(o); return o;
  }
  use(o) {
    const gl = this.gl; if (!o.ready) {
      if (!gl.getProgramParameter(o.p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(`${o.name}: ${gl.getProgramInfoLog(o.p)}\n${gl.getShaderInfoLog(o.v)}\n${gl.getShaderInfoLog(o.f)}`);
      const n = gl.getProgramParameter(o.p, gl.ACTIVE_UNIFORMS) || 0; gl.useProgram(o.p); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(o.p, i), k = a.name.replace(/\[0\]$/, ''), l = gl.getUniformLocation(o.p, a.name); if (!l) continue; o.at[k] = l; if (a.type === gl.SAMPLER_2D || a.type === gl.SAMPLER_2D_ARRAY || a.type === gl.SAMPLER_2D_SHADOW || a.type === gl.SAMPLER_CUBE || a.type === gl.SAMPLER_3D) gl.uniform1i(l, UNIT[k]); }
      const b = gl.getUniformBlockIndex(o.p, 'Frame'); if (b !== gl.INVALID_INDEX) gl.uniformBlockBinding(o.p, b, 0); o.ready = true; this.now = o; return o.at;
    }
    if (this.now !== o) { gl.useProgram(o.p); this.now = o; } return o.at;
  }
  buffer(data, index = false, dynamic = false) { const gl = this.gl, b = gl.createBuffer(), t = index ? gl.ELEMENT_ARRAY_BUFFER : gl.ARRAY_BUFFER; gl.bindVertexArray(null); gl.bindBuffer(t, b); gl.bufferData(t, data, dynamic ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW); return b; }
  /** attributes: [place, size, type, normalized, stride, offset, buffer, per instance?]; whole numbers: type with int: true */
  array(list, index) {
    const gl = this.gl, a = gl.createVertexArray(); gl.bindVertexArray(a);
    for (const [at, n, type, norm, stride, off, buf, div, int] of list) { gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.enableVertexAttribArray(at); if (int) gl.vertexAttribIPointer(at, n, type, stride, off); else gl.vertexAttribPointer(at, n, type, norm, stride, off); if (div) gl.vertexAttribDivisor(at, div); }
    if (index) gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, index); gl.bindVertexArray(null); return a;
  }
  texture(w, h, { data = null, srgb = false, mips = false, repeat = false, format, near = false, layers = 0, depth = false, aniso = 0 } = {}) {
    const gl = this.gl, t = gl.createTexture(), k = layers ? gl.TEXTURE_2D_ARRAY : gl.TEXTURE_2D; gl.activeTexture(gl.TEXTURE0 + 15); gl.bindTexture(k, t); const inner = format ?? (depth ? gl.DEPTH_COMPONENT24 : srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8), levels = mips ? 1 + Math.floor(Math.log2(Math.max(w, h))) : 1;
    if (layers) gl.texStorage3D(k, levels, inner, w, h, layers); else gl.texStorage2D(k, levels, inner, w, h); if (data) this.fill(t, data, w, h);
    gl.texParameteri(k, gl.TEXTURE_MIN_FILTER, near ? gl.NEAREST : mips ? (this.soft ? gl.LINEAR_MIPMAP_NEAREST : gl.LINEAR_MIPMAP_LINEAR) : gl.LINEAR); gl.texParameteri(k, gl.TEXTURE_MAG_FILTER, near ? gl.NEAREST : gl.LINEAR); const r = repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE; gl.texParameteri(k, gl.TEXTURE_WRAP_S, r); gl.texParameteri(k, gl.TEXTURE_WRAP_T, r);
    if (depth) { gl.texParameteri(k, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(k, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL); } if (aniso > 1 && this.aniso) gl.texParameterf(k, this.aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(aniso, gl.getParameter(this.aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
    return Object.assign(t, { w, h, kind: k, mips });
  }
  /** Bytes or a picture into a texture, one layer of it if it has several. */
  fill(t, data, w, h, layer = 0) {
    const gl = this.gl, k = t.kind ?? gl.TEXTURE_2D; gl.activeTexture(gl.TEXTURE0 + 15); gl.bindTexture(k, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); const raw = ArrayBuffer.isView(data);
    if (k === gl.TEXTURE_2D_ARRAY) { if (raw) gl.texSubImage3D(k, 0, 0, 0, layer, w, h, 1, gl.RGBA, gl.UNSIGNED_BYTE, data); else gl.texSubImage3D(k, 0, 0, 0, layer, w, h, 1, gl.RGBA, gl.UNSIGNED_BYTE, data); }
    else if (raw) gl.texSubImage2D(k, 0, 0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, data); else gl.texSubImage2D(k, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, data);
  }
  /** Rows of numbers, four to a point, into a picture that programs read point by point. rows: each a whole number of rows long. */
  numbers(t, rows) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + 15); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); let y = 0; for (const r of rows) { const h = r.length / 4 / t.w; gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y, t.w, h, gl.RGBA, gl.FLOAT, r); y += h; } }
  shrink(t) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + 15); gl.bindTexture(t.kind, t); gl.generateMipmap(t.kind); }
  /** From light to the screen: a cube of n x n x n colours; and the way back for greys, for what the wet road mirrors. */
  film(c, n, top) {
    const gl = this.gl, had = (this.films ??= new Map()); let f = had.get(c); if (!f) { const t = gl.createTexture(), k = gl.TEXTURE_3D; gl.activeTexture(gl.TEXTURE0 + 15); gl.bindTexture(k, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texStorage3D(k, 1, gl.RGBA8, n, n, n); gl.texSubImage3D(k, 0, 0, 0, 0, n, n, n, gl.RGBA, gl.UNSIGNED_BYTE, c); for (const [p, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_R, gl.CLAMP_TO_EDGE]]) gl.texParameteri(k, p, v); t.kind = k;
      const grey = Array.from({ length: n }, (_, i) => c[((i * n + i) * n + i) * 4 + 1]), back = new Uint8Array(1024); for (let y = 0, i = 0; y < 256; y++) { while (i < n - 2 && grey[i + 1] < y) i++; const x = Math.min(n - 1, i + Math.max(0, (y - grey[i]) / Math.max(grey[i + 1] - grey[i], 1))), v = Math.min(65535, Math.round(((x / (n - 1)) * top) ** 2 / 2.56 * 65535)); back[y * 4] = v >> 8; back[y * 4 + 1] = v & 255; } const u = this.texture(256, 1, { data: back, near: true }); had.set(c, f = [t, u]); } this.bind('uFilm', f[0]); this.bind('uUndo', f[1]);
  }
  /** The picture as it is now, to be looked at while more is drawn over it. */
  copy(w, h) { const gl = this.gl; if (!this.back || this.back.w !== w || this.back.h !== h) { if (this.back) gl.deleteTexture(this.back); this.back = this.texture(w, h, { format: gl.RGB8 }); } gl.activeTexture(gl.TEXTURE0 + UNIT.uBack); gl.bindTexture(gl.TEXTURE_2D, this.back); gl.copyTexSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 0, 0, w, h); return this.back; }
  bind(name, t) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0 + UNIT[name]); gl.bindTexture(t.kind ?? gl.TEXTURE_2D, t); }
  target(colours, depth) { const gl = this.gl, f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); colours.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0)); if (depth) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, depth, 0); gl.drawBuffers(colours.length ? colours.map((_, i) => gl.COLOR_ATTACHMENT0 + i) : [gl.NONE]); if (!colours.length) gl.readBuffer(gl.NONE); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return f; }
  /** sides: 0 = both, 1 = only fronts, -1 = only backs. mode: '' solid, 'mix' see-through, 'add' light. */
  state(sides, mode = '', write = true) {
    const gl = this.gl; if (this.cull !== sides) { if (sides === 0) gl.disable(gl.CULL_FACE); else { gl.enable(gl.CULL_FACE); gl.cullFace(sides > 0 ? gl.BACK : gl.FRONT); } this.cull = sides; }
    if (this.blend !== mode) { if (!mode) gl.disable(gl.BLEND); else { gl.enable(gl.BLEND); if (mode === 'mix') gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE); else if (mode === 'over') gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); else gl.blendFunc(gl.ONE, gl.ONE); } this.blend = mode; } if (this.write !== write) { gl.depthMask(write); this.write = write; }
  }
  draw(first, count, copies = 0, lines = false) { const gl = this.gl, k = lines ? gl.LINES : gl.TRIANGLES; if (copies) gl.drawElementsInstanced(k, count, gl.UNSIGNED_INT, first * 4, copies); else gl.drawElements(k, count, gl.UNSIGNED_INT, first * 4); this.draws++; this.tris += count / 3 * (copies || 1); }
}
/** Which picture sits where, for all programs. */
export const UNIT = { uShadowMap: 0, uGroundTex: 1, uTex: 2, uTex2: 3, uNoise: 4, uWalls: 5, uDecal: 6, uRelief: 6, uFlora: 7, uFloraLight: 8, uSigns: 9, uPano: 10, uEnv: 11, uFilm: 12, uBack: 13, uUndo: 14, uCarpet: 15, uPhotoTex: 15, uPuff: 15, uKinds: 9 /* as uSigns, which is bound anew whenever it is needed */ };
