"use strict";
/* 兼容旧浏览器:Canvas roundRect 垫片(缺失时所有带读数面板的场景都会报错) */
if (typeof CanvasRenderingContext2D !== "undefined" &&
    !CanvasRenderingContext2D.prototype.roundRect) {
  CanvasRenderingContext2D.prototype.roundRect = function (x, y, w, h, r) {
    r = Math.min(r || 0, Math.abs(w) / 2, Math.abs(h) / 2);
    this.moveTo(x + r, y);
    this.arcTo(x + w, y, x + w, y + h, r);
    this.arcTo(x + w, y + h, x, y + h, r);
    this.arcTo(x, y + h, x, y, r);
    this.arcTo(x, y, x + w, y, r);
    this.closePath();
    return this;
  };
}
/* 数学视觉奇观 · 共享交互引擎
   每集 HTML = 本引擎 + 该集所在分区的场景代码 + 单集配置。
   全部为真实数学计算的 Canvas 实时渲染,无任何外部依赖。 */
const CFG = window.EP_CONFIG;
const SCENES = window.SCENES || (window.SCENES = {});
const TAU = Math.PI * 2;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const fract = v => v - Math.floor(v);
function mulberry(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const hsl = (h, s, l, a = 1) => `hsla(${((h % 360) + 360) % 360},${s}%,${l}%,${a})`;
/* Lanczos 伽马函数 */
function gamma(z) {
  const c = [0.99999999999980993, 676.5203681218851, -1259.1392167224028,
    771.32342877765313, -176.61502916214059, 12.507343278686905,
    -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
  if (z < 0.5) return Math.PI / (Math.sin(Math.PI * z) * gamma(1 - z));
  z -= 1;
  let x = c[0];
  for (let i = 1; i < 9; i++) x += c[i] / (z + i);
  const t = z + 7.5;
  return Math.sqrt(TAU) * Math.pow(t, z + 0.5) * Math.exp(-t) * x;
}
function rk4(f, y, dt) {
  const k1 = f(y), k2 = f(y.map((v, i) => v + dt / 2 * k1[i])),
        k3 = f(y.map((v, i) => v + dt / 2 * k2[i])), k4 = f(y.map((v, i) => v + dt * k3[i]));
  return y.map((v, i) => v + dt / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
}

const canvas = document.getElementById("stage");
const ctx = canvas.getContext("2d");
const S = {
  t: 0, playing: true, speed: 1, p: CFG.param.def,
  rotX: -0.48, rotY: 0.62, state: {}, w: 960, h: 600, dpr: 1, frame: 0,
  autoRot: true, lastDrag: -1e9,
};
const hexRgb = hx => { const n = parseInt((hx || "#7dd3fc").slice(1), 16);
  return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
const COL = { c1: hexRgb(CFG.colors && CFG.colors.c1),
              c2: hexRgb(CFG.colors && CFG.colors.c2),
              c3: hexRgb(CFG.colors && CFG.colors.c3) };
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
function resize() {
  const r = canvas.getBoundingClientRect();
  S.dpr = Math.min(window.devicePixelRatio || 1, 2);
  S.w = Math.max(320, r.width); S.h = Math.max(300, r.height);
  canvas.width = Math.round(S.w * S.dpr); canvas.height = Math.round(S.h * S.dpr);
}
window.addEventListener("resize", resize);

let dragging = false, lastX = 0, lastY = 0;
canvas.addEventListener("pointerdown", e => { dragging = true; lastX = e.clientX; lastY = e.clientY; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener("pointermove", e => {
  if (!dragging) return;
  S.lastDrag = performance.now();
  S.rotY += (e.clientX - lastX) * 0.008;
  S.rotX = clamp(S.rotX + (e.clientY - lastY) * 0.008, -1.45, 1.45);
  lastX = e.clientX; lastY = e.clientY;
});
canvas.addEventListener("pointerup", () => dragging = false);

/* ---------- 绘图助手 ---------- */
const H = {
  clear() {
    const g = ctx.createRadialGradient(S.w * .5, S.h * .44, 60, S.w * .5, S.h * .5, Math.max(S.w, S.h) * .8);
    g.addColorStop(0, "#0c1230"); g.addColorStop(.55, "#060a1c"); g.addColorStop(1, "#02030a");
    ctx.fillStyle = g; ctx.fillRect(0, 0, S.w, S.h);
    /* 缓慢漂移的主题色星云 */
    ctx.save(); ctx.globalCompositeOperation = "lighter";
    const blobs = [[.22, .3, .52, COL.c2, .16, .05], [.8, .22, .46, COL.c1, .14, -.04],
                   [.62, .88, .55, COL.c3, .07, .03], [.12, .85, .4, COL.c1, .09, -.06]];
    for (const [fx, fy, fr, col, al, sp] of blobs) {
      const bx = (fx + .05 * Math.sin(S.t * sp * 6.28 + fx * 9)) * S.w;
      const by = (fy + .04 * Math.cos(S.t * sp * 6.28 + fy * 7)) * S.h;
      const br = fr * Math.max(S.w, S.h);
      const bg = ctx.createRadialGradient(bx, by, 0, bx, by, br);
      bg.addColorStop(0, rgba(col, al)); bg.addColorStop(1, rgba(col, 0));
      ctx.fillStyle = bg; ctx.fillRect(0, 0, S.w, S.h);
    }
    ctx.restore();
    /* 星空(闪烁) */
    const rnd = mulberry(CFG.seed);
    ctx.save();
    for (let i = 0; i < 170; i++) {
      const x = rnd() * S.w, y = rnd() * S.h, r = rnd() * 1.35 + .3, ph = rnd() * TAU;
      ctx.globalAlpha = .16 + rnd() * .5 * (0.72 + 0.28 * Math.sin(S.t * 1.7 + ph));
      ctx.fillStyle = rnd() < .25 ? "#ffe9bd" : "#cfe4ff";
      ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
    }
    ctx.restore();
    /* 暗角 */
    const vg = ctx.createRadialGradient(S.w / 2, S.h / 2, Math.min(S.w, S.h) * .42,
                                        S.w / 2, S.h / 2, Math.max(S.w, S.h) * .78);
    vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,.5)");
    ctx.fillStyle = vg; ctx.fillRect(0, 0, S.w, S.h);
  },
  /* 3D 投影:先绕 Y 再绕 X,透视除法。scale 为世界单位→像素 */
  proj(pt, scale, cx = S.w / 2, cy = S.h / 2) {
    const cyaw = Math.cos(S.rotY), syaw = Math.sin(S.rotY);
    const cpit = Math.cos(S.rotX), spit = Math.sin(S.rotX);
    let [x, y, z] = pt;
    let x1 = x * cyaw + z * syaw, z1 = -x * syaw + z * cyaw;
    let y2 = y * cpit - z1 * spit, z2 = y * spit + z1 * cpit;
    const f = 4.2 / (4.2 - z2 * 0.55);
    return [cx + x1 * scale * f, cy - y2 * scale * f, z2, f];
  },
  line3(a, b, scale, color, width = 1.6, alpha = 1) {
    const A = H.proj(a, scale), B = H.proj(b, scale);
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = color;
    ctx.lineWidth = width; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.lineTo(B[0], B[1]); ctx.stroke(); ctx.restore();
  },
  poly3(pts, scale, color, width = 2, close = false, alpha = 1) {
    if (pts.length < 2) return;
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = color;
    ctx.lineWidth = width; ctx.lineJoin = "round"; ctx.lineCap = "round";
    ctx.beginPath();
    pts.forEach((p, i) => { const q = H.proj(p, scale); i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); });
    if (close) ctx.closePath();
    ctx.stroke(); ctx.restore();
  },
  glowPoly3(pts, scale, color, width = 2.4, close = false) {
    H.poly3(pts, scale, color, width * 3.2, close, .16);
    H.poly3(pts, scale, color, width, close, .95);
  },
  dots3(pts, scale, colorFn, radius = 2.4) {
    const pr = pts.map((p, i) => [H.proj(p, scale), i]).sort((a, b) => a[0][2] - b[0][2]);
    for (const [q, i] of pr) {
      ctx.fillStyle = typeof colorFn === "function" ? colorFn(i, q) : colorFn;
      ctx.beginPath(); ctx.arc(q[0], q[1], Math.max(.6, radius * q[3]), 0, TAU); ctx.fill();
    }
  },
  axes3(scale, len = 1.55) {
    const cols = ["#f87171", "#4ade80", "#60a5fa"], names = ["x", "y", "z"];
    for (let i = 0; i < 3; i++) {
      const a = [0, 0, 0], b = [0, 0, 0]; b[i] = len;
      H.line3(a, b, scale, cols[i], 1.4, .75);
      const q = H.proj(b, scale); H.label(names[i], q[0] + 6, q[1] - 4, cols[i], 15);
    }
  },
  /* 参数曲面:fn(u,v)->[x,y,z] 或 [x,y,z,hue];画家算法 + 法向光照 */
  surface(fn, nu, nv, scale, opts = {}) {
    const u0 = opts.u0 ?? 0, u1 = opts.u1 ?? TAU, v0 = opts.v0 ?? 0, v1 = opts.v1 ?? Math.PI;
    const hue = opts.hue ?? 215, sat = opts.sat ?? 78, alpha = opts.alpha ?? .92;
    const P = [];
    for (let i = 0; i <= nu; i++) {
      P.push([]);
      for (let j = 0; j <= nv; j++) P[i].push(fn(lerp(u0, u1, i / nu), lerp(v0, v1, j / nv)));
    }
    const quads = [];
    const light = [0.45, 0.75, 0.55];
    for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) {
      const a = P[i][j], b = P[i + 1][j], c = P[i + 1][j + 1], d = P[i][j + 1];
      const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
      const vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2];
      let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      const nl = Math.hypot(nx, ny, nz) || 1; nx /= nl; ny /= nl; nz /= nl;
      const diff = Math.abs(nx * light[0] + ny * light[1] + nz * light[2]);
      const spec = Math.pow(diff, 6);
      const depth = (H.proj(a, scale)[2] + H.proj(c, scale)[2]) / 2;
      quads.push({ pts: [a, b, c, d], depth, diff, spec, h: a[3] !== undefined ? a[3] : hue + (opts.hueSpan || 0) * (i / nu) });
    }
    quads.sort((p, q) => p.depth - q.depth);
    ctx.save(); ctx.globalAlpha = alpha;
    for (const q of quads) {
      ctx.beginPath();
      q.pts.forEach((p, i) => { const s = H.proj(p, scale); i ? ctx.lineTo(s[0], s[1]) : ctx.moveTo(s[0], s[1]); });
      ctx.closePath();
      ctx.fillStyle = hsl(q.h, Math.max(30, sat - q.spec * 34), 13 + q.diff * 44 + q.spec * 30);
      ctx.fill();
      if (opts.wire) { ctx.strokeStyle = "rgba(255,255,255,.13)"; ctx.lineWidth = .6; ctx.stroke(); }
    }
    ctx.restore();
  },
  tube(curve, segs, radius, scale, hueFn, radial = 10) {
    const pts = [];
    for (let i = 0; i <= segs; i++) pts.push(curve(i / segs));
    H.surface((u, v) => {
      const i = clamp(Math.round(u * segs), 0, segs);
      const c = pts[i], c2 = pts[clamp(i + 1, 0, segs)], c0 = pts[clamp(i - 1, 0, segs)];
      let tx = c2[0] - c0[0], ty = c2[1] - c0[1], tz = c2[2] - c0[2];
      const tl = Math.hypot(tx, ty, tz) || 1; tx /= tl; ty /= tl; tz /= tl;
      const up = Math.abs(ty) < .9 ? [0, 1, 0] : [1, 0, 0];
      let nx = ty * up[2] - tz * up[1], ny = tz * up[0] - tx * up[2], nz = tx * up[1] - ty * up[0];
      const nl = Math.hypot(nx, ny, nz) || 1; nx /= nl; ny /= nl; nz /= nl;
      const bx = ty * nz - tz * ny, by = tz * nx - tx * nz, bz = tx * ny - ty * nx;
      const co = Math.cos(v) * radius, si = Math.sin(v) * radius;
      return [c[0] + co * nx + si * bx, c[1] + co * ny + si * by, c[2] + co * nz + si * bz,
              hueFn ? hueFn(u) : 210];
    }, segs, radial, scale, { u0: 0, u1: 1, v0: 0, v1: TAU, sat: 82 });
  },
  label(text, x, y, color = "#e6ecff", size = 15, align = "left") {
    ctx.save(); ctx.font = `${size}px "PingFang SC","Microsoft YaHei",sans-serif`;
    ctx.fillStyle = color; ctx.textAlign = align;
    ctx.shadowColor = "rgba(0,0,0,.85)"; ctx.shadowBlur = 6;
    ctx.fillText(text, x, y); ctx.restore();
  },
  /* 2D 坐标系:返回映射函数 map(x,y)->[px,py],并画网格与轴 */
  axes2(xmin, xmax, ymin, ymax, pad = 54) {
    const x0 = pad, x1 = S.w - pad * .55, y0 = S.h - pad * .8, y1 = pad * .72;
    const map = (x, y) => [lerp(x0, x1, (x - xmin) / (xmax - xmin)),
                           lerp(y0, y1, (y - ymin) / (ymax - ymin))];
    ctx.save(); ctx.strokeStyle = "rgba(160,175,220,.16)"; ctx.lineWidth = 1;
    for (let i = 0; i <= 8; i++) {
      const gx = lerp(x0, x1, i / 8), gy = lerp(y0, y1, i / 8);
      ctx.beginPath(); ctx.moveTo(gx, y1); ctx.lineTo(gx, y0); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(x0, gy); ctx.lineTo(x1, gy); ctx.stroke();
    }
    ctx.strokeStyle = "rgba(230,236,255,.5)";
    if (xmin < 0 && xmax > 0) { const [zx] = map(0, 0); ctx.beginPath(); ctx.moveTo(zx, y1); ctx.lineTo(zx, y0); ctx.stroke(); }
    if (ymin < 0 && ymax > 0) { const [, zy] = map(0, 0); ctx.beginPath(); ctx.moveTo(x0, zy); ctx.lineTo(x1, zy); ctx.stroke(); }
    ctx.restore();
    return map;
  },
  plot(map, fn, xmin, xmax, color, width = 2.6, n = 420) {
    H.plotRaw(map, fn, xmin, xmax, color, width * 3.4, n, .16);
    H.plotRaw(map, fn, xmin, xmax, color, width, n, 1);
  },
  plotRaw(map, fn, xmin, xmax, color, width, n, alpha) {
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineJoin = "round";
    ctx.beginPath(); let pen = false;
    for (let i = 0; i <= n; i++) {
      const x = lerp(xmin, xmax, i / n), y = fn(x);
      if (!isFinite(y)) { pen = false; continue; }
      const [px, py] = map(x, clamp(y, -1e4, 1e4));
      if (py < -400 || py > S.h + 400) { pen = false; continue; }
      pen ? ctx.lineTo(px, py) : ctx.moveTo(px, py); pen = true;
    }
    ctx.stroke(); ctx.restore();
  },
  /* 像素级渲染(分形/场):低分辨率离屏计算后放大,按 key 缓存 */
  pixels(w, h, fn, key) {
    const st = S.state;
    if (!st._pix || st._pix.key !== key) {
      const off = document.createElement("canvas"); off.width = w; off.height = h;
      const octx = off.getContext("2d");
      const img = octx.createImageData(w, h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const c = fn(x / w, y / h), k = (y * w + x) * 4;
        img.data[k] = c[0]; img.data[k + 1] = c[1]; img.data[k + 2] = c[2]; img.data[k + 3] = 255;
      }
      octx.putImageData(img, 0, 0);
      st._pix = { key, off };
    }
    const scale = Math.min(S.w / w, S.h / h);
    const dw = w * scale, dh = h * scale;
    ctx.save(); ctx.imageSmoothingEnabled = true;
    ctx.drawImage(st._pix.off, (S.w - dw) / 2, (S.h - dh) / 2, dw, dh);
    ctx.restore();
    return [(S.w - dw) / 2, (S.h - dh) / 2, dw, dh];
  },
  /* 持久状态初始化:仅当 key 变化时执行 init */
  once(key, init) {
    if (S.state._key !== key) { S.state = { _key: key }; init(S.state); }
    return S.state;
  },
  line2(x1, y1, x2, y2, color, width = 2, alpha = 1) {
    ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = color;
    ctx.lineWidth = width; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.restore();
  },
  dot2(x, y, r, color, glow = true) {
    ctx.save(); ctx.fillStyle = color;
    if (glow) { ctx.shadowColor = color; ctx.shadowBlur = 12; }
    ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); ctx.restore();
  },
  rect(x, y, w, h, color) {
    ctx.save(); ctx.fillStyle = color; ctx.fillRect(x, y, w, h); ctx.restore();
  },
  hsv(h, s, v) {
    h = (((h % 360) + 360) % 360) / 60;
    const i = Math.floor(h), f = h - i;
    const p = v * (1 - s), q = v * (1 - s * f), t = v * (1 - s * (1 - f));
    return [[v,t,p],[q,v,p],[p,v,t],[p,q,v],[t,p,v],[v,p,q]][i % 6]
      .map(x => Math.round(clamp(x, 0, 1) * 255));
  },
  /* 左下角读数面板:主读数 + 可选副行 */
  caption(text, sub) {
    try { H._caption(text, sub); }
    catch (e) { H.label(text, 24, S.h - 24, "#ffe9bd", 16); }
  },
  _caption(text, sub) {
    ctx.save();
    ctx.font = '600 17px Georgia,"Times New Roman",serif';
    const w1 = ctx.measureText(text).width;
    ctx.font = '13px "PingFang SC","Microsoft YaHei",sans-serif';
    const w2 = sub ? ctx.measureText(sub).width : 0;
    const bw = Math.max(w1, w2) + 34, bh = sub ? 62 : 42;
    const x = 18, y = S.h - bh - 18;
    ctx.fillStyle = "rgba(6,9,22,.68)";
    ctx.strokeStyle = rgba(COL.c3, .4); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.roundRect(x, y, bw, bh, 13); ctx.fill(); ctx.stroke();
    ctx.fillStyle = rgba(COL.c3, .95); ctx.fillRect(x, y + 10, 3, bh - 20);
    ctx.font = '600 17px Georgia,"Times New Roman",serif';
    ctx.fillStyle = "#ffe9bd"; ctx.textAlign = "left";
    ctx.fillText(text, x + 18, y + 28);
    if (sub) {
      ctx.font = '13px "PingFang SC","Microsoft YaHei",sans-serif';
      ctx.fillStyle = "rgba(219,226,255,.85)";
      ctx.fillText(sub, x + 18, y + 50);
    }
    ctx.restore();
  },
  /* 右上角小图例:items = [[颜色,文字],...] */
  legend(items) {
    try { H._legend(items); } catch (e) { /* 图例失败不影响场景 */ }
  },
  _legend(items) {
    ctx.save();
    ctx.font = '13px "PingFang SC","Microsoft YaHei",sans-serif';
    const bw = Math.max(...items.map(it => ctx.measureText(it[1]).width)) + 52;
    const bh = items.length * 24 + 18, x = S.w - bw - 18, y = 52;
    ctx.fillStyle = "rgba(6,9,22,.6)";
    ctx.strokeStyle = "rgba(255,255,255,.14)"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.roundRect(x, y, bw, bh, 12); ctx.fill(); ctx.stroke();
    items.forEach((it, i) => {
      ctx.fillStyle = it[0];
      ctx.beginPath(); ctx.arc(x + 20, y + 22 + i * 24, 5, 0, TAU); ctx.fill();
      ctx.fillStyle = "rgba(230,236,255,.92)";
      ctx.fillText(it[1], x + 34, y + 27 + i * 24);
    });
    ctx.restore();
  },
  /* 2D 折线(像素坐标),可选辉光 */
  polyline2(pts, color, width = 2.4, alpha = 1, glow = true) {
    if (pts.length < 2) return;
    const draw = (w, a) => {
      ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color;
      ctx.lineWidth = w; ctx.lineJoin = "round"; ctx.lineCap = "round";
      ctx.beginPath();
      pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]));
      ctx.stroke(); ctx.restore();
    };
    if (glow) draw(width * 3.2, alpha * .18);
    draw(width, alpha);
  },
  /* 呼吸光晕圆环 */
  halo(x, y, r, color, alpha = .5) {
    ctx.save(); ctx.globalCompositeOperation = "lighter";
    const g = ctx.createRadialGradient(x, y, r * .2, x, y, r);
    g.addColorStop(0, color); g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.globalAlpha = alpha; ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); ctx.restore();
  },
  arrow2(x, y, dx, dy, color, width = 1.8) {
    const len = Math.hypot(dx, dy); if (len < 1e-6) return;
    const ux = dx / len, uy = dy / len;
    ctx.save(); ctx.strokeStyle = color; ctx.fillStyle = color; ctx.lineWidth = width; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + dx, y + dy); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(x + dx, y + dy);
    ctx.lineTo(x + dx - ux * 8 - uy * 4.5, y + dy - uy * 8 + ux * 4.5);
    ctx.lineTo(x + dx - ux * 8 + uy * 4.5, y + dy - uy * 8 - ux * 4.5);
    ctx.closePath(); ctx.fill(); ctx.restore();
  },
};

