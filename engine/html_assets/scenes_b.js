/* 场景分区 B:EP026–EP050 混沌 / 拓扑曲面 / 复变与数论 */
window.SCENES = window.SCENES || {};
(function () {
  const c2 = () => document.getElementById("stage").getContext("2d");
  /* 沿轨迹分段上色:色相渐变 + 多个流动光头 */
  function trajectory(S, H, f, y0, dt, steps, mapPt, hue, label) {
    const pts = H.once("traj" + label, st => {
      let y = y0.slice(); st.pts = [];
      for (let i = 0; i < steps; i++) { y = rk4(f, y, dt); if (i > 300) st.pts.push(mapPt(y)); }
    }).pts;
    const scale = Math.min(S.w, S.h) * .34;
    H.axes3(scale, 1.35);
    const K = 26, seg = Math.ceil(pts.length / K);
    for (let k = 0; k < K; k++) {
      const part = pts.slice(k * seg, Math.min(pts.length, (k + 1) * seg + 1));
      H.poly3(part, scale, hsl(hue + k / K * 90, 88, 60), 1.6, false, .62);
    }
    for (let m = 0; m < 5; m++) {
      const head = Math.floor((S.t * 300 + m * pts.length / 5) % pts.length);
      H.glowPoly3(pts.slice(Math.max(0, head - 200), head + 1), scale,
        m === 0 ? "#fff3d6" : hsl(hue + m * 36, 95, 74), m === 0 ? 2.5 : 1.9);
      if (pts[head]) {
        const q = H.proj(pts[head], scale);
        H.halo(q[0], q[1], m === 0 ? 34 : 22, hsl(hue + m * 36, 95, 70), .5);
        H.dots3([pts[head]], scale, "#ffffff", m === 0 ? 4.6 : 3.2);
      }
    }
    return pts;
  }
  /* 参数曲线族叠加在曲面上 */
  function curveFamily(S, H, fn, fixed, range, scale, color, width, alpha) {
    for (const c of fixed) {
      const pts = [];
      for (let i = 0; i <= 90; i++) {
        const s = lerp(range[0], range[1], i / 90);
        pts.push(fn(c, s));
      }
      H.poly3(pts, scale, color, width || 1.3, false, alpha === undefined ? .5 : alpha);
    }
  }
  /* 沿闭曲线流动的光珠 */
  function beads(S, H, curve, count, scale, color, speed, phase) {
    const pts = [];
    for (let i = 0; i < count; i++)
      pts.push(curve(fract(i / count + S.t * (speed || .05) + (phase || 0))));
    H.dots3(pts, scale, color, 3.1);
    const q = H.proj(pts[0], scale);
    H.halo(q[0], q[1], 30, color, .45);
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
    const a = 1 - Math.SQRT2 * Math.cos(-t * Math.LN2);
    const b = -Math.SQRT2 * Math.sin(-t * Math.LN2);
    const den = a * a + b * b;
    return [(re * a + im * b) / den, (im * a - re * b) / den];
  }
  /* ζ 模长曲线:按 tMax 缓存采样,绝不每帧重算 */
  function zetaCurve(S, H, tMax, key) {
    return H.once(key + tMax.toFixed(2), st => {
      st.ts = []; st.vs = [];
      const N = 640;
      for (let i = 0; i <= N; i++) {
        const t = tMax * i / N, z = zetaHalf(t);
        st.ts.push(t); st.vs.push(Math.hypot(z[0], z[1]));
      }
    });
  }
  function drawZeta(S, H, tMax, color, key) {
    const st = zetaCurve(S, H, tMax, key);
    const map = H.axes2(0, tMax, 0, 3.4);
    const g = c2(), pts = st.ts.map((t, i) => map(t, Math.min(st.vs[i], 3.4)));
    /* 曲线下渐变填充 */
    const grad = g.createLinearGradient(0, 40, 0, S.h - 44);
    grad.addColorStop(0, color + "55"); grad.addColorStop(1, color + "05");
    g.save(); g.beginPath();
    pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
    const base = map(0, 0)[1];
    g.lineTo(pts[pts.length - 1][0], base); g.lineTo(pts[0][0], base); g.closePath();
    g.fillStyle = grad; g.fill(); g.restore();
    H.polyline2(pts, color, 2.6, 1, true);
    /* 扫描游标 */
    const tc = (S.t * 2.2) % tMax;
    const idx = clamp(Math.round(tc / tMax * (st.vs.length - 1)), 0, st.vs.length - 1);
    const [cx, cy] = map(tc, Math.min(st.vs[idx], 3.4));
    H.line2(cx, base, cx, cy, "rgba(255,233,189,.55)", 1.4);
    H.halo(cx, cy, 30, "#ffe9bd", .55);
    H.dot2(cx, cy, 5.5, "#ffffff");
    return { map, tc, val: st.vs[idx], base };
  }

  Object.assign(window.SCENES, {
    bifurcation(S, H) {
      const rMin = S.p;
      const st = H.once("bif" + rMin.toFixed(2), st => {
        const W = 880, Hh = 540, off = document.createElement("canvas");
        off.width = W; off.height = Hh;
        const g = off.getContext("2d");
        const bg = g.createLinearGradient(0, 0, W, Hh);
        bg.addColorStop(0, "#0a1030"); bg.addColorStop(.6, "#05070f"); bg.addColorStop(1, "#120826");
        g.fillStyle = bg; g.fillRect(0, 0, W, Hh);
        for (let px = 0; px < W; px++) {
          const r = lerp(rMin, 4, px / W);
          let x = .5;
          for (let i = 0; i < 460; i++) {
            x = r * x * (1 - x);
            if (i > 280) {
              g.fillStyle = `hsla(${190 + (r - rMin) * 62},92%,${60 + (i % 5) * 5}%,.8)`;
              g.fillRect(px, Hh - x * Hh, 1.4, 1.4);
            }
          }
        }
        st.off = off;
      });
      const dw = Math.min(S.w - 130, (S.h - 150) * 880 / 540), dh = dw * 540 / 880;
      const ox = (S.w - dw) / 2 - 18, oy = 34;
      const g = c2();
      g.save();
      g.shadowColor = "rgba(56,189,248,.55)"; g.shadowBlur = 26;
      g.drawImage(st.off, ox, oy, dw, dh);
      g.restore();
      g.save(); g.strokeStyle = "rgba(125,211,252,.5)"; g.lineWidth = 1.4;
      g.strokeRect(ox, oy, dw, dh); g.restore();
      /* 分岔点标记 */
      const marks = [[3, "r=3 周期2"], [1 + Math.sqrt(6), "3.449 周期4"],
                     [3.54409, "3.544 周期8"], [3.56995, "3.570 混沌边缘"]];
      for (const [r, txt] of marks) {
        if (r < rMin) continue;
        const x = ox + (r - rMin) / (4 - rMin) * dw;
        H.line2(x, oy, x, oy + dh, "rgba(251,191,36,.4)", 1.2);
        H.label(txt, x, oy + dh + 20, "#fde68a", 12.5, "center");
      }
      /* 扫描线 + 当前 r 的吸引子值与周期判读 */
      const rScan = rMin + (4 - rMin) * (.5 + .5 * Math.sin(S.t * .35));
      const sx = ox + (rScan - rMin) / (4 - rMin) * dw;
      H.line2(sx, oy, sx, oy + dh, "#ffffff", 1.8, .9);
      let x = .5; const tail = [];
      for (let i = 0; i < 600; i++) { x = rScan * x * (1 - x); if (i > 500) tail.push(x); }
      for (const v of tail) H.dot2(sx, oy + dh - v * dh, 3, "#fbbf24", false);
      const clusters = [];
      for (const v of tail) if (!clusters.some(c => Math.abs(c - v) < .012)) clusters.push(v);
      const period = clusters.length > 16 ? "混沌带" : "周期 " + clusters.length;
      H.legend([["#38bdf8", "吸引子 x*(r)"], ["#fbbf24", "分岔点"], ["#ffffff", "扫描 r"]]);
      H.caption(`xₙ₊₁ = r·xₙ(1−xₙ)   r = ${rScan.toFixed(3)} → ${period}`,
        `倍周期级联 1→2→4→8… 间距比 → Feigenbaum δ ≈ 4.6692`);
    },
    thomas(S, H) {
      const b = S.p;
      trajectory(S, H,
        y => [Math.sin(y[1]) - b * y[0], Math.sin(y[2]) - b * y[1], Math.sin(y[0]) - b * y[2]],
        [.1, 0, 0], .02, 7000, y => y.map(v => v / 4.6), 150, "thomas" + b.toFixed(3));
      H.legend([["#34d399", "轨迹(色相=时间)"], ["#fff3d6", "流动光头 ×5"]]);
      H.caption(`ẋ = sin y − b·x,  ẏ = sin z − b·y,  ż = sin x − b·z`,
        `托马斯吸引子 b = ${b.toFixed(3)}:循环对称正弦流织成的三维迷宫`);
    },
    chua(S, H) {
      const alpha = S.p, m0 = -1.27, m1 = -0.68;
      const h = x => m1 * x + .5 * (m0 - m1) * (Math.abs(x + 1) - Math.abs(x - 1));
      trajectory(S, H,
        y => [alpha * (y[1] - y[0] - h(y[0])), y[0] - y[1] + y[2], -14.87 * y[1]],
        [.7, 0, 0], .008, 9000,
        y => [y[0] / 2.6, y[1] * 2.2, y[2] / 2.6], 320, "chua" + alpha.toFixed(1));
      H.legend([["#f472b6", "双涡卷轨迹"], ["#fff3d6", "流动光头 ×5"]]);
      H.caption(`ẋ = α(y−x−h(x)),  ż = −βy   α = ${alpha.toFixed(1)}, β = 14.87`,
        "蔡氏电路:分段线性电阻 h(x) 造出双涡卷混沌吸引子");
    },
    particleStorm(S, H) {
      const N = 850;
      const st = H.once("storm", st => {
        const rnd = mulberry(7);
        st.pts = Array.from({ length: N }, () =>
          [(rnd() * 2 - 1) * 2.6, (rnd() * 2 - 1) * 2.6, (rnd() * 2 - 1) * 2.6]);
        st.prev = st.pts.map(p => p.slice());
      });
      const A = 1.4, B = 1.1, C = .8;
      const field = p => [
        A * Math.sin(p[2]) + C * Math.cos(p[1]),
        B * Math.sin(p[0]) + A * Math.cos(p[2]),
        C * Math.sin(p[1]) + B * Math.cos(p[0])];
      if (S.playing) {
        const dt = .016 * S.p;
        st.prev = st.pts;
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
      /* 拖尾:按色相分桶批量描边 */
      const g = c2();
      for (let bucket = 0; bucket < 6; bucket++) {
        g.save(); g.strokeStyle = hsl(185 + bucket * 16, 90, 66, .55);
        g.lineWidth = 1.5; g.beginPath();
        for (let i = bucket; i < N; i += 6) {
          const a = st.prev[i], b = st.pts[i];
          if (Math.abs(a[0] - b[0]) > 3 || Math.abs(a[1] - b[1]) > 3) continue;
          const qa = H.proj(a.map(v => v / 2.2), scale);
          const qb = H.proj(b.map(v => v / 2.2), scale);
          g.moveTo(qa[0], qa[1]); g.lineTo(qb[0] + (qb[0] - qa[0]) * 2.2, qb[1] + (qb[1] - qa[1]) * 2.2);
        }
        g.stroke(); g.restore();
      }
      H.dots3(st.pts.map(p => p.map(v => v / 2.2)), scale,
        i => hsl(185 + (i % 90), 92, 70, .9), 2.0);
      H.caption(`ABC 流:ẋ = A sin z + C cos y, …   (A,B,C) = (1.4, 1.1, 0.8)`,
        `${N} 个粒子沿无散度流场漂移 ∇·F = 0,流速 ×${S.p.toFixed(2)}`);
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
      H.axes3(scale, 1.2);
      const chunk = (pts, hue) => {
        const K = 12, seg = Math.ceil(pts.length / K) || 1;
        for (let k = 0; k < K; k++)
          H.poly3(pts.slice(k * seg, (k + 1) * seg + 1), scale,
            hsl(hue, 92, 42 + k / K * 30), 2.1, false, .35 + k / K * .6);
      };
      chunk(st.ta, 200); chunk(st.tb, 345);
      if (st.ta.length) {
        const A = st.ta[st.ta.length - 1], B = st.tb[st.tb.length - 1];
        H.line3(A, B, scale, "#fbbf24", 1.6, .85);
        for (const [P, col] of [[A, "#38bdf8"], [B, "#fb7185"]]) {
          const q = H.proj(P, scale);
          H.halo(q[0], q[1], 32, col, .55);
          H.dots3([P], scale, "#ffffff", 4.6);
        }
      }
      const gx = S.w - Math.min(400, S.w * .42) - 22, gy = S.h - 176;
      const gw = Math.min(400, S.w * .42), gh = 92;
      const g = c2();
      g.save(); g.fillStyle = "rgba(8,11,26,.78)";
      g.strokeStyle = "rgba(251,191,36,.4)"; g.lineWidth = 1;
      g.beginPath(); g.roundRect(gx, gy, gw, gh, 12); g.fill(); g.stroke();
      g.strokeStyle = "rgba(160,175,220,.18)";
      for (let i = 1; i < 4; i++) {
        g.beginPath(); g.moveTo(gx + 8, gy + gh * i / 4);
        g.lineTo(gx + gw - 8, gy + gh * i / 4); g.stroke();
      }
      g.restore();
      const sepPts = st.sep.map((v, i) => [gx + 8 + i / 900 * (gw - 16),
        gy + gh - 6 - clamp((Math.log10(v + 1e-12) + 7) / 8, 0, 1) * (gh - 26)]);
      H.polyline2(sepPts, "#fbbf24", 2.2, 1, true);
      H.label("间距 |a−b|(对数尺度)", gx + 12, gy + 19, "#fde68a", 13);
      const cur = st.sep.length ? st.sep[st.sep.length - 1] : 0;
      H.legend([["#38bdf8", "轨迹 a"], ["#fb7185", "轨迹 b(初值差 10^" + S.p.toFixed(1) + ")"]]);
      H.caption(`当前间距 |a−b| = ${cur.toExponential(2)}`,
        "最大 Lyapunov 指数 λ ≈ 0.905:误差约每 0.77 个时间单位翻倍");
    },
    mobius(S, H) {
      const width = S.p, R = 1.25, scale = Math.min(S.w, S.h) * .30;
      const fn = (u, v) => [
        (R + v * Math.cos(u / 2)) * Math.cos(u),
        v * Math.sin(u / 2),
        (R + v * Math.cos(u / 2)) * Math.sin(u), 195 + v * 95];
      H.surface(fn, 110, 12, scale,
        { u0: 0, u1: TAU, v0: -width, v1: width, sat: 82, wire: true });
      /* 唯一的边:绕行两圈才闭合 */
      const edge = [];
      for (let i = 0; i <= 220; i++) edge.push(fn(i / 220 * TAU * 2 % TAU, width));
      H.glowPoly3(edge, scale, "#fbbf24", 2.2, true);
      const center = [];
      for (let i = 0; i <= 140; i++) center.push(fn(i / 140 * TAU, 0));
      H.poly3(center, scale, "#ffffff", 1.4, true, .55);
      beads(S, H, s => fn(s * TAU, width * .55), 14, scale, "#7dd3fc", .045);
      const u = (S.t * .55) % (TAU * 2);
      const c = fn(u % TAU, 0), e = .01;
      const pu = fn((u + e) % TAU, 0), pv = fn(u % TAU, e);
      let n = [
        (pu[1] - c[1]) * (pv[2] - c[2]) - (pu[2] - c[2]) * (pv[1] - c[1]),
        (pu[2] - c[2]) * (pv[0] - c[0]) - (pu[0] - c[0]) * (pv[2] - c[2]),
        (pu[0] - c[0]) * (pv[1] - c[1]) - (pu[1] - c[1]) * (pv[0] - c[0])];
      const nl = Math.hypot(...n) || 1;
      const flip = Math.floor(u / TAU) % 2 ? -1 : 1;
      n = n.map(x => x / nl * .58 * flip);
      const tip = [c[0] + n[0], c[1] + n[1], c[2] + n[2]];
      H.line3(c, tip, scale, "#fbbf24", 3.6);
      const qt = H.proj(tip, scale), qc = H.proj(c, scale);
      H.halo(qt[0], qt[1], 26, "#fbbf24", .6);
      H.dots3([c, tip], scale, "#ffffff", 4.4);
      H.label("n̂", qt[0] + 10, qt[1] - 6, "#fde68a", 17);
      const deg = (u * 180 / Math.PI).toFixed(0);
      H.legend([["#fbbf24", "唯一的边(绕两圈闭合)"], ["#ffffff", "中心线"], ["#7dd3fc", "面上流动粒子"]]);
      H.caption(`法向量已绕行 ${deg}°${flip < 0 ? ",已翻到反面!" : ""}`,
        "不可定向:只有一个面、一条边,欧拉示性数 χ = 0");
    },
    klein(S, H) {
      const a = S.p, scale = Math.min(S.w, S.h) * .30;
      const fn = (u, v) => {
        const r = a + Math.cos(u / 2) * Math.sin(v) - Math.sin(u / 2) * Math.sin(2 * v);
        return [r * Math.cos(u) * .62,
                (Math.sin(u / 2) * Math.sin(v) + Math.cos(u / 2) * Math.sin(2 * v)) * .95,
                r * Math.sin(u) * .62, 258 + v * 24];
      };
      H.surface(fn, 84, 42, scale, { u0: 0, u1: TAU, v0: 0, v1: TAU, sat: 74, alpha: .95 });
      curveFamily(S, H, (c, s) => fn(c, s), [0, 1.57, 3.14, 4.71], [0, TAU], scale, "#e9d5ff", 1.3, .45);
      curveFamily(S, H, (c, s) => fn(s, c), [0, 1.57, 3.14, 4.71], [0, TAU], scale, "#f0abfc", 1.3, .4);
      beads(S, H, s => fn(s * TAU, 1.2), 16, scale, "#fde68a", .04);
      beads(S, H, s => fn(2.4, s * TAU), 12, scale, "#7dd3fc", .06, .3);
      H.legend([["#e9d5ff", "u = const 曲线"], ["#f0abfc", "v = const 曲线"], ["#fde68a", "面上流动粒子"]]);
      H.caption(`克莱因瓶浸入 ℝ³ 必然自交   (a = ${a.toFixed(2)})`,
        "无边界、不可定向,χ = 0;在 ℝ⁴ 中无需自交、没有内外");
    },
    sphereEversion(S, H) {
      const m = .5 - .5 * Math.cos(S.t * .42);
      const amp = S.p, scale = Math.min(S.w, S.h) * .32;
      const fn = (u, v) => {
        let x = Math.sin(v) * Math.cos(u), y = Math.cos(v), z = Math.sin(v) * Math.sin(u);
        const twist = m * Math.PI * y * .85;
        const xr = x * Math.cos(twist) - z * Math.sin(twist);
        const zr = x * Math.sin(twist) + z * Math.cos(twist);
        const corr = 1 + amp * Math.sin(m * Math.PI) * .30 * Math.sin(3 * u + 2 * v);
        return [xr * corr * 1.18, y * Math.cos(m * Math.PI) * 1.18 + Math.sin(m * Math.PI) * .18 * Math.sin(2 * u),
                zr * corr * 1.18, 195 + m * 135 + v * 16];
      };
      H.surface(fn, 64, 36, scale, { sat: 78, wire: true });
      curveFamily(S, H, (c, s) => fn(s, c), [.6, 1.57, 2.54], [0, TAU], scale, "#ffffff", 1.5, .5);
      const pole = fn(0, 0), pole2 = fn(0, Math.PI);
      for (const [P, col, txt] of [[pole, "#fbbf24", "北极"], [pole2, "#38bdf8", "南极"]]) {
        const q = H.proj(P, scale);
        H.halo(q[0], q[1], 28, col, .55);
        H.dots3([P], scale, "#ffffff", 4.4);
        H.label(txt, q[0] + 10, q[1] - 6, col, 14);
      }
      beads(S, H, s => fn(s * TAU, 1.57), 18, scale, "#fde68a", .05);
      const phase = m < .08 ? "原始球面" : m > .92 ? "已翻转:里外互换" : "中间形态(波纹)";
      H.caption(`翻转进度 ${(m * 100).toFixed(0)}% · ${phase}`,
        "Smale 定理:球面可在 ℝ³ 中翻面,全程浸入、不撕裂、不打折");
    },
    torusFlow(S, H) {
      const R = 1.25, r = .48, scale = Math.min(S.w, S.h) * .30;
      H.surface((u, v) => [
        (R + r * Math.cos(v)) * Math.cos(u), r * Math.sin(v),
        (R + r * Math.cos(v)) * Math.sin(u), 212],
        64, 28, scale, { sat: 58, alpha: .40, wire: true });
      const flows = [["#fbbf24", 0], ["#38bdf8", 2.1], ["#fb7185", 4.2]];
      for (const [col, ph] of flows) {
        const pts = [], turns = 22;
        for (let i = 0; i <= 1100; i++) {
          const s = i / 1100 * turns * TAU + S.t * .55 + ph;
          const th = S.p * s, ps = s;
          pts.push([(R + r * Math.cos(ps)) * Math.cos(th), r * Math.sin(ps),
                    (R + r * Math.cos(ps)) * Math.sin(th)]);
        }
        H.poly3(pts, scale, col, 1.9, false, .85);
        const head = pts[pts.length - 1], q = H.proj(head, scale);
        H.halo(q[0], q[1], 26, col, .5);
        H.dots3([head], scale, "#ffffff", 3.8);
      }
      /* 有理逼近判读 */
      let best = [1, 1], bestErr = 1e9;
      for (let qd = 1; qd <= 16; qd++) {
        const pd = Math.round(S.p * qd), err = Math.abs(S.p - pd / qd);
        if (err < bestErr) { bestErr = err; best = [pd, qd]; }
      }
      const verdict = bestErr < .004
        ? `≈ ${best[0]}/${best[1]}:轨迹绕 ${best[1]} 圈后闭合`
        : `最佳有理逼近 ${best[0]}/${best[1]}(误差 ${bestErr.toFixed(3)}):近乎稠密铺满`;
      H.legend(flows.map(([c], i) => [c, "轨迹 " + "ABC"[i] + "(同流不同初值)"]));
      H.caption(`环面流角速度比 ω₁/ω₂ = ${S.p.toFixed(3)}`, verdict);
    },
    trefoil(S, H) {
      const scale = Math.min(S.w, S.h) * .34;
      const curve = s => {
        const t = s * TAU + S.t * .12;
        return [((2 + Math.cos(3 * t)) * Math.cos(2 * t)) * .42,
                Math.sin(3 * t) * .62,
                ((2 + Math.cos(3 * t)) * Math.sin(2 * t)) * .42];
      };
      const core = [];
      for (let i = 0; i <= 200; i++) core.push(curve(i / 200));
      H.glowPoly3(core.map(p => p.map(v => v * 1.13)), scale, "#f472b6", 1.6, true);
      H.tube(curve, 150, S.p, scale, u => 335 - u * 140, 12);
      beads(S, H, curve, 20, scale, "#fde68a", .055);
      H.legend([["#f472b6", "管面(色相沿结变化)"], ["#fde68a", "沿结流动光珠"]]);
      H.caption("三叶结:交叉数 3 · 亏格 1 · Alexander 多项式 Δ(t) = t − 1 + t⁻¹",
        "最简单的非平凡纽结,不剪断便无法解开;左右手三叶结互不等价");
    },
    borromean(S, H) {
      const e = S.p, scale = Math.min(S.w, S.h) * .32;
      const mk = plane => s => {
        const t = s * TAU;
        const a = 1.28 * Math.cos(t), b = e * Math.sin(t);
        if (plane === 0) return [a, b, 0];
        if (plane === 1) return [0, a, b];
        return [b, 0, a];
      };
      const cols = ["#f87171", "#4ade80", "#60a5fa"], hues = [0, 140, 215];
      const names = ["红环(xy 平面)", "绿环(yz 平面)", "蓝环(zx 平面)"];
      for (let i = 0; i < 3; i++) {
        H.tube(mk(i), 110, .085, scale, () => hues[i], 10);
        beads(S, H, mk(i), 12, scale, cols[i], .05 + i * .012, i * .33);
      }
      const qc = H.proj([0, 0, 0], scale);
      H.halo(qc[0], qc[1], 60 + 12 * Math.sin(S.t * 2), "#ffe9bd", .35);
      H.legend(names.map((n, i) => [cols[i], n]));
      H.caption(`两两环绕数 lk = 0,三重 Massey 乘积 ≠ 0   (椭圆短半轴 ${e.toFixed(2)})`,
        "任意两环不相扣,三环却锁死;剪断任意一个,其余立刻散开");
    },
    boySurface(S, H) {
      const umax = Math.PI * S.p, scale = Math.min(S.w, S.h) * .34;
      const fn = (u, v) => {
        const den = Math.SQRT2 - Math.sin(2 * u) * Math.sin(3 * v);
        const x = 2 / 3 * Math.cos(u) * (Math.cos(u) * Math.cos(2 * v)
          + Math.SQRT2 * Math.sin(u) * Math.cos(v)) / den;
        const y = 2 / 3 * Math.cos(u) * (Math.cos(u) * Math.sin(2 * v)
          - Math.SQRT2 * Math.sin(u) * Math.sin(v)) / den;
        const z = Math.SQRT2 * Math.cos(u) * Math.cos(u) / den;
        return [x * 1.5, (z - .62) * 1.5, y * 1.5, 272 + v * 28];
      };
      H.surface(fn, 62, 62, scale, { u0: 0, u1: umax, v0: 0, v1: Math.PI, sat: 72 });
      curveFamily(S, H, (c, s) => fn(c, s), [.5, 1.0, 1.5], [0, Math.PI], scale, "#e9d5ff", 1.3, .45);
      curveFamily(S, H, (c, s) => fn(s, c), [.8, 1.57, 2.36], [0, umax], scale, "#f0abfc", 1.3, .4);
      beads(S, H, s => fn(umax * .62, s * Math.PI), 14, scale, "#fde68a", .05);
      H.legend([["#c084fc", "RP² 的浸入像"], ["#fde68a", "面上流动粒子"]]);
      H.caption(`博伊曲面:实射影平面 RP² ↪ ℝ³   (展开 ${(S.p * 100).toFixed(0)}%)`,
        "自交线与三重自交点是标志;χ(RP²) = 1,不可定向、无边界");
    },
    intersecting(S, H) {
      const scale = Math.min(S.w, S.h) * .30, off = S.p;
      H.surface((u, v) => [1.12 * Math.sin(v) * Math.cos(u), 1.12 * Math.cos(v),
                            1.12 * Math.sin(v) * Math.sin(u), 202],
        52, 32, scale, { sat: 64, alpha: .38, wire: true });
      const torusPt = (u, v) => [
        (1.05 + .46 * Math.cos(v)) * Math.cos(u) + off,
        .46 * Math.sin(v),
        (1.05 + .46 * Math.cos(v)) * Math.sin(u)];
      H.surface((u, v) => [...torusPt(u, v), 328], 60, 26, scale,
        { sat: 74, alpha: .46, wire: true });
      const hits = [];
      for (let i = 0; i < 240; i++) for (let j = 0; j < 100; j++) {
        const p = torusPt(i / 240 * TAU, j / 100 * TAU);
        if (Math.abs(Math.hypot(...p) - 1.12) < .02) hits.push(p);
      }
      const pulse = 2.4 + .9 * Math.sin(S.t * 3);
      H.dots3(hits, scale, "#f59e0b", pulse + 1.6);
      H.dots3(hits, scale, "#fff7e0", pulse);
      beads(S, H, s => torusPt(s * TAU, .8), 14, scale, "#f9a8d4", .05);
      H.legend([["#38bdf8", "球面 F = 0"], ["#e879f9", "环面 G = 0"], ["#fbbf24", "交线 F = G = 0"]]);
      H.caption(`环面偏移 d = ${off.toFixed(2)} · 交线采样点 ${hits.length} 个`,
        "两曲面横截相交,交线随偏移生灭、分合(隐函数定理)");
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
      const edgeSet = new Set(), edgeFaces = new Map();
      if (faces.length) faces.forEach((f, fi) => {
        for (let i = 0; i < f.length; i++) {
          const a = f[i], b = f[(i + 1) % f.length];
          const key = Math.min(a,b) + "-" + Math.max(a,b);
          edgeSet.add(key);
          if (!edgeFaces.has(key)) edgeFaces.set(key, []);
          edgeFaces.get(key).push(fi);
        }
      });
      else {
        let minD = 1e9;
        for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++)
          minD = Math.min(minD, Math.hypot(...verts[i].map((x, m) => x - verts[j][m])));
        for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++)
          if (Math.hypot(...verts[i].map((x, m) => x - verts[j][m])) < minD * 1.1)
            edgeSet.add(i + "-" + j);
      }
      const scale = Math.min(S.w, S.h) * .32, g = c2();
      /* 内接对偶多面体(面心连线) */
      if (faces.length) {
        const cent = faces.map(f => {
          const c = [0, 0, 0];
          f.forEach(vi => { c[0] += verts[vi][0]; c[1] += verts[vi][1]; c[2] += verts[vi][2]; });
          return c.map(v => v / f.length * .66);
        });
        for (const [, fl] of edgeFaces)
          if (fl.length === 2) H.line3(cent[fl[0]], cent[fl[1]], scale, "#fbbf24", 1.5, .55);
        H.dots3(cent, scale, "#fde68a", 2.6);
      }
      const sorted = faces.map(f => ({
        f, depth: f.reduce((s, i) => s + H.proj(verts[i], scale)[2], 0) / f.length
      })).sort((a, b) => a.depth - b.depth);
      sorted.forEach(({ f }, fi) => {
        g.save(); g.beginPath();
        f.forEach((vi, i) => { const q = H.proj(verts[vi], scale);
          i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); });
        g.closePath();
        const grad = g.createLinearGradient(S.w * .3, S.h * .2, S.w * .7, S.h * .8);
        grad.addColorStop(0, hsl(195 + fi * 13, 82, 52, .8));
        grad.addColorStop(1, hsl(250 + fi * 13, 78, 34, .8));
        g.fillStyle = grad; g.fill();
        g.strokeStyle = "rgba(255,255,255,.65)"; g.lineWidth = 1.5; g.stroke();
        g.restore();
      });
      for (const e of edgeSet) {
        const [i, j] = e.split("-").map(Number);
        H.line3(verts[i], verts[j], scale, "#bae6fd", faces.length ? 1.2 : 2.4, .8);
      }
      for (const v of verts) {
        const q = H.proj(v, scale);
        H.halo(q[0], q[1], 20, "#ffe9bd", .4);
      }
      H.dots3(verts, scale, "#fff7e0", 3.8);
      const V = verts.length, E = edgeSet.size, F = idx === 4 ? 12 : faces.length;
      H.legend([["#7dd3fc", name], ["#fbbf24", "对偶多面体(面心)"], ["#fff7e0", "顶点"]]);
      H.caption(`${name}:V = ${V}, E = ${E}, F = ${F}  →  χ = V − E + F = ${V - E + F}`,
        "五种柏拉图立体共享同一拓扑不变量 χ(S²) = 2");
    },
    poincare(S, H) {
      const m = .5 - .5 * Math.cos(S.t * .4);
      const rough = (1 - m) * S.p, scale = Math.min(S.w, S.h) * .32;
      const fn = (u, v) => {
        const r = 1.18 * (1 + rough * .30 * Math.sin(3 * u + 1.3) * Math.sin(4 * v)
          + rough * .16 * Math.sin(7 * u) * Math.cos(5 * v));
        return [r * Math.sin(v) * Math.cos(u), r * Math.cos(v),
                r * Math.sin(v) * Math.sin(u), 212 - m * 58 + v * 14];
      };
      H.surface(fn, 64, 40, scale, { sat: 74, wire: true });
      const loopR = 1.26 * (1 - m * .74), pts = [];
      for (let i = 0; i <= 90; i++) {
        const a = i / 90 * TAU;
        pts.push([loopR * Math.cos(a), .55 + .1 * Math.sin(2 * a), loopR * Math.sin(a)]);
      }
      H.glowPoly3(pts, scale, "#fbbf24", 2.6, true);
      beads(S, H, s => {
        const a = s * TAU;
        return [loopR * Math.cos(a), .55 + .1 * Math.sin(2 * a), loopR * Math.sin(a)];
      }, 12, scale, "#fde68a", .07);
      H.legend([["#fbbf24", "可收缩的闭环(π₁ = 0)"], ["#7dd3fc", "Ricci 流磨平中"]]);
      H.caption(`Ricci 流 ∂g/∂t = −2 Ric · 磨平进度 ${(m * 100).toFixed(0)}%`,
        "单连通三维闭流形必同胚于 S³(Perelman,2003)");
    },
    eulerIdentity(S, H) {
      const th = S.p + S.t * .45;
      const R = Math.min(S.h * .34, S.w * .27), cx = S.w * .40, cy = S.h / 2;
      const g = c2();
      H.halo(cx, cy, R * 1.5, "#1d4ed8", .30);
      g.save(); g.strokeStyle = "rgba(160,175,220,.35)"; g.lineWidth = 1.4;
      g.beginPath(); g.moveTo(cx - R * 1.4, cy); g.lineTo(cx + R * 1.95, cy);
      g.moveTo(cx, cy - R * 1.32); g.lineTo(cx, cy + R * 1.32); g.stroke();
      g.strokeStyle = "rgba(125,211,252,.9)"; g.lineWidth = 2.4;
      g.shadowColor = "#38bdf8"; g.shadowBlur = 14;
      g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.stroke(); g.restore();
      /* e^{iθ} 已扫过的弧 */
      const arcPts = [];
      const thN = ((th % TAU) + TAU) % TAU;
      for (let i = 0; i <= 80; i++) {
        const a = thN * i / 80;
        arcPts.push([cx + R * Math.cos(a), cy - R * Math.sin(a)]);
      }
      H.polyline2(arcPts, "#fbbf24", 4.2, .95, true);
      /* 角度扇形 */
      g.save(); g.fillStyle = "rgba(251,191,36,.14)";
      g.beginPath(); g.moveTo(cx, cy);
      g.arc(cx, cy, R * .34, 0, -thN, true); g.closePath(); g.fill(); g.restore();
      const p1 = [cx + R, cy];
      const pe = [cx + R * Math.cos(th), cy - R * Math.sin(th)];
      const sum = [pe[0] + R, pe[1]];
      /* 平行四边形填充 */
      g.save(); g.fillStyle = "rgba(74,222,128,.10)";
      g.beginPath(); g.moveTo(cx, cy); g.lineTo(p1[0], p1[1]);
      g.lineTo(sum[0], sum[1]); g.lineTo(pe[0], pe[1]); g.closePath(); g.fill(); g.restore();
      H.line2(cx, cy, p1[0], p1[1], "#4ade80", 3.6);
      H.line2(cx, cy, pe[0], pe[1], "#fbbf24", 3.6);
      H.line2(pe[0], pe[1], sum[0], sum[1], "rgba(74,222,128,.7)", 2.6);
      H.line2(p1[0], p1[1], sum[0], sum[1], "rgba(251,191,36,.55)", 2.2);
      /* 投影虚线 */
      g.save(); g.strokeStyle = "rgba(219,226,255,.4)"; g.setLineDash([5, 5]); g.lineWidth = 1.3;
      g.beginPath(); g.moveTo(pe[0], pe[1]); g.lineTo(pe[0], cy);
      g.moveTo(pe[0], pe[1]); g.lineTo(cx, pe[1]); g.stroke(); g.restore();
      H.dot2(cx, cy, 4.5, "#e6ecff");
      H.dot2(p1[0], p1[1], 6, "#4ade80");
      H.halo(pe[0], pe[1], 34, "#fbbf24", .6);
      H.dot2(pe[0], pe[1], 7, "#fbbf24");
      H.halo(sum[0], sum[1], 28, "#fb7185", .55);
      H.dot2(sum[0], sum[1], 6, "#fb7185");
      H.label("1", p1[0] + 10, p1[1] + 5, "#4ade80", 19);
      H.label("e^(iθ)", pe[0] + 12, pe[1] - 8, "#fde68a", 19);
      H.label("1+e^(iθ)", sum[0] + 10, sum[1] + 5, "#fda4af", 17);
      H.label("θ", cx + R * .42 * Math.cos(thN / 2), cy - R * .42 * Math.sin(thN / 2) + 5, "#fde68a", 16);
      const deg = thN * 180 / Math.PI;
      H.legend([["#4ade80", "实轴上的 1"], ["#fbbf24", "e^(iθ) = cosθ + i·sinθ"], ["#fb7185", "向量和 1+e^(iθ)"]]);
      H.caption(`θ = ${deg.toFixed(0)}° · e^(iθ) = ${Math.cos(th).toFixed(2)} ${Math.sin(th) >= 0 ? "+" : "−"} ${Math.abs(Math.sin(th)).toFixed(2)}i · |1+e^(iθ)| = ${(2 * Math.abs(Math.cos(th / 2))).toFixed(2)}`,
        "θ = 180° 时 e^(iπ) = −1,于是 e^(iπ) + 1 = 0");
    },
    complexExp(S, H) {
      const range = S.p;
      const map = H.axes2(-3.4, 3.4, -2.6, 2.6);
      /* 单位圆(竖线 x=0 的像) */
      const circ = [];
      for (let i = 0; i <= 120; i++) circ.push(map(Math.cos(i / 120 * TAU), Math.sin(i / 120 * TAU)));
      H.polyline2(circ, "#ffffff", 2.2, .8, true);
      for (let k = -6; k <= 6; k++) {
        const y = k / 6 * range, pts = [];
        for (let i = 0; i <= 110; i++) {
          const x = lerp(-1.6, 1.25, i / 110);
          pts.push([Math.exp(x) * Math.cos(y), Math.exp(x) * Math.sin(y)]);
        }
        drawPath(map, pts, hsl(195 + k * 14, 88, 65), 2);
      }
      for (let k = 0; k <= 8; k++) {
        const x = lerp(-1.6, 1.25, k / 8), pts = [];
        for (let i = 0; i <= 130; i++) {
          const y = lerp(-range, range, i / 130);
          pts.push([Math.exp(x) * Math.cos(y), Math.exp(x) * Math.sin(y)]);
        }
        drawPath(map, pts, hsl(32 + k * 9, 90, 63), 2);
      }
      /* 沿射线流动的点:z = x + i·y0,x 增大 */
      for (let m = 0; m < 7; m++) {
        const x = -1.6 + fract(S.t * .14 + m / 7) * 2.85, y0 = range * .55;
        const w = [Math.exp(x) * Math.cos(y0), Math.exp(x) * Math.sin(y0)];
        const [px, py] = map(w[0], w[1]);
        H.dot2(px, py, 4.2, "#fde68a");
      }
      const zt = S.t * .5 % (range * 2) - range;
      const w = [Math.exp(.2) * Math.cos(zt), Math.exp(.2) * Math.sin(zt)];
      const [px, py] = map(w[0], w[1]);
      H.halo(px, py, 32, "#ffffff", .55);
      H.dot2(px, py, 6.5, "#ffffff");
      H.legend([["#38bdf8", "横线 y=const → 射线"], ["#fb923c", "竖线 x=const → 圆"], ["#ffffff", "单位圆 e^(iy)"]]);
      H.caption(`z = 0.20 ${zt >= 0 ? "+" : "−"} ${Math.abs(zt).toFixed(2)}i  →  e^z = ${w[0].toFixed(2)} ${w[1] >= 0 ? "+" : "−"} ${Math.abs(w[1]).toFixed(2)}i`,
        "e^(x+iy) = eˣ(cos y + i sin y):竖直条带被卷成环面状的像,周期 2πi");
    },
    domainColoring(S, H) {
      const n = Math.round(S.p);
      const rect = H.pixels(320, 240, (u, v) => {
        let x = (u - .5) * 3.8, y = (.5 - v) * 2.85;
        let fx = 1, fy = 0;
        for (let k = 0; k < n; k++) {
          const nx = fx * x - fy * y;
          fy = fx * y + fy * x; fx = nx;
        }
        fx -= 1;
        const mag = Math.hypot(fx, fy), phase = Math.atan2(fy, fx);
        const contours = .70 + .30 * Math.sin(Math.log2(mag + 1e-9) * TAU);
        const bright = clamp(.30 + .52 * Math.tanh(Math.log(mag + .12)), .08, .96) * contours;
        return H.hsv(phase * 180 / Math.PI, .84, bright);
      }, "dc" + n);
      const [rx, ry, dw, dh] = rect;
      const toPx = (x, y) => [rx + (x / 3.8 + .5) * dw, ry + (.5 - y / 2.85) * dh];
      const g = c2();
      g.save(); g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = 1.2;
      g.strokeRect(rx, ry, dw, dh);
      const [zx, zy] = toPx(0, 0);
      g.setLineDash([5, 6]); g.strokeStyle = "rgba(255,255,255,.3)";
      g.beginPath(); g.moveTo(rx, zy); g.lineTo(rx + dw, zy);
      g.moveTo(zx, ry); g.lineTo(zx, ry + dh); g.stroke();
      g.setLineDash([]);
      g.beginPath(); g.ellipse(zx, zy, dw / 3.8, dh / 2.85, 0, 0, TAU);
      g.strokeStyle = "rgba(255,255,255,.55)"; g.stroke(); g.restore();
      /* n 个单位根标记 */
      for (let k = 0; k < n; k++) {
        const a = TAU * k / n;
        const [px, py] = toPx(Math.cos(a), Math.sin(a));
        H.halo(px, py, 22 + 5 * Math.sin(S.t * 3 + k), "#ffffff", .5);
        H.dot2(px, py, 4.6, "#ffffff");
        H.label("ζ" + k, px + 9, py - 7, "#ffffff", 13);
      }
      /* 相位色轮图例 */
      const wx = S.w - 74, wy = 108;
      for (let i = 0; i < 36; i++) {
        const a0 = i / 36 * TAU;
        g.save(); g.fillStyle = hsl(i * 10, 85, 58);
        g.beginPath(); g.moveTo(wx, wy);
        g.arc(wx, wy, 30, a0, a0 + TAU / 36 + .02); g.closePath(); g.fill(); g.restore();
      }
      g.save(); g.fillStyle = "rgba(6,9,22,.85)";
      g.beginPath(); g.arc(wx, wy, 15, 0, TAU); g.fill(); g.restore();
      H.label("arg f", wx, wy + 4, "#e6ecff", 11.5, "center");
      H.caption(`f(z) = z^${n} − 1 · ${n} 个零点 = ${n} 次单位根`,
        "颜色 = 辐角 arg f(z),明暗环 = 模 |f(z)| 的 2 的幂等高线");
    },
    zeta(S, H) {
      const tMax = S.p;
      const { map, tc, val } = drawZeta(S, H, tMax, "#38bdf8", "zeta");
      const zeros = [14.134725, 21.022040, 25.010858, 30.424876, 32.935062,
        37.586178, 40.918719, 43.327073, 48.005151, 49.773832];
      const shown = zeros.filter(z => z < tMax);
      for (const z of shown) {
        const [x, y] = map(z, 0);
        H.halo(x, y, 20 + 5 * Math.sin(S.t * 3 + z), "#fbbf24", .55);
        H.dot2(x, y, 5, "#fbbf24");
      }
      H.label("|ζ(½+it)|", 66, 52, "#bae6fd", 19);
      H.label("t →", S.w - 80, S.h - 20, "#a7aecb", 15);
      H.legend([["#38bdf8", "|ζ(½+it)|(Borwein 实算)"], ["#fbbf24", "零点:曲线触零处"]]);
      H.caption(`扫描 t = ${tc.toFixed(2)} · |ζ(½+it)| = ${val.toFixed(3)}`,
        `临界线上每一次触零都是一个非平凡零点;本图内已知 ${shown.length} 个`);
    },
    zetaZeros(S, H) {
      const tMax = S.p;
      const zeros = [14.134725, 21.022040, 25.010858, 30.424876, 32.935062,
        37.586178, 40.918719, 43.327073, 48.005151, 49.773832];
      const { map, tc, val, base } = drawZeta(S, H, tMax, "#c084fc", "zz");
      const shown = zeros.filter(z => z < tMax);
      shown.forEach((z, i) => {
        const [x, y] = map(z, 0);
        const g = c2();
        g.save(); g.strokeStyle = "rgba(251,191,36,.4)"; g.setLineDash([4, 5]);
        g.lineWidth = 1.2;
        g.beginPath(); g.moveTo(x, y); g.lineTo(x, map(z, 3.0)[1]); g.stroke(); g.restore();
        H.halo(x, y, 24 + 6 * Math.sin(S.t * 3 + i * 1.3), "#fbbf24", .6);
        H.dot2(x, y, 6, "#fbbf24");
        H.label(z.toFixed(2), x, y + 26, "#fde68a", 12.5, "center");
        H.label("γ" + (i + 1), x, map(z, 3.12)[1], "#e9d5ff", 13, "center");
      });
      H.label("Re(s) = ½", 66, 52, "#e9d5ff", 18);
      H.legend([["#c084fc", "|ζ(½+it)|"], ["#fbbf24", "零点 ½+iγₙ"]]);
      H.caption(`已显示 ${shown.length} 个零点 · 扫描 t = ${tc.toFixed(2)},|ζ| = ${val.toFixed(3)}`,
        "前十个非平凡零点全在 Re(s)=½ 上;黎曼猜想断言无一例外");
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
        const bg = g.createRadialGradient(N/2, N/2, 4, N/2, N/2, N * .72);
        bg.addColorStop(0, "#101736"); bg.addColorStop(1, "#04060f");
        g.fillStyle = bg; g.fillRect(0, 0, N, N);
        let x = 0, y = 0, dx = 1, dy = 0, step = 1, n = 1;
        const put = () => {
          if (sieve[n]) {
            g.fillStyle = `hsl(${40 + (n % 80)},94%,${58 + (n % 4) * 6}%)`;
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
      const size = Math.min(S.h - 130, S.w - 190);
      const ox = (S.w - size) / 2, oy = 30, g = c2();
      g.save(); g.shadowColor = "rgba(251,191,36,.45)"; g.shadowBlur = 30;
      g.imageSmoothingEnabled = false;
      g.drawImage(st.off, ox, oy, size, size); g.restore();
      /* 对角富集引导线 */
      g.save(); g.strokeStyle = "rgba(251,191,36,.22)"; g.lineWidth = 1.4;
      g.setLineDash([7, 7]);
      g.beginPath();
      g.moveTo(ox, oy); g.lineTo(ox + size, oy + size);
      g.moveTo(ox + size, oy); g.lineTo(ox, oy + size);
      g.stroke(); g.restore();
      /* 扩张扫描环 */
      const rr = fract(S.t * .12) * size * .52;
      g.save(); g.strokeStyle = "rgba(125,211,252,.75)"; g.lineWidth = 2;
      g.shadowColor = "#38bdf8"; g.shadowBlur = 12;
      g.strokeRect(ox + size / 2 - rr, oy + size / 2 - rr, rr * 2, rr * 2);
      g.restore();
      H.dot2(ox + size / 2, oy + size / 2, 4.5, "#ffffff");
      H.label("1", ox + size / 2 + 9, oy + size / 2 + 4, "#ffffff", 13);
      const approx = N * N / Math.log(N * N);
      H.legend([["#fbbf24", "素数"], ["#38bdf8", "扩张的奇数方框"]]);
      H.caption(`乌拉姆螺旋 ${N}×${N} · π(${N}²) = ${st.count} 个素数`,
        `素数定理估计 N²/ln(N²) ≈ ${approx.toFixed(0)};对角线富集至今未完全解释`);
    },
    logSurface(S, H) {
      const sheets = S.p, scale = Math.min(S.w, S.h) * .30;
      const fn = (u, v) => {
        const r = lerp(.14, 1.55, v), th = u;
        return [r * Math.cos(th), th * .30, r * Math.sin(th),
                188 + Math.floor((th + sheets * Math.PI) / TAU) * 54];
      };
      H.surface(fn, 150, 16, scale,
        { u0: -sheets * Math.PI, u1: sheets * Math.PI, v0: 0, v1: 1, sat: 80, wire: true });
      /* 每层外缘螺旋 */
      const rim = [];
      for (let i = 0; i <= 260; i++) rim.push(fn(lerp(-sheets * Math.PI, sheets * Math.PI, i / 260), 1));
      H.glowPoly3(rim, scale, "#fde68a", 2.0);
      /* 支割线 θ=0 高亮 */
      const cut = [];
      for (let i = 0; i <= 30; i++) cut.push(fn(0, i / 30));
      H.glowPoly3(cut, scale, "#fb7185", 2.4);
      /* 绕行点:θ 持续增大,永不回到同一层 */
      const th = -sheets * Math.PI + fract(S.t * .07) * sheets * TAU;
      const P = fn(th, .72), q = H.proj(P, scale);
      H.halo(q[0], q[1], 30, "#ffffff", .55);
      H.dots3([P], scale, "#ffffff", 4.6);
      const sheetIdx = Math.floor((th + Math.PI) / TAU);
      H.legend([["#fde68a", "外缘螺旋"], ["#fb7185", "支割线 arg z = 0"], ["#ffffff", "绕行点"]]);
      H.caption(`log z = ln r + iθ · 当前 θ = ${th.toFixed(2)} rad(第 ${sheetIdx} 层)`,
        "绕原点一圈 θ 增加 2π,登上新的一层,永不回到原处");
    },
    mobiusTransform(S, H) {
      const a = S.p;
      const A = [Math.cos(a), Math.sin(a)], B = [.42, .1];
      const C = [.34 * Math.cos(-a), .34 * Math.sin(-a)], D = [1, 0];
      const mul = (p, q) => [p[0] * q[0] - p[1] * q[1], p[0] * q[1] + p[1] * q[0]];
      const mapW = z => {
        const num = [mul(A, z)[0] + B[0], mul(A, z)[1] + B[1]];
        const den = [mul(C, z)[0] + D[0], mul(C, z)[1] + D[1]];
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
        drawPath(map, ptsH, hsl(200 + k * 16, 86, 65), 2);
        drawPath(map, ptsV, hsl(30 + k * 13, 90, 63), 2);
      }
      /* 单位圆的像(仍是圆) */
      const circImg = [];
      for (let i = 0; i <= 160; i++) {
        const t = i / 160 * TAU;
        circImg.push(mapW([Math.cos(t), Math.sin(t)]));
      }
      drawPath(map, circImg, "#ffffff", 3.2);
      const flowT = S.t * .8;
      const fp = mapW([Math.cos(flowT), Math.sin(flowT)]);
      const [fx, fy] = map(fp[0], fp[1]);
      H.halo(fx, fy, 30, "#ffffff", .55);
      H.dot2(fx, fy, 5.5, "#ffffff");
      /* 极点 z = −D/C */
      const pole = (() => {
        const dd = C[0] * C[0] + C[1] * C[1];
        return [-(D[0] * C[0] + D[1] * C[1]) / dd,
                (D[0] * C[1] - D[1] * C[0]) / dd];
      })();
      if (Math.abs(pole[0]) < 2.6 && Math.abs(pole[1]) < 2) {
        const [px, py] = map(pole[0], pole[1]);
        H.halo(px, py, 26, "#fb7185", .6);
        H.label("✕ 极点", px + 10, py + 4, "#fda4af", 14);
      }
      /* 不动点:Cz²+(D−A)z−B=0 */
      const bb = [D[0] - A[0], D[1] - A[1]];
      const disc = [bb[0] * bb[0] - bb[1] * bb[1] + 4 * (C[0] * B[0] - C[1] * B[1]),
                    2 * bb[0] * bb[1] + 4 * (C[0] * B[1] + C[1] * B[0])];
      const dr = Math.hypot(disc[0], disc[1]), da = Math.atan2(disc[1], disc[0]) / 2;
      const sq = [Math.sqrt(dr) * Math.cos(da), Math.sqrt(dr) * Math.sin(da)];
      for (const sgn of [1, -1]) {
        const num = [-bb[0] + sgn * sq[0], -bb[1] + sgn * sq[1]];
        const dd = 4 * (C[0] * C[0] + C[1] * C[1]);
        const root = [(num[0] * 2 * C[0] + num[1] * 2 * C[1]) / dd,
                      (num[1] * 2 * C[0] - num[0] * 2 * C[1]) / dd];
        if (Math.abs(root[0]) < 2.6 && Math.abs(root[1]) < 2) {
          const [px, py] = map(root[0], root[1]);
          H.halo(px, py, 22, "#4ade80", .55);
          H.dot2(px, py, 4.6, "#4ade80");
        }
      }
      H.legend([["#38bdf8", "横线像"], ["#fb923c", "竖线像"], ["#ffffff", "单位圆像"],
                ["#4ade80", "不动点"], ["#fb7185", "极点"]]);
      H.caption(`w = (az+b)/(cz+d) · a = e^(i·${a.toFixed(2)})`,
        "圆与直线仍映为圆与直线,且保持角度(共形);极点被送到无穷远");
    },
    gammaFn(S, H) {
      const xmax = S.p;
      const map = H.axes2(-4.6, xmax, -4.2, 6.2);
      const st = H.once("gamma" + xmax.toFixed(2), st => {
        st.pts = [];
        const N = 900;
        for (let i = 0; i <= N; i++) {
          const x = lerp(-4.55, xmax, i / N);
          st.pts.push([x, gamma(x)]);
        }
      });
      /* 极点渐近线 */
      const g = c2();
      for (const px of [0, -1, -2, -3, -4]) {
        const [ax] = map(px, 0);
        g.save(); g.strokeStyle = "rgba(251,113,133,.5)"; g.setLineDash([5, 6]);
        g.lineWidth = 1.4;
        g.beginPath(); g.moveTo(ax, 30); g.lineTo(ax, S.h - 40); g.stroke(); g.restore();
        H.label(String(px), ax, S.h - 22, "#fda4af", 13, "center");
      }
      /* 分段绘制(避开极点与越界) */
      let run = [];
      const flush = () => {
        if (run.length > 1) H.polyline2(run, "#38bdf8", 2.8, 1, true);
        run = [];
      };
      for (const [x, y] of st.pts) {
        if (!isFinite(y) || Math.abs(y) > 7.5) { flush(); continue; }
        run.push(map(x, clamp(y, -4.4, 6.4)));
      }
      flush();
      /* 阶乘点与特殊值 */
      [1, 2, 3, 4, 5].forEach(n => {
        if (n > xmax) return;
        const [x, y] = map(n, gamma(n));
        H.halo(x, y, 24, "#fbbf24", .55);
        H.dot2(x, y, 5.5, "#fbbf24");
        H.label(`Γ(${n + 1})=${[1, 2, 6, 24, 120][n - 1]}`, x + 10, y - 8, "#fde68a", 14);
      });
      const [hx, hy] = map(.5, Math.sqrt(Math.PI));
      H.halo(hx, hy, 24, "#4ade80", .55);
      H.dot2(hx, hy, 5.5, "#4ade80");
      H.label("Γ(½)=√π", hx + 10, hy - 8, "#86efac", 14.5);
      const [mx, my] = map(1.461632, 0.885603);
      H.dot2(mx, my, 4.6, "#f0abfc");
      H.label("最小值≈0.886", mx + 10, my + 18, "#f5d0fe", 13);
      /* 扫描点沿正半轴 */
      const xs = .15 + fract(S.t * .09) * Math.min(xmax - .2, 4.6);
      const ys = gamma(xs);
      if (ys < 6.4) {
        const [px, py] = map(xs, ys);
        H.halo(px, py, 28, "#ffffff", .5);
        H.dot2(px, py, 5, "#ffffff");
      }
      H.legend([["#38bdf8", "Γ(x)"], ["#fbbf24", "阶乘点"], ["#fb7185", "极点渐近线"]]);
      H.caption(`Γ(${xs.toFixed(2)}) = ${ys.toFixed(3)} · Γ(x+1) = x·Γ(x)`,
        "阶乘的连续延拓:Γ(n+1) = n!,在 0,−1,−2,… 处有单极点");
    },
    fourierSeries(S, H) {
      const terms = Math.round(S.p);
      const cx = S.w * .28, cy = S.h / 2, R = Math.min(S.h * .30, 205);
      const g = c2();
      H.halo(cx, cy, R * 1.45, "#1d4ed8", .28);
      let x = cx, y = cy;
      for (let k = 0; k < terms; k++) {
        const n = 2 * k + 1;
        const r = R * 4 / (Math.PI * n);
        const ang = n * S.t * 1.15;
        g.save(); g.strokeStyle = hsl(200 + k * 22, 85, 68, .4); g.lineWidth = 1.3;
        g.beginPath(); g.arc(x, y, r, 0, TAU); g.stroke(); g.restore();
        const nx = x + r * Math.cos(ang), ny = y - r * Math.sin(ang);
        H.line2(x, y, nx, ny, hsl(200 + k * 22, 92, 70), 2.4);
        H.dot2(nx, ny, 3.2, hsl(200 + k * 22, 92, 76), false);
        x = nx; y = ny;
      }
      H.halo(x, y, 30, "#ffffff", .55);
      H.dot2(x, y, 6, "#ffffff");
      const st = H.once("fourier", st => { st.trace = []; });
      if (S.playing) { st.trace.unshift(y); if (st.trace.length > 340) st.trace.pop(); }
      const tx = S.w * .54;
      /* 目标方波(虚线) */
      g.save(); g.strokeStyle = "rgba(219,226,255,.45)"; g.setLineDash([6, 6]);
      g.lineWidth = 1.6; g.beginPath();
      const amp = R * .96;
      for (let i = 0; i < 340; i++) {
        const phase = S.t * 1.15 - i * (1.15 / 60);
        const sq = Math.sign(Math.sin(phase)) || 1;
        const px = tx + i * 1.55, py = cy - sq * amp;
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      }
      g.stroke(); g.restore();
      H.line2(x, y, tx, y, "rgba(255,255,255,.45)", 1.5);
      /* 轨迹渐变描边 */
      const K = 10, seg = Math.ceil(st.trace.length / K) || 1;
      for (let k = 0; k < K; k++) {
        const part = [];
        for (let i = k * seg; i < Math.min(st.trace.length, (k + 1) * seg + 1); i++)
          part.push([tx + i * 1.55, st.trace[i]]);
        H.polyline2(part, hsl(42 - k * 2, 95, 62), 2.9, 1 - k / K * .75, k === 0);
      }
      const partial = (cy - y) / (R * 4 / Math.PI) * (Math.PI / 4);
      H.legend([["#38bdf8", "奇次谐波旋转圆"], ["#fbbf24", "部分和轨迹"], ["#dbe2ff", "目标方波"]]);
      H.caption(`${terms} 个奇次谐波 · 部分和 ≈ ${partial.toFixed(3)}(方波幅值 ±1)`,
        "f(t) = (4/π)Σ sin((2k−1)t)/(2k−1);跳变处吉布斯过冲 ≈ 8.95%");
    },
  });

  function drawPath(map, pts, color, width) {
    const g = c2();
    const stroke = (w, alpha) => {
      g.save(); g.globalAlpha = alpha; g.strokeStyle = color;
      g.lineWidth = w; g.lineJoin = "round"; g.lineCap = "round";
      g.beginPath(); let pen = false;
      for (const p of pts) {
        if (!isFinite(p[0]) || !isFinite(p[1]) || Math.abs(p[0]) > 30 || Math.abs(p[1]) > 30) {
          pen = false; continue;
        }
        const [px, py] = map(p[0], p[1]);
        pen ? g.lineTo(px, py) : g.moveTo(px, py); pen = true;
      }
      g.stroke(); g.restore();
    };
    stroke(width * 3.1, .15);
    stroke(width, .95);
  }
})();
