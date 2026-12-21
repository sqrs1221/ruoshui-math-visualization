/* 场景分区 B:EP026–EP050 混沌 / 拓扑曲面 / 复变与数论 */
window.SCENES = window.SCENES || {};
(function () {
  const c2 = () => document.getElementById("stage").getContext("2d");
  function trajectory(S, H, f, y0, dt, steps, mapPt, hue, label) {
    const pts = H.once("traj" + label, st => {
      let y = y0.slice(); st.pts = [];
      for (let i = 0; i < steps; i++) { y = rk4(f, y, dt); if (i > 300) st.pts.push(mapPt(y)); }
    }).pts;
    const scale = Math.min(S.w, S.h) * .34;
    H.poly3(pts, scale, hsl(hue, 85, 62), 1.5, false, .8);
    const head = Math.floor((S.t * 260) % pts.length);
    H.glowPoly3(pts.slice(Math.max(0, head - 260), head + 1), scale, "#fff3d6", 2.4);
    if (pts[head]) H.dots3([pts[head]], scale, "#ffffff", 5);
  }
  /* Borwein 算法计算 Dirichlet η(s),再得 ζ(s)=η(s)/(1−2^(1−s)) */
  let _zetaCoef = null;
  function zetaHalf(t) {
    const n = 28;
    if (!_zetaCoef) {
      const d = [0], fact = [1];
      for (let i = 1; i <= 2 * n; i++) fact.push(fact[i - 1] * i);
      for (let k = 0; k <= n; k++) {
        let sum = 0;
        for (let i = 0; i <= k; i++)
          sum += fact[n + i - 1] * Math.pow(4, i) / (fact[n - i] * fact[2 * i]);
        d.push(n * sum);
      }
      _zetaCoef = d;
    }
    const d = _zetaCoef;
    let re = 0, im = 0;
    for (let k = 0; k < n; k++) {
      const coef = (k % 2 ? 1 : -1) * (d[k + 1] - d[n + 1]) / d[n + 1];
      const m = k + 1, ang = -t * Math.log(m), mag = Math.pow(m, -0.5);
      re += coef * mag * Math.cos(ang);
      im += coef * mag * Math.sin(ang);
    }
    /* η = re+i·im(上式已含负号约定);除以 (1−2^(1−s)),s=1/2+it */
    const a = 1 - Math.SQRT2 * Math.cos(-t * Math.LN2);
    const b = -Math.SQRT2 * Math.sin(-t * Math.LN2);
    const den = a * a + b * b;
    return [(re * a + im * b) / den, (im * a - re * b) / den];
  }

  Object.assign(window.SCENES, {
    bifurcation(S, H) {
      const rMin = S.p;
      const st = H.once("bif" + rMin.toFixed(2), st => {
        const W = 720, Hh = 470, off = document.createElement("canvas");
        off.width = W; off.height = Hh;
        const g = off.getContext("2d");
        g.fillStyle = "#04060d"; g.fillRect(0, 0, W, Hh);
        for (let px = 0; px < W; px++) {
          const r = lerp(rMin, 4, px / W);
          let x = .5;
          for (let i = 0; i < 420; i++) {
            x = r * x * (1 - x);
            if (i > 260) {
              g.fillStyle = `hsla(${195 + (r - rMin) * 60},88%,68%,.75)`;
              g.fillRect(px, Hh - x * Hh, 1.3, 1.3);
            }
          }
        }
        st.off = off;
      });
      const dw = Math.min(S.w - 90, (S.h - 110) * 720 / 470), dh = dw * 470 / 720;
      c2().drawImage(st.off, (S.w - dw) / 2, 44, dw, dh);
      H.label(`r 从 ${rMin.toFixed(2)} 到 4:周期 1→2→4→8…倍周期级联通向混沌,分岔间距比趋于 Feigenbaum 常数 δ≈4.669`,
        26, S.h - 24, "#bae6fd", 15.5);
      H.label("r →", S.w - 76, 44 + dh + 24, "#a7aecb", 14);
    },
    thomas(S, H) {
      const b = S.p;
      trajectory(S, H,
        y => [Math.sin(y[1]) - b * y[0], Math.sin(y[2]) - b * y[1], Math.sin(y[0]) - b * y[2]],
        [.1, 0, 0], .02, 7000, y => y.map(v => v / 4.6), 160, "thomas" + b.toFixed(3));
      H.label(`托马斯吸引子 b=${b.toFixed(3)}:循环对称的正弦流,轨迹织成三维迷宫`,
        26, S.h - 26, "#a7f3d0", 16);
    },
    chua(S, H) {
      const alpha = S.p, m0 = -1.27, m1 = -0.68;
      const h = x => m1 * x + .5 * (m0 - m1) * (Math.abs(x + 1) - Math.abs(x - 1));
      trajectory(S, H,
        y => [alpha * (y[1] - y[0] - h(y[0])), y[0] - y[1] + y[2], -14.87 * y[1]],
        [.7, 0, 0], .008, 9000,
        y => [y[0] / 2.6, y[1] * 2.2, y[2] / 2.6], 330, "chua" + alpha.toFixed(1));
      H.label(`蔡氏电路 α=${alpha.toFixed(1)}:一个电感、一个电容与非线性电阻,造出双涡卷吸引子`,
        26, S.h - 26, "#fbcfe8", 16);
    },
    particleStorm(S, H) {
      const N = 850;
      const st = H.once("storm", st => {
        const rnd = mulberry(7);
        st.pts = Array.from({ length: N }, () =>
          [(rnd() * 2 - 1) * 2.6, (rnd() * 2 - 1) * 2.6, (rnd() * 2 - 1) * 2.6]);
      });
      const A = 1.4, B = 1.1, C = .8;
      const field = p => [
        A * Math.sin(p[2]) + C * Math.cos(p[1]),
        B * Math.sin(p[0]) + A * Math.cos(p[2]),
        C * Math.sin(p[1]) + B * Math.cos(p[0])];
      if (S.playing) {
        const dt = .016 * S.p;
        st.pts = st.pts.map(p => {
          const k1 = field(p);
          const mid = p.map((v, i) => v + dt / 2 * k1[i]);
          const k2 = field(mid);
          return p.map((v, i) => {
            let nv = v + dt * k2[i];
            if (nv > 3.1) nv -= 6.2; if (nv < -3.1) nv += 6.2;
            return nv;
          });
        });
      }
      const scale = Math.min(S.w, S.h) * .155;
      H.dots3(st.pts.map(p => p.map(v => v / 2.2)), scale,
        i => hsl(185 + (i % 90), 88, 66, .8), 2.1);
      H.label("相空间粒子风暴:850 个粒子沿 ABC 流场 ẋ=F(x) 漂移,拖动可旋转视角",
        26, S.h - 26, "#a5f3fc", 16);
    },
    butterfly(S, H) {
      const st = H.once("bfly" + S.p.toFixed(2), st => {
        const eps = Math.pow(10, S.p);
        st.a = [1, 1, 20]; st.b = [1 + eps, 1, 20];
        st.ta = []; st.tb = []; st.sep = [];
      });
      const f = y => [10 * (y[1] - y[0]), y[0] * (28 - y[2]) - y[1], y[0] * y[1] - 8 / 3 * y[2]];
      if (S.playing) for (let i = 0; i < 6; i++) {
        st.a = rk4(f, st.a, .006); st.b = rk4(f, st.b, .006);
        const map = y => [y[0] / 19, y[1] / 19, (y[2] - 26) / 19];
        st.ta.push(map(st.a)); st.tb.push(map(st.b));
        if (st.ta.length > 900) { st.ta.shift(); st.tb.shift(); }
        st.sep.push(Math.hypot(st.a[0] - st.b[0], st.a[1] - st.b[1], st.a[2] - st.b[2]));
        if (st.sep.length > 900) st.sep.shift();
      }
      const scale = Math.min(S.w, S.h) * .30;
      H.poly3(st.ta, scale, "#38bdf8", 2, false, .9);
      H.poly3(st.tb, scale, "#fb7185", 2, false, .9);
      if (st.ta.length) {
        H.dots3([st.ta[st.ta.length - 1]], scale, "#bae6fd", 5);
        H.dots3([st.tb[st.tb.length - 1]], scale, "#fecdd3", 5);
      }
      const gx = 30, gy = S.h - 118, gw = Math.min(430, S.w - 60), gh = 74;
      H.rect(gx, gy, gw, gh, "rgba(10,14,30,.72)");
      const g = c2(); g.save(); g.strokeStyle = "#fbbf24"; g.lineWidth = 2; g.beginPath();
      st.sep.forEach((v, i) => {
        const x = gx + i / 900 * gw;
        const y = gy + gh - clamp((Math.log10(v + 1e-12) + 7) / 8, 0, 1) * gh;
        i ? g.lineTo(x, y) : g.moveTo(x, y);
      });
      g.stroke(); g.restore();
      H.label("两轨迹间距(对数尺度)", gx + 8, gy + 18, "#fde68a", 13);
      const cur = st.sep.length ? st.sep[st.sep.length - 1] : 0;
      H.label(`初始差 10^${S.p.toFixed(1)},当前间距 ${cur.toExponential(2)}:指数分离即蝴蝶效应`,
        26, 36, "#dbe2ff", 16);
    },
    mobius(S, H) {
      const width = S.p, R = 1.25;
      const fn = (u, v) => [
        (R + v * Math.cos(u / 2)) * Math.cos(u),
        v * Math.sin(u / 2),
        (R + v * Math.cos(u / 2)) * Math.sin(u), 200 + v * 90];
      H.surface(fn, 110, 12, Math.min(S.w, S.h) * .30,
        { u0: 0, u1: TAU, v0: -width, v1: width, sat: 80 });
      const u = (S.t * .55) % (TAU * 2);
      const c = fn(u % TAU, 0);
      const e = .01;
      const pu = fn((u + e) % TAU, 0), pv = fn(u % TAU, e);
      let n = [
        (pu[1] - c[1]) * (pv[2] - c[2]) - (pu[2] - c[2]) * (pv[1] - c[1]),
        (pu[2] - c[2]) * (pv[0] - c[0]) - (pu[0] - c[0]) * (pv[2] - c[2]),
        (pu[0] - c[0]) * (pv[1] - c[1]) - (pu[1] - c[1]) * (pv[0] - c[0])];
      const nl = Math.hypot(...n) || 1;
      const flip = Math.floor(u / TAU) % 2 ? -1 : 1;
      n = n.map(x => x / nl * .55 * flip);
      const scale = Math.min(S.w, S.h) * .30;
      H.line3(c, [c[0] + n[0], c[1] + n[1], c[2] + n[2]], scale, "#fbbf24", 3.4);
      H.dots3([c], scale, "#ffffff", 5);
      H.label("金色法向量绕行一圈后指向反面:莫比乌斯带只有一个面、一条边",
        26, S.h - 26, "#dbe2ff", 16);
    },
    klein(S, H) {
      const a = S.p;
      H.surface((u, v) => {
        const r = a + Math.cos(u / 2) * Math.sin(v) - Math.sin(u / 2) * Math.sin(2 * v);
        return [r * Math.cos(u) * .62,
                (Math.sin(u / 2) * Math.sin(v) + Math.cos(u / 2) * Math.sin(2 * v)) * .95,
                r * Math.sin(u) * .62, 265 + v * 22];
      }, 90, 44, Math.min(S.w, S.h) * .30, { u0: 0, u1: TAU, v0: 0, v1: TAU, sat: 72, alpha: .94 });
      H.label("克莱因瓶浸入三维空间必然自交;在四维中它无需自交、没有内外之分",
        26, S.h - 26, "#e9d5ff", 16);
    },
    sphereEversion(S, H) {
      const m = .5 - .5 * Math.cos(S.t * .42);
      const amp = S.p;
      H.surface((u, v) => {
        let x = Math.sin(v) * Math.cos(u), y = Math.cos(v), z = Math.sin(v) * Math.sin(u);
        const twist = m * Math.PI * y * .85;
        const xr = x * Math.cos(twist) - z * Math.sin(twist);
        const zr = x * Math.sin(twist) + z * Math.cos(twist);
        const corr = 1 + amp * Math.sin(m * Math.PI) * .30 * Math.sin(3 * u + 2 * v);
        return [xr * corr * 1.18, y * Math.cos(m * Math.PI) * 1.18 + Math.sin(m * Math.PI) * .18 * Math.sin(2 * u),
                zr * corr * 1.18, 200 + m * 130 + v * 18];
      }, 72, 40, Math.min(S.w, S.h) * .32, { sat: 76 });
      H.label(`球面翻转直觉示意:进度 ${(m * 100).toFixed(0)}%。真正的 Smale 翻转全程不撕裂、不打折`,
        26, S.h - 26, "#dbe2ff", 16);
    },
    torusFlow(S, H) {
      const R = 1.25, r = .48, scale = Math.min(S.w, S.h) * .30;
      H.surface((u, v) => [
        (R + r * Math.cos(v)) * Math.cos(u), r * Math.sin(v),
        (R + r * Math.cos(v)) * Math.sin(u), 215],
        64, 28, scale, { sat: 55, alpha: .42 });
      const pts = [];
      const turns = 26;
      for (let i = 0; i <= 1400; i++) {
        const s = i / 1400 * turns * TAU + S.t * .6;
        const th = S.p * s, ph = s;
        pts.push([(R + r * Math.cos(ph)) * Math.cos(th), r * Math.sin(ph),
                  (R + r * Math.cos(ph)) * Math.sin(th)]);
      }
      H.poly3(pts, scale, "#fbbf24", 2.2, false, .92);
      H.label(`环面流:角速度比 ω₁/ω₂ = ${S.p.toFixed(2)}。比值为无理数时,轨迹永不闭合、稠密铺满环面`,
        26, S.h - 26, "#fde68a", 16);
    },
    trefoil(S, H) {
      const curve = s => {
        const t = s * TAU + S.t * .12;
        return [((2 + Math.cos(3 * t)) * Math.cos(2 * t)) * .42,
                Math.sin(3 * t) * .62,
                ((2 + Math.cos(3 * t)) * Math.sin(2 * t)) * .42];
      };
      H.tube(curve, 150, S.p, Math.min(S.w, S.h) * .34, u => 330 - u * 130, 12);
      H.label("三叶结:最简单的非平凡纽结,无法在不剪断的情况下解开",
        26, S.h - 26, "#fbcfe8", 16);
    },
    borromean(S, H) {
      const e = S.p, scale = Math.min(S.w, S.h) * .32;
      const mk = (plane, hue) => s => {
        const t = s * TAU;
        const a = 1.28 * Math.cos(t), b = e * Math.sin(t);
        if (plane === 0) return [a, b, 0];
        if (plane === 1) return [0, a, b];
        return [b, 0, a];
      };
      H.tube(mk(0), 110, .085, scale, () => 0, 10);
      H.tube(mk(1), 110, .085, scale, () => 140, 10);
      H.tube(mk(2), 110, .085, scale, () => 215, 10);
      H.label("博罗米安环:任意两环并不相扣,三环却锁在一起;剪断任意一个,其余两个立刻散开",
        26, S.h - 26, "#dbe2ff", 16);
    },
    boySurface(S, H) {
      const umax = Math.PI * S.p;
      H.surface((u, v) => {
        const den = Math.SQRT2 - Math.sin(2 * u) * Math.sin(3 * v);
        const x = 2 / 3 * Math.cos(u) * (Math.cos(u) * Math.cos(2 * v)
          + Math.SQRT2 * Math.sin(u) * Math.cos(v)) / den;
        const y = 2 / 3 * Math.cos(u) * (Math.cos(u) * Math.sin(2 * v)
          - Math.SQRT2 * Math.sin(u) * Math.sin(v)) / den;
        const z = Math.SQRT2 * Math.cos(u) * Math.cos(u) / den;
        return [x * 1.5, (z - .62) * 1.5, y * 1.5, 275 + v * 26];
      }, 70, 70, Math.min(S.w, S.h) * .34,
        { u0: 0, u1: umax, v0: 0, v1: Math.PI, sat: 70 });
      H.label("博伊曲面:实射影平面 RP² 在三维空间中的浸入,三重自交点是它的标志",
        26, S.h - 26, "#e9d5ff", 16);
    },
    intersecting(S, H) {
      const scale = Math.min(S.w, S.h) * .30, off = S.p;
      H.surface((u, v) => [1.12 * Math.sin(v) * Math.cos(u), 1.12 * Math.cos(v),
                            1.12 * Math.sin(v) * Math.sin(u), 205],
        56, 34, scale, { sat: 62, alpha: .40 });
      const torusPt = (u, v) => [
        (1.05 + .46 * Math.cos(v)) * Math.cos(u) + off,
        .46 * Math.sin(v),
        (1.05 + .46 * Math.cos(v)) * Math.sin(u)];
      H.surface((u, v) => [...torusPt(u, v), 330], 64, 28, scale, { sat: 72, alpha: .48 });
      const hits = [];
      for (let i = 0; i < 220; i++) for (let j = 0; j < 90; j++) {
        const p = torusPt(i / 220 * TAU, j / 90 * TAU);
        if (Math.abs(Math.hypot(...p) - 1.12) < .022) hits.push(p);
      }
      H.dots3(hits, scale, "#fbbf24", 2.6);
      H.label(`球面与环面相交:金色点满足 F=G=0,交线随环面偏移 ${off.toFixed(2)} 而生灭`,
        26, S.h - 26, "#fde68a", 16);
    },
    eulerChar(S, H) {
      const idx = clamp(Math.round(S.p), 0, 4);
      const phi = (1 + Math.sqrt(5)) / 2;
      let verts = [], faces = [], name = "";
      const norm = v => { const l = Math.hypot(...v); return v.map(x => x / l * 1.25); };
      if (idx === 0) { name = "正四面体";
        verts = [[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]].map(norm);
        faces = [[0,1,2],[0,3,1],[0,2,3],[1,3,2]];
      } else if (idx === 1) { name = "立方体";
        for (let i = 0; i < 8; i++) verts.push([0,1,2].map(d => ((i >> d) & 1 ? .88 : -.88)));
        faces = [[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]];
      } else if (idx === 2) { name = "正八面体";
        verts = [[1.3,0,0],[-1.3,0,0],[0,1.3,0],[0,-1.3,0],[0,0,1.3],[0,0,-1.3]];
        faces = [[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]];
      } else if (idx === 3) { name = "正二十面体";
        for (const a of [-1,1]) for (const b of [-1,1]) {
          verts.push(norm([0, a, b * phi])); verts.push(norm([a, b * phi, 0]));
          verts.push(norm([a * phi, 0, b]));
        }
        const seen = new Set();
        for (let i = 0; i < 12; i++) for (let j = i + 1; j < 12; j++)
          for (let k = j + 1; k < 12; k++) {
            const d = (p, q) => Math.hypot(...verts[p].map((x, m) => x - verts[q][m]));
            if (d(i,j) < 1.45 && d(j,k) < 1.45 && d(i,k) < 1.45) {
              const key = [i,j,k].join(",");
              if (!seen.has(key)) { seen.add(key); faces.push([i,j,k]); }
            }
          }
      } else { name = "正十二面体";
        for (let i = 0; i < 8; i++) verts.push([0,1,2].map(d => ((i >> d) & 1 ? .78 : -.78)));
        for (const a of [-1,1]) for (const b of [-1,1]) {
          verts.push([0, a * .48, b * 1.26]); verts.push([a * .48, b * 1.26, 0]);
          verts.push([a * 1.26, 0, b * .48]);
        }
        faces = [];
      }
      const edgeSet = new Set();
      if (faces.length) for (const f of faces)
        for (let i = 0; i < f.length; i++) {
          const a = f[i], b = f[(i + 1) % f.length];
          edgeSet.add(Math.min(a,b) + "-" + Math.max(a,b));
        }
      else {
        let minD = 1e9;
        for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++)
          minD = Math.min(minD, Math.hypot(...verts[i].map((x, m) => x - verts[j][m])));
        for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++)
          if (Math.hypot(...verts[i].map((x, m) => x - verts[j][m])) < minD * 1.1)
            edgeSet.add(i + "-" + j);
      }
      const scale = Math.min(S.w, S.h) * .32;
      const sorted = faces.map(f => ({
        f, depth: f.reduce((s, i) => s + H.proj(verts[i], scale)[2], 0) / f.length
      })).sort((a, b) => a.depth - b.depth);
      const g = c2();
      sorted.forEach(({ f }, fi) => {
        g.save(); g.beginPath();
        f.forEach((vi, i) => { const q = H.proj(verts[vi], scale);
          i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); });
        g.closePath();
        g.fillStyle = hsl(200 + fi * 13, 74, 42, .82); g.fill();
        g.strokeStyle = "rgba(255,255,255,.55)"; g.lineWidth = 1.4; g.stroke();
        g.restore();
      });
      if (!faces.length) for (const e of edgeSet) {
        const [i, j] = e.split("-").map(Number);
        H.line3(verts[i], verts[j], scale, "#7dd3fc", 2.2, .9);
      }
      H.dots3(verts, scale, "#fff7e0", 3.6);
      const V = verts.length, E = edgeSet.size, F = idx === 4 ? 12 : faces.length;
      H.label(`${name}:V=${V}, E=${E}, F=${F},欧拉示性数 χ=V−E+F=${V - E + F}`,
        26, S.h - 26, "#ffe9bd", 18);
    },
    poincare(S, H) {
      const m = .5 - .5 * Math.cos(S.t * .4);
      const rough = (1 - m) * S.p;
      H.surface((u, v) => {
        const r = 1.18 * (1 + rough * .30 * Math.sin(3 * u + 1.3) * Math.sin(4 * v)
          + rough * .16 * Math.sin(7 * u) * Math.cos(5 * v));
        return [r * Math.sin(v) * Math.cos(u), r * Math.cos(v),
                r * Math.sin(v) * Math.sin(u), 215 - m * 60 + v * 14];
      }, 72, 44, Math.min(S.w, S.h) * .32, { sat: 72 });
      const loopR = 1.24 * (1 - m * .72), pts = [];
      for (let i = 0; i <= 90; i++) {
        const a = i / 90 * TAU;
        pts.push([loopR * Math.cos(a), .55 + .1 * Math.sin(2 * a), loopR * Math.sin(a)]);
      }
      H.glowPoly3(pts, Math.min(S.w, S.h) * .32, "#fbbf24", 2.6, true);
      H.label("庞加莱猜想直觉:单连通的三维闭流形必同胚于 S³;Ricci 流把凹凸磨平(Perelman)",
        26, S.h - 26, "#dbe2ff", 16);
    },
    eulerIdentity(S, H) {
      const th = S.p + S.t * .45;
      const R = Math.min(S.h * .36, S.w * .30), cx = S.w * .42, cy = S.h / 2;
      const g = c2();
      g.save(); g.strokeStyle = "rgba(160,175,220,.35)"; g.lineWidth = 1.4;
      g.beginPath(); g.moveTo(cx - R * 1.35, cy); g.lineTo(cx + R * 1.35, cy);
      g.moveTo(cx, cy - R * 1.3); g.lineTo(cx, cy + R * 1.3); g.stroke();
      g.strokeStyle = "#7dd3fc"; g.lineWidth = 2.4;
      g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.stroke(); g.restore();
      const p1 = [cx + R, cy];
      const pe = [cx + R * Math.cos(th), cy - R * Math.sin(th)];
      const sum = [pe[0] + R, pe[1]];
      H.line2(cx, cy, p1[0], p1[1], "#4ade80", 3.4);
      H.line2(cx, cy, pe[0], pe[1], "#fbbf24", 3.4);
      H.line2(pe[0], pe[1], sum[0], sum[1], "rgba(74,222,128,.65)", 2.4);
      H.dot2(p1[0], p1[1], 6, "#4ade80");
      H.dot2(pe[0], pe[1], 7, "#fbbf24");
      H.dot2(sum[0], sum[1], 6, "#fb7185");
      H.label("1", p1[0] + 10, p1[1] + 5, "#4ade80", 19);
      H.label("e^(iθ)", pe[0] + 12, pe[1] - 8, "#fde68a", 19);
      H.label("1+e^(iθ)", sum[0] + 10, sum[1] + 5, "#fda4af", 17);
      const deg = ((th * 180 / Math.PI) % 360 + 360) % 360;
      H.label(`θ = ${deg.toFixed(0)}°:当 θ=180° 时 e^(iπ)=−1,于是 e^(iπ)+1=0`,
        26, S.h - 26, "#ffe9bd", 17);
    },
    complexExp(S, H) {
      const range = S.p;
      const map = H.axes2(-3.4, 3.4, -2.6, 2.6);
      for (let k = -6; k <= 6; k++) {
        const y = k / 6 * range, pts = [];
        for (let i = 0; i <= 120; i++) {
          const x = lerp(-1.6, 1.25, i / 120);
          pts.push([Math.exp(x) * Math.cos(y), Math.exp(x) * Math.sin(y)]);
        }
        drawPath(map, pts, hsl(195 + k * 14, 86, 64), 2);
      }
      for (let k = 0; k <= 8; k++) {
        const x = lerp(-1.6, 1.25, k / 8), pts = [];
        for (let i = 0; i <= 140; i++) {
          const y = lerp(-range, range, i / 140);
          pts.push([Math.exp(x) * Math.cos(y), Math.exp(x) * Math.sin(y)]);
        }
        drawPath(map, pts, hsl(32 + k * 9, 88, 62), 2);
      }
      const zt = S.t * .5 % (range * 2) - range;
      const w = [Math.exp(.2) * Math.cos(zt), Math.exp(.2) * Math.sin(zt)];
      const [px, py] = map(w[0], w[1]);
      H.dot2(px, py, 7, "#ffffff");
      H.label("复指数把竖直条带卷成环面状的像:横线变射线,竖线变圆,e^(x+iy)=eˣ(cos y+i sin y)",
        26, S.h - 24, "#dbe2ff", 15.5);
    },
    domainColoring(S, H) {
      const n = Math.round(S.p);
      H.pixels(280, 210, (u, v) => {
        let x = (u - .5) * 3.8, y = (.5 - v) * 2.85;
        let fx = 1, fy = 0;
        for (let k = 0; k < n; k++) {
          const nx = fx * x - fy * y;
          fy = fx * y + fy * x; fx = nx;
        }
        fx -= 1;
        const mag = Math.hypot(fx, fy), phase = Math.atan2(fy, fx);
        const contours = .72 + .28 * Math.sin(Math.log2(mag + 1e-9) * TAU);
        const bright = clamp(.28 + .5 * Math.tanh(Math.log(mag + .12)), .08, .95) * contours;
        return H.hsv(phase * 180 / Math.PI, .82, bright);
      }, "dc" + n);
      H.label(`相位着色 f(z)=z^${n}−1:颜色=辐角,明暗=模的等高线;${n} 个零点处颜色汇聚`,
        26, S.h - 24, "#dbe2ff", 16);
    },
    zeta(S, H) {
      const tMax = S.p;
      const map = H.axes2(0, tMax, 0, 3.4);
      H.plot(map, t => {
        const [re, im] = zetaHalf(t);
        return Math.hypot(re, im);
      }, 0, tMax, "#7dd3fc", 2.6, 420);
      H.label("|ζ(1/2+it)|", 66, 52, "#bae6fd", 19);
      H.label("t →", S.w - 80, S.h - 20, "#a7aecb", 15);
      H.label("临界线上的 ζ 函数模长:每一次触到零轴,都是黎曼猜想的一个零点",
        26, S.h - 24, "#dbe2ff", 16);
    },
    zetaZeros(S, H) {
      const tMax = S.p;
      const zeros = [14.134725, 21.022040, 25.010858, 30.424876, 32.935062,
        37.586178, 40.918719, 43.327073, 48.005151, 49.773832];
      const map = H.axes2(0, tMax, 0, 3.2);
      H.plot(map, t => {
        const [re, im] = zetaHalf(t);
        return Math.hypot(re, im);
      }, 0, tMax, "#c084fc", 2.6, 480);
      zeros.filter(z => z < tMax).forEach((z, i) => {
        const [x, y] = map(z, 0);
        H.dot2(x, y, 6, "#fbbf24");
        H.label(z.toFixed(2), x, y + 24, "#fde68a", 12.5, "center");
      });
      H.label("已知前十个非平凡零点全部落在 Re(s)=1/2 上;黎曼猜想断言无一例外",
        26, 38, "#e9d5ff", 16.5);
    },
    primeSpiral(S, H) {
      const N = Math.round(S.p) | 1;
      const st = H.once("ulam" + N, st => {
        const max = N * N, sieve = new Uint8Array(max + 1).fill(1);
        sieve[0] = sieve[1] = 0;
        for (let i = 2; i * i <= max; i++) if (sieve[i])
          for (let j = i * i; j <= max; j += i) sieve[j] = 0;
        const off = document.createElement("canvas");
        off.width = N; off.height = N;
        const g = off.getContext("2d");
        g.fillStyle = "#05070f"; g.fillRect(0, 0, N, N);
        let x = 0, y = 0, dx = 1, dy = 0, step = 1, done = 0, n = 1;
        const put = () => {
          if (sieve[n]) {
            g.fillStyle = `hsl(${42 + (n % 90)},92%,64%)`;
            g.fillRect(x + (N - 1) / 2, (N - 1) / 2 - y, 1, 1);
          }
        };
        put();
        while (n < max) {
          for (let rep = 0; rep < 2 && n < max; rep++) {
            for (let i = 0; i < step && n < max; i++) { x += dx; y += dy; n++; put(); }
            [dx, dy] = [-dy, dx];
          }
          step++;
        }
        st.off = off;
        st.count = sieve.reduce((a, b) => a + b, 0);
      });
      const size = Math.min(S.h - 110, S.w - 120);
      const g = c2(); g.save(); g.imageSmoothingEnabled = false;
      g.drawImage(st.off, (S.w - size) / 2, 36, size, size); g.restore();
      H.label(`乌拉姆素数螺旋 ${N}×${N}:共 ${st.count} 个素数,斜线上的富集至今没有完全解释`,
        26, S.h - 24, "#fde68a", 16);
    },
    logSurface(S, H) {
      const sheets = S.p;
      H.surface((u, v) => {
        const r = lerp(.14, 1.55, v), th = u;
        return [r * Math.cos(th), th * .30, r * Math.sin(th),
                190 + Math.floor((th + sheets * Math.PI) / TAU) * 52];
      }, 150, 16, Math.min(S.w, S.h) * .30,
        { u0: -sheets * Math.PI, u1: sheets * Math.PI, v0: 0, v1: 1, sat: 78 });
      H.label("复对数的黎曼曲面:绕原点一圈,log z 的虚部增加 2π,永不回到同一层",
        26, S.h - 26, "#bae6fd", 16);
    },
    mobiusTransform(S, H) {
      const a = S.p;
      const A = [Math.cos(a), Math.sin(a)], B = [.42, .1];
      const C = [.34 * Math.cos(-a), .34 * Math.sin(-a)], D = [1, 0];
      const mapW = z => {
        const num = [A[0] * z[0] - A[1] * z[1] + B[0], A[0] * z[1] + A[1] * z[0] + B[1]];
        const den = [C[0] * z[0] - C[1] * z[1] + D[0], C[0] * z[1] + C[1] * z[0] + D[1]];
        const dd = den[0] * den[0] + den[1] * den[1];
        return [(num[0] * den[0] + num[1] * den[1]) / dd,
                (num[1] * den[0] - num[0] * den[1]) / dd];
      };
      const map = H.axes2(-2.6, 2.6, -2, 2);
      for (let k = -4; k <= 4; k++) {
        const ptsH = [], ptsV = [];
        for (let i = 0; i <= 130; i++) {
          const s = lerp(-2.4, 2.4, i / 130);
          ptsH.push(mapW([s, k * .45])); ptsV.push(mapW([k * .45, s]));
        }
        drawPath(map, ptsH, hsl(200 + k * 16, 85, 64), 2);
        drawPath(map, ptsV, hsl(30 + k * 13, 88, 62), 2);
      }
      H.label("莫比乌斯变换把圆与直线仍映为圆与直线,并保持角度(共形)",
        26, S.h - 24, "#dbe2ff", 16);
    },
    gammaFn(S, H) {
      const xmax = S.p;
      const map = H.axes2(-4.6, xmax, -4.2, 6.2);
      H.plot(map, x => clamp(gamma(x), -30, 30), -4.55, xmax, "#7dd3fc", 2.8, 760);
      [1, 2, 3, 4, 5].forEach(n => {
        if (n > xmax) return;
        const [x, y] = map(n, gamma(n));
        H.dot2(x, y, 5.5, "#fbbf24");
        H.label(`${n}!`, x + 8, y - 6, "#fde68a", 14);
      });
      H.label("伽马函数 Γ(x):阶乘的连续延拓,在 0,−1,−2,… 处有极点,Γ(n+1)=n!",
        26, 38, "#bae6fd", 16.5);
    },
    fourierSeries(S, H) {
      const terms = Math.round(S.p);
      const cx = S.w * .30, cy = S.h / 2, R = Math.min(S.h * .30, 210);
      let x = cx, y = cy;
      const g = c2();
      for (let k = 0; k < terms; k++) {
        const n = 2 * k + 1;
        const r = R * 4 / (Math.PI * n);
        const ang = n * S.t * 1.15;
        g.save(); g.strokeStyle = "rgba(160,175,220,.4)"; g.lineWidth = 1.2;
        g.beginPath(); g.arc(x, y, r, 0, TAU); g.stroke(); g.restore();
        const nx = x + r * Math.cos(ang), ny = y - r * Math.sin(ang);
        H.line2(x, y, nx, ny, hsl(200 + k * 22, 88, 68), 2.2);
        x = nx; y = ny;
      }
      H.dot2(x, y, 6, "#ffffff");
      const st = H.once("fourier", st => { st.trace = []; });
      if (S.playing) { st.trace.unshift(y); if (st.trace.length > 340) st.trace.pop(); }
      const tx = S.w * .56;
      H.line2(x, y, tx, y, "rgba(255,255,255,.4)", 1.4);
      g.save(); g.strokeStyle = "#fbbf24"; g.lineWidth = 2.8; g.beginPath();
      st.trace.forEach((v, i) => {
        const px = tx + i * 1.55;
        i ? g.lineTo(px, v) : g.moveTo(px, v);
      });
      g.stroke(); g.restore();
      H.label(`${terms} 个奇次谐波的旋转圆叠加,逼近方波:吉布斯现象在跳变处留下过冲`,
        26, S.h - 26, "#fde68a", 16);
    },
  });

  function drawPath(map, pts, color, width) {
    const g = c2();
    g.save(); g.strokeStyle = color; g.lineWidth = width; g.lineJoin = "round";
    g.beginPath(); let pen = false;
    for (const p of pts) {
      if (!isFinite(p[0]) || !isFinite(p[1]) || Math.abs(p[0]) > 30 || Math.abs(p[1]) > 30) {
        pen = false; continue;
      }
      const [px, py] = map(p[0], p[1]);
      pen ? g.lineTo(px, py) : g.moveTo(px, py); pen = true;
    }
    g.stroke(); g.restore();
  }
})();
