/* 场景分区 D:EP076–EP100 几何对称 / 数学物理 / 终极奇观 */
window.SCENES = window.SCENES || {};
(function () {
  const c2 = () => document.getElementById("stage").getContext("2d");

  /* 庞加莱圆盘测地线采样点:与单位圆正交的圆弧,圆心满足 c·a=(|a|²+1)/2 */
  function geodesicPts(a, b, map, n = 64) {
    const ra = (a[0] * a[0] + a[1] * a[1] + 1) / 2;
    const rb = (b[0] * b[0] + b[1] * b[1] + 1) / 2;
    const det = a[0] * b[1] - a[1] * b[0];
    const pts = [];
    if (Math.abs(det) < 1e-9) {
      for (let i = 0; i <= n; i++)
        pts.push(map([lerp(a[0], b[0], i / n), lerp(a[1], b[1], i / n)]));
    } else {
      const cx = (ra * b[1] - rb * a[1]) / det;
      const cy = (a[0] * rb - b[0] * ra) / det;
      let a0 = Math.atan2(a[1] - cy, a[0] - cx);
      let a1 = Math.atan2(b[1] - cy, b[0] - cx);
      let da = a1 - a0;
      while (da > Math.PI) da -= TAU;
      while (da < -Math.PI) da += TAU;
      const r = Math.hypot(a[0] - cx, a[1] - cy);
      for (let i = 0; i <= n; i++) {
        const th = a0 + da * i / n;
        pts.push(map([cx + r * Math.cos(th), cy + r * Math.sin(th)]));
      }
    }
    return pts;
  }
  function geodesicArc(H, a, b, map, color, width = 2.6, alpha = 1) {
    const pts = geodesicPts(a, b, map);
    H.polyline2(pts, color, width, alpha, true);
    return pts;
  }
  /* 沿折线流动的光脉冲 */
  function pulse(H, pts, phase, color, r = 4) {
    const f = fract(phase) * (pts.length - 1);
    const i = Math.floor(f), u = f - i;
    const p = pts[i], q = pts[Math.min(pts.length - 1, i + 1)];
    H.halo(lerp(p[0], q[0], u), lerp(p[1], q[1], u), r * 4.2, color, .5);
    H.dot2(lerp(p[0], q[0], u), lerp(p[1], q[1], u), r, "#ffffff");
  }
  function ring(cx, cy, r, color, width = 2, alpha = 1, dash) {
    const g = c2();
    g.save(); g.globalAlpha = alpha; g.strokeStyle = color; g.lineWidth = width;
    if (dash) g.setLineDash(dash);
    g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.stroke(); g.restore();
  }
  /* 圆盘底:径向渐变 + 辉光外环 + 刻度 */
  function disc(cx, cy, R, hue) {
    const g = c2();
    const grad = g.createRadialGradient(cx, cy, R * .05, cx, cy, R);
    grad.addColorStop(0, hsl(hue, 70, 22, .55));
    grad.addColorStop(.75, hsl(hue, 75, 13, .45));
    grad.addColorStop(1, hsl(hue, 85, 8, .65));
    g.save(); g.fillStyle = grad;
    g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.fill();
    g.strokeStyle = "rgba(230,236,255,.85)"; g.lineWidth = 2.6;
    g.shadowColor = hsl(hue, 90, 65, .9); g.shadowBlur = 16;
    g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.stroke();
    g.shadowBlur = 0; g.strokeStyle = "rgba(230,236,255,.35)"; g.lineWidth = 1.4;
    for (let i = 0; i < 36; i++) {
      const a = i / 36 * TAU, r0 = R * (i % 3 ? .965 : .93);
      g.beginPath();
      g.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0);
      g.lineTo(cx + Math.cos(a) * R, cy + Math.sin(a) * R);
      g.stroke();
    }
    g.restore();
  }
  /* 竖直色标 */
  function colorbar(H, x, y, h, stops, topLabel, botLabel) {
    const g = c2();
    const grad = g.createLinearGradient(0, y, 0, y + h);
    stops.forEach(([o, c]) => grad.addColorStop(o, c));
    g.save(); g.fillStyle = grad;
    g.beginPath(); g.roundRect(x, y, 13, h, 6); g.fill();
    g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = 1; g.stroke();
    g.restore();
    H.label(topLabel, x + 20, y + 12, "#e6ecff", 13);
    H.label(botLabel, x + 20, y + h, "#a7aecb", 13);
  }
  function drawPts(map, pts, color, width, alpha = 1, glow = false) {
    const px = pts.map(p => map(p[0], p[1]));
    const g = c2();
    const stroke = (w, a) => {
      g.save(); g.globalAlpha = a; g.strokeStyle = color;
      g.lineWidth = w; g.lineJoin = "round"; g.lineCap = "round";
      g.beginPath();
      px.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
      g.stroke(); g.restore();
    };
    if (glow) stroke(width * 3.2, alpha * .18);
    stroke(width, alpha);
    return px;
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
        st.gold = tris.filter(t => t[0] === 1).length;
      });
      const R = Math.min(S.h * .43, S.w * .37), cx = S.w / 2, cy = S.h / 2;
      const rot = S.t * .045, cr = Math.cos(rot), sr = Math.sin(rot);
      H.halo(cx, cy, R * 1.35, "rgba(251,191,36,.55)", .35);
      /* 按颜色×明暗分桶批量填充,深度 6 也不卡 */
      const g = c2(), buckets = new Map();
      for (const [color, A, B, C] of st.tris) {
        const mx = (A[0] + B[0] + C[0]) / 3, my = (A[1] + B[1] + C[1]) / 3;
        const d = Math.hypot(mx, my);
        const shade = clamp(Math.floor((1 - d) * 5 + (color ? 1 : 0)), 0, 5);
        const key = color * 10 + shade;
        if (!buckets.has(key)) buckets.set(key, []);
        buckets.get(key).push([A, B, C]);
      }
      for (const [key, list] of buckets) {
        const color = key >= 10, shade = key % 10;
        g.save(); g.beginPath();
        for (const tri of list) tri.forEach((p, k) => {
          const px = cx + (p[0] * cr - p[1] * sr) * R;
          const py = cy - (p[0] * sr + p[1] * cr) * R;
          k ? g.lineTo(px, py) : g.moveTo(px, py);
        });
        g.closePath();
        g.fillStyle = color ? hsl(38 + shade * 3, 88, 38 + shade * 6, .94)
                            : hsl(212 - shade * 4, 82, 30 + shade * 6, .94);
        g.fill();
        g.strokeStyle = "rgba(4,6,16,.55)"; g.lineWidth = .8; g.stroke();
        g.restore();
      }
      /* 扫掠光环 + 五重对称轴 */
      const sweep = fract(S.t * .14);
      ring(cx, cy, R * sweep, "rgba(255,240,200,.8)", 2, .35 * (1 - sweep));
      for (let i = 0; i < 5; i++) {
        const a = rot + i * TAU / 5 + Math.PI / 10;
        H.line2(cx, cy, cx + Math.cos(a) * R, cy - Math.sin(a) * R,
          "rgba(255,255,255,.16)", 1.2);
      }
      ring(cx, cy, R * 1.015, "rgba(251,191,36,.75)", 2.4, .8);
      H.dot2(cx, cy, 5, "#fff7e0");
      const blue = st.tris.length - st.gold;
      H.legend([["#f5b93f", "金色三角形 ×" + st.gold], ["#3d7bd6", "蓝色三角形 ×" + blue]]);
      H.caption(`φ = (1+√5)/2 ≈ 1.6180,金/蓝 = ${(st.gold / blue).toFixed(4)}`,
        `罗宾逊三角形 ${depth} 次细分共 ${st.tris.length} 块:非周期镶嵌,却藏着五重旋转的影子`);
    },
    hyperbolic(S, H) {
      const R = Math.min(S.h * .43, S.w * .37), cx = S.w / 2, cy = S.h / 2;
      const map = p => [cx + p[0] * R, cy - p[1] * R];
      disc(cx, cy, R, 215);
      /* 背景测地线网(淡) */
      for (let k = 0; k < 7; k++) {
        const a0 = k / 7 * TAU + S.t * .03;
        geodesicArc(H, [.99 * Math.cos(a0), .99 * Math.sin(a0)],
          [.99 * Math.cos(a0 + 2.2), .99 * Math.sin(a0 + 2.2)],
          map, "rgba(125,180,252,.5)", 1.2, .30);
      }
      [.35, .62, .85].forEach(r => ring(cx, cy, R * r, "rgba(160,190,255,.28)", 1.2, .7, [4, 6]));
      const rad = S.p;
      const pts = [0, 1, 2].map(k => {
        const a = Math.PI / 2 + k * TAU / 3 + S.t * .12;
        return [rad * Math.cos(a), rad * Math.sin(a)];
      });
      const cols = ["#38bdf8", "#fbbf24", "#fb7185"];
      const edges = [0, 1, 2].map(k =>
        geodesicPts(pts[k], pts[(k + 1) % 3], map));
      /* 三角形内部填充 */
      const g = c2();
      g.save(); g.beginPath();
      edges.flat().forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
      g.closePath();
      const fg = g.createRadialGradient(cx, cy, 4, cx, cy, R * rad);
      fg.addColorStop(0, "rgba(251,191,36,.34)");
      fg.addColorStop(1, "rgba(56,189,248,.10)");
      g.fillStyle = fg; g.fill(); g.restore();
      edges.forEach((e, k) => {
        H.polyline2(e, cols[k], 3.4, 1, true);
        pulse(H, e, S.t * .22 + k / 3, cols[k], 3.6);
      });
      const tangent = (a, b) => {
        const ra = (a[0] ** 2 + a[1] ** 2 + 1) / 2, rb = (b[0] ** 2 + b[1] ** 2 + 1) / 2;
        const det = a[0] * b[1] - a[1] * b[0];
        if (Math.abs(det) < 1e-9) return [b[0] - a[0], b[1] - a[1]];
        const c = [(ra * b[1] - rb * a[1]) / det, (a[0] * rb - b[0] * ra) / det];
        let t = [-(a[1] - c[1]), a[0] - c[0]];
        if (t[0] * (b[0] - a[0]) + t[1] * (b[1] - a[1]) < 0) t = [-t[0], -t[1]];
        return t;
      };
      const angles = [];
      for (let k = 0; k < 3; k++) {
        const t1 = tangent(pts[k], pts[(k + 1) % 3]);
        const t2 = tangent(pts[k], pts[(k + 2) % 3]);
        const cosA = (t1[0] * t2[0] + t1[1] * t2[1]) /
          (Math.hypot(...t1) * Math.hypot(...t2));
        angles.push(Math.acos(clamp(cosA, -1, 1)));
        const [vx, vy] = map(pts[k]);
        H.halo(vx, vy, 30, cols[k], .45);
        H.dot2(vx, vy, 6, "#ffffff");
        H.label((angles[k] * 180 / Math.PI).toFixed(0) + "°",
          vx + Math.cos(Math.PI / 2 + k * TAU / 3 + S.t * .12) * 30,
          vy - Math.sin(Math.PI / 2 + k * TAU / 3 + S.t * .12) * 30 + 5,
          cols[k], 15, "center");
      }
      const sum = angles.reduce((a, b) => a + b, 0);
      const defect = Math.PI - sum;
      H.caption(`α+β+γ = ${(sum * 180 / Math.PI).toFixed(1)}° < 180°`,
        `角亏 π−(α+β+γ) = ${defect.toFixed(3)} rad = 三角形面积(高斯–博内,曲率 −1)`);
    },
    poincareDisk(S, H) {
      const R = Math.min(S.h * .43, S.w * .37), cx = S.w / 2, cy = S.h / 2;
      const map = p => [cx + p[0] * R, cy - p[1] * R];
      disc(cx, cy, R, 255);
      const count = Math.round(S.p);
      for (let k = 0; k < count; k++) {
        const a0 = k / count * TAU + S.t * .05;
        const a1 = a0 + Math.PI * (0.55 + .3 * Math.sin(k * 2.3));
        const p = [.985 * Math.cos(a0), .985 * Math.sin(a0)];
        const q = [.985 * Math.cos(a1), .985 * Math.sin(a1)];
        const col = hsl(190 + k * 360 / count, 88, 66);
        const pts = geodesicArc(H, p, q, map, col, 2.1, .82);
        if (k % 4 === 0) pulse(H, pts, S.t * .16 + k * .37, col, 3);
        const [px, py] = map(p);
        H.dot2(px, py, 2.6, col, false);
      }
      /* 等双曲距离圆:d = 2·artanh(r) */
      [[.3, "d=0.62"], [.55, "d=1.24"], [.78, "d=2.09"]].forEach(([r, txt]) => {
        ring(cx, cy, R * r, "rgba(251,191,36,.5)", 1.6, .85, [6, 6]);
        H.label(txt, cx + R * r * .72, cy - R * r * .72 - 4, "#fde68a", 13);
      });
      H.halo(cx, cy, 46, "rgba(255,240,200,.8)", .4);
      H.dot2(cx, cy, 4.5, "#ffffff");
      H.legend([["#7dd3fc", "测地线 ×" + count], ["#fbbf24", "等双曲距离圆"],
                ["#e6ecff", "边界 = 无穷远"]]);
      H.caption("ds² = 4(dx²+dy²)/(1−x²−y²)²",
        "整个双曲平面装进一个圆:r=0.9 处度量放大 ×10.5,越靠近边界同样的欧氏步子越远");
    },
    sphericalGeometry(S, H) {
      const scale = Math.min(S.w, S.h) * .34;
      H.surface((u, v) => [1.22 * Math.sin(v) * Math.cos(u), 1.22 * Math.cos(v),
                            1.22 * Math.sin(v) * Math.sin(u), 215],
        56, 34, scale, { sat: 52, alpha: .42 });
      /* 经纬网 */
      for (let k = 0; k < 6; k++) {
        const lon = k * Math.PI / 6;
        const pts = Array.from({ length: 61 }, (_, i) => {
          const v = i / 60 * TAU;
          return [1.225 * Math.sin(v) * Math.cos(lon), 1.225 * Math.cos(v),
                  1.225 * Math.sin(v) * Math.sin(lon)];
        });
        H.poly3(pts, scale, "rgba(160,200,255,.35)", 1, true, .5);
      }
      [-.6, 0, .6].forEach(lat => {
        const rr = 1.225 * Math.cos(lat), yy = 1.225 * Math.sin(lat);
        const pts = Array.from({ length: 61 }, (_, i) => {
          const u = i / 60 * TAU;
          return [rr * Math.cos(u), yy, rr * Math.sin(u)];
        });
        H.poly3(pts, scale, lat === 0 ? "rgba(251,191,36,.55)" : "rgba(160,200,255,.3)",
          lat === 0 ? 1.8 : 1, true, .7);
      });
      const size = S.p;
      const mk = (th, ph) => [Math.sin(ph) * Math.cos(th), Math.cos(ph), Math.sin(ph) * Math.sin(th)];
      const A = mk(0, .35), B = mk(size, .35 + size * .55), C = mk(size * .4, .35 + size * 1.15);
      const slerp = (a, b, t) => {
        const dot = clamp(a[0] * b[0] + a[1] * b[1] + a[2] * b[2], -1, 1);
        const om = Math.acos(dot), so = Math.sin(om) || 1;
        return a.map((x, i) => (Math.sin((1 - t) * om) * x + Math.sin(t * om) * b[i]) / so * 1.24);
      };
      /* 三角形内部:重心插值点阵 */
      const fill = [];
      const M = 22;
      for (let i = 0; i <= M; i++) for (let j = 0; j <= M - i; j++) {
        const wa = i / M, wb = j / M, wc = 1 - wa - wb;
        const p = [0, 1, 2].map(m => wa * A[m] + wb * B[m] + wc * C[m]);
        const l = Math.hypot(...p) || 1;
        fill.push(p.map(x => x / l * 1.235));
      }
      H.dots3(fill, scale, "rgba(251,191,36,.5)", 3.4);
      [[A, B, "#38bdf8"], [B, C, "#fbbf24"], [C, A, "#fb7185"]].forEach(([a, b, col], k) => {
        const pts = Array.from({ length: 60 }, (_, i) => slerp(a, b, i / 59));
        H.glowPoly3(pts, scale, col, 3.2);
        const px = pts.map(p => H.proj(p, scale));
        pulse(H, px, S.t * .2 + k / 3, col, 3.4);
      });
      [A, B, C].forEach((p, k) => {
        const q = H.proj(p.map(x => x * 1.24), scale);
        H.halo(q[0], q[1], 30, ["#38bdf8", "#fbbf24", "#fb7185"][k], .5);
      });
      H.dots3([A, B, C].map(p => p.map(x => x * 1.24)), scale, "#ffffff", 5);
      const angleAt = (a, b, c) => {
        const t1 = b.map((x, i) => x - a[i] * (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]));
        const t2 = c.map((x, i) => x - a[i] * (a[0] * c[0] + a[1] * c[1] + a[2] * c[2]));
        const cosA = (t1[0] * t2[0] + t1[1] * t2[1] + t1[2] * t2[2]) /
          (Math.hypot(...t1) * Math.hypot(...t2));
        return Math.acos(clamp(cosA, -1, 1));
      };
      const angs = [angleAt(A, B, C), angleAt(B, A, C), angleAt(C, A, B)];
      const sum = angs.reduce((a, b) => a + b, 0);
      H.caption(`α+β+γ = ${(sum * 180 / Math.PI).toFixed(1)}° > 180°`,
        `球面盈余 ${(sum - Math.PI).toFixed(3)} rad = 面积/R²(单位球);三边皆大圆弧`);
    },
    lieGroup(S, H) {
      const angle = S.p + S.t * .5;
      let axis = [.45, .8, .35];
      const al = Math.hypot(...axis); axis = axis.map(x => x / al);
      const rotAt = (v, ang) => {
        const c = Math.cos(ang), s = Math.sin(ang);
        const dot = axis[0] * v[0] + axis[1] * v[1] + axis[2] * v[2];
        const cross = [axis[1] * v[2] - axis[2] * v[1],
                       axis[2] * v[0] - axis[0] * v[2],
                       axis[0] * v[1] - axis[1] * v[0]];
        return v.map((x, i) => x * c + cross[i] * s + axis[i] * dot * (1 - c));
      };
      const scale = Math.min(S.w, S.h) * .32;
      /* 单位球面(淡) */
      H.surface((u, v) => [1.28 * Math.sin(v) * Math.cos(u), 1.28 * Math.cos(v),
                            1.28 * Math.sin(v) * Math.sin(u), 230],
        30, 20, scale, { sat: 45, alpha: .15 });
      const basis = [[1.35, 0, 0], [0, 1.35, 0], [0, 0, 1.35]];
      const cols = ["#f87171", "#4ade80", "#60a5fa"];
      /* 基向量端点的旋转轨迹圆 */
      basis.forEach((b, i) => {
        const trail = Array.from({ length: 73 }, (_, k) =>
          rotAt(b, angle - k / 72 * TAU));
        H.poly3(trail, scale, cols[i], 1.4, true, .32);
        H.line3([0, 0, 0], b, scale, cols[i], 1.6, .30);
      });
      /* 立方体残影 + 本体 */
      const cubeAt = ang => {
        const cube = [];
        for (let i = 0; i < 8; i++)
          cube.push(rotAt([0, 1, 2].map(d => ((i >> d) & 1 ? .62 : -.62)), ang));
        return cube;
      };
      const drawCube = (cube, color, width, alpha) => {
        for (let i = 0; i < 8; i++) for (let d = 0; d < 3; d++) {
          const j = i ^ (1 << d);
          if (j > i) H.line3(cube[i], cube[j], scale, color, width, alpha);
        }
      };
      drawCube(cubeAt(angle - .55), "rgba(148,180,255,.8)", 1.4, .18);
      drawCube(cubeAt(angle - .28), "rgba(190,215,255,.9)", 1.6, .34);
      const cube = cubeAt(angle);
      drawCube(cube, "rgba(240,246,255,.95)", 2.2, .92);
      H.dots3(cube, scale, "#ffe9bd", 3.2);
      basis.forEach((b, i) => {
        const tip = rotAt(b, angle);
        H.line3([0, 0, 0], tip, scale, cols[i], 4, .98);
        const q = H.proj(tip, scale);
        H.halo(q[0], q[1], 26, cols[i], .5);
        H.dot2(q[0], q[1], 4.5, cols[i]);
      });
      /* 生成元轴(辉光) */
      H.glowPoly3([axis.map(x => x * -1.62), axis.map(x => x * 1.62)], scale, "#fbbf24", 2.6);
      const aq = H.proj(axis.map(x => x * 1.72), scale);
      H.label("轴 u", aq[0] + 8, aq[1], "#fde68a", 15);
      const deg = ((angle * 180 / Math.PI) % 360).toFixed(0);
      H.legend([["#fbbf24", "生成元轴 u"], ["#f87171", "旋转标架 e₁e₂e₃"],
                ["#e6ecff", "立方体残影"]]);
      H.caption(`R(θ) = e^{θA}, θ = ${deg}°, tr R = ${(1 + 2 * Math.cos(angle)).toFixed(3)}`,
        "SO(3) 李群:A 反对称(Aᵀ=−A),det R = 1 恒成立,旋转保长保定向");
    },
    standingWave(S, H) {
      const k = S.p, W = 220, Hh = 165;
      const sinX = [], cosY = [], sinD = [];
      for (let i = 0; i < W; i++) sinX.push(Math.sin(k * (i / W - .5) * 6.4));
      for (let j = 0; j < Hh; j++) cosY.push(Math.cos(k * (.5 - j / Hh) * 4.8 * .8));
      for (let i = 0; i < W + Hh; i++)
        sinD.push(Math.sin(k * .7 * ((i / W - .5) * 6.4 + (.5 - 0) * 4.8 - i * 4.8 / Hh)));
      const c1 = Math.cos(S.t * 2.6), c2v = Math.cos(S.t * 2.6 + 1.2);
      const rect = H.pixels(W, Hh, (u, v) => {
        const i = Math.min(W - 1, Math.floor(u * W));
        const j = Math.min(Hh - 1, Math.floor(v * Hh));
        const val = sinX[i] * cosY[j] * c1 + .55 * sinD[i + j] * c2v;
        const a = clamp(Math.abs(val), 0, 1.25);
        /* 波峰暖金、波谷深蓝,振幅越大越亮,近波节泛白 */
        return H.hsv(val > 0 ? 32 - a * 14 : 212 + a * 22, .88 - a * .25,
          clamp(.06 + a * .92, .05, .98));
      }, "sw" + k.toFixed(2) + "," + (S.t % TAU).toFixed(1));
      const [rx, ry, rw, rh] = rect;
      const g = c2();
      g.save(); g.strokeStyle = "rgba(255,255,255,.4)"; g.lineWidth = 1.6;
      g.strokeRect(rx, ry, rw, rh); g.restore();
      /* 主驻波的波节线 sin(kx)=0 */
      g.save(); g.strokeStyle = "rgba(255,255,255,.5)"; g.setLineDash([5, 6]);
      g.lineWidth = 1.3;
      for (let n = -8; n <= 8; n++) {
        const u = .5 + n * Math.PI / (k * 6.4);
        if (u <= 0 || u >= 1) continue;
        g.beginPath(); g.moveTo(rx + u * rw, ry); g.lineTo(rx + u * rw, ry + rh); g.stroke();
      }
      g.restore();
      H.legend([["#ffb84d", "波峰 +A"], ["#4d8dff", "波谷 −A"], ["#ffffff", "波节(虚线)"]]);
      H.caption(`u = 2A·sin(kx)cos(ωt), k = ${k.toFixed(1)}, λ = ${(TAU / k).toFixed(2)}`,
        `当前 cos(ωt) = ${c1.toFixed(2)}:波节纹丝不动,波腹在 ±2A 间往复`);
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
      /* 势垒:渐变 + 斜纹 */
      const bx0 = map(.4, 0)[0], bx1 = map(1.5, 0)[0], by = map(0, 1.05)[1];
      const yBase = map(0, 0)[1];
      const g = c2();
      const bg = g.createLinearGradient(bx0, by, bx1, yBase);
      bg.addColorStop(0, "rgba(251,113,133,.55)");
      bg.addColorStop(1, "rgba(190,40,80,.28)");
      g.save(); g.fillStyle = bg; g.fillRect(bx0, by, bx1 - bx0, yBase - by);
      g.strokeStyle = "rgba(255,190,205,.5)"; g.lineWidth = 1.2;
      g.beginPath(); g.rect(bx0, by, bx1 - bx0, yBase - by); g.clip();
      for (let x = bx0 - (yBase - by); x < bx1; x += 11) {
        g.beginPath(); g.moveTo(x, yBase); g.lineTo(x + (yBase - by), by); g.stroke();
      }
      g.restore();
      H.label("势垒 V₀", (bx0 + bx1) / 2, by - 10, "#fda4af", 15, "center");
      /* 概率统计 */
      let pL = 0, pR = 0, pTot = 0, xMean = 0;
      const probPts = [], rePts = [], imPts = [];
      for (let i = 0; i < N; i++) {
        const x = st.x0 + i * st.dx;
        const prob = st.re[i] ** 2 + st.im[i] ** 2;
        pTot += prob; xMean += x * prob;
        if (x < .4) pL += prob; else if (x > 1.5) pR += prob;
        if (i % 2 === 0) {
          probPts.push(map(x, prob * .95));
          rePts.push(map(x, st.re[i] * .8));
          imPts.push(map(x, st.im[i] * .8));
        }
      }
      xMean /= pTot || 1;
      /* |Ψ|² 填充 */
      g.save(); g.beginPath();
      probPts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
      g.lineTo(probPts[probPts.length - 1][0], yBase);
      g.lineTo(probPts[0][0], yBase); g.closePath();
      const pg = g.createLinearGradient(0, map(0, 1)[1], 0, yBase);
      pg.addColorStop(0, "rgba(251,191,36,.55)");
      pg.addColorStop(1, "rgba(251,191,36,.04)");
      g.fillStyle = pg; g.fill(); g.restore();
      H.polyline2(imPts, "rgba(192,132,252,.75)", 1.7, .8, false);
      H.polyline2(rePts, "rgba(125,211,252,.9)", 1.9, .95, true);
      H.polyline2(probPts, "#fbbf24", 3, 1, true);
      const xm = map(xMean, 0);
      H.line2(xm[0], yBase, xm[0], map(0, .55)[1], "rgba(255,255,255,.55)", 1.4);
      H.label("⟨x⟩", xm[0], map(0, .62)[1], "#ffffff", 14, "center");
      H.legend([["#fbbf24", "|Ψ|² 概率密度"], ["#7dd3fc", "Re Ψ"],
                ["#c084fc", "Im Ψ"], ["#fb7185", "势垒"]]);
      H.caption(`隧穿概率 P(x>1.5) = ${(100 * pR / (pTot || 1)).toFixed(1)}%,反射侧 ${(100 * pL / (pTot || 1)).toFixed(1)}%`,
        `分步傅里叶实算:初始动量 p₀=${S.p.toFixed(1)},⟨x⟩=${xMean.toFixed(2)},总概率守恒`);
    },
    hydrogen(S, H) {
      const idx = clamp(Math.round(S.p), 0, 2);
      const names = ["1s", "2p_z", "3d_z²"];
      const meanR = [1.5, 5, 10.5];
      const st = H.once("hyd" + idx, st => {
        const rnd = mulberry(17 + idx);
        st.pts = []; st.signs = [];
        let guard = 0;
        while (st.pts.length < 3200 && guard++ < 300000) {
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
      const scale = Math.min(S.w, S.h) * .30;
      /* 节面指示:2p 的赤道面 / 3d 的魔角锥面(3cos²θ=1) */
      if (idx === 1) {
        const ringPts = Array.from({ length: 73 }, (_, i) => {
          const u = i / 72 * TAU;
          return [1.35 * Math.cos(u), 0, 1.35 * Math.sin(u)];
        });
        H.poly3(ringPts, scale, "rgba(255,255,255,.5)", 1.6, true, .65);
      } else if (idx === 2) {
        const ca = 1 / Math.sqrt(3), sa = Math.sqrt(2 / 3);
        [1, -1].forEach(sgn => {
          const ringPts = Array.from({ length: 73 }, (_, i) => {
            const u = i / 72 * TAU;
            return [1.55 * sa * Math.cos(u), sgn * 1.55 * ca, 1.55 * sa * Math.sin(u)];
          });
          H.poly3(ringPts, scale, "rgba(255,255,255,.45)", 1.4, true, .6);
        });
      }
      H.dots3(st.pts, scale,
        i => st.signs[i] > 0 ? "rgba(125,211,252,.72)" : "rgba(251,191,36,.72)", 2.1);
      const o = H.proj([0, 0, 0], scale);
      H.halo(o[0], o[1], 52 + 8 * Math.sin(S.t * 2.4), "rgba(255,233,189,.9)", .55);
      H.dot2(o[0], o[1], 5, "#fff7e0");
      H.axes3(scale, 1.5);
      H.legend([["#7dd3fc", "Ψ > 0"], ["#fbbf24", "Ψ < 0"], ["#fff7e0", "原子核"]]);
      H.caption(`氢原子 ${names[idx]}:⟨r⟩ = ${meanR[idx]} a₀`,
        `点密度 ∝ |Ψ|²(${st.pts.length} 个采样点);电子没有轨道,只有概率云`);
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
      const scale = Math.min(S.w, S.h) * .36;
      /* 参考单位球(淡)与赤道环 */
      H.surface((u, v) => [.42 * Math.sin(v) * Math.cos(u), .42 * Math.cos(v),
                            .42 * Math.sin(v) * Math.sin(u), 230],
        28, 18, scale, { sat: 40, alpha: .20 });
      H.surface((u, v) => {
        const Y = legendre(l, m, Math.cos(v)) * Math.cos(m * u);
        const r = .38 + Math.abs(Y) * .85;
        return [r * Math.sin(v) * Math.cos(u), r * Math.cos(v),
                r * Math.sin(v) * Math.sin(u), Y > 0 ? 205 : 28];
      }, 80, 50, scale, { sat: 82 });
      const eq = Array.from({ length: 73 }, (_, i) => {
        const u = i / 72 * TAU;
        return [1.32 * Math.cos(u), 0, 1.32 * Math.sin(u)];
      });
      H.poly3(eq, scale, "rgba(251,191,36,.5)", 1.6, true, .7);
      H.line3([0, -1.45, 0], [0, 1.45, 0], scale, "rgba(230,236,255,.55)", 1.6, .8);
      const o = H.proj([0, 0, 0], scale);
      H.halo(o[0], o[1], 40, "rgba(160,200,255,.7)", .35);
      H.legend([["#4d9fff", "Y > 0"], ["#ff9a3d", "Y < 0"]]);
      H.caption(`Y_${l}^${m}: Δ_{S²}Y = −${l * (l + 1)}Y`,
        `半径 ∝ |Y|;纬向节点 ${l - m} 条、经向节点 ${m} 条——球面上的驻波本征函数`);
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
      let vmax = -9, vmin = 9, vsum = 0;
      for (let i = 0; i < W * Hh; i++) {
        const v = st.grid[i];
        vmax = Math.max(vmax, v); vmin = Math.min(vmin, v); vsum += v;
        const c = H.hsv(v > 0 ? 16 - clamp(v, 0, 1.4) * 13 : 215,
          .88, clamp(.06 + Math.abs(v), .06, .98));
        img.data[i * 4] = c[0]; img.data[i * 4 + 1] = c[1];
        img.data[i * 4 + 2] = c[2]; img.data[i * 4 + 3] = 255;
      }
      g.putImageData(img, 0, 0);
      const dw = Math.min(S.w - 150, (S.h - 120) * W / Hh), dh = dw * Hh / W;
      const ox = (S.w - dw) / 2 - 26, oy = 40;
      const gg = c2();
      gg.save(); gg.imageSmoothingEnabled = true;
      gg.shadowColor = "rgba(255,120,50,.45)"; gg.shadowBlur = 26;
      gg.drawImage(st.off, ox, oy, dw, dh);
      gg.shadowBlur = 0;
      gg.strokeStyle = "rgba(255,255,255,.4)"; gg.lineWidth = 1.6;
      gg.strokeRect(ox, oy, dw, dh);
      /* 等温线:与阈值相交的格点 */
      gg.fillStyle = "rgba(255,255,255,.55)";
      const cellW = dw / W, cellH = dh / Hh;
      for (let y = 1; y < Hh - 1; y++) for (let x = 1; x < W - 1; x++) {
        const v = st.grid[y * W + x], vr = st.grid[y * W + x + 1];
        for (const th of [.15, .45, .8])
          if ((v - th) * (vr - th) < 0)
            gg.fillRect(ox + x * cellW, oy + y * cellH, 1.8, 1.8);
      }
      gg.restore();
      colorbar(H, ox + dw + 22, oy + 6, dh - 12,
        [[0, "#ff3d00"], [.45, "#ffb84d"], [.72, "#1c2a52"], [1, "#3d6bff"]],
        "+1.4 热", "−1 冷");
      H.caption(`∂ₜu = κΔu, κ = ${S.p.toFixed(2)}:最高温 ${vmax.toFixed(2)},平均 ${(vsum / (W * Hh)).toFixed(3)}`,
        "热量自发从高温流向低温,尖峰只会被抹平、永不自发变尖——时间之箭");
    },
    waveEq(S, H) {
      const W = 120, Hh = 88;
      const st = H.once("wave", st => {
        st.u = new Float32Array(W * Hh);
        st.prev = new Float32Array(W * Hh);
        st.off = document.createElement("canvas");
        st.off.width = W; st.off.height = Hh;
      });
      const sx = W / 2 + Math.sin(S.t * 1.3) * 18, sy = Hh / 2;
      if (S.playing) {
        const c = clamp(S.p, .1, .48);
        for (let step = 0; step < 2; step++) {
          const src = st.u, prev = st.prev, dst = new Float32Array(W * Hh);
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
      let energy = 0, amp = 0;
      for (let i = 0; i < W * Hh; i++) {
        const raw = st.u[i];
        energy += raw * raw; amp = Math.max(amp, Math.abs(raw));
        const v = clamp(raw * 1.6, -1, 1);
        const c = H.hsv(v > 0 ? 198 - Math.abs(v) * 30 : 272,
          .85, clamp(.05 + Math.abs(v), .05, .98));
        img.data[i * 4] = c[0]; img.data[i * 4 + 1] = c[1];
        img.data[i * 4 + 2] = c[2]; img.data[i * 4 + 3] = 255;
      }
      g.putImageData(img, 0, 0);
      const dw = Math.min(S.w - 150, (S.h - 120) * W / Hh), dh = dw * Hh / W;
      const ox = (S.w - dw) / 2 - 26, oy = 40;
      const gg = c2();
      gg.save(); gg.imageSmoothingEnabled = true;
      gg.shadowColor = "rgba(80,160,255,.4)"; gg.shadowBlur = 24;
      gg.drawImage(st.off, ox, oy, dw, dh);
      gg.shadowBlur = 0;
      gg.strokeStyle = "rgba(255,255,255,.4)"; gg.lineWidth = 1.6;
      gg.strokeRect(ox, oy, dw, dh);
      gg.restore();
      /* 波源标记 + 扩散波前环 */
      const px = ox + sx / W * dw, py = oy + sy / Hh * dh;
      for (let i = 0; i < 3; i++) {
        const rr = fract(S.t * .45 + i / 3) * dw * .42;
        ring(px, py, rr, "rgba(190,230,255,.8)", 1.6, .4 * (1 - rr / (dw * .42)));
      }
      H.halo(px, py, 34, "rgba(255,240,200,.9)", .6);
      H.dot2(px, py, 5, "#fff7e0");
      colorbar(H, ox + dw + 22, oy + 6, dh - 12,
        [[0, "#54d8ff"], [.5, "#101a3a"], [1, "#a855f7"]], "波峰", "波谷");
      H.caption(`∂ₜₜu = c²Δu, c = ${S.p.toFixed(2)}:最大振幅 ${amp.toFixed(2)},Σu² = ${energy.toFixed(1)}`,
        "移动波源激起涟漪,在边界反射并与自身干涉;与热方程不同,波会往返振荡");
    },
    maxwell(S, H) {
      const lambda = S.p, scale = Math.min(S.w, S.h) * .30;
      H.line3([-2.2, 0, 0], [2.2, 0, 0], scale, "rgba(230,236,255,.5)", 2);
      /* 波前圆盘(等相位面) */
      for (let k = 0; k < 5; k++) {
        const x = -1.9 + k * (lambda * .92) + fract(S.t * .51) * lambda * .92;
        if (x > 2.2) continue;
        const discPts = Array.from({ length: 49 }, (_, i) => {
          const a = i / 48 * TAU;
          return [x, .92 * Math.cos(a), .92 * Math.sin(a)];
        });
        H.poly3(discPts, scale, "rgba(160,200,255,.4)", 1.2, true, .4);
      }
      const ePts = [], bPts = [];
      for (let i = 0; i <= 170; i++) {
        const x = lerp(-2.1, 2.1, i / 170);
        const ph = TAU * x / lambda - S.t * 3.2;
        ePts.push([x, Math.sin(ph) * .85, 0]);
        bPts.push([x, 0, Math.sin(ph) * .85]);
      }
      H.glowPoly3(ePts, scale, "#38bdf8", 3.2);
      H.glowPoly3(bPts, scale, "#fb7185", 3.2);
      for (let i = 0; i <= 18; i++) {
        const x = lerp(-2.1, 2.1, i / 18);
        const ph = TAU * x / lambda - S.t * 3.2, a = Math.sin(ph) * .85;
        const o = H.proj([x, 0, 0], scale);
        const pe = H.proj([x, a, 0], scale), pb = H.proj([x, 0, a], scale);
        if (Math.abs(a) > .12) {
          H.arrow2(o[0], o[1], pe[0] - o[0], pe[1] - o[1], "rgba(56,189,248,.9)", 2.2);
          H.arrow2(o[0], o[1], pb[0] - o[0], pb[1] - o[1], "rgba(251,113,133,.9)", 2.2);
        }
      }
      /* 光子流 + 坡印廷矢量方向 */
      for (let i = 0; i < 9; i++) {
        const x = -2.1 + fract(S.t * .24 + i / 9) * 4.2;
        const q = H.proj([x, 0, 0], scale);
        H.halo(q[0], q[1], 20, "rgba(255,233,189,.9)", .55);
        H.dot2(q[0], q[1], 3, "#fff7e0", false);
      }
      const k0 = H.proj([1.55, -1.15, 0], scale), k1 = H.proj([2.25, -1.15, 0], scale);
      H.arrow2(k0[0], k0[1], k1[0] - k0[0], k1[1] - k0[1], "#fbbf24", 3);
      H.label("S = E×B/μ₀", k1[0] + 8, k1[1] + 5, "#fde68a", 15);
      H.legend([["#38bdf8", "电场 E"], ["#fb7185", "磁场 B"], ["#fbbf24", "能流 S"]]);
      H.caption(`λ = ${lambda.toFixed(1)}, k = 2π/λ = ${(TAU / lambda).toFixed(2)}, ω = ck`,
        "变化的电场生磁场、变化的磁场生电场,彼此感生以光速 c 自我传播");
    },
    blackHole(S, H) {
      const incl = S.p;
      const cx = S.w / 2, cy = S.h / 2, R = Math.min(S.h * .30, S.w * .24);
      const g = c2();
      const st = H.once("bh", st => {
        const rnd = mulberry(88);
        st.disk = Array.from({ length: 780 }, () => {
          const rr = 1.22 + Math.pow(rnd(), 1.6) * 2.15;
          return { rr, ph: rnd() * TAU, sz: .7 + rnd() * 2.1, tw: rnd() * TAU };
        });
        st.stars = Array.from({ length: 190 }, () => ({
          x: rnd(), y: rnd(), r: .5 + rnd() * 1.5, ph: rnd() * TAU,
        }));
        st.jet = Array.from({ length: 90 }, () => ({
          u: rnd(), off: (rnd() - .5), side: rnd() < .5 ? -1 : 1, sp: .5 + rnd() * .8,
        }));
      });
      /* 引力透镜背景星光:近中心被径向推开并拉成弧 */
      for (const s of st.stars) {
        let x = s.x * S.w, y = s.y * S.h;
        const dx = x - cx, dy = y - cy;
        const d = Math.hypot(dx, dy) || 1;
        const bend = 1 + (R * 1.15) ** 2 / (d * d + (R * .8) ** 2) * .55;
        x = cx + dx * bend; y = cy + dy * bend;
        if (d < R * 1.02) continue;
        const tw = .55 + .45 * Math.sin(S.t * 2 + s.ph);
        H.dot2(x, y, s.r, `rgba(214,232,255,${.75 * tw})`, false);
      }
      /* 相对论喷流:渐变锥 + 粒子流 */
      for (const side of [-1, 1]) {
        const tipY = cy + side * R * 2.9, baseY = cy + side * R * .55;
        const jg = g.createLinearGradient(cx, baseY, cx, tipY);
        jg.addColorStop(0, "rgba(165,220,255,.55)");
        jg.addColorStop(.5, "rgba(96,150,255,.20)");
        jg.addColorStop(1, "rgba(96,150,255,0)");
        g.save(); g.fillStyle = jg; g.globalCompositeOperation = "lighter";
        g.beginPath();
        g.moveTo(cx - R * .16, baseY);
        g.lineTo(cx + side * R * .30, tipY);
        g.lineTo(cx + side * R * .52, tipY);
        g.lineTo(cx + R * .16, baseY);
        g.closePath(); g.fill(); g.restore();
      }
      for (const p of st.jet) {
        const u = fract(p.u + S.t * .30 * p.sp);
        const y = cy + p.side * (R * .6 + u * R * 2.3);
        const x = cx + p.side * u * R * .4 + p.off * R * (.10 + u * .30);
        H.dot2(x, y, 1.6 * (1 - u) + .6, `rgba(190,228,255,${.85 * (1 - u)})`, false);
      }
      /* 吸积盘辉光椭圆(底层) */
      g.save(); g.globalCompositeOperation = "lighter";
      for (let i = 0; i < 7; i++) {
        const rr = R * (1.35 + i * .30);
        g.strokeStyle = hsl(26 + i * 6, 95, 52, .10);
        g.lineWidth = R * .30;
        g.beginPath();
        g.ellipse(cx, cy, rr * 1.5, rr * incl, 0, 0, TAU);
        g.stroke();
      }
      g.restore();
      /* 吸积盘粒子:开普勒角速度 ω∝r^(−3/2),分远/近两半绘制 */
      const drawDisk = front => {
        for (const p of st.disk) {
          const ang = p.ph + S.t * 2.6 * Math.pow(p.rr, -1.5);
          const sn = Math.sin(ang);
          if ((sn > 0) !== front) continue;
          const x = cx + Math.cos(ang) * p.rr * R * 1.5;
          const y = cy + sn * p.rr * R * incl;
          /* 多普勒:左侧朝向我们增亮偏蓝,右侧远离变暗偏红 */
          const dop = .5 - .5 * Math.cos(ang);
          const heat = clamp(1.25 - (p.rr - 1.22) * .42, .25, 1.2);
          const light = clamp(16 + dop * 46 * heat + heat * 22, 10, 88);
          const hue = 14 + dop * 26 + (p.rr - 1.22) * 7;
          g.fillStyle = hsl(hue, 96, light, .92);
          g.beginPath();
          g.arc(x, y, p.sz * (0.75 + heat * .55), 0, TAU);
          g.fill();
        }
      };
      drawDisk(false);
      /* 事件视界阴影 + 光子环 */
      H.halo(cx, cy, R * 2.1, "rgba(255,150,60,.75)", .5);
      const grad = g.createRadialGradient(cx, cy, R * .55, cx, cy, R * 1.42);
      grad.addColorStop(0, "rgba(0,0,0,1)");
      grad.addColorStop(.70, "rgba(0,0,0,.98)");
      grad.addColorStop(.84, "rgba(20,8,2,.92)");
      grad.addColorStop(.93, "rgba(255,170,80,.40)");
      grad.addColorStop(1, "rgba(255,120,40,0)");
      g.save(); g.fillStyle = grad;
      g.beginPath(); g.arc(cx, cy, R * 1.42, 0, TAU); g.fill();
      g.restore();
      ring(cx, cy, R * 1.10, "rgba(255,214,150,.55)", 7, .5);
      ring(cx, cy, R * 1.045, "rgba(255,244,220,.98)", 2.8, 1);
      ring(cx, cy, R * 1.22, "rgba(255,170,90,.35)", 2, .8);
      /* 盘面被透镜弯到阴影上方的像(上下两道弧) */
      for (const side of [-1, 1]) {
        g.save(); g.globalCompositeOperation = "lighter";
        g.strokeStyle = "rgba(255,190,110,.5)"; g.lineWidth = R * .13;
        g.beginPath();
        g.ellipse(cx, cy + side * R * .10, R * 1.30, R * .98, 0,
          side < 0 ? Math.PI * 1.12 : Math.PI * .12,
          side < 0 ? Math.PI * 1.88 : Math.PI * .88);
        g.stroke(); g.restore();
      }
      drawDisk(true);
      H.legend([["#ffd9a0", "光子环 1.5 r_s"], ["#ff9a3d", "吸积盘(左亮=多普勒)"],
                ["#a5dcff", "相对论喷流"]]);
      H.caption("r_s = 2GM/c²,光子球 1.5 r_s,最内稳定圆轨道 3 r_s",
        "阴影边缘是光也逃不出的界线;盘的远侧被引力透镜弯到阴影上下方");
    },
    lensing(S, H) {
      const beta = S.p;
      const cx = S.w / 2, cy = S.h / 2, R = Math.min(S.h * .36, 260);
      const g = c2();
      const thetaE = .62;
      /* 背景星场被透镜径向推开 + 切向拉伸 */
      const rnd = mulberry(3);
      for (let i = 0; i < 230; i++) {
        const x = rnd() * S.w, y = rnd() * S.h;
        const dx = (x - cx) / R, dy = (y - cy) / R;
        const r2 = dx * dx + dy * dy;
        const f = r2 > .02 ? 1 + .30 / (r2 + .25) : 1;
        const px = cx + dx * R * f, py = cy + dy * R * f;
        const stretch = clamp(.30 / (r2 + .25), 0, 1.4);
        const ang = Math.atan2(py - cy, px - cx) + Math.PI / 2;
        const len = 2 + stretch * 7;
        H.line2(px - Math.cos(ang) * len / 2, py - Math.sin(ang) * len / 2,
          px + Math.cos(ang) * len / 2, py + Math.sin(ang) * len / 2,
          "rgba(207,228,255,.6)", 1.5);
      }
      /* 中央透镜星系:辉光 + 旋臂点 */
      H.halo(cx, cy, R * .62, "rgba(251,191,36,.8)", .55);
      const grad = g.createRadialGradient(cx, cy, 4, cx, cy, R * .34);
      grad.addColorStop(0, "rgba(255,246,224,.98)");
      grad.addColorStop(.5, "rgba(251,191,36,.55)");
      grad.addColorStop(1, "rgba(251,191,36,0)");
      g.save(); g.fillStyle = grad;
      g.beginPath(); g.arc(cx, cy, R * .34, 0, TAU); g.fill(); g.restore();
      const rnd2 = mulberry(21);
      for (let i = 0; i < 130; i++) {
        const u = rnd2(), a = u * 5.2 + (rnd2() < .5 ? 0 : Math.PI) + S.t * .05;
        const rr = R * .30 * u;
        H.dot2(cx + Math.cos(a) * rr * 1.25, cy + Math.sin(a) * rr * .8,
          1.5, "rgba(255,236,200,.8)", false);
      }
      /* 爱因斯坦环:β 越小越亮越完整 */
      const ringAlpha = clamp(1.15 - beta * 1.15, .16, 1);
      ring(cx, cy, R * thetaE, "rgba(251,191,36,.35)", 9, ringAlpha * .5);
      ring(cx, cy, R * thetaE, "#ffd97a", 2.8, ringAlpha, beta > .45 ? [7, 7] : undefined);
      H.label("爱因斯坦环 θ_E", cx + R * thetaE * .72, cy - R * thetaE * .72 - 8,
        "#fde68a", 14);
      /* 双像与放大率 */
      const disc = Math.sqrt(beta * beta + 4 * thetaE * thetaE);
      const t1 = (beta + disc) / 2, t2 = (beta - disc) / 2;
      const mu = t => Math.abs(1 / (1 - Math.pow(thetaE / t, 4)));
      const m1 = mu(t1), m2 = mu(t2);
      H.halo(cx + t1 * R, cy, 44, "rgba(125,211,252,.9)", .6);
      H.dot2(cx + t1 * R, cy, 6 + Math.min(6, m1 * 2.4), "#7dd3fc");
      H.halo(cx + t2 * R, cy, 36, "rgba(251,113,133,.9)", .55);
      H.dot2(cx + t2 * R, cy, 5 + Math.min(5, m2 * 2.4), "#fb7185");
      H.label("像 1", cx + t1 * R + 16, cy - 12, "#bae6fd", 15);
      H.label("像 2", cx + t2 * R - 48, cy - 12, "#fda4af", 15);
      H.line2(cx, cy, cx + beta * R, cy, "rgba(255,255,255,.4)", 1.4);
      H.dot2(cx + beta * R, cy, 3.5, "#ffffff", false);
      H.label("源真实位置 β", cx + beta * R, cy + 26, "#e6ecff", 13.5, "center");
      H.caption(`β = ${beta.toFixed(2)}, θ₁ = ${t1.toFixed(2)}, θ₂ = ${t2.toFixed(2)}`,
        `放大率 |μ₁|=${m1.toFixed(2)},|μ₂|=${m2.toFixed(2)};β→0 时双像连成完整光环`);
    },
    geodesics(S, H) {
      const scale = Math.min(S.w, S.h) * .34;
      H.surface((u, v) => [1.2 * Math.sin(v) * Math.cos(u), 1.2 * Math.cos(v),
                            1.2 * Math.sin(v) * Math.sin(u), 220],
        56, 34, scale, { sat: 50, alpha: .40 });
      /* 经纬网 + 赤道 */
      for (let k = 0; k < 6; k++) {
        const lon = k * Math.PI / 6;
        const pts = Array.from({ length: 61 }, (_, i) => {
          const v = i / 60 * TAU;
          return [1.205 * Math.sin(v) * Math.cos(lon), 1.205 * Math.cos(v),
                  1.205 * Math.sin(v) * Math.sin(lon)];
        });
        H.poly3(pts, scale, "rgba(160,200,255,.3)", 1, true, .45);
      }
      const eq = Array.from({ length: 73 }, (_, i) => {
        const u = i / 72 * TAU;
        return [1.205 * Math.cos(u), 0, 1.205 * Math.sin(u)];
      });
      H.poly3(eq, scale, "rgba(251,191,36,.6)", 1.8, true, .8);
      const count = 12, spread = S.p;
      const sMax = Math.PI * (1 + spread * .12);
      for (let k = 0; k < count; k++) {
        const dirAngle = k / count * TAU;
        const dir = [Math.cos(dirAngle), 0, Math.sin(dirAngle)];
        const pts = [];
        for (let i = 0; i <= 110; i++) {
          const s = i / 110 * sMax;
          pts.push([0, 1, 2].map(m =>
            (Math.cos(s) * [0, 1, 0][m] + Math.sin(s) * dir[m]) * 1.23));
        }
        const col = hsl(190 + k * 360 / count, 88, 66);
        H.poly3(pts, scale, col, 5.5, false, .14);
        H.poly3(pts, scale, col, 2.2, false, .92);
        const px = pts.map(p => H.proj(p, scale));
        pulse(H, px, S.t * .13 + k / count, col, 3.2);
      }
      const np = H.proj([0, 1.23, 0], scale), sp = H.proj([0, -1.23, 0], scale);
      H.halo(np[0], np[1], 34, "rgba(255,255,255,.9)", .55);
      H.halo(sp[0], sp[1], 40 + 7 * Math.sin(S.t * 2.6), "rgba(251,191,36,.95)", .65);
      H.dots3([[0, 1.23, 0]], scale, "#ffffff", 6);
      H.dots3([[0, -1.23, 0]], scale, "#fbbf24", 6);
      H.label("北极出发", np[0] + 14, np[1] - 6, "#ffffff", 14.5);
      H.label("南极汇聚", sp[0] + 14, sp[1] + 16, "#fde68a", 14.5);
      H.caption(`ẍ^μ + Γ^μ_{αβ}ẋ^αẋ^β = 0,已行进 ${(sMax * 180 / Math.PI).toFixed(0)}°`,
        `${count} 条测地线从北极出发,行满 180° 必在对极点重新汇聚——弯曲空间的「直线」`);
    },
    brownian(S, H) {
      const count = Math.round(S.p);
      const st = H.once("brown" + count, st => {
        st.walkers = Array.from({ length: count }, () => [[0, 0]]);
        st.msd = [];
      });
      const stepLen = .055;
      if (S.playing) {
        for (const w of st.walkers) {
          const lastP = w[w.length - 1];
          const a = Math.random() * TAU;
          w.push([lastP[0] + Math.cos(a) * stepLen, lastP[1] + Math.sin(a) * stepLen]);
          if (w.length > 700) w.shift();
        }
        const msd = st.walkers.reduce((s, w) => {
          const p = w[w.length - 1]; return s + p[0] ** 2 + p[1] ** 2;
        }, 0) / count;
        st.msd.push(msd);
        if (st.msd.length > 700) st.msd.shift();
      }
      const R = Math.min(S.h * .40, S.w * .30), cx = S.w * .38, cy = S.h / 2;
      const steps = st.walkers[0].length - 1;
      const theory = steps * stepLen * stepLen;
      /* 理论 RMS 圆 */
      ring(cx, cy, Math.sqrt(theory) * R, "rgba(251,191,36,.75)", 2, .9, [7, 6]);
      H.label("理论 RMS √(E‖B_t‖²)", cx + Math.sqrt(theory) * R * .72,
        cy - Math.sqrt(theory) * R * .72 - 6, "#fde68a", 13.5);
      /* 轨迹:按年龄分段渐隐 */
      st.walkers.forEach((w, i) => {
        const col = hsl(i * 360 / count, 84, 66);
        const chunks = 6, n = w.length;
        for (let c = 0; c < chunks; c++) {
          const a0 = Math.floor(c / chunks * n), a1 = Math.ceil((c + 1) / chunks * n);
          if (a1 - a0 < 2) continue;
          const pts = [];
          for (let k = a0; k < a1; k += 2)
            pts.push([cx + w[k][0] * R, cy - w[k][1] * R]);
          pts.push([cx + w[a1 - 1][0] * R, cy - w[a1 - 1][1] * R]);
          H.polyline2(pts, col, 1.7, .10 + .75 * (c + 1) / chunks, c === chunks - 1);
        }
        const head = w[w.length - 1];
        H.dot2(cx + head[0] * R, cy - head[1] * R, 3.4, col);
      });
      H.halo(cx, cy, 30, "rgba(255,255,255,.85)", .5);
      H.dot2(cx, cy, 5, "#ffffff");
      /* MSD 面板:实测 vs 理论直线 */
      const gx = S.w * .66, gy = S.h * .16, gw = S.w * .29, gh = S.h * .46;
      const g = c2();
      g.save();
      g.fillStyle = "rgba(8,12,28,.72)";
      g.strokeStyle = "rgba(255,255,255,.16)"; g.lineWidth = 1;
      g.beginPath(); g.roundRect(gx, gy, gw, gh, 13); g.fill(); g.stroke();
      g.restore();
      const yMax = Math.max(2.4, theory * 1.25);
      const px = i => gx + 14 + i / 700 * (gw - 28);
      const py = v => gy + gh - 16 - clamp(v / yMax, 0, 1) * (gh - 56);
      H.line2(px(0), py(0), px(700), py(700 * stepLen * stepLen),
        "rgba(255,255,255,.55)", 1.6);
      const msdPts = st.msd.map((v, i) => [px(i), py(v)]);
      if (msdPts.length > 1) H.polyline2(msdPts, "#fbbf24", 2.8, 1, true);
      H.label("均方位移 E‖B_t‖²", gx + 14, gy + 26, "#fde68a", 15);
      H.label("白线 = 理论 d·t", gx + 14, gy + 48, "#a7aecb", 13);
      const emp = st.msd.length ? st.msd[st.msd.length - 1] : 0;
      H.caption(`${count} 条路径,步数 ${steps}:实测 MSD = ${emp.toFixed(3)}`,
        `理论 E‖B_t‖² = ${theory.toFixed(3)}(每步 ${stepLen});单条不可测,系综严格线性`);
    },
    monteCarlo(S, H) {
      const st = H.once("mc", st => {
        st.pts = []; st.inside = 0; st.total = 0; st.hist = [];
      });
      let fresh = [];
      if (S.playing) {
        const batch = Math.round(S.p);
        for (let i = 0; i < batch; i++) {
          const x = Math.random() * 2 - 1, y = Math.random() * 2 - 1;
          const inside = x * x + y * y <= 1;
          if (inside) st.inside++;
          st.total++;
          st.pts.push([x, y, inside]);
          if (st.pts.length > 3600) st.pts.shift();
          fresh.push([x, y]);
        }
        if (st.total > 0) {
          st.hist.push(4 * st.inside / st.total);
          if (st.hist.length > 420) st.hist.shift();
        }
      }
      const R = Math.min(S.h * .40, S.w * .29), cx = S.w * .34, cy = S.h / 2;
      const g = c2();
      /* 圆内渐变底 + 方框 */
      const cg = g.createRadialGradient(cx, cy, 4, cx, cy, R);
      cg.addColorStop(0, "rgba(56,189,248,.20)");
      cg.addColorStop(1, "rgba(56,189,248,.05)");
      g.save(); g.fillStyle = cg;
      g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.fill();
      g.strokeStyle = "rgba(230,236,255,.55)"; g.lineWidth = 2;
      g.strokeRect(cx - R, cy - R, R * 2, R * 2);
      g.strokeStyle = "#fbbf24"; g.lineWidth = 2.8;
      g.shadowColor = "rgba(251,191,36,.8)"; g.shadowBlur = 14;
      g.beginPath(); g.arc(cx, cy, R, 0, TAU); g.stroke();
      g.restore();
      for (const [x, y, inside] of st.pts)
        H.rect(cx + x * R - 1.4, cy - y * R - 1.4, 2.8, 2.8,
          inside ? "rgba(86,204,255,.8)" : "rgba(251,113,133,.55)");
      for (const [x, y] of fresh)
        H.dot2(cx + x * R, cy - y * R, 3.2, "#ffffff", false);
      const est = st.total ? 4 * st.inside / st.total : 0;
      const err = est - Math.PI;
      const se = st.total ? 4 * Math.sqrt(Math.max(0, (st.inside / st.total) *
        (1 - st.inside / st.total)) / st.total) : 0;
      /* 收敛曲线面板 */
      const gx = S.w * .63, gy = S.h * .14, gw = S.w * .32, gh = S.h * .40;
      g.save();
      g.fillStyle = "rgba(8,12,28,.72)";
      g.strokeStyle = "rgba(255,255,255,.16)"; g.lineWidth = 1;
      g.beginPath(); g.roundRect(gx, gy, gw, gh, 13); g.fill(); g.stroke();
      g.restore();
      H.label(`π ≈ ${est.toFixed(5)}`, gx + 18, gy + 44, "#fde68a", 32);
      H.label(`误差 ${err >= 0 ? "+" : ""}${err.toFixed(5)} · 标准误 ±${se.toFixed(4)}`,
        gx + 18, gy + 72, "#a7aecb", 14.5);
      const yLo = Math.PI - .14, yHi = Math.PI + .14;
      const py = v => gy + gh - 18 - clamp((v - yLo) / (yHi - yLo), 0, 1) * (gh - 104);
      H.line2(gx + 16, py(Math.PI), gx + gw - 16, py(Math.PI),
        "rgba(255,255,255,.6)", 1.6);
      H.label("π", gx + gw - 34, py(Math.PI) - 8, "#ffffff", 15);
      const histPts = st.hist.map((v, i) =>
        [gx + 16 + i / 420 * (gw - 32), py(v)]);
      if (histPts.length > 1) H.polyline2(histPts, "#56ccff", 2.6, 1, true);
      H.label(`圆内 ${st.inside} · 圆外 ${st.total - st.inside}`, gx + 18, gy + 96, "#8fd8ff", 14);
      H.caption(`π̂ = 4·N_in/N = ${est.toFixed(5)}(N = ${st.total})`,
        "随机撒点用面积比估计 π:误差按 1/√N 收缩——用随机性换取确定性");
    },
    cellularAutomaton(S, H) {
      const rules = [30, 90, 110, 150, 54, 106];
      const rule = rules[clamp(Math.round(S.p), 0, rules.length - 1)];
      const W = 171, rows = 118;
      const st = H.once("ca" + rule, st => {
        let row = new Uint8Array(W); row[Math.floor(W / 2)] = 1;
        st.grid = [row];
        st.counts = [1];
        for (let r = 1; r < rows; r++) {
          const next = new Uint8Array(W);
          let cnt = 0;
          for (let i = 0; i < W; i++) {
            const code = row[(i - 1 + W) % W] * 4 + row[i] * 2 + row[(i + 1) % W];
            next[i] = (rule >> code) & 1;
            cnt += next[i];
          }
          st.grid.push(next); st.counts.push(cnt); row = next;
        }
      });
      const cell = Math.min((S.w - 170) / W, (S.h - 115) / rows);
      const ox = (S.w - cell * W) / 2 - 34, oy = 40;
      const reveal = Math.floor((S.t * 26) % (rows + 24));
      const g = c2();
      g.save();
      g.fillStyle = "rgba(8,12,28,.55)";
      g.fillRect(ox - 8, oy - 8, cell * W + 16, cell * rows + 16);
      for (let r = 0; r <= Math.min(reveal, rows - 1); r++) {
        const freshRow = r > reveal - 3;
        g.fillStyle = hsl(198 + r * 1.15, 88, freshRow ? 76 : 60);
        const row = st.grid[r];
        for (let i = 0; i < W; i++)
          if (row[i]) g.fillRect(ox + i * cell, oy + r * cell,
            Math.max(1, cell - .5), Math.max(1, cell - .5));
      }
      g.restore();
      if (reveal < rows)
        H.line2(ox - 8, oy + reveal * cell, ox + cell * W + 8, oy + reveal * cell,
          "rgba(255,240,200,.85)", 2);
      /* 右侧:规则表 + 每行活细胞数 */
      const rx = ox + cell * W + 30;
      H.label("规则 " + rule, rx, oy + 16, "#fde68a", 19);
      for (let code = 7; code >= 0; code--) {
        const yy = oy + 34 + (7 - code) * 26;
        for (let b = 0; b < 3; b++) {
          const bit = (code >> (2 - b)) & 1;
          H.rect(rx + b * 17, yy, 14, 14,
            bit ? "rgba(86,204,255,.95)" : "rgba(70,85,130,.5)");
        }
        H.label("→", rx + 56, yy + 13, "#a7aecb", 14);
        H.rect(rx + 78, yy, 14, 14,
          ((rule >> code) & 1) ? "#fbbf24" : "rgba(70,85,130,.5)");
      }
      const shown = Math.min(reveal + 1, rows);
      const live = st.counts.slice(0, shown).reduce((a, b) => a + b, 0);
      const density = shown ? live / (shown * W) : 0;
      H.caption(`元胞自动机规则 ${rule}:已生成 ${shown} 行,活细胞密度 ${(density * 100).toFixed(1)}%`,
        "每格只看左右邻居三格,却涌现出复杂图案;规则 110 已被证明图灵完备");
    },
    gameOfLife(S, H) {
      const W = 104, Hh = 72;
      const st = H.once("life" + S.p.toFixed(2), st => {
        const rnd = mulberry(64);
        st.grid = new Uint8Array(W * Hh);
        st.age = new Uint16Array(W * Hh);
        for (let i = 0; i < W * Hh; i++) {
          st.grid[i] = rnd() < S.p ? 1 : 0;
          st.age[i] = st.grid[i];
        }
        const glider = [[1, 0], [2, 1], [0, 2], [1, 2], [2, 2]];
        glider.forEach(([x, y]) => { st.grid[(8 + y) * W + 8 + x] = 1; });
        st.gen = 0; st.hist = [];
      });
      if (S.playing && S.frame % 4 === 0) {
        const src = st.grid, dst = new Uint8Array(W * Hh);
        let pop = 0;
        for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) {
          let n = 0;
          for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
            if (!dx && !dy) continue;
            n += src[((y + dy + Hh) % Hh) * W + ((x + dx + W) % W)];
          }
          const alive = src[y * W + x];
          const next = (alive && (n === 2 || n === 3)) || (!alive && n === 3) ? 1 : 0;
          dst[y * W + x] = next;
          st.age[y * W + x] = next ? (alive ? st.age[y * W + x] + 1 : 1) : 0;
          pop += next;
        }
        st.grid = dst; st.gen++;
        st.hist.push(pop);
        if (st.hist.length > 300) st.hist.shift();
      }
      const cell = Math.min((S.w - 250) / W, (S.h - 140) / Hh);
      const ox = (S.w - cell * W) / 2, oy = 34;
      const g = c2();
      g.save();
      g.fillStyle = "rgba(8,14,24,.55)";
      g.fillRect(ox - 8, oy - 8, cell * W + 16, cell * Hh + 16);
      let pop = 0;
      /* 按年龄分桶:新生亮白→青→绿→金(长寿) */
      const buckets = [[], [], [], []];
      for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) {
        const i = y * W + x;
        if (!st.grid[i]) continue;
        pop++;
        const a = st.age[i];
        buckets[a <= 1 ? 0 : a <= 4 ? 1 : a <= 14 ? 2 : 3].push([x, y]);
      }
      const bucketCols = ["#eafff2", "#5eead4", "#4ade80", "#fbbf24"];
      buckets.forEach((list, bi) => {
        g.fillStyle = bucketCols[bi];
        if (bi === 0) { g.shadowColor = "#a7f3d0"; g.shadowBlur = 7; }
        else g.shadowBlur = 0;
        for (const [x, y] of list)
          g.fillRect(ox + x * cell, oy + y * cell,
            Math.max(1, cell - .7), Math.max(1, cell - .7));
      });
      g.restore();
      /* 种群曲线 */
      if (st.hist.length > 1) {
        const hx = ox, hy = oy + cell * Hh + 22, hw = cell * W, hh = 34;
        const hMax = Math.max(...st.hist, 10);
        const pts = st.hist.map((v, i) =>
          [hx + i / 300 * hw, hy + hh - v / hMax * hh]);
        H.polyline2(pts, "#4ade80", 2.2, .95, true);
        H.label("种群", hx + hw + 8, hy + hh, "#bbf7d0", 13);
      }
      H.legend([["#eafff2", "新生"], ["#4ade80", "存活"], ["#fbbf24", "长寿结构"]]);
      H.caption(`B3/S23:第 ${st.gen} 代,存活 ${pop} 个细胞(${(100 * pop / (W * Hh)).toFixed(1)}%)`,
        "三条规则涌现滑翔机、振荡器与繁殖器——简单规则,复杂世界");
    },
    svd(S, H) {
      const shear = S.p;
      const A = [[1.25, shear], [.35, .8]];
      const apply = p => [A[0][0] * p[0] + A[0][1] * p[1], A[1][0] * p[0] + A[1][1] * p[1]];
      const map = H.axes2(-2.9, 2.9, -2.2, 2.2);
      for (let k = -3; k <= 3; k++) {
        const ptsH = [], ptsV = [];
        for (let i = 0; i <= 40; i++) {
          const s = lerp(-2.4, 2.4, i / 40);
          ptsH.push(apply([s, k * .6])); ptsV.push(apply([k * .6, s]));
        }
        drawPts(map, ptsH, "rgba(125,211,252,.4)", 1.4, .8);
        drawPts(map, ptsV, "rgba(251,191,36,.4)", 1.4, .8);
      }
      const circ = [], ell = [];
      for (let i = 0; i <= 130; i++) {
        const a = i / 130 * TAU;
        circ.push([Math.cos(a), Math.sin(a)]);
        ell.push(apply([Math.cos(a), Math.sin(a)]));
      }
      /* 椭圆填充 */
      const g = c2();
      g.save(); g.beginPath();
      ell.forEach((p, i) => {
        const [px, py] = map(p[0], p[1]);
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      });
      g.closePath();
      const [ccx, ccy] = map(0, 0);
      const eg = g.createRadialGradient(ccx, ccy, 4, ccx, ccy, Math.min(S.w, S.h) * .34);
      eg.addColorStop(0, "rgba(251,113,133,.30)");
      eg.addColorStop(1, "rgba(251,113,133,.05)");
      g.fillStyle = eg; g.fill(); g.restore();
      drawPts(map, circ, "rgba(230,236,255,.7)", 2, .9);
      drawPts(map, ell, "#fb7185", 3.4, 1, true);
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
      const arrow = (p, color, label) => {
        const [x0, y0] = map(0, 0), [x1, y1] = map(p[0], p[1]);
        H.arrow2(x0, y0, x1 - x0, y1 - y0, color, 3.6);
        H.halo(x1, y1, 24, color, .5);
        if (label) H.label(label, x1 + 10, y1 - 8, color, 15.5);
      };
      arrow(v1, "#4ade80", "v₁");
      arrow(v2, "#4ade80", "v₂");
      arrow(u1, "#fbbf24", "σ₁u₁");
      arrow(u2, "#fbbf24", "σ₂u₂");
      /* 旋转测试向量 x 与像 Ax */
      const th = S.t * .7;
      const xv = [Math.cos(th), Math.sin(th)], axv = apply(xv);
      const [ox0, oy0] = map(0, 0);
      const [xx, xy] = map(xv[0], xv[1]), [axx, axy] = map(axv[0], axv[1]);
      H.line2(ox0, oy0, xx, xy, "rgba(255,255,255,.85)", 2.2);
      H.line2(ox0, oy0, axx, axy, "#e879f9", 2.8);
      H.dot2(xx, xy, 4.5, "#ffffff");
      H.halo(axx, axy, 28, "rgba(232,121,249,.9)", .55);
      H.dot2(axx, axy, 5, "#e879f9");
      H.label("Ax", axx + 10, axy + 16, "#f0abfc", 15);
      H.legend([["#e6ecff", "单位圆"], ["#fb7185", "像椭圆"],
                ["#4ade80", "右奇异向量 v"], ["#fbbf24", "σ·左奇异向量"]]);
      H.caption(`A = UΣVᵀ:σ₁ = ${s1.toFixed(3)}, σ₂ = ${s2.toFixed(3)},条件数 ${(s1 / (s2 || 1e-9)).toFixed(2)}`,
        `单位圆被映成半轴 σ₁、σ₂ 的椭圆;|det A| = σ₁σ₂ = ${(s1 * s2).toFixed(3)}(面积缩放)`);
    },
    pca(S, H) {
      const st = H.once("pca", st => {
        const rnd = mulberry(8);
        const gauss = () => (rnd() + rnd() + rnd() - 1.5) * 1.15;
        st.pts = Array.from({ length: 520 }, () => {
          const a = gauss() * 1.5, b = gauss() * .48, c = gauss() * .22;
          return [a * .82 - b * .4, a * .38 + b * .85, a * .3 + c];
        });
        /* 样本协方差 + 幂迭代求第一主成分与方差占比 */
        const mean = [0, 1, 2].map(m =>
          st.pts.reduce((s, p) => s + p[m], 0) / st.pts.length);
        const cov = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
        for (const p of st.pts)
          for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++)
            cov[i][j] += (p[i] - mean[i]) * (p[j] - mean[j]) / st.pts.length;
        let vec = [1, .4, .3];
        for (let it = 0; it < 60; it++) {
          vec = cov.map(row => row[0] * vec[0] + row[1] * vec[1] + row[2] * vec[2]);
          const l = Math.hypot(...vec) || 1;
          vec = vec.map(x => x / l);
        }
        const lam1 = vec.reduce((s, vi, i) =>
          s + vi * (cov[i][0] * vec[0] + cov[i][1] * vec[1] + cov[i][2] * vec[2]), 0);
        st.pc1 = vec;
        st.share = lam1 / (cov[0][0] + cov[1][1] + cov[2][2]);
        st.proj = st.pts.map(p =>
          (p[0] - mean[0]) * vec[0] + (p[1] - mean[1]) * vec[1] + (p[2] - mean[2]) * vec[2]);
      });
      const m = S.p;
      const scale = Math.min(S.w, S.h) * .30;
      /* 主成分平面网格(z=0 平面,压扁目标) */
      if (m > .02) {
        for (let k = -3; k <= 3; k++) {
          const a = [], b = [];
          for (let i = 0; i <= 20; i++) {
            const s = lerp(-2.1, 2.1, i / 20);
            a.push([s, k * .6, 0]); b.push([k * .6, s, 0]);
          }
          H.poly3(a, scale, "rgba(125,211,252,.5)", 1.1, false, m * .55);
          H.poly3(b, scale, "rgba(125,211,252,.5)", 1.1, false, m * .55);
        }
      }
      const pts = st.pts.map(p => {
        const flat = [p[0] * .82 + p[1] * .38 + p[2] * .3,
                      -p[0] * .4 + p[1] * .85, 0];
        return p.map((x, i) => lerp(x, flat[i] * .92, m));
      });
      H.dots3(pts, scale, i => {
        const u = clamp(.5 + st.proj[i] * .28, 0, 1);
        return hsl(265 - u * 230, 86, 58 + u * 12, .85);
      }, 2.5);
      /* 主成分轴 */
      const pc = st.pc1;
      H.glowPoly3([pc.map(x => x * -2.3), pc.map(x => x * 2.3)], scale, "#fbbf24", 3);
      const pq = H.proj(pc.map(x => x * 2.45), scale);
      H.label("PC1", pq[0] + 8, pq[1], "#fde68a", 16);
      const o = H.proj([0, 0, 0], scale);
      H.halo(o[0], o[1], 34, "rgba(251,191,36,.8)", .4);
      H.legend([["#fbbf24", "第一主成分 PC1"], ["#7dd3fc", "投影平面"],
                ["#e879f9", "点色 = PC1 坐标"]]);
      H.caption(`PC1 解释方差 ${(st.share * 100).toFixed(1)}%(样本协方差实算)`,
        `降维程度 ${(m * 100).toFixed(0)}%:沿方差最大方向保留信息,丢弃噪声维度`);
    },
    series(S, H) {
      const r = S.p;
      const limit = 1 / (1 - r);
      const map = H.axes2(0, 26, 0, Math.max(2.2, limit * 1.14));
      const g = c2();
      let sum = 0, term = 1;
      const sumPts = [];
      const highlight = Math.floor(S.t * 2.2) % 25;
      for (let n = 0; n < 25; n++) {
        sum += term;
        sumPts.push(map(n + 1, sum));
        const [x, y] = map(n + 1, term);
        const [, y0] = map(n + 1, 0);
        const bw = (S.w - 110) / 26 * .58;
        const grad = g.createLinearGradient(0, y, 0, y0);
        const hue = 200 + n * 6;
        grad.addColorStop(0, hsl(hue, 90, n === highlight ? 74 : 60, .95));
        grad.addColorStop(1, hsl(hue, 85, 30, .9));
        g.save(); g.fillStyle = grad;
        if (n === highlight) { g.shadowColor = hsl(hue, 95, 70); g.shadowBlur = 16; }
        g.beginPath();
        g.roundRect(x - bw / 2, y, bw, Math.max(2, y0 - y), 3);
        g.fill(); g.restore();
        if (n === highlight)
          H.label("r^" + n + " = " + term.toFixed(3), x, y - 12, "#ffffff", 14.5, "center");
        term *= r;
      }
      H.polyline2(sumPts, "#fbbf24", 3, 1, true);
      sumPts.forEach((p, i) => { if (i % 4 === 0) H.dot2(p[0], p[1], 3.6, "#fde68a", false); });
      const [, ly] = map(0, limit);
      H.line2(54, ly, S.w - 40, ly, "rgba(255,255,255,.75)", 2.2);
      H.label(`极限 1/(1−r) = ${limit.toFixed(3)}`, S.w - 46, ly - 12, "#ffffff", 16.5, "right");
      /* 余项阴影带 */
      const last = sumPts[sumPts.length - 1];
      g.save(); g.fillStyle = "rgba(251,191,36,.16)";
      g.fillRect(last[0], ly, S.w - 40 - last[0], last[1] - ly);
      g.restore();
      const remainder = Math.pow(r, 25) / (1 - r);
      H.legend([["#56ccff", "每一项 rⁿ"], ["#fbbf24", "部分和 S_N"], ["#ffffff", "极限"]]);
      H.caption(`Σ_{n=0}^∞ rⁿ = 1/(1−r) = ${limit.toFixed(4)}(r = ${r.toFixed(2)})`,
        `前 25 项和 ${(limit - remainder).toFixed(4)},剩余尾巴仅 ${remainder.toExponential(1)}——芝诺悖论的回答`);
    },
    fourierTransform(S, H) {
      const f0 = S.p, N = 256;
      const st = H.once("ft" + f0.toFixed(2), st => {
        st.sig = [];
        st.comp = [[], [], []];
        for (let i = 0; i < N; i++) {
          const t = i / N * 2;
          const c0 = Math.sin(TAU * f0 * t);
          const c1 = .55 * Math.sin(TAU * 7.3 * t + 1.1);
          const c2v = .3 * Math.sin(TAU * 13.7 * t);
          st.comp[0].push(c0); st.comp[1].push(c1); st.comp[2].push(c2v);
          st.sig.push(c0 + c1 + c2v);
        }
        st.mags = [];
        for (let k = 0; k < 48; k++) {
          let re = 0, im = 0;
          for (let i = 0; i < N; i++) {
            const a = -TAU * k * i / N;
            re += st.sig[i] * Math.cos(a); im += st.sig[i] * Math.sin(a);
          }
          st.mags.push(Math.hypot(re, im) / N * 2);
        }
        st.peak = st.mags.indexOf(Math.max(...st.mags));
      });
      const mapTop = (x, y) => [70 + x / 2 * (S.w - 140), S.h * .30 - y * S.h * .105];
      H.line2(70, S.h * .30, S.w - 70, S.h * .30, "rgba(255,255,255,.3)", 1.4);
      const compCols = ["rgba(251,191,36,.55)", "rgba(74,222,128,.55)", "rgba(232,121,249,.55)"];
      st.comp.forEach((comp, ci) => {
        const pts = comp.map((v, i) => mapTop(i / N * 2, v));
        H.polyline2(pts, compCols[ci], 1.7, .8, false);
      });
      const sigPts = st.sig.map((v, i) => mapTop(i / N * 2, v));
      H.polyline2(sigPts, "#7dd3fc", 2.8, 1, true);
      const sweepI = Math.floor(fract(S.t * .16) * (N - 1));
      H.dot2(sigPts[sweepI][0], sigPts[sweepI][1], 5, "#ffffff");
      H.label("时域信号 f(t) = 三个正弦之和", 70, S.h * .30 - S.h * .185, "#bae6fd", 16);
      const baseY = S.h - 96, bw = (S.w - 140) / 48;
      const g = c2();
      H.line2(70, baseY, S.w - 70, baseY, "rgba(255,255,255,.35)", 1.4);
      st.mags.forEach((m, k) => {
        const h = Math.max(1.5, m * S.h * .30);
        const grad = g.createLinearGradient(0, baseY - h, 0, baseY);
        grad.addColorStop(0, hsl(32 + k * 4, 92, 66));
        grad.addColorStop(1, hsl(32 + k * 4, 88, 34));
        g.save(); g.fillStyle = grad;
        if (k === st.peak) { g.shadowColor = "#fbbf24"; g.shadowBlur = 18; }
        g.beginPath();
        g.roundRect(70 + k * bw + 2, baseY - h, bw - 4, h, 3);
        g.fill(); g.restore();
        if (m > .18)
          H.label((k / 2).toFixed(1) + "Hz", 70 + k * bw + bw / 2, baseY - h - 10,
            "#fde68a", 13.5, "center");
        if (k % 4 === 0) H.label(String(k), 70 + k * bw + bw / 2, baseY + 22,
          "#a7aecb", 12, "center");
      });
      H.label("频域 |f̂(ξ)|(DFT 实算,横轴为频率 bin)", 70, baseY - S.h * .345, "#fde68a", 16);
      H.legend([["#7dd3fc", "合成信号"], ["#fbbf24", "成分 f₀=" + f0.toFixed(2)],
                ["#4ade80", "成分 7.3Hz"], ["#e879f9", "成分 13.7Hz"]]);
      H.caption(`主峰 bin ${st.peak} → ${(st.peak / 2).toFixed(1)} Hz,幅度 ${st.mags[st.peak].toFixed(2)}`,
        "傅里叶变换把纠缠的波形拆回纯频率:音乐、图像压缩与量子力学共用同一把钥匙");
    },
    infinity(S, H) {
      const rows = Math.round(S.p);
      const rnd = mulberry(4);
      const cell = Math.min(34, (S.w * .50) / (rows + 2), (S.h * .52) / rows);
      const ox = 70, oy = 78;
      const g = c2();
      const diagBits = [];
      const pulseRow = Math.floor(S.t * 1.6) % rows;
      for (let r = 0; r < rows; r++) {
        H.label(`r${r + 1}`, ox - 10, oy + r * cell + cell * .72, "#a7aecb", 14, "right");
        for (let cix = 0; cix < rows; cix++) {
          const bit = rnd() < .5 ? 0 : 1;
          const diag = r === cix;
          if (diag) diagBits.push(bit);
          const x = ox + cix * cell, y = oy + r * cell;
          g.save();
          const grad = g.createLinearGradient(x, y, x, y + cell);
          if (diag) {
            grad.addColorStop(0, r === pulseRow ? "#ffe9a8" : "#fbbf24");
            grad.addColorStop(1, "#d97706");
            if (r === pulseRow) { g.shadowColor = "#fbbf24"; g.shadowBlur = 16; }
          } else {
            grad.addColorStop(0, "rgba(72,110,210,.75)");
            grad.addColorStop(1, "rgba(40,62,140,.65)");
          }
          g.fillStyle = grad;
          g.beginPath(); g.roundRect(x, y, cell - 3, cell - 3, 5); g.fill();
          g.restore();
          H.label(String(bit), x + cell / 2 - 1, y + cell * .72,
            diag ? "#1a1205" : "#dbe2ff", Math.min(17, cell * .55), "center");
        }
      }
      /* 对角线取反的新数 + 连接箭头 */
      const fx0 = S.w * .64;
      H.label("对角线逐位取反 → 新数", fx0, oy - 16, "#fda4af", 16);
      diagBits.forEach((bit, r) => {
        const fx = fx0 + r * cell;
        if (fx + cell > S.w - 16) return;
        g.save();
        const grad = g.createLinearGradient(fx, oy, fx, oy + cell);
        grad.addColorStop(0, r === pulseRow ? "#fecdd3" : "#fb7185");
        grad.addColorStop(1, "#be123c");
        if (r === pulseRow) { g.shadowColor = "#fb7185"; g.shadowBlur = 16; }
        g.fillStyle = grad;
        g.beginPath(); g.roundRect(fx, oy, cell - 3, cell - 3, 5); g.fill();
        g.restore();
        H.label(String(1 - bit), fx + cell / 2 - 1, oy + cell * .72,
          "#2a0a12", Math.min(17, cell * .55), "center");
        if (r === pulseRow) {
          const sx = ox + r * cell + cell / 2, sy = oy + r * cell;
          H.arrow2(sx, sy - 8, fx + cell / 2 - sx, oy + cell + 14 - sy,
            "rgba(251,113,133,.9)", 2.2);
        }
      });
      H.label("它与第 r 行在第 r 位不同 → 不在名单中", fx0, oy + cell + 34, "#fda4af", 14.5);
      /* 希尔伯特旅馆 */
      const hy = S.h - 128;
      H.label("希尔伯特旅馆:住满无穷多间,新客人让每人搬到下一间", 80, hy - 20, "#bae6fd", 16);
      const shift = fract(S.t * .55);
      for (let i = 0; i < 13; i++) {
        const x = 80 + i * 64;
        if (x + 54 > S.w - 30) break;
        g.save();
        const grad = g.createLinearGradient(x, hy, x, hy + 46);
        grad.addColorStop(0, "rgba(48,66,128,.95)");
        grad.addColorStop(1, "rgba(24,34,72,.95)");
        g.fillStyle = grad;
        g.strokeStyle = "rgba(160,190,255,.4)"; g.lineWidth = 1.2;
        g.beginPath(); g.roundRect(x, hy, 54, 46, 8); g.fill(); g.stroke();
        g.restore();
        H.label(String(i + 1), x + 27, hy + 20, "#8fa3d9", 13, "center");
        const gx = x + 27 + shift * 64 * (i < 12 ? 1 : 0);
        H.halo(gx, hy + 33, 17, "rgba(251,191,36,.85)", .5);
        H.dot2(gx, hy + 33, 6.5, "#fbbf24");
      }
      const newX = 80 + 27 - (1 - shift) * 64;
      H.halo(newX, hy + 33, 20, "rgba(251,113,133,.9)", .6);
      H.dot2(newX, hy + 33, 7, "#fb7185");
      H.label("新客人", Math.max(52, newX), hy + 66, "#fda4af", 13.5, "center");
      H.caption(`|ℕ| < |ℝ|:对角线 0.${diagBits.join("")}… 取反得新实数`,
        "假设实数可列,总能构造不在名单中的数——实数的无穷比自然数更大");
    },
    finale(S, H) {
      const cx = S.w / 2, cy = S.h / 2;
      const g = c2();
      /* 三臂黄金螺旋(辉光分层) */
      for (let arm = 0; arm < 3; arm++) {
        const pts = [];
        for (let i = 0; i <= 420; i++) {
          const th = i / 420 * TAU * 3.6 + S.t * .16 * S.p + arm * TAU / 3;
          const r = Math.pow(1.618, (th - arm * TAU / 3) / (Math.PI / 2)) * 2.6;
          const px = cx + r * Math.cos(th), py = cy + r * Math.sin(th) * .84;
          if (px < -60 || px > S.w + 60 || py < -60 || py > S.h + 60) continue;
          pts.push([px, py]);
        }
        H.polyline2(pts, hsl(42 + arm * 95, 90, 62), arm === 0 ? 3 : 2, .85, true);
        /* 沿螺旋流动的星尘 */
        for (let i = 0; i < 16; i++) {
          const idx = Math.floor(fract(S.t * .07 * S.p + i / 16) * (pts.length - 1));
          if (pts[idx]) H.dot2(pts[idx][0], pts[idx][1], 2.6,
            hsl(42 + arm * 95, 95, 78), false);
        }
      }
      /* 百集光环 */
      const lit = Math.floor((S.t * 14 * S.p) % 112);
      const R = Math.min(S.h * .44, S.w * .40);
      ring(cx, cy, R, "rgba(255,255,255,.10)", 1.4, 1);
      g.save(); g.beginPath();
      g.ellipse(cx, cy, R * 1.28, R, 0, 0, TAU);
      g.strokeStyle = "rgba(255,255,255,.10)"; g.lineWidth = 1.4; g.stroke();
      g.restore();
      for (let i = 0; i < 100; i++) {
        const a = i / 100 * TAU - Math.PI / 2;
        const x = cx + Math.cos(a) * R * 1.28, y = cy + Math.sin(a) * R;
        const on = i <= lit;
        if (on && i === Math.min(lit, 99)) H.halo(x, y, 30, hsl(i * 3.6, 92, 70), .7);
        H.dot2(x, y, on ? 4.6 : 2.4, on ? hsl(i * 3.6, 90, 66) : "rgba(148,163,184,.4)", on);
        if (i % 10 === 0) H.label("EP" + String(i + 1).padStart(3, "0"),
          cx + Math.cos(a) * R * 1.44, cy + Math.sin(a) * R * 1.12 + 4,
          "#a7aecb", 12, "center");
      }
      /* 十大主题环绕 */
      const shapes = ["高维", "分形", "混沌", "拓扑", "复变", "微积分", "曲面", "对称", "物理", "无限"];
      shapes.forEach((name, i) => {
        const a = i / 10 * TAU + S.t * .14 * S.p;
        const RR = Math.min(S.h * .30, S.w * .27);
        const x = cx + Math.cos(a) * RR * 1.3, y = cy + Math.sin(a) * RR;
        H.halo(x, y, 34, hsl(i * 36, 90, 65), .5);
        H.dot2(x, y, 7, hsl(i * 36, 88, 66));
        H.label(name, x, y - 17, "#e6ecff", 15, "center");
      });
      H.halo(cx, cy, 120 + 16 * Math.sin(S.t * 1.8), "rgba(255,214,130,.9)", .5);
      H.label("数学宇宙 · 终章", cx, cy + 8, "#fff7e0", 36, "center");
      H.label("一百集 · 一百种数学之美", cx, cy + 46, "#fde68a", 17, "center");
      H.caption(`已点亮 ${Math.min(lit + 1, 100)} / 100 集`,
        "geometry ↔ analysis ↔ symmetry:从四维超立方体到无穷的对角线");
    },
  });
})();
