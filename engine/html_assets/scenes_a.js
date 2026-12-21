/* 场景分区 A:EP001–EP025 高维空间 / 分形宇宙 / 混沌入门 */
window.SCENES = window.SCENES || {};
(function () {
  const C2 = () => document.getElementById("stage").getContext("2d");
  const rotPlane = (v, i, j, a) => {
    const c = Math.cos(a), s = Math.sin(a), x = v[i], y = v[j];
    v[i] = x * c - y * s; v[j] = x * s + y * c; return v;
  };
  function projectND(v, dist = 2.6) {
    let a = v.slice();
    while (a.length > 3) {
      const w = a.pop(), f = dist / Math.max(.35, dist - w * .62);
      a = a.map(x => x * f);
    }
    return a;
  }
  function hypercubeData(n) {
    const verts = [], edges = [], faces = [];
    for (let i = 0; i < (1 << n); i++) {
      const v = [];
      for (let d = 0; d < n; d++) v.push((i >> d) & 1 ? 1 : -1);
      verts.push(v);
    }
    for (let i = 0; i < (1 << n); i++) for (let d = 0; d < n; d++) {
      const j = i ^ (1 << d);
      if (j > i) edges.push([i, j, d]);
    }
    if (n <= 5) for (let i = 0; i < (1 << n); i++)
      for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++)
        if (!((i >> a) & 1) && !((i >> b) & 1))
          faces.push({ q: [i, i | (1 << a), i | (1 << a) | (1 << b), i | (1 << b)], a, b });
    return { verts, edges, faces };
  }
  /* 深度排序的辉光棱:先宽而淡的辉光层,再亮芯;越靠前越亮 */
  function drawEdges(S, H, pts, edges, scale, hueFn, width, alpha = .92, step = 1) {
    const P = []; for (let i = 0; i < pts.length; i += 2) P.push(H.proj(pts[i], scale));
    const list = [];
    for (let e = 0; e < edges.length; e += step) list.push(edges[e]);
    list.sort((p, q) => (P[p[0]][2] + P[p[1]][2]) - (P[q[0]][2] + P[q[1]][2]));
    const c = C2(); c.save(); c.lineCap = "round"; c.lineJoin = "round";
    const colCache = {};
    for (const pass of [0, 1]) {
      c.lineWidth = pass ? width : width * 3.4;
      for (const e of list) {
        const A = P[e[0]], B = P[e[1]];
        const df = clamp(.62 + (A[2] + B[2]) * .16, .25, 1.1);
        const ck = hueFn(e) * 32 + Math.round(df * 20);
        c.strokeStyle = colCache[ck] || (colCache[ck] = hsl(hueFn(e), 90, 34 + 34 * df));
        c.globalAlpha = (pass ? alpha : alpha * .13) * clamp(df + .25, .3, 1);
        c.beginPath(); c.moveTo(A[0], A[1]); c.lineTo(B[0], B[1]); c.stroke();
      }
    }
    c.restore();
    return P;
  }
  /* 半透明面填充(画家算法),给线框加上体积感 */
  function drawFaces(S, H, pts, faces, scale, hueFn, alpha = .13) {
    const P = []; for (let i = 0; i < pts.length; i += 2) P.push(H.proj(pts[i], scale));
    const list = faces.map(f => ({
      f, z: f.q.reduce((s, i) => s + P[i][2], 0) / f.q.length,
    })).sort((a, b) => a.z - b.z);
    const c = C2(); c.save();
    for (const { f, z } of list) {
      c.beginPath();
      f.q.forEach((i, k) => k ? c.lineTo(P[i][0], P[i][1]) : c.moveTo(P[i][0], P[i][1]));
      c.closePath();
      c.fillStyle = hsl(hueFn(f), 85, 46 + clamp(z, -1.6, 1.6) * 9, alpha);
      c.fill();
    }
    c.restore();
  }
  /* 顶点光点:外晕 + 亮芯,带呼吸脉动;点多时抽样 */
  function drawVerts(S, H, pts, scale, colorFn, radius = 3, maxDots = 320) {
    const stride = Math.max(1, Math.ceil(pts.length / maxDots));
    const P = [];
    for (let i = 0; i < pts.length; i += stride) P.push([H.proj(pts[i], scale), i]);
    P.sort((a, b) => a[0][2] - b[0][2]);
    const c = C2(); c.save();
    const pulse = 1 + .22 * Math.sin(S.t * 2.6);
    for (const [q, i] of P) {
      const r = Math.max(.7, radius * q[3]);
      c.globalAlpha = .20; c.fillStyle = colorFn(i);
      c.beginPath(); c.arc(q[0], q[1], r * 2.5 * pulse, 0, TAU); c.fill();
      c.globalAlpha = .96; c.fillStyle = "#fff7e0";
      c.beginPath(); c.arc(q[0], q[1], r * .72, 0, TAU); c.fill();
    }
    c.restore();
  }
  const DIM_HUE = d => 190 + d * 38;
  function hypercubePts(data, n, t, dist, speed2 = 1) {
    return data.verts.map(v0 => {
      const v = v0.slice();
      for (let d = 0; d < Math.floor(n / 2); d++)
        rotPlane(v, d, n - 1 - d, t * (0.32 + d * 0.13) * (d % 2 ? speed2 : 1));
      if (n === 4) rotPlane(v, 0, 1, t * .18);
      return projectND(v, dist);
    });
  }
  function drawHypercube(S, H, n, dist, speed2 = 1) {
    const data = H.once("hc" + n, st => { st.data = hypercubeData(n); }).data;
    const scale = Math.min(S.w, S.h) * (n <= 4 ? .205 : n <= 5 ? .175 : .13);
    const step = data.edges.length > 3000 ? 2 : 1;
    if (n <= 5) { /* 运动残影:两个更早时刻的淡淡影子 */
      for (const [dt, al] of [[.34, .10], [.17, .18]]) {
        const ghost = hypercubePts(data, n, S.t - dt, dist, speed2);
        drawEdges(S, H, ghost, data.edges, scale, e => DIM_HUE(e[2]),
          1.5, al, step);
      }
      const pts = hypercubePts(data, n, S.t, dist, speed2);
      drawFaces(S, H, pts, data.faces, scale, f => DIM_HUE((f.a + f.b) / 2), .12);
      drawEdges(S, H, pts, data.edges, scale, e => DIM_HUE(e[2]), 1.9, .95);
      drawVerts(S, H, pts, scale,
        i => hsl(DIM_HUE(data.verts[i].filter(x => x > 0).length % n), 90, 68),
        n <= 4 ? 3.4 : 2.9);
    } else {
      const pts = hypercubePts(data, n, S.t, dist, speed2);
      drawEdges(S, H, pts, data.edges, scale, e => DIM_HUE(e[2]),
        n > 8 ? .75 : 1.15, n > 8 ? .5 : .72, step);
      if (n <= 8) drawVerts(S, H, pts, scale, () => "#bae6fd", 1.9, 256);
    }
    return data;
  }
  function sphereWire(S, H, R, scale, hue, alpha = .8, lite = false) {
    const NM = lite ? 6 : 10, NP = lite ? 4 : 7, SEG = lite ? 32 : 48;
    for (let i = 0; i < NM; i++) {
      const th = i / NM * TAU, pts = [];
      for (let j = 0; j <= SEG; j++) {
        const ph = j / SEG * TAU;
        pts.push([R * Math.sin(ph) * Math.cos(th), R * Math.cos(ph), R * Math.sin(ph) * Math.sin(th)]);
      }
      H.poly3(pts, scale, hsl(hue, 80, 66), 1.1, false, alpha * .55);
    }
    for (let i = 1; i < NP; i++) {
      const ph = i / NP * Math.PI, pts = [];
      for (let j = 0; j <= SEG + 8; j++) {
        const th = j / (SEG + 8) * TAU;
        pts.push([R * Math.sin(ph) * Math.cos(th), R * Math.cos(ph), R * Math.sin(ph) * Math.sin(th)]);
      }
      H.poly3(pts, scale, hsl(hue + 40, 85, 70), 1.2, true, alpha * .85);
    }
  }
  /* 吸引子轨迹:沿轨迹的色相渐变 + 辉光底 + 三颗流动光珠 */
  function trajectory(S, H, f, y0, dt, steps, mapPt, hue, label, extra) {
    const pts = H.once("traj" + label, st => {
      let y = y0.slice(); st.pts = [];
      for (let i = 0; i < steps; i++) { y = rk4(f, y, dt); if (i > 300) st.pts.push(mapPt(y)); }
    }).pts;
    const scale = Math.min(S.w, S.h) * .34;
    const P = []; for (let i = 0; i < pts.length; i += 2) P.push(H.proj(pts[i], scale));
    const c = C2(); c.save(); c.lineJoin = "round"; c.lineCap = "round";
    const chunks = 48, per = Math.ceil(P.length / chunks);
    for (const pass of [0, 1]) {
      c.lineWidth = pass ? 1.5 : 4.6;
      for (let k = 0; k < chunks; k++) {
        const a = k * per, b = Math.min(P.length - 1, a + per);
        if (b - a < 2) continue;
        c.strokeStyle = hsl(hue + (k / chunks) * 95, 88, pass ? 60 : 50);
        c.globalAlpha = pass ? .78 : .12;
        c.beginPath(); c.moveTo(P[a][0], P[a][1]);
        for (let i = a + 1; i <= b; i++) c.lineTo(P[i][0], P[i][1]);
        c.stroke();
      }
    }
    c.restore();
    if (extra) extra(scale);
    for (let m = 0; m < 3; m++) {
      const head = Math.floor((S.t * 260 + m * pts.length / 3) % pts.length);
      const trail = pts.slice(Math.max(0, head - 180), head + 1);
      H.glowPoly3(trail, scale, m === 0 ? "#fff3d6" : hsl(hue + m * 55, 92, 72), 2.3);
      if (pts[head]) {
        const q = H.proj(pts[head], scale);
        H.halo(q[0], q[1], 26, hsl(hue + m * 55, 95, 70, .8), .5);
        H.dot2(q[0], q[1], 4.2, "#ffffff");
      }
    }
    return pts;
  }
  /* 余弦调色板(Iñigo Quílez 式),分形着色用 */
  function pal(t, a, b, c, d) {
    return [0, 1, 2].map(i =>
      Math.round(255 * clamp(a[i] + b[i] * Math.cos(TAU * (c[i] * t + d[i])), 0, 1)));
  }
  const PAL_FIRE = t => pal(t, [.5, .5, .5], [.5, .5, .5], [1, 1, 1], [0, .1, .2]);
  const PAL_OCEAN = t => pal(t, [.5, .5, .5], [.5, .5, .5], [1, 1, .5], [.8, .9, .3]);
  const PAL_NEON = t => pal(t, [.5, .5, .5], [.5, .5, .5], [1, 1, 1], [.3, .2, .2]);
  /* 像素图外框辉光 */
  function frameRect(H, rect, color) {
    const c = C2(); c.save();
    c.strokeStyle = color; c.globalAlpha = .55; c.lineWidth = 1.4;
    c.shadowColor = color; c.shadowBlur = 14;
    c.strokeRect(rect[0], rect[1], rect[2], rect[3]);
    c.restore();
  }

  Object.assign(window.SCENES, {
    hypercube(S, H, o) {
      const n = o.n || 4;
      drawHypercube(S, H, n, S.p);
      const F = (n * (n - 1) / 2) * Math.pow(2, n - 2);
      H.legend([0, 1, 2, 3, 4].slice(0, n).map(d =>
        [hsl(DIM_HUE(d), 90, 64), "沿 " + "xyzwv"[d] + " 方向的棱"]));
      H.caption(`V = 2^${n} = ${1 << n} ,  E = ${n}·2^${n - 1} = ${n * (1 << (n - 1))} ,  面 F = ${F}`,
        `投影距离 d = ${S.p.toFixed(2)}:d 越小,内层胞体胀得越大`);
    },
    hypercubeRotate(S, H) {
      drawHypercube(S, H, 4, 2.55, S.p);
      const deg = a => ((a * 180 / Math.PI) % 360).toFixed(0);
      H.legend([[hsl(DIM_HUE(0), 90, 64), "xw 平面旋转"],
                [hsl(DIM_HUE(1), 90, 64), "yz 平面旋转"],
                ["#fff7e0", "内框 ↔ 外框交替穿越"]]);
      H.caption(`θ_xw = ${deg(S.t * .32)}° ,  θ_yz = ${deg(S.t * .45 * S.p)}°`,
        `双旋转速度比 = ${S.p.toFixed(2)}:两个互相垂直的平面同时转动,立方体从内部翻出`);
    },
    hypercubeDim(S, H) {
      const n = Math.round(S.p);
      drawHypercube(S, H, n, 2.9);
      /* 右侧维度阶梯 */
      const x = S.w - 56, y0 = 96, dy = Math.min(44, (S.h - 210) / 8);
      for (let d = 3; d <= 11; d++) {
        const y = y0 + (d - 3) * dy;
        if (d === n) H.halo(x, y, 24, hsl(DIM_HUE(d), 95, 68, .85), .55);
        H.dot2(x, y, d === n ? 6 : 3, d === n ? "#fff3d6" : "rgba(170,185,225,.55)", d === n);
        H.label(d + " 维", x + 14, y + 5, d === n ? "#ffe9bd" : "rgba(167,174,203,.8)", 13);
      }
      H.caption(`n = ${n} :  V = 2^${n} = ${1 << n} ,  E = ${n}·2^${n - 1} = ${n * (1 << (n - 1))}`,
        n > 9 ? "棱数过万,画面抽样绘制一半棱" : "每升一维,顶点翻倍、棱数变为原来的 2(n+1)/n 倍");
    },
    hypersphere(S, H) {
      const w = S.p * Math.sin(S.t * .55);
      const R = Math.sqrt(Math.max(0, 1 - w * w)) * 1.35;
      const scale = Math.min(S.w, S.h) * .34;
      sphereWire(S, H, 1.35, scale, 265, .20, true);
      for (const dw of [-.22, .22]) { /* 相邻切片的影子 */
        const w2 = clamp(w + dw, -1, 1);
        const R2 = Math.sqrt(Math.max(0, 1 - w2 * w2)) * 1.35;
        if (R2 > .05) sphereWire(S, H, R2, scale, 200, .16, true);
      }
      if (R > .03) {
        H.surface((u, v) => [R * Math.sin(v) * Math.cos(u), R * Math.cos(v),
                             R * Math.sin(v) * Math.sin(u), 28 + 26 * Math.cos(v)],
          34, 22, scale, { alpha: .5, sat: 84 });
        sphereWire(S, H, R, scale, 32, .95);
        const eq = [];
        for (let j = 0; j <= 72; j++) {
          const th = j / 72 * TAU;
          eq.push([R * Math.cos(th), 0, R * Math.sin(th)]);
        }
        H.glowPoly3(eq, scale, "#fde68a", 2.2, true);
      }
      const bx = S.w - 74, by0 = 84, by1 = S.h - 96;
      H.line2(bx, by0, bx, by1, "rgba(255,255,255,.35)", 2);
      for (const tv of [-1, -.5, 0, .5, 1]) {
        const ty = lerp(by0, by1, (tv + 1) / 2);
        H.line2(bx - 6, ty, bx + 6, ty, "rgba(255,255,255,.5)", 1.4);
        H.label(tv.toFixed(1), bx + 12, ty + 5, "rgba(219,226,255,.75)", 12);
      }
      const wy = lerp(by0, by1, (w + 1) / 2);
      H.halo(bx, wy, 26, "rgba(251,191,36,.85)", .55);
      H.dot2(bx, wy, 7, "#fbbf24");
      H.label("w", bx, by0 - 16, "#ffe9bd", 17, "center");
      const r = R / 1.35;
      H.caption(`w = ${w.toFixed(2)} ,  截面半径 √(1−w²) = ${r.toFixed(3)}`,
        `截面球体积 (4/3)πR³ = ${(4 / 3 * Math.PI * r ** 3).toFixed(3)}(单位球切片,幅度 ${S.p.toFixed(2)})`);
    },
    polytopes(S, H) {
      const idx = clamp(Math.round(S.p), 0, 5);
      const names = ["5-胞体(四维单形)", "8-胞体(超立方体)", "16-胞体(正轴体)",
                     "24-胞体", "120-胞体", "600-胞体"];
      const schlafli = ["{3,3,3}", "{4,3,3}", "{3,3,4}", "{3,4,3}", "{5,3,3}", "{3,3,5}"];
      const counts = [[5,10,10,5],[16,32,24,8],[8,24,32,16],[24,96,96,24],
                      [600,1200,720,120],[120,720,1200,600]];
      const st = H.once("poly" + idx, st => {
        let verts = [];
        const phi = (1 + Math.sqrt(5)) / 2;
        if (idx === 0) {
          const a = 1 / Math.sqrt(5);
          verts = [[1,1,1,-a],[1,-1,-1,-a],[-1,1,-1,-a],[-1,-1,1,-a],[0,0,0,4*a]]
            .map(v => v.map(x => x * .95));
        } else if (idx === 1) verts = hypercubeData(4).verts;
        else if (idx === 2) for (let d = 0; d < 4; d++) for (const s of [-1, 1]) {
          const v = [0,0,0,0]; v[d] = s * Math.SQRT2; verts.push(v);
        }
        else if (idx === 3) {
          for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++)
            for (const a of [-1,1]) for (const b of [-1,1]) {
              const v = [0,0,0,0]; v[i] = a; v[j] = b; verts.push(v);
            }
        } else if (idx === 4) {
          const rnd = mulberry(120);
          while (verts.length < 600) {
            const v = [0,0,0,0].map(() => rnd() * 2 - 1);
            const l = Math.hypot(...v); if (l < .2) continue;
            verts.push(v.map(x => x / l * 1.55));
          }
        } else {
          for (let d = 0; d < 4; d++) for (const s of [-1,1]) {
            const v = [0,0,0,0]; v[d] = s; verts.push(v);
          }
          for (let i = 0; i < 16; i++) verts.push([0,1,2,3].map(d => ((i >> d) & 1 ? .5 : -.5)));
          const base = [0, 1, phi, 1 / phi];
          const perms = [];
          const permute = (a, l = 0) => {
            if (l === a.length) { perms.push(a.slice()); return; }
            for (let i = l; i < a.length; i++) {
              [a[l], a[i]] = [a[i], a[l]]; permute(a, l + 1); [a[l], a[i]] = [a[i], a[l]];
            }
          };
          permute([0,1,2,3]);
          const parity = p => { let inv = 0;
            for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) if (p[i] > p[j]) inv++;
            return inv % 2; };
          for (const p of perms) if (parity(p) === 0)
            for (let s = 0; s < 8; s++) {
              const v = [0,0,0,0];
              for (let d = 0; d < 4; d++)
                v[d] = base[p[d]] / 2 * (base[p[d]] === 0 ? 1 : ((s >> d) & 1 ? 1 : -1));
              verts.push(v.map(x => x * 1.35));
            }
        }
        st.verts = verts; st.edges = [];
        if (idx === 4) { /* 120-胞体:每顶点连 3 个最近邻示意棱网 */
          const seen = new Set();
          for (let i = 0; i < verts.length; i++) {
            const near = [[1e9, -1], [1e9, -1], [1e9, -1]];
            for (let j = 0; j < verts.length; j++) if (j !== i) {
              const d = Math.hypot(...verts[i].map((x, k) => x - verts[j][k]));
              if (d < near[2][0]) { near[2] = [d, j]; near.sort((a, b) => a[0] - b[0]); }
            }
            for (let k = 0; k < 3; k++) {
              const j = near[k][1], key = Math.min(i, j) + "-" + Math.max(i, j);
              if (!seen.has(key)) { seen.add(key); st.edges.push([i, j, 0]); }
            }
          }
        } else {
          let minD = 1e9;
          for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++) {
            const d = Math.hypot(...verts[i].map((x, k) => x - verts[j][k]));
            if (d < minD) minD = d;
          }
          for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++) {
            const d = Math.hypot(...verts[i].map((x, k) => x - verts[j][k]));
            if (d < minD * 1.08) st.edges.push([i, j, 0]);
          }
        }
      });
      const rot4 = t => st.verts.map(v0 => {
        const v = v0.slice();
        rotPlane(v, 0, 3, t * .34); rotPlane(v, 1, 2, t * .22);
        return projectND(v, 2.7);
      });
      const scale = Math.min(S.w, S.h) * .24;
      const hue = 200 + idx * 28;
      if (idx <= 3) drawEdges(S, H, rot4(S.t - .22), st.edges, scale, () => hue, 1.4, .16);
      const pts = rot4(S.t);
      drawEdges(S, H, pts, st.edges, scale, () => hue,
        idx >= 4 ? .8 : 1.8, idx >= 4 ? .5 : .95);
      drawVerts(S, H, pts, scale, () => hsl(hue + 60, 92, 70),
        idx === 4 ? 1.8 : 3.2, idx === 4 ? 600 : 320);
      const c = counts[idx];
      H.caption(`${names[idx]}  ${schlafli[idx]}`,
        `顶点 ${c[0]} · 棱 ${c[1]} · 面 ${c[2]} · 胞 ${c[3]};欧拉公式 V−E+F−C = 0` +
        (idx === 4 ? "(600 顶点投影,棱为近邻示意)" : ""));
    },
    slice(S, H) {
      const c = clamp(S.p + Math.sin(S.t * .45) * .35, -3.7, 3.7);
      const data = H.once("slice", st => { st.data = hypercubeData(4); }).data;
      const rot = v0 => { const v = v0.slice();
        rotPlane(v, 0, 3, .7 + .14 * Math.sin(S.t * .3));
        rotPlane(v, 1, 2, .45 + .1 * Math.cos(S.t * .23));
        return projectND(v, 2.7); };
      const scale = Math.min(S.w, S.h) * .2;
      const proj = data.verts.map(rot);
      drawEdges(S, H, proj, data.edges, scale, e => 210 + e[2] * 30, 1.1, .34);
      const cuts = [];
      for (const [i, j, d] of data.edges) {
        const si = data.verts[i].reduce((a, b) => a + b, 0);
        const sj = data.verts[j].reduce((a, b) => a + b, 0);
        if ((si - c) * (sj - c) < 0) {
          const f = (c - si) / (sj - si);
          const v = data.verts[i].map((x, k) => lerp(x, data.verts[j][k], f));
          cuts.push({ v, edge: [i, j, d] });
        }
      }
      const cutPts = cuts.map(x => rot(x.v));
      if (cutPts.length >= 4) { /* 截面内部的金色体积感:质心扇形填充 */
        const cen = [0, 1, 2].map(k =>
          cutPts.reduce((s, p) => s + p[k], 0) / cutPts.length);
        const c2 = C2(); const qc = H.proj(cen, scale);
        c2.save();
        for (let a = 0; a < cutPts.length; a++) {
          const qa = H.proj(cutPts[a], scale);
          c2.fillStyle = "rgba(251,191,36,.10)";
          c2.beginPath(); c2.moveTo(qc[0], qc[1]);
          c2.lineTo(qa[0], qa[1]);
          const qb = H.proj(cutPts[(a + 1) % cutPts.length], scale);
          c2.lineTo(qb[0], qb[1]); c2.closePath(); c2.fill();
        }
        c2.restore();
      }
      const cutEdges = [];
      for (let a = 0; a < cuts.length; a++) for (let b = a + 1; b < cuts.length; b++) {
        const ea = cuts[a].edge, eb = cuts[b].edge;
        if (ea[2] === eb[2]) continue;
        const va = data.verts[ea[0]], vb = data.verts[eb[0]];
        let sameFace = true;
        for (let d = 0; d < 4; d++)
          if (d !== ea[2] && d !== eb[2] && va[d] !== vb[d]) sameFace = false;
        if (sameFace) cutEdges.push([a, b, 0]);
      }
      drawEdges(S, H, cutPts, cutEdges, scale, () => 42, 3, .98);
      drawVerts(S, H, cutPts, scale, () => "#fbbf24", 4.4);
      /* 右侧 c 标尺:拓扑在 c=±2,0 处改变 */
      const bx = S.w - 66, by0 = 92, by1 = S.h - 104;
      H.line2(bx, by0, bx, by1, "rgba(255,255,255,.3)", 2);
      for (const tv of [-4, -2, 0, 2, 4]) {
        const ty = lerp(by0, by1, (tv + 4) / 8);
        H.line2(bx - 6, ty, bx + 6, ty, tv === 0 ? "#fbbf24" : "rgba(255,255,255,.5)", 1.4);
        H.label(String(tv), bx + 12, ty + 5, "rgba(219,226,255,.75)", 12);
      }
      const cy = lerp(by0, by1, (c + 4) / 8);
      H.halo(bx, cy, 24, "rgba(251,191,36,.85)", .55);
      H.dot2(bx, cy, 6.5, "#fbbf24");
      H.label("c", bx, by0 - 16, "#ffe9bd", 17, "center");
      const shape = Math.abs(c) > 2 ? "正四面体" :
        Math.abs(c) < .12 ? "截角四面体(趋于正八面体)" : "截角四面体";
      H.caption(`x+y+z+w = ${c.toFixed(2)} : 截面为${shape},${cuts.length} 个顶点`,
        "超平面扫过超立方体,截面在 c = ±2 与 c = 0 处改变拓扑");
    },
    hopf(S, H) {
      const per = Math.round(S.p), scale = Math.min(S.w, S.h) * .30;
      const rings = [0.45, 0.95, 1.45, 1.95, 2.45];
      const fiberPt = (theta, phi, tt) => {
        const z1 = [Math.cos(theta / 2) * Math.cos(tt + phi / 2),
                    Math.cos(theta / 2) * Math.sin(tt + phi / 2)];
        const z2 = [Math.sin(theta / 2) * Math.cos(tt - phi / 2),
                    Math.sin(theta / 2) * Math.sin(tt - phi / 2)];
        const den = Math.max(.28, 1 - z2[1]);
        return [z1[0] / den, z1[1] / den, z2[0] / den].map(x => clamp(x, -2.6, 2.6));
      };
      const beads = [];
      rings.forEach((theta, ri) => {
        for (let k = 0; k < per; k++) {
          const phi = k / per * TAU + ri * .35, pts = [];
          for (let i = 0; i <= 44; i++)
            pts.push(fiberPt(theta, phi, i / 44 * TAU + S.t * .25));
          H.glowPoly3(pts, scale, hsl(185 + ri * 42, 88, 64), 1.55, true);
          beads.push({ p: fiberPt(theta, phi, S.t * 1.15 + k * 1.7 + ri), ri });
        }
      });
      drawVerts(S, H, beads.map(b => b.p), scale,
        i => hsl(185 + beads[i].ri * 42, 95, 74), 3.1, 200);
      /* 右下角:S² 底空间小图,点 = 每条纤维的 Hopf 像 */
      const R = Math.min(S.w, S.h) * .115, cx = S.w - R - 34, cy = S.h - R - 34;
      const c2 = C2(); c2.save();
      c2.strokeStyle = "rgba(219,226,255,.55)"; c2.lineWidth = 1.4;
      c2.beginPath(); c2.arc(cx, cy, R, 0, TAU); c2.stroke();
      c2.globalAlpha = .35;
      c2.beginPath(); c2.ellipse(cx, cy, R, R * .34, 0, 0, TAU); c2.stroke();
      c2.beginPath(); c2.ellipse(cx, cy, R * .34, R, 0, 0, TAU); c2.stroke();
      c2.restore();
      const spin = S.t * .3;
      rings.forEach((theta, ri) => {
        for (let k = 0; k < per; k++) {
          const phi = k / per * TAU + ri * .35 + spin;
          const x = Math.sin(theta) * Math.cos(phi), y = Math.cos(theta);
          const z = Math.sin(theta) * Math.sin(phi);
          H.dot2(cx + x * R, cy - y * R, z > 0 ? 3.4 : 2,
            hsl(185 + ri * 42, 92, z > 0 ? 70 : 42), false);
        }
      });
      H.label("底空间 S²", cx, cy - R - 10, "#dbe2ff", 13, "center");
      H.legend(rings.map((th, ri) =>
        [hsl(185 + ri * 42, 88, 64), `θ = ${th.toFixed(2)} 的环面层`]));
      H.caption(`${rings.length} 层环面 × ${per} 条纤维 = ${rings.length * per} 条圆`,
        "每条纤维对应 S² 上一点;任意两条纤维的环绕数 Lk = 1");
    },
    quaternion(S, H) {
      let u = [S.p, .62, .34];
      const ul = Math.hypot(...u); u = u.map(x => x / ul);
      const th = S.t * .85, half = th / 2;
      const q = [Math.cos(half), u[0] * Math.sin(half), u[1] * Math.sin(half), u[2] * Math.sin(half)];
      const rotQ = (v, ang) => {
        const hh = ang / 2, w = Math.cos(hh), s = Math.sin(hh);
        const x = u[0] * s, y = u[1] * s, z = u[2] * s;
        const [vx, vy, vz] = v;
        const tx = 2 * (y * vz - z * vy), ty = 2 * (z * vx - x * vz), tz = 2 * (x * vy - y * vx);
        return [vx + w * tx + (y * tz - z * ty),
                vy + w * ty + (z * tx - x * tz),
                vz + w * tz + (x * ty - y * tx)];
      };
      const data = H.once("quat", st => { st.data = hypercubeData(3); }).data;
      const scale = Math.min(S.w, S.h) * .27;
      const cubeAt = ang => data.verts.map(v => rotQ(v.map(x => x * .82), ang));
      for (const [da, al] of [[.5, .12], [.25, .22]])
        drawEdges(S, H, cubeAt(th - da), data.edges, scale, e => 195 + e[2] * 55, 1.7, al);
      const pts = cubeAt(th);
      drawFaces(S, H, pts, data.faces, scale, f => 195 + (f.a + f.b) * 27, .15);
      drawEdges(S, H, pts, data.edges, scale, e => 195 + e[2] * 55, 2.4, .97);
      drawVerts(S, H, pts, scale, () => "#7dd3fc", 3.4);
      /* 被追踪顶点的圆形轨迹(绕轴的圆) */
      const v0 = [.82, .82, .82];
      const along = u[0] * v0[0] + u[1] * v0[1] + u[2] * v0[2];
      const cen = u.map(x => x * along);
      const path = [];
      for (let i = 0; i <= 72; i++) path.push(rotQ(v0, i / 72 * TAU));
      H.poly3(path, scale, "rgba(251,191,36,.5)", 1.5, true, .8);
      H.line3(cen, pts[7], scale, "rgba(251,191,36,.65)", 1.4, .9);
      const qp = H.proj(pts[7], scale);
      H.halo(qp[0], qp[1], 30, "rgba(251,191,36,.9)", .6);
      H.dot2(qp[0], qp[1], 5, "#fde68a");
      H.line3(u.map(x => x * -1.55), u.map(x => x * 1.55), scale, "#fbbf24", 2.6, .95);
      const tip = H.proj(u.map(x => x * 1.55), scale);
      H.label("轴 u", tip[0] + 8, tip[1] - 6, "#fde68a", 15);
      H.axes3(scale, 1.45);
      const names = ["w=cos(θ/2)", "x", "y", "z"];
      q.forEach((v, i) => {
        const bx = 30 + i * 128, by = S.h - 92;
        ctxFill(bx, by - 12, 104, 12, "rgba(255,255,255,.12)");
        ctxFill(bx + 52, by - 12, v * 52, 12, hsl(200 + i * 45, 85, 62));
        H.label(names[i] + " " + v.toFixed(2), bx, by - 20, "#dbe2ff", 13);
      });
      H.caption(`θ = ${((th * 180 / Math.PI) % 360).toFixed(0)}° ,  u = (${u.map(x => x.toFixed(2)).join(", ")})`,
        "q 与 −q 给出同一旋转:转满 360° 后 q 变号,要转 720° 才回到原点");
    },
    ballVolume(S, H) {
      const nMax = Math.round(S.p);
      const map = H.axes2(0, nMax + 1, 0, 5.6);
      const bw = (S.w - 90) / (nMax + 1) * .62;
      const V = n => Math.pow(Math.PI, n / 2) / gamma(n / 2 + 1);
      const c2 = C2();
      for (let n = 1; n <= nMax; n++) {
        const grow = clamp(S.t * 1.1 - n * .05, 0, 1);
        const ease = 1 - Math.pow(1 - grow, 3);
        const [x, y] = map(n, V(n) * ease), [, y0] = map(n, 0);
        const grad = c2.createLinearGradient(0, y, 0, y0);
        grad.addColorStop(0, hsl(200 + n * 9, 88, n === 5 ? 72 : 58));
        grad.addColorStop(1, hsl(230 + n * 9, 80, 26));
        c2.save(); c2.fillStyle = grad;
        c2.beginPath(); c2.roundRect(x - bw / 2, y, bw, Math.max(1, y0 - y), 4);
        c2.fill(); c2.restore();
        if (n % 2 === 1 || nMax <= 14) H.label(String(n), x, y0 + 20, "#a7aecb", 12, "center");
        if (n === 5 && ease > .95) {
          H.halo(x, y, 34, "rgba(253,230,138,.9)", .55);
          H.label("V₅ 最大 ≈ 5.26", x, y - 14, "#ffe9bd", 16, "center");
        }
      }
      /* 连续延拓曲线 V(x),x∈ℝ */
      H.plot(map, x => x <= 0 ? NaN : V(x), .2, nMax + .6, "#fde68a", 2.2, 300);
      const [lx, ly] = map(nMax, V(nMax));
      H.dot2(lx, ly, 4, "#fde68a");
      H.label("V" + nMax + " ≈ " + V(nMax).toExponential(2), lx - 8, ly - 14, "#ffe9bd", 14, "right");
      H.label("维度 n →", S.w - 110, S.h - 18, "#a7aecb", 14);
      H.caption(`Vₙ = π^(n/2) / Γ(n/2+1) ,  V₅ ≈ ${V(5).toFixed(3)} 为峰值`,
        `V${nMax} / V₅ ≈ ${(V(nMax) / V(5)).toExponential(2)}:高维球体积趋于 0,且几乎全贴在球面附近`);
    },
    mandelbrot(S, H) {
      const zoomE = S.p + .22 * Math.sin(S.t * .3);
      const zoom = Math.pow(10, -zoomE);
      const cx = -0.743643887, cy = 0.131825904, span = 3.1 * zoom;
      const maxI = Math.round(90 + S.p * 45);
      const rect = H.pixels(270, 203, (u, v) => {
        const x0 = cx + (u - .5) * span * 1.33, y0 = cy + (.5 - v) * span;
        let x = 0, y = 0, i = 0;
        while (x * x + y * y < 256 && i < maxI) {
          const xt = x * x - y * y + x0; y = 2 * x * y + y0; x = xt; i++;
        }
        if (i >= maxI) return [3, 5, 16];
        const mu = i + 1 - Math.log2(Math.log2(Math.hypot(x, y)));
        const c = PAL_FIRE(fract(mu * .045));
        const glow = clamp(mu / maxI * 2.2, .25, 1);
        return c.map(vv => Math.round(vv * glow));
      }, "mb" + zoomE.toFixed(1));
      frameRect(H, rect, "#f59e0b");
      /* 中心点 c 的临界轨道 0→c→c²+c→… 叠加显示 */
      const toPx = (x, y) => [rect[0] + ((x - cx) / (span * 1.33) + .5) * rect[2],
                              rect[1] + (.5 - (y - cy) / span) * rect[3]];
      let ox = 0, oy = 0; const orbit = [];
      for (let i = 0; i < 60; i++) {
        const xt = ox * ox - oy * oy + cx; oy = 2 * ox * oy + cy; ox = xt;
        orbit.push(toPx(ox, oy));
        if (ox * ox + oy * oy > 4) break;
      }
      H.polyline2(orbit, "rgba(255,243,214,.75)", 1.5, .85, true);
      orbit.forEach((p, i) => { if (i % 3 === 0) H.dot2(p[0], p[1], 2.2, "#fff3d6", false); });
      const [ccx, ccy] = toPx(cx, cy);
      H.halo(ccx, ccy, 30, "rgba(245,158,11,.9)", .5);
      H.dot2(ccx, ccy, 3.6, "#ffffff");
      /* 比例尺:画面宽度对应的复平面尺度 */
      const barW = rect[2] * .22;
      H.line2(rect[0] + 18, rect[1] + rect[3] - 20, rect[0] + 18 + barW,
        rect[1] + rect[3] - 20, "rgba(255,243,214,.85)", 2.4);
      H.label("≈ " + (span * 1.33 * .22).toExponential(1),
        rect[0] + 18 + barW / 2, rect[1] + rect[3] - 28, "#fff3d6", 13, "center");
      H.caption(`放大 ≈ 10^${zoomE.toFixed(1)} ,  视野宽 ${(span * 1.33).toExponential(2)}`,
        `中心 c = −0.74364 + 0.13183i(海马谷);白点轨迹为临界轨道,最大迭代 ${maxI} 次`);
    },
    julia(S, H) {
      const a = S.t * .32, cx = S.p * Math.cos(a), cy = S.p * Math.sin(a);
      const rect = H.pixels(250, 188, (u, v) => {
        let x = (u - .5) * 3.4, y = (.5 - v) * 2.55, i = 0;
        while (x * x + y * y < 256 && i < 92) {
          const xt = x * x - y * y + cx; y = 2 * x * y + cy; x = xt; i++;
        }
        if (i >= 92) return [4, 10, 14];
        const mu = i + 1 - Math.log2(Math.log2(Math.hypot(x, y)));
        const c = PAL_OCEAN(fract(mu * .05));
        const glow = clamp(mu / 60, .3, 1);
        return c.map(vv => Math.round(vv * glow));
      }, "ju" + cx.toFixed(1) + "," + cy.toFixed(1));
      frameRect(H, rect, "#34d399");
      /* 临界轨道:逃逸 ⇔ 集合碎裂(Fatou–Julia 定理) */
      const toPx = (x, y) => [rect[0] + (x / 3.4 + .5) * rect[2],
                              rect[1] + (.5 - y / 2.55) * rect[3]];
      let ox = 0, oy = 0, escaped = -1; const orbit = [toPx(0, 0)];
      for (let i = 0; i < 200; i++) {
        const xt = ox * ox - oy * oy + cx; oy = 2 * ox * oy + cy; ox = xt;
        if (i < 40) orbit.push(toPx(ox, oy));
        if (ox * ox + oy * oy > 4) { escaped = i + 1; break; }
      }
      H.polyline2(orbit, "rgba(255,243,214,.8)", 1.5, .9, true);
      orbit.forEach((p, i) => { if (i % 2 === 0) H.dot2(p[0], p[1], 2.2, "#fff3d6", false); });
      H.legend([["#fff3d6", "临界轨道 0→c→c²+c→…"],
                [escaped > 0 ? "#fb7185" : "#34d399",
                 escaped > 0 ? `第 ${escaped} 步逃逸 → 碎裂` : "200 步未逃逸 → 连通"]]);
      H.caption(`c = ${cx.toFixed(3)} ${cy >= 0 ? "+" : "−"} ${Math.abs(cy).toFixed(3)}i ,  |c| = ${S.p.toFixed(2)}`,
        "c 沿圆周运动;c 在曼德博集合内时朱利亚集合连通,否则碎成尘埃");
    },
    mandelbulb(S, H) {
      const power = Math.round(S.p), ang = .6 + (S.rotY - .62) * 1.3;
      const cam = [Math.sin(ang) * 2.6, .75, Math.cos(ang) * 2.6];
      const fwd = norm3([-cam[0], -.55, -cam[2]]);
      const right = norm3(cross3(fwd, [0, 1, 0]));
      const up = cross3(right, fwd);
      const cpow = (c, s, n) => { /* (c+is)^n 复数快速幂,避免三角函数 */
        let rc = 1, rs = 0, bc = c, bs = s;
        while (n > 0) {
          if (n & 1) { const t = rc * bc - rs * bs; rs = rc * bs + rs * bc; rc = t; }
          const t = bc * bc - bs * bs; bs = 2 * bc * bs; bc = t;
          n >>= 1;
        }
        return [rc, rs];
      };
      const DE = p => {
        let zx = p[0], zy = p[1], zz = p[2], dr = 1, r = 0;
        for (let i = 0; i < 7; i++) {
          r = Math.sqrt(zx * zx + zy * zy + zz * zz);
          if (r > 2.2) break;
          const cosT = zz / r;
          const sinT = Math.sqrt(Math.max(0, 1 - cosT * cosT));
          const rho = Math.sqrt(zx * zx + zy * zy);
          const cosP = rho > 1e-9 ? zx / rho : 1;
          const sinP = rho > 1e-9 ? zy / rho : 0;
          const [cosPT, sinPT] = cpow(cosT, sinT, power);
          const [cosPP, sinPP] = cpow(cosP, sinP, power);
          const zr = Math.pow(r, power);
          dr = power * zr / r * dr + 1;
          zx = zr * sinPT * cosPP + p[0];
          zy = zr * sinPT * sinPP + p[1];
          zz = zr * cosPT + p[2];
        }
        return .5 * Math.log(Math.max(r, 1e-6)) * r / dr;
      };
      const rect = H.pixels(132, 99, (u, v) => {
        const dir = norm3([0, 1, 2].map(i =>
          fwd[i] * 1.55 + right[i] * (u - .5) * 1.5 + up[i] * (.5 - v) * 1.13));
        /* 先与包围球求交,未命中的射线直接返回背景 */
        const oc = cam, bq = oc[0]*dir[0] + oc[1]*dir[1] + oc[2]*dir[2];
        const cq = oc[0]*oc[0] + oc[1]*oc[1] + oc[2]*oc[2] - 1.85;
        const disc = bq*bq - cq;
        const bg = [Math.round(6 + 14 * (1 - v)), Math.round(8 + 10 * (1 - v)),
                    Math.round(22 + 26 * (1 - v))];
        if (disc < 0) return bg;
        let dist = Math.max(0, -bq - Math.sqrt(disc)), hit = -1, minD = 1e9, hitP = null;
        for (let i = 0; i < 30; i++) {
          const p = cam.map((c, k) => c + dir[k] * dist);
          const d = DE(p);
          if (d < minD) minD = d;
          if (d < .0016) { hit = i; hitP = p; break; }
          dist += d * .92;
          if (dist > 6) break;
        }
        if (hit < 0) { /* 擦过表面的射线给轮廓辉光 */
          const g = clamp(1 - minD / .06, 0, 1);
          return bg.map((vv, i) => Math.round(vv + g * g * [150, 80, 190][i]));
        }
        const ao = clamp(1.18 - hit / 40, .16, 1);       /* 步数多≈凹陷处,环境遮蔽 */
        const height = clamp((hitP[2] + 1.2) / 2.4, 0, 1);
        const c = PAL_FIRE(.08 + height * .34);
        return c.map(vv => Math.round(vv * ao));
      }, "bulb" + power.toFixed(1) + "," + Math.round((ang % TAU) * 5));
      frameRect(H, rect, "#c084fc");
      H.caption(`Mandelbulb 幂次 p = ${power}`,
        "球坐标 (r,θ,φ) ↦ (r^p, pθ, pφ) 的距离估计光线步进;拖动旋转视角");
    },
    mandelbox(S, H) {
      const scaleF = Math.abs(S.p) < .25 ? .25 * Math.sign(S.p || 1) : S.p;
      const rect = H.pixels(240, 180, (u, v) => {
        const p0 = [(u - .5) * 5.2, (.5 - v) * 3.9, 0];
        let z = p0.slice(), i = 0, trap = 1e9;
        const fold = x => x > 1 ? 2 - x : x < -1 ? -2 - x : x;
        while (i < 46) {
          z = z.map(fold);
          const r2 = z[0] * z[0] + z[1] * z[1] + z[2] * z[2];
          if (r2 < .25) z = z.map(x => x * 4);
          else if (r2 < 1) z = z.map(x => x / r2);
          z = z.map((x, k) => scaleF * x + p0[k]);
          trap = Math.min(trap, Math.hypot(z[0], z[1]));
          if (Math.hypot(...z) > 24) break;
          i++;
        }
        const c = PAL_NEON(fract(i * .055 + clamp(1 - trap, 0, 1) * .25));
        const glow = i >= 46 ? .32 : clamp(.3 + i / 40, .3, 1);
        return c.map(vv => Math.round(vv * glow));
      }, "box" + scaleF.toFixed(2));
      frameRect(H, rect, "#a78bfa");
      H.caption(`Mandelbox 切片 z = 0 ,  缩放 s = ${scaleF.toFixed(2)}`,
        "盒折叠(镜面反射)+ 球折叠(反演)迭代;|s| 越大结构越尖锐,s<0 时内外翻转");
    },
    koch(S, H) {
      const depth = Math.round(S.p);
      const pts = H.once("koch" + depth, st => {
        let p = [[0, 1], [-.87, -.5], [.87, -.5], [0, 1]];
        for (let d = 0; d < depth; d++) {
          const next = [];
          for (let i = 0; i < p.length - 1; i++) {
            const a = p[i], b = p[i + 1];
            const p1 = [lerp(a[0], b[0], 1 / 3), lerp(a[1], b[1], 1 / 3)];
            const p2 = [lerp(a[0], b[0], 2 / 3), lerp(a[1], b[1], 2 / 3)];
            const dx = p2[0] - p1[0], dy = p2[1] - p1[1];
            const peak = [p1[0] + dx * .5 - dy * Math.sqrt(3) / 2,
                          p1[1] + dy * .5 + dx * Math.sqrt(3) / 2];
            next.push(a, p1, peak, p2);
          }
          next.push(p[p.length - 1]); p = next;
        }
        st.pts = p;
      }).pts;
      const R = Math.min(S.w, S.h) * .36, cx = S.w / 2, cy = S.h / 2 + 18;
      const toPx = p => [cx + p[0] * R, cy - p[1] * R];
      H.halo(cx, cy, R * 1.25, "rgba(56,189,248,.5)", .35);
      /* 内部渐变填充 */
      const c2 = C2();
      const grad = c2.createRadialGradient(cx, cy, 10, cx, cy, R * 1.15);
      grad.addColorStop(0, "rgba(125,211,252,.34)");
      grad.addColorStop(1, "rgba(59,130,246,.05)");
      c2.save(); c2.fillStyle = grad; c2.beginPath();
      pts.forEach((p, i) => { const q = toPx(p);
        i ? c2.lineTo(q[0], q[1]) : c2.moveTo(q[0], q[1]); });
      c2.closePath(); c2.fill(); c2.restore();
      /* 描边生长动画:辉光层 + 亮芯 */
      const frac = .25 + .75 * (0.5 + 0.5 * Math.sin(S.t * .7));
      const upto = Math.max(2, Math.floor(pts.length * frac));
      const seg = pts.slice(0, upto).map(toPx);
      H.polyline2(seg, "#38bdf8", 2.3, .98, true);
      const tip = seg[seg.length - 1];
      H.halo(tip[0], tip[1], 26, "rgba(186,230,253,.9)", .6);
      H.dot2(tip[0], tip[1], 3.6, "#ffffff");
      const area = 1 + .6 * (1 - Math.pow(4 / 9, depth));
      H.caption(`第 ${depth} 次迭代 : ${3 * Math.pow(4, depth)} 条边 ,  周长 = ${Math.pow(4 / 3, depth).toFixed(2)}·L₀`,
        `面积 = ${area.toFixed(3)}·A₀ → 8/5·A₀:周长趋于无穷,面积却收敛;自相似维数 log4/log3 ≈ 1.262`);
    },
    sierpinski(S, H) {
      const depth = Math.round(S.p);
      const R = Math.min(S.w, S.h) * .42, cx = S.w / 2, cy = S.h / 2 + R * .28;
      const A = [cx, cy - R], B = [cx - R * .9, cy + R * .62], C = [cx + R * .9, cy + R * .62];
      const c2 = C2();
      const tri = (a, b, c, d, path) => {
        if (d === 0) {
          const hue = 140 + path * 46 + depth * 6;
          const g = c2.createLinearGradient(a[0], a[1], b[0], c[1]);
          g.addColorStop(0, hsl(hue, 82, 58, .92));
          g.addColorStop(1, hsl(hue + 40, 82, 34, .92));
          c2.fillStyle = g;
          c2.beginPath(); c2.moveTo(...a); c2.lineTo(...b); c2.lineTo(...c);
          c2.closePath(); c2.fill();
          c2.strokeStyle = "rgba(220,255,235,.28)"; c2.lineWidth = .6; c2.stroke();
          return;
        }
        const ab = mid(a, b), bc = mid(b, c), ca = mid(c, a);
        tri(a, ab, ca, d - 1, path); tri(ab, b, bc, d - 1, path + 1);
        tri(ca, bc, c, d - 1, path + 2);
      };
      tri(A, B, C, depth, 0);
      /* 混沌游戏:落点按所选顶点着色,加色叠加发光 */
      const st = H.once("chaos" + Math.round(S.w) + "x" + Math.round(S.h), st => {
        const rnd = mulberry(42); let p = [cx, cy]; st.pts = [];
        const corners = [A, B, C];
        for (let i = 0; i < 4200; i++) {
          const k = Math.floor(rnd() * 3);
          p = mid(p, corners[k]); if (i > 20) st.pts.push([p[0], p[1], k]);
        }
      });
      const n = Math.floor((S.t * 650) % st.pts.length);
      const cornerCols = ["rgba(255,243,214,.9)", "rgba(125,211,252,.9)", "rgba(253,164,175,.9)"];
      c2.save(); c2.globalCompositeOperation = "lighter";
      for (let i = 0; i < n; i++) {
        c2.fillStyle = cornerCols[st.pts[i][2]];
        c2.fillRect(st.pts[i][0], st.pts[i][1], 1.8, 1.8);
      }
      c2.restore();
      if (n > 0) {
        const last = st.pts[n - 1];
        H.halo(last[0], last[1], 22, "rgba(255,243,214,.9)", .6);
        H.dot2(last[0], last[1], 3.2, "#ffffff");
      }
      H.legend(cornerCols.map((col, i) => [col, "朝顶点 " + "ABC"[i] + " 走一半"]));
      H.caption(`第 ${depth} 级 : ${Math.pow(3, depth)} 个小三角形 ,  面积剩 (3/4)^${depth} = ${Math.pow(3 / 4, depth).toFixed(3)}`,
        "自相似维数 D = log3/log2 ≈ 1.585;混沌游戏随机迭代,图案自现");
    },
    menger(S, H) {
      const level = clamp(Math.round(S.p), 0, 3);
      const st = H.once("menger" + level, st => {
        st.cubes = [];
        const rec = (c, size, d) => {
          if (d === 0) { st.cubes.push([c, size]); return; }
          for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) {
            const zeros = (i === 0) + (j === 0) + (k === 0);
            if (zeros >= 2) continue;
            rec([c[0] + i * size / 3, c[1] + j * size / 3, c[2] + k * size / 3], size / 3, d - 1);
          }
        };
        rec([0, 0, 0], 1.9, level);
      });
      const scale = Math.min(S.w, S.h) * .34;
      const faces = [];
      const dirs = [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
      const light = norm3([.5, .8, .45]);
      for (const [c, size] of st.cubes) {
        const h = size / 2;
        for (const d of dirs) {
          const ax = d.findIndex(x => x !== 0);
          const others = [0, 1, 2].filter(x => x !== ax);
          const corners = [[-1,-1],[1,-1],[1,1],[-1,1]].map(([a, b]) => {
            const v = c.slice(); v[ax] += d[ax] * h;
            v[others[0]] += a * h; v[others[1]] += b * h; return v;
          });
          const diff = Math.abs(d[0] * light[0] + d[1] * light[1] + d[2] * light[2]);
          faces.push({ corners, depth: H.proj(c, scale)[2], diff,
            hue: 34 + 26 * clamp((c[1] + .95) / 1.9, 0, 1) });
        }
      }
      faces.sort((a, b) => a.depth - b.depth);
      const c2 = C2(), vCache = new Map();
      const projC = p => {
        const k = Math.round(p[0] * 90) + "," + Math.round(p[1] * 90) + "," + Math.round(p[2] * 90);
        let q = vCache.get(k);
        if (!q) { q = H.proj(p, scale); vCache.set(k, q); }
        return q;
      };
      for (const f of faces) {
        c2.beginPath();
        f.corners.forEach((p, i) => { const q = projC(p);
          i ? c2.lineTo(q[0], q[1]) : c2.moveTo(q[0], q[1]); });
        c2.closePath();
        c2.fillStyle = hsl(f.hue, 74, 12 + f.diff * 40);
        c2.fill();
        c2.strokeStyle = "rgba(20,10,0,.4)"; c2.lineWidth = .5; c2.stroke();
      }
      H.caption(`第 ${level} 级 : ${Math.pow(20, level)} 个小立方体 ,  体积剩 (20/27)^${level} = ${Math.pow(20 / 27, level).toFixed(3)}`,
        "豪斯多夫维数 log20/log3 ≈ 2.727:体积趋于 0,表面积却趋于无穷");
    },
    newton(S, H) {
      const n = Math.round(S.p);
      const roots = Array.from({ length: n }, (_, k) =>
        [Math.cos(TAU * k / n), Math.sin(TAU * k / n)]);
      const rect = H.pixels(240, 180, (u, v) => {
        let x = (u - .5) * 3.6, y = (.5 - v) * 2.7, i = 0;
        for (; i < 36; i++) {
          const r2 = x * x + y * y;
          if (r2 < 1e-9) break;
          const ang = Math.atan2(y, x), rn = Math.pow(r2, (n - 1) / 2);
          const dx = rn * Math.cos((n - 1) * ang), dy = rn * Math.sin((n - 1) * ang);
          const den = dx * dx + dy * dy;
          /* z ← z(1−1/n) + 1/(n·z^(n−1)) */
          x = x * (1 - 1 / n) + dx / (n * den);
          y = y * (1 - 1 / n) - dy / (n * den);
          let done = false;
          for (const r of roots) if ((x - r[0]) ** 2 + (y - r[1]) ** 2 < 1e-8) done = true;
          if (done) break;
        }
        let best = 0, bd = 1e9;
        roots.forEach((r, k) => { const d = Math.hypot(x - r[0], y - r[1]);
          if (d < bd) { bd = d; best = k; } });
        const shade = clamp(1 - i / 40, .18, 1);
        return hsv(best * 360 / n + 10, .8, .25 + .75 * shade * shade);
      }, "newton" + n);
      frameRect(H, rect, "#93c5fd");
      const toPx = (x, y) => [rect[0] + (x / 3.6 + .5) * rect[2],
                              rect[1] + (.5 - y / 2.7) * rect[3]];
      const [ox, oy] = toPx(0, 0);
      const c2 = C2(); c2.save();
      c2.strokeStyle = "rgba(255,255,255,.4)"; c2.setLineDash([5, 6]); c2.lineWidth = 1.2;
      c2.beginPath();
      c2.ellipse(ox, oy, rect[2] / 3.6, rect[3] / 2.7, 0, 0, TAU); c2.stroke();
      c2.restore();
      roots.forEach((r, k) => {
        const [px, py] = toPx(r[0], r[1]);
        H.halo(px, py, 24, hsl(k * 360 / n + 10, 95, 70, .9), .55);
        H.dot2(px, py, 4.6, "#ffffff");
        H.label(k === 0 ? "1" : "ω^" + k, px + 10, py - 8, "#ffffff", 14);
      });
      H.caption(`牛顿法求 z^${n} = 1 的 ${n} 个根(虚线为单位圆)`,
        "颜色 = 收敛到哪个根,亮度 = 收敛快慢;分形边界上任意接近的初值命运完全不同");
    },
    apollonian(S, H) {
      const depth = Math.round(S.p);
      const st = H.once("apol" + depth, st => {
        st.circles = [{ x: 0, y: 0, r: 1, d: 0 }];
        const d0 = 2 / (2 + Math.sqrt(3)), r0 = 1 - d0;
        const inners = [0, 1, 2].map(k => {
          const a = Math.PI / 2 + k * TAU / 3;
          return { x: d0 * Math.cos(a), y: d0 * Math.sin(a), r: r0, d: 1 };
        });
        st.circles.push(...inners);
        const outer = { x: 0, y: 0, r: 1, d: 0, k: -1 };
        const toK = c => ({ ...c, k: c.k !== undefined ? c.k : 1 / c.r });
        const soddy = (A, B, C, avoid) => {
          const k4 = A.k + B.k + C.k + 2 * Math.sqrt(Math.max(0,
            A.k * B.k + B.k * C.k + C.k * A.k));
          const k4b = A.k + B.k + C.k - 2 * Math.sqrt(Math.max(0,
            A.k * B.k + B.k * C.k + C.k * A.k));
          const solve = k => {
            const pts = [A, B, C].map(c => [c.k * c.x, c.k * c.y]);
            const s = [pts[0][0] + pts[1][0] + pts[2][0], pts[0][1] + pts[1][1] + pts[2][1]];
            const cross = (p, q) => [p[0] * q[0] - p[1] * q[1], p[0] * q[1] + p[1] * q[0]];
            const sq = p => { const r = Math.hypot(...p), a = Math.atan2(p[1], p[0]) / 2;
              return [Math.sqrt(r) * Math.cos(a), Math.sqrt(r) * Math.sin(a)]; };
            const t1 = sq(cross(pts[0], pts[1])), t2 = sq(cross(pts[1], pts[2])),
                  t3 = sq(cross(pts[2], pts[0]));
            const cand = [1, -1].map(sg => ({
              x: (s[0] + 2 * sg * (t1[0] + t2[0] + t3[0])) / k,
              y: (s[1] + 2 * sg * (t1[1] + t2[1] + t3[1])) / k, r: 1 / k, k }));
            return cand;
          };
          const cands = [...solve(k4), ...solve(k4b)];
          let best = null, bestScore = -1;
          for (const c of cands) {
            if (!(c.r > 0.0015 && c.r < 1)) continue;
            const distAvoid = Math.hypot(c.x - avoid.x, c.y - avoid.y);
            const tangency = [A, B, C].reduce((acc, o) => {
              const dd = Math.hypot(c.x - o.x, c.y - o.y);
              const expect = o.k < 0 ? Math.abs(o.r - c.r) : o.r + c.r;
              return acc - Math.abs(dd - expect);
            }, 0);
            const score = tangency + (distAvoid > .05 ? 1 : -2);
            if (score > bestScore) { bestScore = score; best = c; }
          }
          return best;
        };
        const rec = (A, B, C, avoid, d) => {
          if (d > depth) return;
          const c = soddy(toK(A), toK(B), toK(C), avoid);
          if (!c) return;
          c.d = d; st.circles.push(c);
          rec(A, B, c, C, d + 1); rec(B, C, c, A, d + 1); rec(C, A, c, B, d + 1);
        };
        const [a, b, c] = inners;
        rec(outer, a, b, c, 2); rec(outer, b, c, a, 2); rec(outer, c, a, b, 2);
        rec(a, b, c, outer, 2);
      });
      const R = Math.min(S.w, S.h) * .40, cx = S.w / 2, cy = S.h / 2;
      const c2 = C2();
      H.halo(cx, cy, R * 1.18, "rgba(52,211,153,.45)", .35);
      const reveal = 1 + (S.t * .8) % (depth + 1.6);
      for (const c of st.circles) {
        if (c.d > reveal) continue;
        const px = cx + c.x * R, py = cy - c.y * R, pr = Math.abs(c.r) * R;
        const born = clamp(reveal - c.d, 0, 1);
        if (c.d > 0 && pr > 2.5) {
          const g = c2.createRadialGradient(px - pr * .35, py - pr * .35, pr * .1, px, py, pr);
          g.addColorStop(0, hsl(165 + c.d * 34, 88, 62, .30 * born));
          g.addColorStop(1, hsl(165 + c.d * 34, 88, 40, .07 * born));
          c2.save(); c2.fillStyle = g;
          c2.beginPath(); c2.arc(px, py, pr, 0, TAU); c2.fill(); c2.restore();
        }
        c2.save();
        c2.strokeStyle = hsl(165 + c.d * 34, 88, 66, .92 * born);
        c2.lineWidth = c.d === 0 ? 2.8 : 1.5;
        c2.shadowColor = hsl(165 + c.d * 34, 90, 60); c2.shadowBlur = c.d <= 1 ? 10 : 4;
        c2.beginPath(); c2.arc(px, py, pr, 0, TAU); c2.stroke(); c2.restore();
      }
      H.caption(`阿波罗尼奥斯圆堆积 : 共 ${st.circles.length} 个圆(深度 ${depth})`,
        "每个空隙塞入与三圆相切的圆;曲率满足笛卡尔圆定理 (Σk)² = 2Σk²");
    },
    fractalTree(S, H) {
      const angle = S.p * Math.PI / 180;
      const c2 = C2();
      const sway = Math.sin(S.t * .8) * .035;
      const segs = [], leaves = [];
      const branch = (x, y, dir, len, d) => {
        const x2 = x + Math.cos(dir) * len, y2 = y + Math.sin(dir) * len;
        segs.push([x, y, x2, y2, d]);
        if (d <= 0) { leaves.push([x2, y2]); return; }
        branch(x2, y2, dir - angle + sway * d * .14, len * .76, d - 1);
        branch(x2, y2, dir + angle * .86 + sway * d * .14, len * .74, d - 1);
      };
      const baseY = S.h - 56;
      branch(S.w / 2, baseY, -Math.PI / 2, Math.min(S.h * .24, 165), 10);
      /* 地面光晕 */
      c2.save();
      const gg = c2.createRadialGradient(S.w / 2, baseY + 6, 6, S.w / 2, baseY + 6, S.w * .3);
      gg.addColorStop(0, "rgba(74,222,128,.30)"); gg.addColorStop(1, "rgba(74,222,128,0)");
      c2.fillStyle = gg;
      c2.beginPath(); c2.ellipse(S.w / 2, baseY + 6, S.w * .3, 30, 0, 0, TAU); c2.fill();
      c2.restore();
      /* 按层批量描枝:辉光层 + 渐变色芯 */
      for (const pass of [0, 1]) {
        for (let d = 10; d >= 0; d--) {
          c2.save();
          c2.strokeStyle = hsl(95 + d * 9, 74, pass ? 34 + (10 - d) * 3.2 : 46);
          c2.lineWidth = Math.max(.7, d * .85) * (pass ? 1 : 2.6);
          c2.globalAlpha = pass ? .96 : .16;
          c2.lineCap = "round";
          c2.beginPath();
          for (const s of segs) if (s[4] === d) { c2.moveTo(s[0], s[1]); c2.lineTo(s[2], s[3]); }
          c2.stroke(); c2.restore();
        }
      }
      /* 花朵:批量填充 + 呼吸闪烁 */
      c2.save(); c2.globalCompositeOperation = "lighter";
      leaves.forEach((p, i) => {
        const tw = .55 + .45 * Math.sin(S.t * 2.2 + i * 1.37);
        c2.fillStyle = hsl(320 + (i % 5) * 12, 88, 66, .5 * tw);
        c2.beginPath(); c2.arc(p[0], p[1], 3.4, 0, TAU); c2.fill();
        c2.fillStyle = hsl(45, 95, 82, .8 * tw);
        c2.beginPath(); c2.arc(p[0], p[1], 1.5, 0, TAU); c2.fill();
      });
      /* 飘落花瓣 */
      const rnd = mulberry(7);
      for (let i = 0; i < 42; i++) {
        const seedX = rnd(), seedY = rnd(), seedP = rnd() * TAU;
        const fall = fract(seedY + S.t * .045 * (0.6 + seedX));
        const px = S.w / 2 + (seedX - .5) * S.w * .62 + Math.sin(S.t * 1.3 + seedP) * 22;
        const py = 40 + fall * (baseY - 50);
        c2.fillStyle = hsl(330, 85, 76, .5 * (1 - fall * .6));
        c2.beginPath(); c2.ellipse(px, py, 3.6, 2, seedP + S.t, 0, TAU); c2.fill();
      }
      c2.restore();
      H.caption(`分叉张角 ${S.p.toFixed(0)}° ,  11 层共 2047 段枝 ,  ${leaves.length} 朵花`,
        "每枝按 r≈0.75 缩短:总长 ≈ 171·L₀,却收进有限的树冠里");
    },
    lorenz(S, H) {
      const rho = S.p;
      trajectory(S, H,
        y => [10 * (y[1] - y[0]), y[0] * (rho - y[2]) - y[1], y[0] * y[1] - 8 / 3 * y[2]],
        [1, 1, 20], .008, 5200,
        y => [y[0] / 19, y[1] / 19, (y[2] - 26) / 19], 18, "lorenz" + rho.toFixed(1),
        scale => { /* 两个非平凡平衡点 C± */
          if (rho <= 1) return;
          const s = Math.sqrt(8 / 3 * (rho - 1));
          for (const sg of [1, -1]) {
            const q = H.proj([sg * s / 19, sg * s / 19, (rho - 1 - 26) / 19], scale);
            H.halo(q[0], q[1], 30, "rgba(255,255,255,.8)", .45);
            H.dot2(q[0], q[1], 4, "#ffffff");
            H.label(sg > 0 ? "C₊" : "C₋", q[0] + 10, q[1] - 8, "#ffffff", 15);
          }
        });
      const s = rho > 1 ? Math.sqrt(8 / 3 * (rho - 1)) : 0;
      H.caption(`σ = 10 ,  β = 8/3 ,  ρ = ${rho.toFixed(1)}`,
        rho > 1 ? `平衡点 C± = (±${s.toFixed(1)}, ±${s.toFixed(1)}, ${(rho - 1).toFixed(1)});轨迹绕两叶永不重复`
                : "ρ ≤ 1 时原点稳定,轨迹螺旋收进原点");
    },
    doublePendulum(S, H) {
      const st = H.once("pend" + S.p.toFixed(2), st => {
        st.y = [2.2, 0, 2.2 + S.p, 0];
        st.twin = [2.2, 0, 2.2 + S.p + .001, 0]; /* 影子摆:只差 0.001 rad */
        st.trail = []; st.twinTrail = [];
      });
      const f = y => {
        const [a1, w1, a2, w2] = y, g = 9.8, L = 1, m = 1;
        const den = 2 * m - m * Math.cos(2 * a1 - 2 * a2);
        const dw1 = (-g * 2 * m * Math.sin(a1) - m * g * Math.sin(a1 - 2 * a2)
          - 2 * Math.sin(a1 - a2) * m * (w2 * w2 * L + w1 * w1 * L * Math.cos(a1 - a2))) / (L * den);
        const dw2 = (2 * Math.sin(a1 - a2) * (w1 * w1 * L * 2 * m + g * 2 * m * Math.cos(a1)
          + w2 * w2 * L * m * Math.cos(a1 - a2))) / (L * den);
        return [w1, dw1, w2, dw2];
      };
      if (S.playing) for (let i = 0; i < 4; i++) {
        st.y = rk4(f, st.y, .004); st.twin = rk4(f, st.twin, .004);
      }
      const L = Math.min(S.w, S.h) * .27, cx = S.w / 2, cy = S.h * .30;
      const posOf = y => {
        const p1 = [cx + L * Math.sin(y[0]), cy + L * Math.cos(y[0])];
        return [p1, [p1[0] + L * Math.sin(y[2]), p1[1] + L * Math.cos(y[2])]];
      };
      const [p1, p2] = posOf(st.y), [t1, t2] = posOf(st.twin);
      if (S.playing) {
        st.trail.push(p2); if (st.trail.length > 420) st.trail.shift();
        st.twinTrail.push(t2); if (st.twinTrail.length > 420) st.twinTrail.shift();
      }
      const drawTrail = (trail, hue) => {
        const chunks = 28, per = Math.ceil(trail.length / chunks);
        for (let k = 0; k < chunks; k++) {
          const seg = trail.slice(k * per, Math.min(trail.length, (k + 1) * per + 1));
          if (seg.length < 2) continue;
          H.polyline2(seg, hsl(hue, 92, 34 + 34 * (k / chunks)), 2,
            .12 + .75 * (k / chunks), k > chunks - 6);
        }
      };
      drawTrail(st.twinTrail, 195);
      drawTrail(st.trail, 42);
      /* 影子摆(半透明青色) */
      H.line2(cx, cy, t1[0], t1[1], "rgba(125,211,252,.45)", 2.4);
      H.line2(t1[0], t1[1], t2[0], t2[1], "rgba(125,211,252,.45)", 2.4);
      H.dot2(t1[0], t1[1], 9, "rgba(125,211,252,.55)", false);
      H.dot2(t2[0], t2[1], 9, "rgba(125,211,252,.55)", false);
      /* 主摆 */
      H.line2(cx, cy, p1[0], p1[1], "#e6ecff", 3.6);
      H.line2(p1[0], p1[1], p2[0], p2[1], "#e6ecff", 3.6);
      H.dot2(cx, cy, 6, "#94a3b8");
      H.halo(p1[0], p1[1], 34, "rgba(56,189,248,.85)", .5);
      H.dot2(p1[0], p1[1], 13, "#38bdf8");
      H.halo(p2[0], p2[1], 38, "rgba(251,113,133,.9)", .55);
      H.dot2(p2[0], p2[1], 13, "#fb7185");
      const [a1, w1, a2, w2] = st.y;
      const E = .5 * (2 * w1 * w1 + w2 * w2 + 2 * w1 * w2 * Math.cos(a1 - a2))
        - 9.8 * (2 * Math.cos(a1) + Math.cos(a2));
      const sep = Math.hypot(p2[0] - t2[0], p2[1] - t2[1]) / L;
      H.legend([["#fb7185", "主摆"], ["rgba(125,211,252,.8)", "影子摆(初角差 0.001 rad)"]]);
      H.caption(`总能量 E = ${E.toFixed(2)}(守恒) ,  两摆锤间距 = ${sep.toFixed(3)}·L`,
        `初始角差 ${S.p.toFixed(2)} rad;影子摆只差 0.001 rad,看间距如何指数放大`);
    },
    rossler(S, H) {
      const c = S.p;
      trajectory(S, H,
        y => [-y[1] - y[2], y[0] + .2 * y[1], .2 + y[2] * (y[0] - c)],
        [1, 1, 0], .012, 6500,
        y => [y[0] / 13, y[1] / 13, (y[2] - 6) / 13], 190, "rossler" + c.toFixed(2));
      H.caption(`a = b = 0.2 ,  c = ${c.toFixed(2)}`,
        "轨迹在平面上螺旋外扩,偶尔被踢向第三维再折回;c 增大时由周期走向混沌");
    },
    threeBody(S, H) {
      const st = H.once("tb" + S.p.toFixed(3), st => {
        const v = .93240737 / 2, u = .86473146 / 2;
        st.y = [.97000436, -.24308753, 0, 0, -.97000436, .24308753,
                v + S.p, u, -2 * v, -2 * u, v, u];
        st.trails = [[], [], []]; st.time = 0;
      });
      const f = y => {
        const pos = [[y[0], y[1]], [y[2], y[3]], [y[4], y[5]]];
        const acc = [[0, 0], [0, 0], [0, 0]];
        for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) if (i !== j) {
          const dx = pos[j][0] - pos[i][0], dy = pos[j][1] - pos[i][1];
          const r3 = Math.pow(dx * dx + dy * dy + 1e-6, 1.5);
          acc[i][0] += dx / r3; acc[i][1] += dy / r3;
        }
        return [y[6], y[7], y[8], y[9], y[10], y[11],
                acc[0][0], acc[0][1], acc[1][0], acc[1][1], acc[2][0], acc[2][1]];
      };
      if (S.playing) {
        for (let i = 0; i < 5; i++) st.y = rk4(f, st.y, .0035);
        st.time += 5 * .0035;
      }
      const R = Math.min(S.w, S.h) * .36, cx = S.w / 2, cy = S.h / 2;
      const pos = [[st.y[0], st.y[1]], [st.y[2], st.y[3]], [st.y[4], st.y[5]]];
      const vel = [[st.y[6], st.y[7]], [st.y[8], st.y[9]], [st.y[10], st.y[11]]];
      const cols = ["#38bdf8", "#fbbf24", "#fb7185"];
      const hues = [199, 43, 350];
      pos.forEach((p, i) => {
        const sp = [cx + p[0] * R, cy - p[1] * R];
        if (S.playing) { st.trails[i].push(sp); if (st.trails[i].length > 520) st.trails[i].shift(); }
        const trail = st.trails[i], chunks = 26, per = Math.ceil(trail.length / chunks);
        for (let k = 0; k < chunks; k++) {
          const seg = trail.slice(k * per, Math.min(trail.length, (k + 1) * per + 1));
          if (seg.length < 2) continue;
          H.polyline2(seg, hsl(hues[i], 92, 32 + 36 * (k / chunks)), 2,
            .10 + .8 * (k / chunks), k > chunks - 5);
        }
        H.arrow2(sp[0], sp[1], vel[i][0] * R * .16, -vel[i][1] * R * .16,
          "rgba(255,255,255,.75)", 1.8);
        H.halo(sp[0], sp[1], 40, hsl(hues[i], 95, 68, .9), .55);
        H.dot2(sp[0], sp[1], 10, cols[i]);
        H.dot2(sp[0], sp[1], 4, "#ffffff", false);
      });
      /* 质心标记 */
      const com = [cx + (pos[0][0] + pos[1][0] + pos[2][0]) / 3 * R,
                   cy - (pos[0][1] + pos[1][1] + pos[2][1]) / 3 * R];
      H.line2(com[0] - 8, com[1], com[0] + 8, com[1], "rgba(255,255,255,.6)", 1.4);
      H.line2(com[0], com[1] - 8, com[0], com[1] + 8, "rgba(255,255,255,.6)", 1.4);
      let minD = 1e9;
      for (let i = 0; i < 3; i++) for (let j = i + 1; j < 3; j++)
        minD = Math.min(minD, Math.hypot(pos[i][0] - pos[j][0], pos[i][1] - pos[j][1]));
      H.caption(`t = ${st.time.toFixed(2)} ,  最近星距 = ${minD.toFixed(3)} ,  扰动 = ${S.p.toFixed(3)}`,
        "8 字轨道周期 T ≈ 6.326;白箭头为速度,十字为质心;扰动越大轨道瓦解越快");
    },
    logistic(S, H) {
      const r = S.p;
      const size = Math.min(S.h * .74, S.w * .52), x0 = 70, y0 = S.h - 118;
      const map = (x, y) => [x0 + x * size, y0 - y * size];
      const c2 = C2();
      /* 网格与框 */
      c2.save();
      c2.strokeStyle = "rgba(160,175,220,.14)"; c2.lineWidth = 1;
      for (let i = 1; i < 5; i++) {
        c2.beginPath(); c2.moveTo(x0 + size * i / 5, y0 - size);
        c2.lineTo(x0 + size * i / 5, y0); c2.stroke();
        c2.beginPath(); c2.moveTo(x0, y0 - size * i / 5);
        c2.lineTo(x0 + size, y0 - size * i / 5); c2.stroke();
      }
      c2.strokeStyle = "rgba(230,236,255,.45)"; c2.lineWidth = 1.4;
      c2.strokeRect(x0, y0 - size, size, size);
      c2.setLineDash([6, 6]);
      c2.beginPath(); c2.moveTo(...map(0, 0)); c2.lineTo(...map(1, 1)); c2.stroke();
      c2.setLineDash([]);
      /* 抛物线下方的渐变填充 */
      const grad = c2.createLinearGradient(0, y0 - size, 0, y0);
      grad.addColorStop(0, "rgba(56,189,248,.30)");
      grad.addColorStop(1, "rgba(56,189,248,.02)");
      c2.fillStyle = grad; c2.beginPath(); c2.moveTo(...map(0, 0));
      for (let i = 0; i <= 160; i++) {
        const x = i / 160; c2.lineTo(...map(x, r * x * (1 - x)));
      }
      c2.lineTo(...map(1, 0)); c2.closePath(); c2.fill();
      c2.restore();
      const parab = [];
      for (let i = 0; i <= 160; i++) {
        const x = i / 160; parab.push(map(x, r * x * (1 - x)));
      }
      H.polyline2(parab, "#38bdf8", 2.8, .98, true);
      const [vx, vy] = map(.5, r / 4);
      H.dot2(vx, vy, 4, "#bae6fd");
      H.label("顶点 r/4 = " + (r / 4).toFixed(3), vx + 10, vy - 8, "#bae6fd", 13);
      /* 蛛网轨迹:渐亮 */
      let x = .21;
      const steps = 8 + Math.floor((S.t * 14) % 90);
      const web = [map(x, 0)];
      for (let i = 0; i < steps; i++) {
        const y = r * x * (1 - x);
        web.push(map(x, y), map(y, y));
        x = y;
      }
      const chunks = 18, per = Math.ceil(web.length / chunks);
      for (let k = 0; k < chunks; k++) {
        const seg = web.slice(k * per, Math.min(web.length, (k + 1) * per + 1));
        if (seg.length < 2) continue;
        H.polyline2(seg, hsl(42, 95, 40 + 30 * (k / chunks)), 1.8,
          .25 + .75 * (k / chunks), k > chunks - 4);
      }
      const head = web[web.length - 1];
      H.halo(head[0], head[1], 26, "rgba(251,191,36,.9)", .6);
      H.dot2(head[0], head[1], 4, "#fde68a");
      /* 右侧:分岔图小图 + 当前 r 标记 */
      const bx = x0 + size + 64, bw = Math.max(120, S.w - bx - 36);
      const by1 = 120, by0 = y0;
      c2.save();
      c2.strokeStyle = "rgba(230,236,255,.35)"; c2.lineWidth = 1.2;
      c2.strokeRect(bx, by1, bw, by0 - by1);
      c2.fillStyle = "rgba(125,211,252,.55)";
      const cols = 150;
      for (let i = 0; i < cols; i++) {
        const rr = lerp(2.4, 4, i / (cols - 1));
        let xx = .21;
        for (let k = 0; k < 220; k++) xx = rr * xx * (1 - xx);
        for (let k = 0; k < 46; k++) {
          xx = rr * xx * (1 - xx);
          c2.fillRect(bx + i / (cols - 1) * bw, by0 - xx * (by0 - by1), 1.4, 1.4);
        }
      }
      c2.restore();
      const rx = bx + (r - 2.4) / 1.6 * bw;
      H.line2(rx, by1, rx, by0, "#fbbf24", 2);
      H.label("分岔图 r ∈ [2.4, 4]", bx, by1 - 12, "#a7aecb", 13);
      H.label("r = " + r.toFixed(3), clamp(rx, bx + 34, bx + bw - 34), by1 - 12,
        "#ffe9bd", 15, "center");
      /* 数值判定周期 */
      let xx = .21;
      for (let i = 0; i < 600; i++) xx = r * xx * (1 - xx);
      const tail = [];
      for (let i = 0; i < 80; i++) { xx = r * xx * (1 - xx); tail.push(xx); }
      const clusters = [];
      for (const v of tail)
        if (!clusters.some(c => Math.abs(c - v) < 2e-3)) clusters.push(v);
      const regime = clusters.length <= 16
        ? `周期 ${clusters.length} 轨道` : "混沌(或长周期)";
      H.caption(`r = ${r.toFixed(3)} : ${regime}` +
        (r > 1 && r < 3 ? ` ,  不动点 x* = 1−1/r = ${(1 - 1 / r).toFixed(3)}` : ""),
        "蛛网图:竖直投到抛物线,再水平投到对角线;金线为当前 r 在分岔图中的位置");
    },
  });

  /* 小工具(需访问 ctx 的封装) */
  function ctxStroke(H, x1, y1, x2, y2, color, w) {
    const c2 = C2();
    c2.save(); c2.strokeStyle = color; c2.lineWidth = w; c2.lineCap = "round";
    c2.beginPath(); c2.moveTo(x1, y1); c2.lineTo(x2, y2); c2.stroke(); c2.restore();
  }
  function ctxFill(x, y, w, h, color) {
    const c2 = C2();
    c2.save(); c2.fillStyle = color; c2.fillRect(x, y, w, h); c2.restore();
  }
  function dot2(x, y, r, color) {
    const c2 = C2();
    c2.save(); c2.fillStyle = color; c2.shadowColor = color; c2.shadowBlur = 12;
    c2.beginPath(); c2.arc(x, y, r, 0, TAU); c2.fill(); c2.restore();
  }
  const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  function norm3(v) { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }
  function cross3(a, b) {
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  }
  function hsv(h, s, v) {
    h = ((h % 360) + 360) % 360 / 60;
    const i = Math.floor(h), f = h - i;
    const p = v * (1 - s), q = v * (1 - s * f), t = v * (1 - s * (1 - f));
    const rgb = [[v,t,p],[q,v,p],[p,v,t],[p,q,v],[t,p,v],[v,p,q]][i % 6];
    return rgb.map(x => Math.round(clamp(x, 0, 1) * 255));
  }
  window._sceneUtils = { ctxStroke, ctxFill, dot2, mid, norm3, cross3, hsv, rotPlane, projectND };
})();
