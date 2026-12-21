/* 场景分区 D:EP076–EP100 几何对称 / 数学物理 / 终极奇观 */
window.SCENES = window.SCENES || {};
(function () {
  const c2 = () => document.getElementById("stage").getContext("2d");
  function geodesicArc(H, a, b, map, color, width = 2.6) {
    /* 庞加莱圆盘测地线:与单位圆正交的圆弧,圆心满足 c·a=(|a|²+1)/2 */
    const ra = (a[0] * a[0] + a[1] * a[1] + 1) / 2;
    const rb = (b[0] * b[0] + b[1] * b[1] + 1) / 2;
    const det = a[0] * b[1] - a[1] * b[0];
    const g = c2();
    g.save(); g.strokeStyle = color; g.lineWidth = width; g.lineCap = "round";
    g.beginPath();
    if (Math.abs(det) < 1e-9) {
      const [x1, y1] = map(a), [x2, y2] = map(b);
      g.moveTo(x1, y1); g.lineTo(x2, y2);
    } else {
      const cx = (ra * b[1] - rb * a[1]) / det;
      const cy = (a[0] * rb - b[0] * ra) / det;
      let a0 = Math.atan2(a[1] - cy, a[0] - cx);
      let a1 = Math.atan2(b[1] - cy, b[0] - cx);
      let da = a1 - a0;
      while (da > Math.PI) da -= TAU;
      while (da < -Math.PI) da += TAU;
      const r = Math.hypot(a[0] - cx, a[1] - cy);
      for (let i = 0; i <= 70; i++) {
        const th = a0 + da * i / 70;
        const [px, py] = map([cx + r * Math.cos(th), cy + r * Math.sin(th)]);
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      }
    }
    g.stroke(); g.restore();
  }

  Object.assign(window.SCENES, {
    penrose(S, H) {
      const depth = Math.round(S.p);
      const st = H.once("pen" + depth, st => {
        const phi = (1 + Math.sqrt(5)) / 2;
        let tris = [];
        for (let i = 0; i < 10; i++) {
          let B = [Math.cos((2 * i - 1) * Math.PI / 10), Math.sin((2 * i - 1) * Math.PI / 10)];
          let C = [Math.cos((2 * i + 1) * Math.PI / 10), Math.sin((2 * i + 1) * Math.PI / 10)];
          if (i % 2 === 0) [B, C] = [C, B];
          tris.push([0, [0, 0], B, C]);
        }
        const sub = ([color, A, B, C]) => {
          if (color === 0) {
            const P = [A[0] + (B[0] - A[0]) / phi, A[1] + (B[1] - A[1]) / phi];
            return [[0, C, P, B], [1, P, C, A]];
          }
          const Q = [B[0] + (A[0] - B[0]) / phi, B[1] + (A[1] - B[1]) / phi];
          const R = [B[0] + (C[0] - B[0]) / phi, B[1] + (C[1] - B[1]) / phi];
          return [[1, R, C, A], [1, Q, R, B], [0, R, Q, A]];
        };
        for (let d = 0; d < depth; d++) tris = tris.flatMap(sub);
        st.tris = tris;
      });
      const R = Math.min(S.h * .42, S.w * .36), cx = S.w / 2, cy = S.h / 2;
      const g = c2();
      st.tris.forEach(([color, A, B, C], i) => {
        g.save(); g.beginPath();
        [A, B, C].forEach((p, k) => {
          const px = cx + p[0] * R, py = cy - p[1] * R;
          k ? g.lineTo(px, py) : g.moveTo(px, py);
        });
        g.closePath();
        g.fillStyle = color ? hsl(42, 82, 52, .88) : hsl(205, 80, 46, .88);
        g.fill();
        g.strokeStyle = "rgba(5,8,18,.65)"; g.lineWidth = 1; g.stroke();
        g.restore();
      });
      H.label(`彭罗斯镶嵌(罗宾逊三角形 ${depth} 次细分,${st.tris.length} 块):非周期,却有五重旋转的影子`,
        26, S.h - 26, "#fde68a", 16);
    },
    hyperbolic(S, H) {
      const R = Math.min(S.h * .42, S.w * .36), cx = S.w / 2, cy = S.h / 2;
      const map = p => [cx + p[0] * R, cy - p[1] * R];
      const g = c2();
      g.save(); g.strokeStyle = "rgba(230,236,255,.65)"; g.lineWidth = 2.4;
      g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.stroke();
      g.strokeStyle = "rgba(160,175,220,.18)";
      [.35, .62, .85].forEach(r => { g.beginPath(); g.arc(cx, cy, R * r, 0, TAU); g.stroke(); });
      g.restore();
      const rad = S.p;
      const pts = [0, 1, 2].map(k => {
        const a = Math.PI / 2 + k * TAU / 3 + S.t * .12;
        return [rad * Math.cos(a), rad * Math.sin(a)];
      });
      geodesicArc(H, pts[0], pts[1], map, "#38bdf8", 3.2);
      geodesicArc(H, pts[1], pts[2], map, "#fbbf24", 3.2);
      geodesicArc(H, pts[2], pts[0], map, "#fb7185", 3.2);
      pts.forEach(p => { const [x, y] = map(p); H.dot2(x, y, 6, "#ffffff"); });
      /* 双曲三角形内角:用测地线在顶点处的切向量计算 */
      const tangent = (a, b) => {
        const ra = (a[0] ** 2 + a[1] ** 2 + 1) / 2, rb = (b[0] ** 2 + b[1] ** 2 + 1) / 2;
        const det = a[0] * b[1] - a[1] * b[0];
        if (Math.abs(det) < 1e-9) return [b[0] - a[0], b[1] - a[1]];
        const c = [(ra * b[1] - rb * a[1]) / det, (a[0] * rb - b[0] * ra) / det];
        let t = [-(a[1] - c[1]), a[0] - c[0]];
        if (t[0] * (b[0] - a[0]) + t[1] * (b[1] - a[1]) < 0) t = [-t[0], -t[1]];
        return t;
      };
      let sum = 0;
      for (let k = 0; k < 3; k++) {
        const t1 = tangent(pts[k], pts[(k + 1) % 3]);
        const t2 = tangent(pts[k], pts[(k + 2) % 3]);
        const cosA = (t1[0] * t2[0] + t1[1] * t2[1]) /
          (Math.hypot(...t1) * Math.hypot(...t2));
        sum += Math.acos(clamp(cosA, -1, 1));
      }
      H.label(`双曲三角形内角和 = ${(sum * 180 / Math.PI).toFixed(1)}° < 180°,亏量 = 面积(高斯–博内)`,
        26, S.h - 26, "#bae6fd", 17);
    },
    poincareDisk(S, H) {
      const R = Math.min(S.h * .42, S.w * .36), cx = S.w / 2, cy = S.h / 2;
      const map = p => [cx + p[0] * R, cy - p[1] * R];
      const g = c2();
      g.save(); g.strokeStyle = "rgba(230,236,255,.7)"; g.lineWidth = 2.6;
      g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.stroke(); g.restore();
      const count = Math.round(S.p);
      for (let k = 0; k < count; k++) {
        const a0 = k / count * TAU + S.t * .05;
        const a1 = a0 + Math.PI * (0.55 + .3 * Math.sin(k * 2.3));
        const p = [.985 * Math.cos(a0), .985 * Math.sin(a0)];
        const q = [.985 * Math.cos(a1), .985 * Math.sin(a1)];
        geodesicArc(H, p, q, map, hsl(190 + k * 360 / count, 85, 64, .8), 2);
      }
      [.3, .55, .78].forEach(r => {
        g.save(); g.strokeStyle = "rgba(251,191,36,.35)"; g.lineWidth = 1.6;
        g.beginPath(); g.arc(cx, cy, R * r, 0, TAU); g.stroke(); g.restore();
      });
      H.label("庞加莱圆盘:整个双曲平面装进一个圆,越靠近边界,同样的欧氏距离代表越远的双曲距离",
        26, S.h - 26, "#dbe2ff", 15.5);
    },
    sphericalGeometry(S, H) {
      const scale = Math.min(S.w, S.h) * .34;
      H.surface((u, v) => [1.22 * Math.sin(v) * Math.cos(u), 1.22 * Math.cos(v),
                            1.22 * Math.sin(v) * Math.sin(u), 215],
        56, 34, scale, { sat: 52, alpha: .40 });
      const size = S.p;
      const mk = (th, ph) => [Math.sin(ph) * Math.cos(th), Math.cos(ph), Math.sin(ph) * Math.sin(th)];
      const A = mk(0, .35), B = mk(size, .35 + size * .55), C = mk(size * .4, .35 + size * 1.15);
      const slerp = (a, b, t) => {
        const dot = clamp(a[0] * b[0] + a[1] * b[1] + a[2] * b[2], -1, 1);
        const om = Math.acos(dot), so = Math.sin(om) || 1;
        return a.map((x, i) => (Math.sin((1 - t) * om) * x + Math.sin(t * om) * b[i]) / so * 1.24);
      };
      [[A, B, "#38bdf8"], [B, C, "#fbbf24"], [C, A, "#fb7185"]].forEach(([a, b, col]) => {
        const pts = Array.from({ length: 60 }, (_, i) => slerp(a, b, i / 59));
        H.glowPoly3(pts, scale, col, 3);
      });
      H.dots3([A, B, C].map(p => p.map(x => x * 1.24)), scale, "#ffffff", 5);
      const angleAt = (a, b, c) => {
        const t1 = b.map((x, i) => x - a[i] * (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]));
        const t2 = c.map((x, i) => x - a[i] * (a[0] * c[0] + a[1] * c[1] + a[2] * c[2]));
        const cosA = (t1[0] * t2[0] + t1[1] * t2[1] + t1[2] * t2[2]) /
          (Math.hypot(...t1) * Math.hypot(...t2));
        return Math.acos(clamp(cosA, -1, 1));
      };
      const sum = angleAt(A, B, C) + angleAt(B, A, C) + angleAt(C, A, B);
      H.label(`球面三角形内角和 = ${(sum * 180 / Math.PI).toFixed(1)}° > 180°,超出部分正比于面积`,
        26, S.h - 26, "#fde68a", 17);
    },
    lieGroup(S, H) {
      const angle = S.p + S.t * .5;
      let axis = [.45, .8, .35];
      const al = Math.hypot(...axis); axis = axis.map(x => x / al);
      const rot = v => {
        const c = Math.cos(angle), s = Math.sin(angle);
        const dot = axis[0] * v[0] + axis[1] * v[1] + axis[2] * v[2];
        const cross = [axis[1] * v[2] - axis[2] * v[1],
                       axis[2] * v[0] - axis[0] * v[2],
                       axis[0] * v[1] - axis[1] * v[0]];
        return v.map((x, i) => x * c + cross[i] * s + axis[i] * dot * (1 - c));
      };
      const scale = Math.min(S.w, S.h) * .32;
      const basis = [[1.35, 0, 0], [0, 1.35, 0], [0, 0, 1.35]];
      const cols = ["#f87171", "#4ade80", "#60a5fa"];
      basis.forEach((b, i) => {
        H.line3([0, 0, 0], b, scale, cols[i], 1.6, .35);
        H.line3([0, 0, 0], rot(b), scale, cols[i], 3.6, .98);
      });
      const cube = [];
      for (let i = 0; i < 8; i++)
        cube.push(rot([0, 1, 2].map(d => ((i >> d) & 1 ? .62 : -.62))));
      for (let i = 0; i < 8; i++) for (let d = 0; d < 3; d++) {
        const j = i ^ (1 << d);
        if (j > i) H.line3(cube[i], cube[j], scale, "rgba(230,236,255,.75)", 1.8, .8);
      }
      H.line3(axis.map(x => x * -1.6), axis.map(x => x * 1.6), scale, "#fbbf24", 2.6, .9);
      H.label(`李群 SO(3):旋转 R(t)=e^(tA),A 为反对称矩阵;金色轴是生成元的方向`,
        26, S.h - 26, "#fde68a", 16);
    },
    standingWave(S, H) {
      const k = S.p, W = 220, Hh = 165;
      const sinX = [], cosY = [], sinD = [];
      for (let i = 0; i < W; i++) sinX.push(Math.sin(k * (i / W - .5) * 6.4));
      for (let j = 0; j < Hh; j++) cosY.push(Math.cos(k * (.5 - j / Hh) * 4.8 * .8));
      for (let i = 0; i < W + Hh; i++)
        sinD.push(Math.sin(k * .7 * ((i / W - .5) * 6.4 + (.5 - 0) * 4.8 - i * 4.8 / Hh)));
      const c1 = Math.cos(S.t * 2.6), c2v = Math.cos(S.t * 2.6 + 1.2);
      H.pixels(W, Hh, (u, v) => {
        const i = Math.min(W - 1, Math.floor(u * W));
        const j = Math.min(Hh - 1, Math.floor(v * Hh));
        const val = sinX[i] * cosY[j] * c1 + .55 * sinD[i + j] * c2v;
        return H.hsv(val > 0 ? 205 : 18, .82, clamp(Math.abs(val) * .95, .04, .95));
      }, "sw" + k.toFixed(2) + "," + (S.t % TAU).toFixed(1));
      H.label(`驻波干涉 u=2A·sin(kx)cos(ωt),k=${k.toFixed(1)}:波节不动,波腹往复振荡`,
        26, S.h - 24, "#bae6fd", 16);
    },
    schrodinger(S, H) {
      const N = 512;
      const st = H.once("sch" + S.p.toFixed(1), st => {
        st.re = new Float64Array(N); st.im = new Float64Array(N);
        const x0 = -7, dx = 22 / N;
        for (let i = 0; i < N; i++) {
          const x = x0 + i * dx;
          const env = Math.exp(-((x + 4.2) ** 2) / 1.4);
          st.re[i] = env * Math.cos(S.p * x);
          st.im[i] = env * Math.sin(S.p * x);
        }
        st.dx = dx; st.x0 = x0;
      });
      const fft = (re, im, invert) => {
        const n = re.length;
        for (let i = 1, j = 0; i < n; i++) {
          let bit = n >> 1;
          for (; j & bit; bit >>= 1) j ^= bit;
          j ^= bit;
          if (i < j) {
            [re[i], re[j]] = [re[j], re[i]];
            [im[i], im[j]] = [im[j], im[i]];
          }
        }
        for (let len = 2; len <= n; len <<= 1) {
          const ang = (invert ? 1 : -1) * TAU / len;
          const wr = Math.cos(ang), wi = Math.sin(ang);
          for (let i = 0; i < n; i += len) {
            let cwr = 1, cwi = 0;
            for (let j = 0; j < len / 2; j++) {
              const ur = re[i + j], ui = im[i + j];
              const vr = re[i + j + len / 2] * cwr - im[i + j + len / 2] * cwi;
              const vi = re[i + j + len / 2] * cwi + im[i + j + len / 2] * cwr;
              re[i + j] = ur + vr; im[i + j] = ui + vi;
              re[i + j + len / 2] = ur - vr; im[i + j + len / 2] = ui - vi;
              const nwr = cwr * wr - cwi * wi;
              cwi = cwr * wi + cwi * wr; cwr = nwr;
            }
          }
        }
        if (invert) for (let i = 0; i < n; i++) { re[i] /= n; im[i] /= n; }
      };
      if (S.playing) for (let step = 0; step < 3; step++) {
        const dt = .012, dx = st.dx;
        const pot = i => {
          const x = st.x0 + i * dx;
          return (x > .4 && x < 1.5) ? 2.6 : 0;
        };
        for (let i = 0; i < N; i++) {
          const ph = -pot(i) * dt / 2, c = Math.cos(ph), s = Math.sin(ph);
          const r = st.re[i] * c - st.im[i] * s;
          st.im[i] = st.re[i] * s + st.im[i] * c; st.re[i] = r;
        }
        fft(st.re, st.im, false);
        for (let i = 0; i < N; i++) {
          const kk = (i <= N / 2 ? i : i - N) * TAU / (N * dx);
          const ph = -kk * kk * dt / 2, c = Math.cos(ph), s = Math.sin(ph);
          const r = st.re[i] * c - st.im[i] * s;
          st.im[i] = st.re[i] * s + st.im[i] * c; st.re[i] = r;
        }
        fft(st.re, st.im, true);
        for (let i = 0; i < N; i++) {
          const ph = -pot(i) * dt / 2, c = Math.cos(ph), s = Math.sin(ph);
          const r = st.re[i] * c - st.im[i] * s;
          st.im[i] = st.re[i] * s + st.im[i] * c; st.re[i] = r;
        }
      }
      const map = H.axes2(-7, 15, -1.25, 1.25);
      const bx0 = map(.4, 0)[0], bx1 = map(1.5, 0)[0], by = map(0, 1.05)[1];
      H.rect(bx0, by, bx1 - bx0, map(0, 0)[1] - by, "rgba(251,113,133,.30)");
      H.label("势垒", (bx0 + bx1) / 2, by - 10, "#fda4af", 15, "center");
      const g = c2();
      g.save(); g.strokeStyle = "#fbbf24"; g.lineWidth = 3; g.beginPath();
      for (let i = 0; i < N; i += 2) {
        const x = st.x0 + i * st.dx;
        const prob = st.re[i] ** 2 + st.im[i] ** 2;
        const [px, py] = map(x, prob * .95);
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      }
      g.stroke();
      g.strokeStyle = "rgba(125,211,252,.8)"; g.lineWidth = 1.8; g.beginPath();
      for (let i = 0; i < N; i += 2) {
        const x = st.x0 + i * st.dx;
        const [px, py] = map(x, st.re[i] * .8);
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      }
      g.stroke(); g.restore();
      H.label(`薛定谔方程分步傅里叶模拟:金=|Ψ|²,蓝=Re Ψ;波包撞上势垒,部分反射、部分隧穿`,
        26, S.h - 24, "#fde68a", 15.5);
    },
    hydrogen(S, H) {
      const idx = clamp(Math.round(S.p), 0, 2);
      const names = ["1s 轨道", "2p_z 轨道", "3d_z² 轨道"];
      const st = H.once("hyd" + idx, st => {
        const rnd = mulberry(17 + idx);
        st.pts = []; st.signs = [];
        let guard = 0;
        while (st.pts.length < 2600 && guard++ < 300000) {
          const r = -Math.log(1 - rnd() * .999) * (idx === 0 ? .55 : 1.05);
          const u = rnd() * 2 - 1, th = rnd() * TAU;
          const s = Math.sqrt(1 - u * u);
          const p = [r * s * Math.cos(th), r * u, r * s * Math.sin(th)];
          let density, sign = 1;
          if (idx === 0) density = Math.exp(-2 * r / .8);
          else if (idx === 1) { density = u * u * Math.exp(-r / .9); sign = Math.sign(u); }
          else { const a = 3 * u * u - 1; density = a * a * Math.exp(-r / 1.1); sign = Math.sign(a); }
          if (rnd() < density * 1.6) { st.pts.push(p.map(x => x * .62)); st.signs.push(sign); }
        }
      });
      H.dots3(st.pts, Math.min(S.w, S.h) * .30,
        i => st.signs[i] > 0 ? "rgba(125,211,252,.75)" : "rgba(251,191,36,.75)", 2.1);
      H.axes3(Math.min(S.w, S.h) * .30, 1.5);
      H.label(`氢原子${names[idx]}:点密度 ∝ |Ψ|²,颜色表示波函数符号;电子没有轨道,只有概率云`,
        26, S.h - 26, "#bae6fd", 16);
    },
    sphericalHarmonics(S, H) {
      const l = Math.round(S.p), m = Math.max(0, Math.floor(l / 2));
      const legendre = (l, m, x) => {
        let pmm = 1;
        if (m > 0) {
          const somx2 = Math.sqrt(Math.max(0, (1 - x) * (1 + x)));
          let fact = 1;
          for (let i = 1; i <= m; i++) { pmm *= -fact * somx2; fact += 2; }
        }
        if (l === m) return pmm;
        let pmmp1 = x * (2 * m + 1) * pmm;
        if (l === m + 1) return pmmp1;
        let pll = 0;
        for (let ll = m + 2; ll <= l; ll++) {
          pll = (x * (2 * ll - 1) * pmmp1 - (ll + m - 1) * pmm) / (ll - m);
          pmm = pmmp1; pmmp1 = pll;
        }
        return pll;
      };
      H.surface((u, v) => {
        const Y = legendre(l, m, Math.cos(v)) * Math.cos(m * u);
        const r = .38 + Math.abs(Y) * .85;
        return [r * Math.sin(v) * Math.cos(u), r * Math.cos(v),
                r * Math.sin(v) * Math.sin(u), Y > 0 ? 205 : 28];
      }, 84, 52, Math.min(S.w, S.h) * .36, { sat: 80 });
      H.label(`球谐函数 Y_${l}^${m}:半径∝|Y|,蓝/橙为正负号;它是球面上拉普拉斯方程的本征函数`,
        26, S.h - 26, "#dbe2ff", 16);
    },
    heat(S, H) {
      const W = 110, Hh = 82;
      const st = H.once("heat", st => {
        st.grid = new Float32Array(W * Hh);
        const hot = (cx, cy, amp, sig) => {
          for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) {
            const d2 = (x - cx) ** 2 + (y - cy) ** 2;
            st.grid[y * W + x] += amp * Math.exp(-d2 / sig);
          }
        };
        hot(32, 40, 1.4, 90); hot(78, 30, 1.1, 60); hot(66, 58, -.8, 70);
        st.off = document.createElement("canvas");
        st.off.width = W; st.off.height = Hh;
      });
      if (S.playing) {
        const alpha = clamp(S.p, .02, .24);
        for (let step = 0; step < 3; step++) {
          const src = st.grid, dst = new Float32Array(W * Hh);
          for (let y = 1; y < Hh - 1; y++) for (let x = 1; x < W - 1; x++) {
            const i = y * W + x;
            dst[i] = src[i] + alpha * (src[i - 1] + src[i + 1] + src[i - W] + src[i + W] - 4 * src[i]);
          }
          st.grid = dst;
        }
      }
      const g = st.off.getContext("2d");
      const img = g.createImageData(W, Hh);
      for (let i = 0; i < W * Hh; i++) {
        const v = clamp(st.grid[i], -1, 1.4);
        const c = H.hsv(v > 0 ? 18 - v * 14 : 215, .85, clamp(Math.abs(v), .05, .95));
        img.data[i * 4] = c[0]; img.data[i * 4 + 1] = c[1];
        img.data[i * 4 + 2] = c[2]; img.data[i * 4 + 3] = 255;
      }
      g.putImageData(img, 0, 0);
      const dw = Math.min(S.w - 90, (S.h - 105) * W / Hh), dh = dw * Hh / W;
      c2().drawImage(st.off, (S.w - dw) / 2, 38, dw, dh);
      H.label("热传导方程 ∂ₜu=κΔu:热量从高温流向低温,尖峰被抹平且永不自发变尖(时间之箭)",
        26, S.h - 24, "#fed7aa", 15.5);
    },
    waveEq(S, H) {
      const W = 120, Hh = 88;
      const st = H.once("wave", st => {
        st.u = new Float32Array(W * Hh);
        st.prev = new Float32Array(W * Hh);
        st.off = document.createElement("canvas");
        st.off.width = W; st.off.height = Hh;
      });
      if (S.playing) {
        const c = clamp(S.p, .1, .48);
        for (let step = 0; step < 2; step++) {
          const src = st.u, prev = st.prev, dst = new Float32Array(W * Hh);
          const sx = W / 2 + Math.sin(S.t * 1.3) * 18, sy = Hh / 2;
          for (let y = 1; y < Hh - 1; y++) for (let x = 1; x < W - 1; x++) {
            const i = y * W + x;
            dst[i] = 2 * src[i] - prev[i]
              + c * c * (src[i - 1] + src[i + 1] + src[i - W] + src[i + W] - 4 * src[i]);
            dst[i] *= .9992;
          }
          const si = Math.floor(sy) * W + Math.floor(sx);
          dst[si] += Math.sin(S.t * 9) * .9;
          st.prev = src; st.u = dst;
        }
      }
      const g = st.off.getContext("2d");
      const img = g.createImageData(W, Hh);
      for (let i = 0; i < W * Hh; i++) {
        const v = clamp(st.u[i] * 1.6, -1, 1);
        const c = H.hsv(v > 0 ? 200 : 275, .82, clamp(Math.abs(v), .04, .95));
        img.data[i * 4] = c[0]; img.data[i * 4 + 1] = c[1];
        img.data[i * 4 + 2] = c[2]; img.data[i * 4 + 3] = 255;
      }
      g.putImageData(img, 0, 0);
      const dw = Math.min(S.w - 90, (S.h - 105) * W / Hh), dh = dw * Hh / W;
      c2().drawImage(st.off, (S.w - dw) / 2, 38, dw, dh);
      H.label("波动方程 ∂ₜₜu=c²Δu:移动波源激起的涟漪在边界反射、干涉",
        26, S.h - 24, "#bae6fd", 16);
    },
    maxwell(S, H) {
      const lambda = S.p, scale = Math.min(S.w, S.h) * .30;
      H.line3([-2.1, 0, 0], [2.1, 0, 0], scale, "rgba(230,236,255,.55)", 2);
      const ePts = [], bPts = [];
      for (let i = 0; i <= 160; i++) {
        const x = lerp(-2.1, 2.1, i / 160);
        const ph = TAU * x / lambda - S.t * 3.2;
        ePts.push([x, Math.sin(ph) * .85, 0]);
        bPts.push([x, 0, Math.sin(ph) * .85]);
      }
      H.glowPoly3(ePts, scale, "#38bdf8", 3);
      H.glowPoly3(bPts, scale, "#fb7185", 3);
      for (let i = 0; i <= 16; i++) {
        const x = lerp(-2.1, 2.1, i / 16);
        const ph = TAU * x / lambda - S.t * 3.2, a = Math.sin(ph) * .85;
        H.line3([x, 0, 0], [x, a, 0], scale, "rgba(56,189,248,.75)", 2);
        H.line3([x, 0, 0], [x, 0, a], scale, "rgba(251,113,133,.75)", 2);
      }
      H.label("电磁波:电场 E(蓝)与磁场 B(红)互相垂直、彼此感生,以光速 c 传播",
        26, S.h - 26, "#dbe2ff", 16);
    },
    blackHole(S, H) {
      const incl = S.p;
      const cx = S.w / 2, cy = S.h / 2, R = Math.min(S.h * .30, S.w * .24);
      const g = c2();
      for (let ring = 0; ring < 26; ring++) {
        const rr = R * (1.18 + ring * .085);
        const segs = 90;
        for (let i = 0; i < segs; i++) {
          const a0 = i / segs * TAU + S.t * (1.5 / (1 + ring * .22));
          const x = cx + Math.cos(a0) * rr * 1.55;
          const y = cy + Math.sin(a0) * rr * incl;
          const dop = .45 + .75 * (.5 - .5 * Math.cos(a0));
          g.save();
          g.fillStyle = hsl(24 + ring * 5.5, 92, 34 + dop * 34, .75);
          g.beginPath();
          g.arc(x, y, Math.max(1.1, 3.4 - ring * .08), 0, TAU);
          g.fill(); g.restore();
        }
      }
      g.save();
      const grad = g.createRadialGradient(cx, cy, R * .7, cx, cy, R * 1.45);
      grad.addColorStop(0, "rgba(0,0,0,1)");
      grad.addColorStop(.72, "rgba(0,0,0,.96)");
      grad.addColorStop(.86, "rgba(255,180,84,.55)");
      grad.addColorStop(1, "rgba(255,120,40,0)");
      g.fillStyle = grad;
      g.beginPath(); g.arc(cx, cy, R * 1.45, 0, TAU); g.fill();
      g.strokeStyle = "rgba(255,240,214,.95)"; g.lineWidth = 3;
      g.shadowColor = "rgba(255,190,90,.95)"; g.shadowBlur = 18;
      g.beginPath(); g.arc(cx, cy, R * 1.04, 0, TAU); g.stroke();
      g.strokeStyle = "rgba(125,211,252,.5)"; g.lineWidth = 5;
      g.beginPath(); g.moveTo(cx, cy - R * .8); g.lineTo(cx - R * .12, cy - R * 2.5);
      g.moveTo(cx, cy + R * .8); g.lineTo(cx + R * .12, cy + R * 2.5); g.stroke();
      g.restore();
      H.label("黑洞时空几何:事件视界半径 r_s=2GM/c²,光子环贴着影子,吸积盘左侧因多普勒增亮",
        26, S.h - 26, "#fde68a", 16);
    },
    lensing(S, H) {
      const beta = S.p;
      const cx = S.w / 2, cy = S.h / 2, R = Math.min(S.h * .34, 250);
      const g = c2();
      const rnd = mulberry(3);
      for (let i = 0; i < 240; i++) {
        const x = rnd() * S.w, y = rnd() * S.h;
        const dx = (x - cx) / R, dy = (y - cy) / R;
        const r2 = dx * dx + dy * dy;
        const f = r2 > .02 ? 1 + .30 / (r2 + .25) : 1;
        H.dot2(cx + dx * R * f, cy + dy * R * f, 1.4, "rgba(207,228,255,.65)", false);
      }
      g.save();
      g.strokeStyle = "rgba(251,191,36,.85)"; g.lineWidth = 2.6;
      g.setLineDash([7, 7]);
      g.beginPath(); g.arc(cx, cy, R * .62, 0, TAU); g.stroke();
      g.setLineDash([]);
      const grad = g.createRadialGradient(cx, cy, 4, cx, cy, R * .34);
      grad.addColorStop(0, "rgba(255,243,214,.98)");
      grad.addColorStop(.55, "rgba(251,191,36,.55)");
      grad.addColorStop(1, "rgba(251,191,36,0)");
      g.fillStyle = grad;
      g.beginPath(); g.arc(cx, cy, R * .34, 0, TAU); g.fill();
      g.restore();
      const thetaE = .62;
      const disc = Math.sqrt(beta * beta + 4 * thetaE * thetaE);
      const t1 = (beta + disc) / 2, t2 = (beta - disc) / 2;
      H.dot2(cx + t1 * R, cy, 9, "#7dd3fc");
      H.dot2(cx + t2 * R, cy, 7, "#fb7185");
      H.label("像 1", cx + t1 * R + 14, cy - 10, "#bae6fd", 15);
      H.label("像 2", cx + t2 * R - 44, cy - 10, "#fda4af", 15);
      H.label(`引力透镜:源偏移 β=${beta.toFixed(2)},虚线为爱因斯坦环;β→0 时两像连成完整光环`,
        26, S.h - 26, "#fde68a", 16);
    },
    geodesics(S, H) {
      const scale = Math.min(S.w, S.h) * .34;
      H.surface((u, v) => [1.2 * Math.sin(v) * Math.cos(u), 1.2 * Math.cos(v),
                            1.2 * Math.sin(v) * Math.sin(u), 220],
        56, 34, scale, { sat: 50, alpha: .38 });
      const start = [0, 1.2, 0];
      const count = 9;
      for (let k = 0; k < count; k++) {
        const dirAngle = k / count * TAU;
        const dir = [Math.cos(dirAngle), 0, Math.sin(dirAngle)];
        const pts = [];
        const spread = S.p;
        for (let i = 0; i <= 110; i++) {
          const s = i / 110 * Math.PI * (1 + spread * .12);
          pts.push([0, 1, 2].map(m =>
            (Math.cos(s) * [0, 1, 0][m] + Math.sin(s) * dir[m]) * 1.23));
        }
        H.poly3(pts, scale, hsl(190 + k * 360 / count, 86, 64), 2.2, false, .9);
      }
      H.dots3([start], scale, "#ffffff", 6);
      H.dots3([[0, -1.23, 0]], scale, "#fbbf24", 6);
      H.label("测地线:弯曲空间中的「直线」。从北极出发的测地线全部在南极重新汇聚",
        26, S.h - 26, "#dbe2ff", 16);
    },
    brownian(S, H) {
      const count = Math.round(S.p);
      const st = H.once("brown" + count, st => {
        st.walkers = Array.from({ length: count }, () => [[0, 0]]);
        st.msd = [];
      });
      if (S.playing) {
        for (const w of st.walkers) {
          const lastP = w[w.length - 1];
          const a = Math.random() * TAU;
          w.push([lastP[0] + Math.cos(a) * .055, lastP[1] + Math.sin(a) * .055]);
          if (w.length > 700) w.shift();
        }
        const msd = st.walkers.reduce((s, w) => {
          const p = w[w.length - 1]; return s + p[0] ** 2 + p[1] ** 2;
        }, 0) / count;
        st.msd.push(msd);
        if (st.msd.length > 700) st.msd.shift();
      }
      const R = Math.min(S.h * .40, S.w * .30), cx = S.w * .40, cy = S.h / 2;
      const g = c2();
      st.walkers.forEach((w, i) => {
        g.save(); g.strokeStyle = hsl(i * 360 / count, 82, 64, .55);
        g.lineWidth = 1.5; g.beginPath();
        w.forEach((p, k) => {
          const px = cx + p[0] * R, py = cy - p[1] * R;
          k ? g.lineTo(px, py) : g.moveTo(px, py);
        });
        g.stroke(); g.restore();
      });
      H.dot2(cx, cy, 5, "#ffffff");
      const gx = S.w * .68, gy = S.h * .30, gw = S.w * .26, gh = S.h * .42;
      H.rect(gx, gy, gw, gh, "rgba(10,14,30,.72)");
      g.save(); g.strokeStyle = "#fbbf24"; g.lineWidth = 2.6; g.beginPath();
      st.msd.forEach((v, i) => {
        const px = gx + i / 700 * gw;
        const py = gy + gh - clamp(v / 2.4, 0, 1) * gh;
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      });
      g.stroke(); g.restore();
      H.label("均方位移 E‖B_t‖²", gx + 10, gy + 24, "#fde68a", 15);
      H.label("布朗运动:单条路径不可预测,但均方位移随时间线性增长",
        26, S.h - 26, "#dbe2ff", 16);
    },
    monteCarlo(S, H) {
      const st = H.once("mc", st => { st.pts = []; st.inside = 0; });
      if (S.playing) {
        const batch = Math.round(S.p);
        for (let i = 0; i < batch; i++) {
          const x = Math.random() * 2 - 1, y = Math.random() * 2 - 1;
          const inside = x * x + y * y <= 1;
          if (inside) st.inside++;
          st.pts.push([x, y, inside]);
          if (st.pts.length > 4500) st.pts.shift();
        }
      }
      const R = Math.min(S.h * .40, S.w * .30), cx = S.w * .38, cy = S.h / 2;
      const g = c2();
      g.save(); g.strokeStyle = "rgba(230,236,255,.6)"; g.lineWidth = 2;
      g.strokeRect(cx - R, cy - R, R * 2, R * 2);
      g.strokeStyle = "#fbbf24";
      g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.stroke(); g.restore();
      for (const [x, y, inside] of st.pts)
        H.rect(cx + x * R - 1.4, cy - y * R - 1.4, 2.8, 2.8,
          inside ? "rgba(56,189,248,.75)" : "rgba(251,113,133,.55)");
      const total = st.pts.length;
      const est = total ? 4 * st.pts.filter(p => p[2]).length / total : 0;
      H.label(`π ≈ ${est.toFixed(5)}`, S.w * .68, S.h * .42, "#fde68a", 34);
      H.label(`样本 ${total} 个,真值 π=3.14159…`, S.w * .68, S.h * .42 + 38, "#a7aecb", 16);
      H.label("蒙特卡洛方法:随机撒点,用圆内比例估计 π——用随机性换取确定性",
        26, S.h - 26, "#bae6fd", 16);
    },
    cellularAutomaton(S, H) {
      const rules = [30, 90, 110, 150, 54, 106];
      const rule = rules[clamp(Math.round(S.p), 0, rules.length - 1)];
      const W = 171, rows = 118;
      const st = H.once("ca" + rule, st => {
        let row = new Uint8Array(W); row[Math.floor(W / 2)] = 1;
        st.grid = [row];
        for (let r = 1; r < rows; r++) {
          const next = new Uint8Array(W);
          for (let i = 0; i < W; i++) {
            const code = row[(i - 1 + W) % W] * 4 + row[i] * 2 + row[(i + 1) % W];
            next[i] = (rule >> code) & 1;
          }
          st.grid.push(next); row = next;
        }
      });
      const cell = Math.min((S.w - 80) / W, (S.h - 105) / rows);
      const ox = (S.w - cell * W) / 2, oy = 36;
      const reveal = Math.floor((S.t * 26) % (rows + 24));
      st.grid.forEach((row, r) => {
        if (r > reveal) return;
        row.forEach((v, i) => {
          if (v) H.rect(ox + i * cell, oy + r * cell, cell - .4, cell - .4,
            hsl(200 + r * 1.1, 86, 62));
        });
      });
      H.label(`元胞自动机规则 ${rule}:每格只看左右邻居,却涌现出复杂图案(规则 110 已证图灵完备)`,
        26, S.h - 24, "#bae6fd", 15.5);
    },
    gameOfLife(S, H) {
      const W = 104, Hh = 72;
      const st = H.once("life" + S.p.toFixed(2), st => {
        const rnd = mulberry(64);
        st.grid = new Uint8Array(W * Hh);
        for (let i = 0; i < W * Hh; i++) st.grid[i] = rnd() < S.p ? 1 : 0;
        const glider = [[1, 0], [2, 1], [0, 2], [1, 2], [2, 2]];
        glider.forEach(([x, y]) => { st.grid[(8 + y) * W + 8 + x] = 1; });
        st.gen = 0;
      });
      if (S.playing && S.frame % 4 === 0) {
        const src = st.grid, dst = new Uint8Array(W * Hh);
        for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) {
          let n = 0;
          for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
            if (!dx && !dy) continue;
            n += src[((y + dy + Hh) % Hh) * W + ((x + dx + W) % W)];
          }
          const alive = src[y * W + x];
          dst[y * W + x] = (alive && (n === 2 || n === 3)) || (!alive && n === 3) ? 1 : 0;
        }
        st.grid = dst; st.gen++;
      }
      const cell = Math.min((S.w - 80) / W, (S.h - 105) / Hh);
      const ox = (S.w - cell * W) / 2, oy = 36;
      let pop = 0;
      for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++)
        if (st.grid[y * W + x]) {
          pop++;
          H.rect(ox + x * cell, oy + y * cell, cell - .6, cell - .6,
            hsl(140 + ((x + y) % 60), 82, 60));
        }
      H.label(`康威生命游戏 B3/S23:第 ${st.gen} 代,存活 ${pop} 个细胞;三条规则涌现滑翔机与繁殖器`,
        26, S.h - 24, "#bbf7d0", 15.5);
    },
    svd(S, H) {
      const shear = S.p;
      const A = [[1.25, shear], [.35, .8]];
      const apply = p => [A[0][0] * p[0] + A[0][1] * p[1], A[1][0] * p[0] + A[1][1] * p[1]];
      const map = H.axes2(-2.9, 2.9, -2.2, 2.2);
      const g = c2();
      for (let k = -3; k <= 3; k++) {
        const ptsH = [], ptsV = [];
        for (let i = 0; i <= 40; i++) {
          const s = lerp(-2.4, 2.4, i / 40);
          ptsH.push(apply([s, k * .6])); ptsV.push(apply([k * .6, s]));
        }
        drawPts(map, ptsH, "rgba(125,211,252,.45)", 1.5);
        drawPts(map, ptsV, "rgba(251,191,36,.45)", 1.5);
      }
      const circ = [], ell = [];
      for (let i = 0; i <= 130; i++) {
        const a = i / 130 * TAU;
        circ.push([Math.cos(a), Math.sin(a)]);
        ell.push(apply([Math.cos(a), Math.sin(a)]));
      }
      drawPts(map, circ, "rgba(230,236,255,.65)", 2);
      drawPts(map, ell, "#fb7185", 3.2);
      /* 2×2 SVD:对 AᵀA 做特征分解 */
      const m00 = A[0][0] ** 2 + A[1][0] ** 2;
      const m01 = A[0][0] * A[0][1] + A[1][0] * A[1][1];
      const m11 = A[0][1] ** 2 + A[1][1] ** 2;
      const tr = m00 + m11, det = m00 * m11 - m01 * m01;
      const disc = Math.sqrt(Math.max(0, tr * tr / 4 - det));
      const l1 = tr / 2 + disc, l2 = Math.max(0, tr / 2 - disc);
      const s1 = Math.sqrt(l1), s2 = Math.sqrt(l2);
      let v1 = Math.abs(m01) > 1e-9 ? [m01, l1 - m00] : [1, 0];
      const vl = Math.hypot(...v1); v1 = v1.map(x => x / vl);
      const v2 = [-v1[1], v1[0]];
      const u1 = apply(v1), u2 = apply(v2);
      const arrow = (p, color) => {
        const [x0, y0] = map(0, 0), [x1, y1] = map(p[0], p[1]);
        H.arrow2(x0, y0, x1 - x0, y1 - y0, color, 3.4);
      };
      arrow(v1, "#4ade80"); arrow(v2, "#4ade80");
      arrow(u1, "#fbbf24"); arrow(u2, "#fbbf24");
      H.label(`奇异值分解 A=UΣVᵀ:单位圆(白)被映成椭圆(红),半轴长 σ₁=${s1.toFixed(2)}, σ₂=${s2.toFixed(2)}`,
        26, S.h - 26, "#fde68a", 16);
    },
    pca(S, H) {
      const st = H.once("pca", st => {
        const rnd = mulberry(8);
        const gauss = () => (rnd() + rnd() + rnd() - 1.5) * 1.15;
        st.pts = Array.from({ length: 520 }, () => {
          const a = gauss() * 1.5, b = gauss() * .48, c = gauss() * .22;
          return [a * .82 - b * .4, a * .38 + b * .85, a * .3 + c];
        });
      });
      const m = S.p;
      const scale = Math.min(S.w, S.h) * .30;
      const pts = st.pts.map(p => {
        const flat = [p[0] * .82 + p[1] * .38 + p[2] * .3,
                      -p[0] * .4 + p[1] * .85, 0];
        return p.map((x, i) => lerp(x, flat[i] * .92, m));
      });
      H.dots3(pts, scale, i => hsl(200 + (i % 70), 84, 64, .8), 2.4);
      H.line3([-1.9, -.88, -.7], [1.9, .88, .7], scale, "#fbbf24", 3, .9);
      H.label(`主成分分析:高维数据沿方差最大的方向投影降维;拖动滑杆把三维点云压到主成分平面`,
        26, S.h - 26, "#fde68a", 15.5);
    },
    series(S, H) {
      const r = S.p;
      const map = H.axes2(0, 26, 0, Math.max(2.2, 1 / (1 - r) * 1.12));
      let sum = 0, term = 1;
      const g = c2();
      for (let n = 0; n < 25; n++) {
        sum += term;
        const [x, y] = map(n + 1, sum);
        const [, y0] = map(n + 1, 0);
        const bw = (S.w - 110) / 26 * .6;
        g.save(); g.fillStyle = hsl(200 + n * 6, 84, 56, .9);
        g.fillRect(x - bw / 2, y, bw, y0 - y); g.restore();
        term *= r;
      }
      const limit = 1 / (1 - r);
      const [, ly] = map(0, limit);
      H.line2(54, ly, S.w - 40, ly, "#fbbf24", 2.6);
      H.label(`极限 1/(1−r) = ${limit.toFixed(3)}`, S.w - 300, ly - 12, "#fde68a", 17);
      H.label(`几何级数 Σrⁿ(r=${r.toFixed(2)}):无穷多项相加,和却有限;芝诺悖论的数学回答`,
        26, 38, "#bae6fd", 16.5);
    },
    fourierTransform(S, H) {
      const f0 = S.p, N = 256;
      const sig = [];
      for (let i = 0; i < N; i++) {
        const t = i / N * 2;
        sig.push(Math.sin(TAU * f0 * t) + .55 * Math.sin(TAU * 7.3 * t + 1.1)
          + .3 * Math.sin(TAU * 13.7 * t));
      }
      const mapTop = (x, y) => [70 + x / 2 * (S.w - 140), S.h * .30 - y * S.h * .11];
      const g = c2();
      g.save(); g.strokeStyle = "#7dd3fc"; g.lineWidth = 2.6; g.beginPath();
      sig.forEach((v, i) => {
        const [px, py] = mapTop(i / N * 2, v);
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      });
      g.stroke(); g.restore();
      H.label("时域信号 f(t)", 70, S.h * .30 - S.h * .17, "#bae6fd", 16);
      const mags = [];
      for (let k = 0; k < 48; k++) {
        let re = 0, im = 0;
        for (let i = 0; i < N; i++) {
          const a = -TAU * k * i / N;
          re += sig[i] * Math.cos(a); im += sig[i] * Math.sin(a);
        }
        mags.push(Math.hypot(re, im) / N * 2);
      }
      const baseY = S.h - 74, bw = (S.w - 140) / 48;
      mags.forEach((m, k) => {
        const h = m * S.h * .34;
        H.rect(70 + k * bw + 2, baseY - h, bw - 4, h, hsl(32 + k * 4, 88, 58));
        if (k % 4 === 0) H.label(String(k), 70 + k * bw + bw / 2, baseY + 22,
          "#a7aecb", 12, "center");
      });
      H.label("频域 |f̂(ξ)|:三个频率成分被干净地分离出来", 70, baseY - S.h * .38, "#fde68a", 16);
    },
    infinity(S, H) {
      const rows = Math.round(S.p);
      const rnd = mulberry(4);
      const cell = Math.min(34, (S.w * .52) / (rows + 2));
      const ox = 64, oy = 66;
      for (let r = 0; r < rows; r++) {
        H.label(`r${r + 1}`, ox - 8, oy + r * cell + cell * .72, "#a7aecb", 14, "right");
        for (let cix = 0; cix < rows; cix++) {
          const bit = rnd() < .5 ? 0 : 1;
          const diag = r === cix;
          H.rect(ox + cix * cell, oy + r * cell, cell - 3, cell - 3,
            diag ? "rgba(251,191,36,.9)" : "rgba(56,89,199,.55)");
          H.label(String(bit), ox + cix * cell + cell / 2, oy + r * cell + cell * .72,
            diag ? "#1a1205" : "#dbe2ff", Math.min(17, cell * .55), "center");
          if (diag) {
            const fx = S.w * .66 + r * cell;
            H.rect(fx, oy + 10, cell - 3, cell - 3, "rgba(251,113,133,.9)");
            H.label(String(1 - bit), fx + cell / 2, oy + 10 + cell * .72,
              "#2a0a12", Math.min(17, cell * .55), "center");
          }
        }
      }
      H.label("对角线逐位取反得到的新数(红),不在任何一行中", S.w * .66, oy - 14, "#fda4af", 16);
      const hy = S.h - 120;
      for (let i = 0; i < 14; i++) {
        const shift = (S.t * .8) % 1;
        const x = 80 + (i + shift * .9) * 62;
        H.rect(x, hy, 52, 44, "rgba(30,41,82,.9)");
        H.label(String(i + 1), x + 26, hy + 29, "#dbe2ff", 17, "center");
      }
      H.label("希尔伯特旅馆:无穷多间房住满了,新客人只需让每人搬到下一间",
        80, hy - 18, "#bae6fd", 16);
      H.label("康托尔对角线法:|ℕ| < |ℝ|,实数的无穷比自然数更大",
        26, 38, "#fde68a", 17);
    },
    finale(S, H) {
      const cx = S.w / 2, cy = S.h / 2;
      const g = c2();
      g.save(); g.strokeStyle = "#fbbf24"; g.lineWidth = 3;
      g.shadowColor = "rgba(251,191,36,.85)"; g.shadowBlur = 14;
      g.beginPath();
      for (let i = 0; i <= 700; i++) {
        const th = i / 700 * TAU * 4.2 + S.t * .18 * S.p;
        const r = Math.pow(1.618, th / (Math.PI / 2)) * 3.1;
        const px = cx + r * Math.cos(th), py = cy + r * Math.sin(th) * .86;
        if (px < -40 || px > S.w + 40 || py < -40 || py > S.h + 40) continue;
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      }
      g.stroke(); g.restore();
      const lit = Math.floor((S.t * 14 * S.p) % 110);
      for (let i = 0; i < 100; i++) {
        const a = i / 100 * TAU - Math.PI / 2;
        const R = Math.min(S.h * .44, S.w * .40);
        const x = cx + Math.cos(a) * R * 1.28, y = cy + Math.sin(a) * R;
        const on = i <= lit;
        H.dot2(x, y, on ? 4.6 : 2.4, on ? hsl(i * 3.6, 88, 66) : "rgba(148,163,184,.4)", on);
        if (i % 10 === 0) H.label("EP" + String(i + 1).padStart(3, "0"),
          cx + Math.cos(a) * R * 1.42, cy + Math.sin(a) * R * 1.1 + 4,
          "#a7aecb", 12, "center");
      }
      const shapes = ["高维", "分形", "混沌", "拓扑", "复变", "微积分", "曲面", "对称", "物理", "无限"];
      shapes.forEach((name, i) => {
        const a = i / 10 * TAU + S.t * .14 * S.p;
        const R = Math.min(S.h * .30, S.w * .27);
        const x = cx + Math.cos(a) * R * 1.3, y = cy + Math.sin(a) * R;
        H.dot2(x, y, 7, hsl(i * 36, 86, 64));
        H.label(name, x, y - 16, "#e6ecff", 15, "center");
      });
      H.label("数学宇宙 · 终章", cx, cy + 8, "#fff7e0", 34, "center");
      H.label("一百集 · 一百种数学之美", cx, cy + 44, "#fde68a", 17, "center");
    },
  });

  function drawPts(map, pts, color, width) {
    const g = c2();
    g.save(); g.strokeStyle = color; g.lineWidth = width; g.lineJoin = "round";
    g.beginPath();
    pts.forEach((p, i) => {
      const [px, py] = map(p[0], p[1]);
      i ? g.lineTo(px, py) : g.moveTo(px, py);
    });
    g.stroke(); g.restore();
  }
})();