/* ---------- UI ---------- */
const $ = id => document.getElementById(id);
const slider = $("param"), out = $("paramVal");
function fmtVal(v) {
  const step = CFG.param.step;
  const dec = step >= 1 ? 0 : step >= .1 ? 1 : step >= .01 ? 2 : 3;
  return Number(v).toFixed(dec);
}
slider.addEventListener("input", () => { S.p = parseFloat(slider.value); out.textContent = fmtVal(S.p); });
$("btnPlay").addEventListener("click", () => {
  S.playing = !S.playing;
  $("btnPlay").textContent = S.playing ? "⏸ 暂停" : "▶ 播放";
});
$("btnRestart").addEventListener("click", () => { S.t = 0; S.state = {}; });
const btnSpin = $("btnSpin");
if (btnSpin) btnSpin.addEventListener("click", () => {
  S.autoRot = !S.autoRot;
  btnSpin.classList.toggle("off", !S.autoRot);
  btnSpin.textContent = S.autoRot ? "⟳ 自动旋转" : "⟳ 已静止";
});
$("btnFull").addEventListener("click", () => {
  const box = document.querySelector(".stagebox");
  if (document.fullscreenElement) document.exitFullscreen();
  else if (box.requestFullscreen) box.requestFullscreen();
});
document.addEventListener("keydown", e => {
  if (e.code === "Space" && e.target.tagName !== "INPUT") { e.preventDefault(); $("btnPlay").click(); }
});
out.textContent = fmtVal(S.p);

