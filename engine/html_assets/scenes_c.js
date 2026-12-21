/* 场景分区 C:EP051–EP075 微积分与场论 / 数学曲面 / 几何入门 */
window.SCENES = window.SCENES || {};
(function () {
  const c2 = () => document.getElementById("stage").getContext("2d");
  function implicitSurface(S, H, f, freq, hue) {
    const ang = .5 + (S.rotY - .62) * 1.3;
    const cam = [Math.sin(ang) * 4.6, 1.5, Math.cos(ang) * 4.6];
    const fwd = norm3([-cam[0], -1.1, -cam[2]]);
    const right = norm3(cross3(fwd, [0, 1, 0]));
    const up = cross3(right, fwd);
    H.pixels(164, 123, (u, v) => {
      const dir = norm3([0, 1, 2].map(i =>
        fwd[i] * 1.6 + right[i] * (u - .5) * 1.55 + up[i] * (.5 - v) * 1.16));
      /* 与包围盒求交,盒外射线直接返回背景 */
      let t0 = 0, t1 = 1e9;
      for (let k = 0; k < 3; k++) {
        if (Math.abs(dir[k]) < 1e-9) {
          if (Math.abs(cam[k]) > 1.85) { t0 = 1; t1 = 0; break; }
          continue;
        }
        let ta = (-1.85 - cam[k]) / dir[k], tb = (1.85 - cam[k]) / dir[k];
        if (ta > tb) [ta, tb] = [tb, ta];
        t0 = Math.max(t0, ta); t1 = Math.min(t1, tb);
      }
      if (t0 > t1) return [5, 7, 18];
      let dist = t0, hit = -1;
      for (let i = 0; i < 56; i++) {
        const p = cam.map((c, k) => c + dir[k] * dist);
        const d = Math.abs(f(p[0] * freq, p[1] * freq, p[2] * freq)) / (freq * 2.4);
        if (d < .005) { hit = i; break; }
        dist += Math.max(d, .02);
        if (dist > t1) break;
      }
      if (hit < 0) return [5, 7, 18];
      const shade = clamp(1.12 - hit / 78, .2, 1);
      return H.hsv(hue + shade * 46, .72, shade);
    }, "imp" + hue + "," + freq.toFixed(2) + "," + Math.round((ang % TAU) * 5));
  }

  Object.assign(window.SCENES, {
    derivative(S, H) {
      const f = x => Math.sin(x) + .22 * x;
      const x0 = 1.1 + .8 * Math.sin(S.t * .4);
      const h = Math.pow(10, S.p);
      const map = H.axes2(-3.6, 3.6, -2.1, 2.1);
      H.plot(map, f, -3.6, 3.6, "#7dd3fc", 3);
      const slope = (f(x0 + h) - f(x0)) / h;
      H.plot(map, x => f(x0) + slope * (x - x0), x0 - 1.7, x0 + 1.7, "#fbbf24", 2.6, 60);
      const [ax, ay] = map(x0, f(x0)), [bx, by] = map(x0 + h, f(x0 + h));
      H.dot2(ax, ay, 6, "#ffffff"); H.dot2(bx, by, 6, "#fb7185");
      H.line2(ax, ay, bx, by, "#fb7185", 2.4);
      H.label(`h = ${h.toExponential(1)},割线斜率 ${slope.toFixed(4)} → f′(${x0.toFixed(2)}) = ${(Math.cos(x0) + .22).toFixed(4)}`,
        26, S.h - 26, "#fde68a", 17);
    },
    riemann(S, H) {
      const n = Math.round(S.p);
      const f = x => 1.15 + Math.sin(x * 1.7) * .75 + x * .16;
      const a = 0, b = 4.4;
      const map = H.axes2(-.3, 4.9, -.4, 3.1);
      const dx = (b - a) / n;
      let sum = 0;
      const g = c2();
      for (let i = 0; i < n; i++) {
        const x = a + i * dx, mid = x + dx / 2, y = f(mid);
        sum += y * dx;
        const [px, py] = map(x, y), [qx, qy] = map(x + dx, 0);
        g.save(); g.fillStyle = hsl(205 + i * 130 / n, 82, 52, .55);
        g.fillRect(px, py, qx - px - 1, qy - py); g.restore();
      }
      H.plot(map, f, a, b, "#fbbf24", 3.2);
      let exact = 0; const M = 4000;
      for (let i = 0; i < M; i++) exact += f(a + (i + .5) * (b - a) / M) * (b - a) / M;
      H.label(`${n} 个中点矩形:近似面积 ${sum.toFixed(4)},真值 ${exact.toFixed(4)},误差 ${Math.abs(sum - exact).toExponential(2)}`,
        26, S.h - 26, "#bae6fd", 16.5);
    },
    taylor(S, H) {
      const order = Math.round(S.p);
      const map = H.axes2(-3.4, 3.4, -2.4, 2.4);
      H.plot(map, Math.sin, -3.4, 3.4, "rgba(230,236,255,.75)", 2.6);
      const fact = [1];
      for (let i = 1; i <= 30; i++) fact.push(fact[i - 1] * i);
      H.plot(map, x => {
        let s = 0;
        for (let k = 0; k <= order; k++)
          s += Math.pow(-1, k) * Math.pow(x, 2 * k + 1) / fact[2 * k + 1];
        return clamp(s, -8, 8);
      }, -3.4, 3.4, "#fbbf24", 3.2, 520);
      H.label(`sin x 的 ${2 * order + 1} 次泰勒多项式(金)逼近 sin x(白):原点附近几乎重合,远处发散`,
        26, S.h - 26, "#fde68a", 16);
    },
    gradient(S, H) {
      const f = (x, y) => Math.sin(x) * Math.cos(y) + .35 * Math.cos(2 * x + y);
      const rect = H.pixels(300, 225, (u, v) => {
        const x = (u - .5) * 6.6, y = (.5 - v) * 4.95;
        const val = f(x, y);
        const band = .5 + .5 * Math.sin(val * 14);
        return H.hsv(215 + val * 55, .78, .18 + .5 * band * (.5 + .5 * Math.tanh(val)));
      }, "grad");
      const map = (x, y) => [rect[0] + (x / 6.6 + .5) * rect[2],
                              rect[1] + (.5 - y / 4.95) * rect[3]];
      const grad = (x, y) => [
        Math.cos(x) * Math.cos(y) - .7 * Math.sin(2 * x + y),
        -Math.sin(x) * Math.sin(y) - .35 * Math.sin(2 * x + y)];
      for (let i = -3; i <= 3; i++) for (let j = -2; j <= 2; j++) {
        const x = i * .95, y = j * .95, g = grad(x, y);
        const [px, py] = map(x, y);
        H.arrow2(px, py, g[0] * 26, -g[1] * 26, "rgba(255,243,214,.9)", 1.9);
      }
      let p = [2.6 * Math.cos(S.p), 1.9 * Math.sin(S.p)];
      const path = [p.slice()];
      for (let i = 0; i < 260; i++) {
        const g = grad(p[0], p[1]);
        p = [p[0] + g[0] * .035, p[1] + g[1] * .035];
        path.push(p.slice());
      }
      const g2 = c2(); g2.save(); g2.strokeStyle = "#fbbf24"; g2.lineWidth = 3;
      g2.beginPath();
      path.forEach((q, i) => { const [px, py] = map(q[0], q[1]);
        i ? g2.lineTo(px, py) : g2.moveTo(px, py); });
      g2.stroke(); g2.restore();
      const head = path[Math.floor((S.t * 60) % path.length)];
      const [hx, hy] = map(head[0], head[1]);
      H.dot2(hx, hy, 6.5, "#ffffff");
      H.label("箭头为梯度 ∇f(最陡上升方向,垂直于等高线);金线为梯度上升路径",
        26, S.h - 24, "#fde68a", 16);
    },
    divCurl(S, H) {
      const kind = clamp(Math.round(S.p), 0, 2);
      const names = ["源场 F=(x,y):散度=2,旋度=0",
                     "旋转场 F=(−y,x):散度=0,旋度=2",
                     "鞍点场 F=(x,−y):散度=0,旋度=0"];
      const field = p => kind === 0 ? [p[0], p[1]]
        : kind === 1 ? [-p[1], p[0]] : [p[0], -p[1]];
      const map = H.axes2(-2.6, 2.6, -2, 2);
      for (let i = -4; i <= 4; i++) for (let j = -3; j <= 3; j++) {
        const x = i * .58, y = j * .58, v = field([x, y]);
        const l = Math.hypot(...v) || 1;
        const [px, py] = map(x, y);
        H.arrow2(px, py, v[0] / l * 24, -v[1] / l * 24,
          hsl(200 + l * 40, 85, 66, .9), 1.9);
      }
      const st = H.once("dc" + kind, st => {
        const rnd = mulberry(11);
        st.pts = Array.from({ length: 260 }, () =>
          [(rnd() * 2 - 1) * 2.3, (rnd() * 2 - 1) * 1.75]);
      });
      if (S.playing) st.pts = st.pts.map(p => {
        const v = field(p);
        let np = [p[0] + v[0] * .014, p[1] + v[1] * .014];
        if (Math.abs(np[0]) > 2.55 || Math.abs(np[1]) > 1.95) {
          const rnd = Math.random;
          np = [(rnd() * 2 - 1) * .7, (rnd() * 2 - 1) * .55];
        }
        return np;
      });
      for (const p of st.pts) {
        const [px, py] = map(p[0], p[1]);
        H.dot2(px, py, 2.2, "#fff3d6", false);
      }
      H.label(names[kind], 26, 38, "#dbe2ff", 18);
    },
    stokes(S, H) {
      const scale = Math.min(S.w, S.h) * .32, strength = S.p;
      H.surface((u, v) => {
        const r = v;
        return [r * Math.cos(u), .34 * (1 - r * r), r * Math.sin(u), 205];
      }, 64, 12, scale, { u0: 0, u1: TAU, v0: 0, v1: 1.35, sat: 62, alpha: .55 });
      const boundary = [];
      for (let i = 0; i <= 100; i++) {
        const a = i / 100 * TAU;
        boundary.push([1.35 * Math.cos(a), 0, 1.35 * Math.sin(a)]);
      }
      H.glowPoly3(boundary, scale, "#fbbf24", 3, true);
      for (let k = 0; k < 14; k++) {
        const a = k / 14 * TAU + S.t * .5;
        const p = [1.35 * Math.cos(a), 0, 1.35 * Math.sin(a)];
        const tang = [-Math.sin(a), 0, Math.cos(a)].map(x => x * .34 * strength);
        H.line3(p, [p[0] + tang[0], p[1] + tang[1], p[2] + tang[2]], scale, "#fde68a", 3);
      }
      for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) {
        const x = i * .5, z = j * .5;
        if (x * x + z * z > 1.55) continue;
        const y = .34 * (1 - (x * x + z * z) / 1.82);
        H.line3([x, y, z], [x, y + .42 * strength, z], scale, "#7dd3fc", 2.4, .9);
      }
      H.label("斯托克斯公式:边界环流 ∮F·dr(金)=曲面上旋度通量 ∬(∇×F)·n dS(蓝箭头)",
        26, S.h - 26, "#dbe2ff", 16);
    },
    gauss(S, H) {
      const scale = Math.min(S.w, S.h) * .32, R = 1.15;
      H.surface((u, v) => [R * Math.sin(v) * Math.cos(u), R * Math.cos(v),
                            R * Math.sin(v) * Math.sin(u), 150],
        56, 34, scale, { sat: 58, alpha: .42 });
      const rnd = mulberry(5);
      for (let i = 0; i < 72; i++) {
        const u = rnd() * TAU, v = Math.acos(rnd() * 2 - 1);
        const dir = [Math.sin(v) * Math.cos(u), Math.cos(v), Math.sin(v) * Math.sin(u)];
        const p = dir.map(x => x * R);
        const q = dir.map(x => x * (R + .34 * S.p));
        H.line3(p, q, scale, "#fbbf24", 2.2, .9);
      }
      H.dots3([[0, 0, 0]], scale, "#ffffff", 6);
      H.label(`高斯公式:穿出闭曲面的通量 = 内部源的总量;点源场通量恒为 4π(与半径无关)`,
        26, S.h - 26, "#fde68a", 16);
    },
    surfaceArea(S, H) {
      const n = Math.round(S.p);
      const fn = (x, y) => .55 * Math.sin(x * 1.6) * Math.cos(y * 1.6);
      const scale = Math.min(S.w, S.h) * .30;
      let area = 0;
      const quads = [];
      for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
        const x0 = lerp(-1.35, 1.35, i / n), x1 = lerp(-1.35, 1.35, (i + 1) / n);
        const y0 = lerp(-1.35, 1.35, j / n), y1 = lerp(-1.35, 1.35, (j + 1) / n);
        const corners = [[x0, fn(x0, y0), y0], [x1, fn(x1, y0), y0],
                         [x1, fn(x1, y1), y1], [x0, fn(x0, y1), y1]];
        const triArea = (a, b, c) => {
          const u = b.map((v, k) => v - a[k]), w = c.map((v, k) => v - a[k]);
          return .5 * Math.hypot(u[1] * w[2] - u[2] * w[1],
                                 u[2] * w[0] - u[0] * w[2],
                                 u[0] * w[1] - u[1] * w[0]);
        };
        area += triArea(corners[0], corners[1], corners[2])
              + triArea(corners[0], corners[2], corners[3]);
        quads.push({ corners, depth: H.proj(corners[0], scale)[2], i, j });
      }
      quads.sort((a, b) => a.depth - b.depth);
      const g = c2();
      for (const q of quads) {
        g.save(); g.beginPath();
        q.corners.forEach((p, i) => { const s = H.proj(p, scale);
          i ? g.lineTo(s[0], s[1]) : g.moveTo(s[0], s[1]); });
        g.closePath();
        g.fillStyle = hsl(190 + (q.i + q.j) * 90 / n, 76, 46, .92);
        g.fill(); g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = .8; g.stroke();
        g.restore();
      }
      H.label(`${n}×${n} 个小面片拼出的面积 ≈ ${area.toFixed(4)}(投影面积 ${(2.7 * 2.7).toFixed(2)}):面片越细,越接近 ∬‖X_u×X_v‖`,
        26, S.h - 26, "#bae6fd", 15.5);
    },
    lagrange(S, H) {
      const R = S.p;
      const map = H.axes2(-2.7, 2.7, -2.05, 2.05);
      const center = [1.0, .55];
      const g = c2();
      for (let k = 1; k <= 7; k++) {
        const level = k * .42;
        g.save(); g.strokeStyle = hsl(210 + k * 14, 80, 60, .65); g.lineWidth = 1.7;
        g.beginPath();
        for (let i = 0; i <= 110; i++) {
          const a = i / 110 * TAU;
          const x = center[0] + Math.sqrt(level) * Math.cos(a);
          const y = center[1] + Math.sqrt(level / 2) * Math.sin(a);
          const [px, py] = map(x, y);
          i ? g.lineTo(px, py) : g.moveTo(px, py);
        }
        g.stroke(); g.restore();
      }
      g.save(); g.strokeStyle = "#fbbf24"; g.lineWidth = 3; g.beginPath();
      for (let i = 0; i <= 120; i++) {
        const a = i / 120 * TAU;
        const [px, py] = map(R * Math.cos(a), R * Math.sin(a));
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      }
      g.stroke(); g.restore();
      const f = p => (p[0] - center[0]) ** 2 + 2 * (p[1] - center[1]) ** 2;
      let best = null, bestVal = 1e9;
      for (let i = 0; i < 720; i++) {
        const a = i / 720 * TAU;
        const p = [R * Math.cos(a), R * Math.sin(a)];
        if (f(p) < bestVal) { bestVal = f(p); best = p; }
      }
      const [px, py] = map(best[0], best[1]);
      const gradF = [2 * (best[0] - center[0]), 4 * (best[1] - center[1])];
      const gradG = [2 * best[0], 2 * best[1]];
      const normArrow = (v, color) => {
        const l = Math.hypot(...v) || 1;
        H.arrow2(px, py, v[0] / l * 62, -v[1] / l * 62, color, 3);
      };
      normArrow(gradF, "#38bdf8"); normArrow(gradG, "#fbbf24");
      H.dot2(px, py, 7, "#ffffff");
      H.label("约束圆(金)上 f 最小处:∇f(蓝)与 ∇g(金)平行,即 ∇f=λ∇g,两曲线相切",
        26, S.h - 26, "#dbe2ff", 16);
    },
    vectorField3d(S, H) {
      const strength = S.p;
      const field = p => [
        Math.sin(p[2] * 1.6) + .7 * Math.cos(p[1] * 1.6),
        Math.sin(p[0] * 1.6) + .7 * Math.cos(p[2] * 1.6),
        Math.sin(p[1] * 1.6) + .7 * Math.cos(p[0] * 1.6)];
      const scale = Math.min(S.w, S.h) * .30;
      for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) for (let k = -2; k <= 2; k++) {
        const p = [i * .62, j * .62, k * .62];
        const v = field(p), l = Math.hypot(...v) || 1;
        const q = p.map((x, m) => x + v[m] / l * .30 * strength);
        H.line3(p, q, scale, hsl(195 + l * 55, 86, 64), 1.9, .85);
      }
      const st = H.once("vf3", st => {
        const rnd = mulberry(23);
        st.pts = Array.from({ length: 240 }, () =>
          [(rnd() * 2 - 1) * 1.4, (rnd() * 2 - 1) * 1.4, (rnd() * 2 - 1) * 1.4]);
      });
      if (S.playing) st.pts = st.pts.map(p => {
        const v = field(p);
        return p.map((x, m) => {
          let nv = x + v[m] * .012 * strength;
          if (nv > 1.55) nv -= 3.1; if (nv < -1.55) nv += 3.1;
          return nv;
        });
      });
      H.dots3(st.pts, scale, "#fff3d6", 2.3);
      H.label("三维向量场:箭头是每点的速度方向,粒子沿流线 Ẋ=F(X) 运动",
        26, S.h - 26, "#bae6fd", 16);
    },
    helicoid(S, H) {
      const turns = S.p;
      H.surface((u, v) => [v * Math.cos(u), u * .30, v * Math.sin(u), 190 + u * 16],
        130, 14, Math.min(S.w, S.h) * .30,
        { u0: -turns * Math.PI, u1: turns * Math.PI, v0: -1.25, v1: 1.25, sat: 78 });
      H.label("螺旋面:一条直线段绕轴匀速旋转并上升扫出的极小曲面,如旋转楼梯",
        26, S.h - 26, "#bae6fd", 16);
    },
    catenoid(S, H) {
      const a = S.p;
      H.surface((u, v) => {
        const r = a * Math.cosh(v / a);
        return [r * Math.cos(u), v, r * Math.sin(u), 32 + v * 26];
      }, 80, 30, Math.min(S.w, S.h) * .30,
        { u0: 0, u1: TAU, v0: -1.25, v1: 1.25, sat: 74 });
      H.label(`悬链面:悬链线 r=a·cosh(z/a)(a=${a.toFixed(2)})绕轴旋转,是肥皂膜的形状`,
        26, S.h - 26, "#fde68a", 16);
    },
    enneper(S, H) {
      const d = S.p;
      H.surface((u, v) => [
        (u - u ** 3 / 3 + u * v * v) * .52,
        (u * u - v * v) * .52,
        (v - v ** 3 / 3 + v * u * u) * .52, 285 + u * 34],
        52, 52, Math.min(S.w, S.h) * .32,
        { u0: -d, u1: d, v0: -d, v1: d, sat: 72 });
      H.label("恩内珀曲面:处处平均曲率 H=0 的极小曲面,自交形成优美的三叶瓣",
        26, S.h - 26, "#e9d5ff", 16);
    },
    hyperbolicParaboloid(S, H) {
      const k = S.p;
      const fn = (u, v) => [u, k * (u * u - v * v) * .62, v, 205 + u * 36];
      H.surface(fn, 44, 44, Math.min(S.w, S.h) * .31,
        { u0: -1.3, u1: 1.3, v0: -1.3, v1: 1.3, sat: 72 });
      const scale = Math.min(S.w, S.h) * .31;
      for (let i = -3; i <= 3; i++) {
        const c = i * .38, pts1 = [], pts2 = [];
        for (let j = 0; j <= 40; j++) {
          const s = lerp(-1.3, 1.3, j / 40);
          pts1.push(fn(s, s - c)); pts2.push(fn(s, c - s));
        }
        H.poly3(pts1, scale, "#fbbf24", 1.8, false, .8);
        H.poly3(pts2, scale, "#fb7185", 1.8, false, .8);
      }
      H.label("双曲抛物面(马鞍面):金、红两族直线都躺在曲面上——它是直纹面",
        26, S.h - 26, "#dbe2ff", 16);
    },
    gyroid(S, H) {
      implicitSurface(S, H,
        (x, y, z) => Math.sin(x) * Math.cos(y) + Math.sin(y) * Math.cos(z)
                   + Math.sin(z) * Math.cos(x), S.p, 140);
      H.label("Gyroid 极小曲面:sin x cos y+sin y cos z+sin z cos x=0,自然界的蝴蝶翅膀与骨骼中都有它",
        26, S.h - 24, "#bbf7d0", 15);
    },
    schwarzP(S, H) {
      implicitSurface(S, H,
        (x, y, z) => Math.cos(x) + Math.cos(y) + Math.cos(z), S.p, 205);
      H.label("Schwarz P 曲面:cos x+cos y+cos z=0,把空间分成两个全等的迷宫",
        26, S.h - 24, "#bae6fd", 16);
    },
    romanSurface(S, H) {
      const sc = S.p;
      H.surface((u, v) => {
        const x = Math.sin(v) * Math.cos(u), y = Math.cos(v), z = Math.sin(v) * Math.sin(u);
        return [y * z * 2.6 * sc, x * y * 2.6 * sc, z * x * 2.6 * sc, 320 + v * 30];
      }, 72, 44, Math.min(S.w, S.h) * .36, { sat: 74 });
      H.label("罗马曲面:球面在映射 (x,y,z)↦(yz,zx,xy) 下的像,Steiner 用它研究射影平面",
        26, S.h - 26, "#fbcfe8", 16);
    },
    dupinCyclide(S, H) {
      const tube = S.p, R = 1.05;
      const center = [.55, 0, 0], invR2 = 1.75;
      H.surface((u, v) => {
        const p = [(R + tube * Math.cos(v)) * Math.cos(u),
                   tube * Math.sin(v),
                   (R + tube * Math.cos(v)) * Math.sin(u)];
        const d = p.map((x, i) => x - center[i]);
        const den = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
        const q = center.map((c, i) => c + invR2 * d[i] / den);
        return [q[0] - .35, q[1], q[2], 175 + v * 30];
      }, 80, 36, Math.min(S.w, S.h) * .34, { u0: 0, u1: TAU, v0: 0, v1: TAU, sat: 76 });
      H.label("杜潘旋轮面:环面经球面反演得到的曲面,所有曲率线都是圆",
        26, S.h - 26, "#a7f3d0", 16);
    },
    superquadric(S, H) {
      const e = 2 / S.p;
      const spow = (x, e) => Math.sign(x) * Math.pow(Math.abs(x), e);
      H.surface((u, v) => {
        const cv = Math.cos(v), sv = Math.sin(v);
        return [spow(cv, e) * spow(Math.cos(u), e) * 1.22,
                spow(sv, e) * 1.22,
                spow(cv, e) * spow(Math.sin(u), e) * 1.22, 24 + v * 34];
      }, 72, 44, Math.min(S.w, S.h) * .33,
        { u0: 0, u1: TAU, v0: -Math.PI / 2, v1: Math.PI / 2, sat: 78 });
      H.label(`超二次曲面 |x|^p+|y|^p+|z|^p=1,p=${S.p.toFixed(1)}:p=2 是球,p 越大越接近立方体`,
        26, S.h - 26, "#fed7aa", 16);
    },
    surfaceMorph(S, H) {
      const m = S.p;
      const point = (u, v) => {
        const sphere = [1.2 * Math.sin(v) * Math.cos(u), 1.2 * Math.cos(v),
                        1.2 * Math.sin(v) * Math.sin(u)];
        const torus = [(1.05 + .46 * Math.cos(v * 2)) * Math.cos(u),
                       .46 * Math.sin(v * 2),
                       (1.05 + .46 * Math.cos(v * 2)) * Math.sin(u)];
        const eu = (u / TAU - .5) * 2.6, ev = (v / Math.PI - .5) * 2.6;
        const enneper = [(eu - eu ** 3 / 3 + eu * ev * ev) * .5,
                         (eu * eu - ev * ev) * .5,
                         (ev - ev ** 3 / 3 + ev * eu * eu) * .5];
        if (m < 1) return sphere.map((x, i) => lerp(x, torus[i], m));
        return torus.map((x, i) => lerp(x, enneper[i], m - 1));
      };
      H.surface((u, v) => [...point(u, v), 200 + m * 70 + v * 16],
        72, 44, Math.min(S.w, S.h) * .32, { sat: 74 });
      const names = ["球面", "环面", "恩内珀曲面"];
      H.label(`参数曲面变形 X_t=(1−t)X₀+tX₁:当前在${names[Math.round(m)]}附近(拖动滑杆变形)`,
        26, S.h - 26, "#dbe2ff", 16);
    },
    goldenSpiral(S, H) {
      const count = Math.round(S.p);
      const fib = [1, 1];
      while (fib.length < count) fib.push(fib[fib.length - 1] + fib[fib.length - 2]);
      const totalW = fib[count - 1] + fib[count - 2];
      const unit = Math.min(S.w * .82, S.h * 1.15) / totalW;
      const g = c2();
      const rects = [];
      let cx = 0, cy = 0, w = totalW, h = fib[count - 1], dir = 0;
      for (let i = count - 1; i >= 0; i--) {
        const s = fib[i];
        let rx, ry;
        if (dir === 0) { rx = cx + w - s; ry = cy; w -= s; }
        else if (dir === 1) { rx = cx; ry = cy + h - s; h -= s; }
        else if (dir === 2) { rx = cx; ry = cy; cx += s; w -= s; }
        else { rx = cx; ry = cy; cy += s; h -= s; }
        rects.push([rx, ry, s]);
        dir = (dir + 1) % 4;
      }
      const ox = S.w / 2 - totalW * unit / 2, oy = S.h / 2 - fib[count - 1] * unit / 2;
      rects.forEach(([rx, ry, s], i) => {
        g.save();
        g.fillStyle = hsl(42 + i * 16, 78, 46, .45);
        g.strokeStyle = "rgba(255,243,214,.8)"; g.lineWidth = 1.5;
        const px = ox + rx * unit, py = oy + ry * unit;
        g.fillRect(px, py, s * unit, s * unit);
        g.strokeRect(px, py, s * unit, s * unit);
        if (s * unit > 26) H.label(String(s), px + s * unit / 2, py + s * unit / 2 + 6,
          "#fff7e0", 16, "center");
        g.restore();
      });
      g.save(); g.strokeStyle = "#fbbf24"; g.lineWidth = 3.4;
      g.shadowColor = "rgba(251,191,36,.8)"; g.shadowBlur = 10;
      g.beginPath();
      const turns = count / 4;
      for (let i = 0; i <= 500; i++) {
        const th = i / 500 * turns * TAU + S.t * .12;
        const r = Math.pow(1.6180339887, th / (Math.PI / 2)) * unit * .32;
        const px = S.w / 2 + r * Math.cos(th), py = S.h / 2 + r * Math.sin(th) * .82;
        if (px < -60 || px > S.w + 60 || py < -60 || py > S.h + 60) continue;
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      }
      g.stroke(); g.restore();
      H.label(`斐波那契正方形拼出黄金矩形;金色对数螺旋 r=a·e^(bθ) 每转 90° 放大 φ≈1.618 倍`,
        26, S.h - 26, "#fde68a", 16);
    },
    platonic(S, H) {
      const idx = clamp(Math.round(S.p), 0, 4);
      const phi = (1 + Math.sqrt(5)) / 2;
      const norm = v => { const l = Math.hypot(...v); return v.map(x => x / l * 1.28); };
      let verts = [], name = "", pq = "";
      if (idx === 0) { name = "正四面体"; pq = "{3,3}";
        verts = [[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]].map(norm);
      } else if (idx === 1) { name = "立方体"; pq = "{4,3}";
        for (let i = 0; i < 8; i++) verts.push([0,1,2].map(d => ((i >> d) & 1 ? .9 : -.9)));
      } else if (idx === 2) { name = "正八面体"; pq = "{3,4}";
        verts = [[1.35,0,0],[-1.35,0,0],[0,1.35,0],[0,-1.35,0],[0,0,1.35],[0,0,-1.35]];
      } else if (idx === 3) { name = "正十二面体"; pq = "{5,3}";
        for (let i = 0; i < 8; i++) verts.push([0,1,2].map(d => ((i >> d) & 1 ? .8 : -.8)));
        for (const a of [-1,1]) for (const b of [-1,1]) {
          verts.push([0, a * .5, b * 1.3]); verts.push([a * .5, b * 1.3, 0]);
          verts.push([a * 1.3, 0, b * .5]);
        }
      } else { name = "正二十面体"; pq = "{3,5}";
        for (const a of [-1,1]) for (const b of [-1,1]) {
          verts.push(norm([0, a, b * phi])); verts.push(norm([a, b * phi, 0]));
          verts.push(norm([a * phi, 0, b]));
        }
      }
      let minD = 1e9;
      for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++)
        minD = Math.min(minD, Math.hypot(...verts[i].map((x, m) => x - verts[j][m])));
      const scale = Math.min(S.w, S.h) * .33;
      let E = 0;
      for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++)
        if (Math.hypot(...verts[i].map((x, m) => x - verts[j][m])) < minD * 1.1) {
          H.line3(verts[i], verts[j], scale, hsl(200 + idx * 34, 86, 66), 2.6, .95); E++;
        }
      H.dots3(verts, scale, "#fff7e0", 4);
      H.label(`${name} ${pq}:顶点 ${verts.length},棱 ${E}。柏拉图立体只有五种,因为 1/p+1/q>1/2`,
        26, S.h - 26, "#ffe9bd", 16.5);
    },
    archimedean(S, H) {
      const idx = clamp(Math.round(S.p), 0, 2);
      let verts = [], name = "";
      const perms3 = [[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
      const addPerms = base => {
        const seen = new Set();
        for (const p of perms3) for (let s = 0; s < 8; s++) {
          const v = [0, 0, 0];
          for (let d = 0; d < 3; d++)
            v[d] = base[p[d]] * (base[p[d]] === 0 ? 1 : ((s >> d) & 1 ? 1 : -1));
          const key = v.map(x => x.toFixed(3)).join(",");
          if (!seen.has(key)) { seen.add(key); verts.push(v); }
        }
      };
      if (idx === 0) { name = "截角立方体"; addPerms([1, 1, Math.SQRT2 - 1]); }
      else if (idx === 1) { name = "截角八面体"; addPerms([0, 1, 2]); }
      else { name = "立方八面体"; addPerms([1, 1, 0]); }
      verts = verts.map(v => { const l = Math.hypot(...v); return v.map(x => x / l * 1.3); });
      let minD = 1e9;
      for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++)
        minD = Math.min(minD, Math.hypot(...verts[i].map((x, m) => x - verts[j][m])));
      const scale = Math.min(S.w, S.h) * .33;
      let E = 0;
      for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++)
        if (Math.hypot(...verts[i].map((x, m) => x - verts[j][m])) < minD * 1.08) {
          H.line3(verts[i], verts[j], scale, hsl(150 + idx * 60, 84, 64), 2.2, .92); E++;
        }
      H.dots3(verts, scale, "#fff7e0", 3.6);
      H.label(`${name}:顶点 ${verts.length},棱 ${E}。阿基米德立体每个顶点处面型相同,仍满足 V−E+F=2`,
        26, S.h - 26, "#bbf7d0", 16);
    },
    voronoi(S, H) {
      const count = Math.round(S.p);
      const rnd = mulberry(99);
      const seeds = Array.from({ length: count }, () => [rnd(), rnd()]);
      const rect = H.pixels(240, 180, (u, v) => {
        let best = 0, bd = 1e9, second = 1e9;
        seeds.forEach((s, i) => {
          const d = (u - s[0]) ** 2 + (v - s[1]) ** 2;
          if (d < bd) { second = bd; bd = d; best = i; }
          else if (d < second) second = d;
        });
        const edge = Math.sqrt(second) - Math.sqrt(bd);
        const bright = edge < .012 ? .95 : .34 + .3 * Math.exp(-bd * 26);
        return H.hsv(best * 137.5, .72, bright);
      }, "vor" + count);
      seeds.forEach(s => H.dot2(rect[0] + s[0] * rect[2], rect[1] + s[1] * rect[3],
        3.4, "#ffffff"));
      H.label(`沃罗诺伊图:${count} 个种子,每个区域是离该种子最近的点集——自然界的细胞与裂纹`,
        26, S.h - 24, "#dbe2ff", 16);
    },
    delaunay(S, H) {
      const count = Math.round(S.p);
      const st = H.once("del" + count, st => {
        const rnd = mulberry(31);
        const pts = Array.from({ length: count }, () =>
          [.08 + rnd() * .84, .08 + rnd() * .84]);
        const superTri = [[-2, -2], [3, -2], [.5, 3]];
        const all = pts.concat(superTri);
        let tris = [[count, count + 1, count + 2]];
        const circum = (a, b, c) => {
          const d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]));
          if (Math.abs(d) < 1e-12) return null;
          const ux = ((a[0] ** 2 + a[1] ** 2) * (b[1] - c[1])
            + (b[0] ** 2 + b[1] ** 2) * (c[1] - a[1])
            + (c[0] ** 2 + c[1] ** 2) * (a[1] - b[1])) / d;
          const uy = ((a[0] ** 2 + a[1] ** 2) * (c[0] - b[0])
            + (b[0] ** 2 + b[1] ** 2) * (a[0] - c[0])
            + (c[0] ** 2 + c[1] ** 2) * (b[0] - a[0])) / d;
          return [[ux, uy], Math.hypot(a[0] - ux, a[1] - uy)];
        };
        for (let pi = 0; pi < count; pi++) {
          const bad = [], keep = [];
          for (const t of tris) {
            const cc = circum(all[t[0]], all[t[1]], all[t[2]]);
            if (cc && Math.hypot(all[pi][0] - cc[0][0], all[pi][1] - cc[0][1]) < cc[1])
              bad.push(t);
            else keep.push(t);
          }
          const edgeCount = new Map();
          for (const t of bad) for (let e = 0; e < 3; e++) {
            const a = t[e], b = t[(e + 1) % 3];
            const key = Math.min(a, b) + "-" + Math.max(a, b);
            edgeCount.set(key, (edgeCount.get(key) || 0) + 1);
          }
          tris = keep;
          for (const [key, cnt] of edgeCount) if (cnt === 1) {
            const [a, b] = key.split("-").map(Number);
            tris.push([a, b, pi]);
          }
        }
        st.pts = pts;
        st.tris = tris.filter(t => t.every(i => i < count));
      });
      const size = Math.min(S.w - 110, (S.h - 110) * 1.25);
      const ox = (S.w - size) / 2, oy = 40, hh = size * .8;
      const map = p => [ox + p[0] * size, oy + p[1] * hh];
      const g = c2();
      st.tris.forEach((t, i) => {
        g.save(); g.beginPath();
        t.forEach((vi, k) => { const [px, py] = map(st.pts[vi]);
          k ? g.lineTo(px, py) : g.moveTo(px, py); });
        g.closePath();
        g.fillStyle = hsl(195 + (i * 47) % 130, 74, 40, .55); g.fill();
        g.strokeStyle = "rgba(230,236,255,.75)"; g.lineWidth = 1.4; g.stroke();
        g.restore();
      });
      st.pts.forEach(p => { const [px, py] = map(p); H.dot2(px, py, 3.6, "#ffffff"); });
      H.label(`德劳内三角剖分:${count} 个点,${st.tris.length} 个三角形;每个外接圆内部不含其他点`,
        26, S.h - 24, "#bae6fd", 16);
    },
  });

  function norm3(v) { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }
  function cross3(a, b) {
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  }
})();