let last = performance.now();
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min((now - last) / 1000, .05); last = now;
  if (S.playing) S.t += dt * S.speed;
  if (S.autoRot && !dragging && now - S.lastDrag > 3500) S.rotY += dt * 0.1;
  S.frame++;
  ctx.setTransform(S.dpr, 0, 0, S.dpr, 0, 0);
  H.clear();
  const scene = SCENES[CFG.scene];
  if (scene) {
    try { scene(S, H, CFG.opts || {}); }
    catch (err) {
      if (window.console && console.error) console.error("[scene]", err);
      H.label("场景计算出错:" + err.message, 24, 40, "#fca5a5", 16);
    }
  } else H.label("场景未注册:" + CFG.scene, 24, 40, "#fca5a5", 16);
}
resize();
requestAnimationFrame(frame);

/* LaTeX 公式在线渲染(KaTeX CDN);加载失败时保留文本公式回退 */
(function renderTex() {
  if (!document.querySelectorAll) return;
  const els = document.querySelectorAll(".tex[data-tex]");
  if (!els.length) return;
  if (window.katex) {
    els.forEach(el => {
      try {
        window.katex.render(el.dataset.tex, el, {
          displayMode: el.dataset.display === "1",
          throwOnError: false, errorColor: "#fca5a5", trust: false,
        });
      } catch (err) { /* 保留回退文本 */ }
    });
  } else if (document.readyState === "loading" || !renderTex._retried) {
    renderTex._retried = true;
    window.addEventListener("load", renderTex, { once: true });
  }
})();
