/* 场景分区 A:EP001–EP025 高维空间 / 分形宇宙 / 混沌入门 */
window.SCENES = window.SCENES || {};
(function () {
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
    const verts = [], edges = [];
    for (let i = 0; i < (1 << n); i++) {
      const v = [];
      for (let d = 0; d < n; d++) v.push((i >> d) & 1 ? 1 : -1);
      verts.push(v);
    }
    for (let i = 0; i < (1 << n); i++) for (let d = 0; d < n; d++) {
      const j = i ^ (1 << d);
      if (j > i) edges.push([i, j, d]);
    }
    return { verts, edges };
  }
  function drawHypercube(S, H, n, dist, speed2 = 1) {
    const data = H.once("hc" + n, st => { st.data = hypercubeData(n); }).data;
    const t = S.t;
    const pts = data.verts.map(v0 => {
      const v = v0.slice();
      for (let d = 0; d < Math.floor(n / 2); d++)
        rotPlane(v, d, n - 1 - d, t * (0.32 + d * 0.13) * (d % 2 ? speed2 : 1));
      if (n === 4) rotPlane(v, 0, 1, t * .18);
      return projectND(v, dist);
    });
    const scale = Math.min(S.w, S.h) * (n <= 4 ? .205 : n <= 5 ? .175 : .13);
    const step = data.edges.length > 3000 ? 2 : 1;
    for (let e = 0; e < data.edges.length; e += step) {
      const [i, j, d] = data.edges[e];
      H.line3(pts[i], pts[j], scale, hsl(190 + d * 38, 88, 64), n > 6 ? .8 : 1.7, n > 6 ? .4 : .85);
    }
    if (n <= 6) H.dots3(pts, scale, "#fff7e0", 3);
    H.label(`顶点 V = 2^${n} = ${1 << n}    棱 E = ${n}·2^${n - 1} = ${n * (1 << (n - 1))}`,
      26, S.h - 26, "#ffe9bd", 17);
  }
  function sphereWire(S, H, R, scale, hue, alpha = .8) {
    for (let i = 0; i < 10; i++) {
      const th = i / 10 * TAU, pts = [];
      for (let j = 0; j <= 48; j++) {
        const ph = j / 48 * TAU;
        pts.push([R * Math.sin(ph) * Math.cos(th), R * Math.cos(ph), R * Math.sin(ph) * Math.sin(th)]);
      }
      H.poly3(pts, scale, hsl(hue, 80, 66), 1.2, false, alpha * .65);
    }
    for (let i = 1; i < 7; i++) {
      const ph = i / 7 * Math.PI, pts = [];
      for (let j = 0; j <= 56; j++) {
        const th = j / 56 * TAU;
        pts.push([R * Math.sin(ph) * Math.cos(th), R * Math.cos(ph), R * Math.sin(ph) * Math.sin(th)]);
      }
      H.poly3(pts, scale, hsl(hue + 40, 85, 70), 1.3, true, alpha);
    }
  }
  function trajectory(S, H, f, y0, dt, steps, mapPt, hue, label) {
    const pts = H.once("traj" + label, st => {
      let y = y0.slice(); st.pts = [];
      for (let i = 0; i < steps; i++) { y = rk4(f, y, dt); if (i > 300) st.pts.push(mapPt(y)); }
    }).pts;
    const scale = Math.min(S.w, S.h) * .34;
    H.poly3(pts, scale, hsl(hue, 85, 62), 1.5, false, .8);
    const head = Math.floor((S.t * 260) % pts.length);
    const trail = pts.slice(Math.max(0, head - 260), head + 1);
    H.glowPoly3(trail, scale, "#fff3d6", 2.4);
    if (pts[head]) H.dots3([pts[head]], scale, "#ffffff", 5);
  }

  Object.assign(window.SCENES, {
    hypercube(S, H, o) { drawHypercube(S, H, o.n || 4, S.p); },
    hypercubeRotate(S, H) {
      drawHypercube(S, H, 4, 2.55, S.p);
      H.label("xw 平面与 yz 平面同时旋转:内框与外框交替穿越", 26, 36, "#dbe2ff", 16);
    },
    hypercubeDim(S, H) { drawHypercube(S, H, Math.round(S.p), 2.9); },
    hypersphere(S, H) {
      const w = S.p * Math.sin(S.t * .55);
      const R = Math.sqrt(Math.max(0, 1 - w * w)) * 1.35;
      const scale = Math.min(S.w, S.h) * .34;
      sphereWire(S, H, 1.35, scale, 265, .22);
      if (R > .03) sphereWire(S, H, R, scale, 32, .95);
      const bx = S.w - 74, by0 = 70, by1 = S.h - 80;
      ctxStroke(H, bx, by0, bx, by1, "rgba(255,255,255,.35)", 2);
      const wy = lerp(by0, by1, (w + 1) / 2);
      H.label("w", bx - 8, by0 - 12, "#ffe9bd", 16, "center");
      dot2(bx, wy, 7, "#fbbf24");
      H.label(`切片 w = ${w.toFixed(2)},截面球半径 √(1−w²) = ${(R / 1.35).toFixed(3)}`,
        26, S.h - 26, "#ffe9bd", 17);
    },
    polytopes(S, H) {
      const idx = clamp(Math.round(S.p), 0, 5);
      const names = ["5-胞体(四维单形)", "8-胞体(超立方体)", "16-胞体(正轴体)",
                     "24-胞体", "120-胞体", "600-胞体"];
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
        if (idx !== 4) {
          let minD = 1e9;
          for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++) {
            const d = Math.hypot(...verts[i].map((x, k) => x - verts[j][k]));
            if (d < minD) minD = d;
          }
          for (let i = 0; i < verts.length; i++) for (let j = i + 1; j < verts.length; j++) {
            const d = Math.hypot(...verts[i].map((x, k) => x - verts[j][k]));
            if (d < minD * 1.08) st.edges.push([i, j]);
          }
        }
      });
      const pts = st.verts.map(v0 => {
        const v = v0.slice();
        rotPlane(v, 0, 3, S.t * .34); rotPlane(v, 1, 2, S.t * .22);
        return projectND(v, 2.7);
      });
      const scale = Math.min(S.w, S.h) * .24;
      for (const [i, j] of st.edges)
        H.line3(pts[i], pts[j], scale, hsl(200 + idx * 28, 85, 66), idx >= 4 ? .7 : 1.6, idx >= 4 ? .45 : .85);
      H.dots3(pts, scale, "#fff7e0", idx === 4 ? 1.7 : 3);
      const c = counts[idx];
      H.label(`${names[idx]}   顶点 ${c[0]} · 棱 ${c[1]} · 面 ${c[2]} · 胞 ${c[3]}` +
        (idx === 4 ? "(600 顶点投影示意)" : ""), 26, S.h - 26, "#ffe9bd", 17);
    },
    slice(S, H) {
      const c = clamp(S.p + Math.sin(S.t * .45) * .35, -3.7, 3.7);
      const data = hypercubeData(4);
      const rot = v0 => { const v = v0.slice();
        rotPlane(v, 0, 3, .7); rotPlane(v, 1, 2, .45); return projectND(v, 2.7); };
      const scale = Math.min(S.w, S.h) * .2;
      const proj = data.verts.map(rot);
      for (const [i, j, d] of data.edges)
        H.line3(proj[i], proj[j], scale, hsl(210 + d * 30, 70, 60), 1.1, .35);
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
      for (let a = 0; a < cuts.length; a++) for (let b = a + 1; b < cuts.length; b++) {
        const ea = cuts[a].edge, eb = cuts[b].edge;
        if (ea[2] === eb[2]) continue;
        const va = data.verts[ea[0]], vb = data.verts[eb[0]];
        let sameFace = true;
        for (let d = 0; d < 4; d++)
          if (d !== ea[2] && d !== eb[2] && va[d] !== vb[d]) sameFace = false;
        if (sameFace) H.line3(cutPts[a], cutPts[b], scale, "#fbbf24", 3, .95);
      }
      H.dots3(cutPts, scale, "#fff3d6", 4.5);
      H.label(`超平面 x+y+z+w = ${c.toFixed(2)} 的截面:金色多面体有 ${cuts.length} 个顶点`,
        26, S.h - 26, "#ffe9bd", 17);
    },
    hopf(S, H) {
      const per = Math.round(S.p), scale = Math.min(S.w, S.h) * .30;
      const rings = [0.45, 0.95, 1.45, 1.95, 2.45];
      rings.forEach((theta, ri) => {
        for (let k = 0; k < per; k++) {
          const phi = k / per * TAU + ri * .35, pts = [];
          for (let i = 0; i <= 56; i++) {
            const tt = i / 56 * TAU + S.t * .25;
            const z1 = [Math.cos(theta / 2) * Math.cos(tt + phi / 2),
                        Math.cos(theta / 2) * Math.sin(tt + phi / 2)];
            const z2 = [Math.sin(theta / 2) * Math.cos(tt - phi / 2),
                        Math.sin(theta / 2) * Math.sin(tt - phi / 2)];
            const w = z2[1], den = Math.max(.28, 1 - w);
            pts.push([z1[0] / den, z1[1] / den, z2[0] / den].map(x => clamp(x, -2.6, 2.6)));
          }
          H.poly3(pts, scale, hsl(185 + ri * 42, 88, 64), 1.7, true, .8);
        }
      });
      H.label("S³ 中的每条圆纤维,经 Hopf 映射对应 S² 上一点;不同纤维互不相交却彼此环绕",
        26, S.h - 26, "#dbe2ff", 16);
    },
    quaternion(S, H) {
      let u = [S.p, .62, .34];
      const ul = Math.hypot(...u); u = u.map(x => x / ul);
      const th = S.t * .85, half = th / 2;
      const q = [Math.cos(half), u[0] * Math.sin(half), u[1] * Math.sin(half), u[2] * Math.sin(half)];
      const rotQ = v => {
        const [w, x, y, z] = q, [vx, vy, vz] = v;
        const tx = 2 * (y * vz - z * vy), ty = 2 * (z * vx - x * vz), tz = 2 * (x * vy - y * vx);
        return [vx + w * tx + (y * tz - z * ty),
                vy + w * ty + (z * tx - x * tz),
                vz + w * tz + (x * ty - y * tx)];
      };
      const data = hypercubeData(3);
      const scale = Math.min(S.w, S.h) * .27;
      const pts = data.verts.map(v => rotQ(v.map(x => x * .82)));
      for (const [i, j, d] of data.edges)
        H.line3(pts[i], pts[j], scale, hsl(195 + d * 55, 88, 66), 2.4, .95);
      H.dots3(pts, scale, "#fff7e0", 3.4);
      H.line3(u.map(x => x * -1.5), u.map(x => x * 1.5), scale, "#fbbf24", 2.4, .9);
      H.axes3(scale, 1.45);
      const names = ["w=cos(θ/2)", "x", "y", "z"];
      q.forEach((v, i) => {
        const bx = 30 + i * 128, by = S.h - 34;
        ctxFill(bx, by - 12, 104, 12, "rgba(255,255,255,.12)");
        ctxFill(bx + 52, by - 12, v * 52, 12, hsl(200 + i * 45, 85, 62));
        H.label(names[i], bx, by - 20, "#dbe2ff", 13);
      });
      H.label(`转角 θ = ${(th % TAU).toFixed(2)} rad,绕金色轴 u 旋转`, 26, 36, "#ffe9bd", 16);
    },
    ballVolume(S, H) {
      const nMax = Math.round(S.p);
      const map = H.axes2(0, nMax + 1, 0, 5.6);
      const bw = (S.w - 90) / (nMax + 1) * .62;
      for (let n = 1; n <= nMax; n++) {
        const V = Math.pow(Math.PI, n / 2) / gamma(n / 2 + 1);
        const [x, y] = map(n, V), [, y0] = map(n, 0);
        ctxFill(x - bw / 2, y, bw, y0 - y, hsl(200 + n * 9, 82, n === 5 ? 66 : 50));
        if (n % 2 === 1 || nMax <= 14) H.label(String(n), x, y0 + 20, "#a7aecb", 12, "center");
        if (n === 5) H.label("V₅ 最大 ≈ 5.26", x, y - 12, "#ffe9bd", 15, "center");
      }
      H.label("维度 n →", S.w - 110, S.h - 18, "#a7aecb", 14);
      H.label("单位球体积先增后减,高维球的体积几乎全贴在表面附近", 26, 36, "#dbe2ff", 16);
    },
    mandelbrot(S, H) {
      const zoom = Math.pow(10, -(S.p + .22 * Math.sin(S.t * .3)));
      const cx = -0.743643887, cy = 0.131825904, span = 3.1 * zoom;
      const maxI = Math.round(90 + S.p * 45);
      H.pixels(270, 203, (u, v) => {
        const x0 = cx + (u - .5) * span * 1.33, y0 = cy + (.5 - v) * span;
        let x = 0, y = 0, i = 0;
        while (x * x + y * y < 256 && i < maxI) {
          const xt = x * x - y * y + x0; y = 2 * x * y + y0; x = xt; i++;
        }
        if (i >= maxI) return [4, 4, 12];
        const mu = i + 1 - Math.log2(Math.log2(Math.hypot(x, y)));
        return hsv(215 + mu * 9, .82, .25 + .75 * fract(mu * .16));
      }, "mb" + (S.p + .22 * Math.sin(S.t * .3)).toFixed(1));
      H.label(`放大倍率 ≈ 10^${S.p.toFixed(1)},中心 c = −0.74364 + 0.13183i(海马谷)`,
        26, S.h - 24, "#ffe9bd", 16);
    },
    julia(S, H) {
      const a = S.t * .32, cx = S.p * Math.cos(a), cy = S.p * Math.sin(a);
      H.pixels(250, 188, (u, v) => {
        let x = (u - .5) * 3.4, y = (.5 - v) * 2.55, i = 0;
        while (x * x + y * y < 256 && i < 92) {
          const xt = x * x - y * y + cx; y = 2 * x * y + cy; x = xt; i++;
        }
        if (i >= 92) return [8, 6, 18];
        const mu = i + 1 - Math.log2(Math.log2(Math.hypot(x, y)));
        return hsv(150 + mu * 11, .8, .22 + .78 * fract(mu * .13));
      }, "ju" + cx.toFixed(1) + "," + cy.toFixed(1));
      H.label(`c = ${cx.toFixed(3)} ${cy >= 0 ? "+" : "−"} ${Math.abs(cy).toFixed(3)}i 沿圆周运动,集合随之变形`,
        26, S.h - 24, "#d9fbe8", 16);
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
      H.pixels(132, 99, (u, v) => {
        const dir = norm3([0, 1, 2].map(i =>
          fwd[i] * 1.55 + right[i] * (u - .5) * 1.5 + up[i] * (.5 - v) * 1.13));
        /* 先与包围球求交,未命中的射线直接返回背景 */
        const oc = cam, bq = oc[0]*dir[0] + oc[1]*dir[1] + oc[2]*dir[2];
        const cq = oc[0]*oc[0] + oc[1]*oc[1] + oc[2]*oc[2] - 1.85;
        const disc = bq*bq - cq;
        if (disc < 0) return [5, 7, 18];
        let dist = Math.max(0, -bq - Math.sqrt(disc)), hit = -1;
        for (let i = 0; i < 30; i++) {
          const p = cam.map((c, k) => c + dir[k] * dist);
          const d = DE(p);
          if (d < .0016) { hit = i; break; }
          dist += d * .92;
          if (dist > 6) break;
        }
        if (hit < 0) return [5, 7, 18];
        const shade = clamp(1.15 - hit / 46, .18, 1);
        return hsv(28 + shade * 55, .78, shade);
      }, "bulb" + power.toFixed(1) + "," + Math.round((ang % TAU) * 5));
      H.label(`Mandelbulb 幂次 p = ${power.toFixed(1)}:球坐标三倍角公式的距离估计光线步进`,
        26, S.h - 24, "#ffe9bd", 16);
    },
    mandelbox(S, H) {
      const scaleF = Math.abs(S.p) < .25 ? .25 * Math.sign(S.p || 1) : S.p;
      H.pixels(240, 180, (u, v) => {
        const p0 = [(u - .5) * 5.2, (.5 - v) * 3.9, 0];
        let z = p0.slice(), i = 0;
        const fold = x => x > 1 ? 2 - x : x < -1 ? -2 - x : x;
        while (i < 46) {
          z = z.map(fold);
          const r2 = z[0] * z[0] + z[1] * z[1] + z[2] * z[2];
          if (r2 < .25) z = z.map(x => x * 4);
          else if (r2 < 1) z = z.map(x => x / r2);
          z = z.map((x, k) => scaleF * x + p0[k]);
          if (Math.hypot(...z) > 24) break;
          i++;
        }
        if (i >= 46) return [10, 8, 20];
        return hsv(265 - i * 6, .75, .25 + .7 * fract(i * .21));
      }, "box" + scaleF.toFixed(2));
      H.label(`Mandelbox 切片 z=0,缩放因子 s = ${scaleF.toFixed(2)}(盒折叠 + 球折叠)`,
        26, S.h - 24, "#e9d5ff", 16);
    },
    koch(S, H) {
      const depth = Math.round(S.p);
      let pts = [[0, 1], [-.87, -.5], [.87, -.5], [0, 1]];
      for (let d = 0; d < depth; d++) {
        const next = [];
        for (let i = 0; i < pts.length - 1; i++) {
          const a = pts[i], b = pts[i + 1];
          const p1 = [lerp(a[0], b[0], 1 / 3), lerp(a[1], b[1], 1 / 3)];
          const p2 = [lerp(a[0], b[0], 2 / 3), lerp(a[1], b[1], 2 / 3)];
          const dx = p2[0] - p1[0], dy = p2[1] - p1[1];
          const peak = [p1[0] + dx * .5 - dy * Math.sqrt(3) / 2,
                        p1[1] + dy * .5 + dx * Math.sqrt(3) / 2];
          next.push(a, p1, peak, p2);
        }
        next.push(pts[pts.length - 1]); pts = next;
      }
      const R = Math.min(S.w, S.h) * .36, cx = S.w / 2, cy = S.h / 2 + 18;
      const frac = .25 + .75 * (0.5 + 0.5 * Math.sin(S.t * .7));
      const upto = Math.max(2, Math.floor(pts.length * frac));
      const c2 = document.getElementById("stage").getContext("2d");
      c2.save(); c2.strokeStyle = "#7dd3fc"; c2.lineWidth = 2.2; c2.lineJoin = "round";
      c2.shadowColor = "rgba(56,189,248,.8)"; c2.shadowBlur = 9;
      c2.beginPath();
      pts.slice(0, upto).forEach((p, i) =>
        i ? c2.lineTo(cx + p[0] * R, cy - p[1] * R) : c2.moveTo(cx + p[0] * R, cy - p[1] * R));
      c2.stroke(); c2.restore();
      H.label(`第 ${depth} 次迭代:${3 * Math.pow(4, depth)} 条边,周长 L = L₀·(4/3)^${depth} = ${(Math.pow(4 / 3, depth)).toFixed(2)}·L₀,面积却有限`,
        26, S.h - 26, "#bae6fd", 16);
    },
    sierpinski(S, H) {
      const depth = Math.round(S.p);
      const R = Math.min(S.w, S.h) * .42, cx = S.w / 2, cy = S.h / 2 + R * .28;
      const A = [cx, cy - R], B = [cx - R * .9, cy + R * .62], C = [cx + R * .9, cy + R * .62];
      const c2 = document.getElementById("stage").getContext("2d");
      const tri = (a, b, c, d) => {
        if (d === 0) {
          c2.fillStyle = hsl(150 + depth * 18, 78, 52, .88);
          c2.beginPath(); c2.moveTo(...a); c2.lineTo(...b); c2.lineTo(...c);
          c2.closePath(); c2.fill(); return;
        }
        const ab = mid(a, b), bc = mid(b, c), ca = mid(c, a);
        tri(a, ab, ca, d - 1); tri(ab, b, bc, d - 1); tri(ca, bc, c, d - 1);
      };
      tri(A, B, C, depth);
      const st = H.once("chaos", st => {
        const rnd = mulberry(42); let p = [cx, cy]; st.pts = [];
        const corners = [A, B, C];
        for (let i = 0; i < 2600; i++) {
          const c = corners[Math.floor(rnd() * 3)];
          p = mid(p, c); if (i > 20) st.pts.push(p.slice());
        }
      });
      const n = Math.floor((S.t * 500) % st.pts.length);
      c2.fillStyle = "rgba(255,243,214,.85)";
      for (let i = 0; i < n; i += 2) c2.fillRect(st.pts[i][0], st.pts[i][1], 1.7, 1.7);
      H.label(`自相似维数 D = log3/log2 ≈ 1.585;金色点为混沌游戏随机迭代的落点`,
        26, S.h - 26, "#bbf7d0", 16);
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
      for (const [c, size] of st.cubes) {
        const h = size / 2;
        for (const d of dirs) {
          const ax = d.findIndex(x => x !== 0);
          const others = [0, 1, 2].filter(x => x !== ax);
          const corners = [[-1,-1],[1,-1],[1,1],[-1,1]].map(([a, b]) => {
            const v = c.slice(); v[ax] += d[ax] * h;
            v[others[0]] += a * h; v[others[1]] += b * h; return v;
          });
          faces.push({ corners, depth: H.proj(c, scale)[2], light: .45 + .55 * Math.abs(d[1]) + .25 * Math.abs(d[0]) });
        }
      }
      faces.sort((a, b) => a.depth - b.depth);
      const c2 = document.getElementById("stage").getContext("2d");
      for (const f of faces) {
        c2.beginPath();
        f.corners.forEach((p, i) => { const q = H.proj(p, scale);
          i ? c2.lineTo(q[0], q[1]) : c2.moveTo(q[0], q[1]); });
        c2.closePath();
        c2.fillStyle = hsl(38, 72, 18 + f.light * 30);
        c2.fill();
        c2.strokeStyle = "rgba(0,0,0,.35)"; c2.lineWidth = .5; c2.stroke();
      }
      H.label(`第 ${level} 级:${Math.pow(20, level)} 个小立方体,体积剩 (20/27)^${level} = ${Math.pow(20 / 27, level).toFixed(3)},表面积却不断增长`,
        26, S.h - 26, "#fde68a", 16);
    },
    newton(S, H) {
      const n = Math.round(S.p);
      const roots = Array.from({ length: n }, (_, k) =>
        [Math.cos(TAU * k / n), Math.sin(TAU * k / n)]);
      H.pixels(240, 180, (u, v) => {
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
        return hsv(best * 360 / n + 10, .78, clamp(1 - i / 42, .2, .95));
      }, "newton" + n);
      H.label(`牛顿法求 z^${n} = 1:颜色表示最终收敛到哪个根,边界处任意接近的初值命运完全不同`,
        26, S.h - 24, "#dbe2ff", 16);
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
      const c2 = document.getElementById("stage").getContext("2d");
      const reveal = 1 + (S.t * .8) % (depth + 1.6);
      for (const c of st.circles) {
        if (c.d > reveal) continue;
        c2.beginPath();
        c2.arc(cx + c.x * R, cy - c.y * R, Math.abs(c.r) * R, 0, TAU);
        c2.strokeStyle = hsl(165 + c.d * 34, 85, 64, .9);
        c2.lineWidth = c.d === 0 ? 2.6 : 1.5;
        c2.stroke();
        if (c.d > 0) { c2.fillStyle = hsl(165 + c.d * 34, 85, 55, .10); c2.fill(); }
      }
      H.label(`阿波罗尼奥斯圆堆积:共 ${st.circles.length} 个圆,曲率满足笛卡尔圆定理`,
        26, S.h - 26, "#a7f3d0", 16);
    },
    fractalTree(S, H) {
      const angle = S.p * Math.PI / 180;
      const c2 = document.getElementById("stage").getContext("2d");
      const sway = Math.sin(S.t * .8) * .035;
      const branch = (x, y, dir, len, d) => {
        const x2 = x + Math.cos(dir) * len, y2 = y + Math.sin(dir) * len;
        c2.strokeStyle = hsl(95 + d * 9, 72, 34 + d * 3.4);
        c2.lineWidth = Math.max(.7, d * .85);
        c2.beginPath(); c2.moveTo(x, y); c2.lineTo(x2, y2); c2.stroke();
        if (d <= 0) {
          c2.fillStyle = hsl(330, 85, 72, .85);
          c2.beginPath(); c2.arc(x2, y2, 2.6, 0, TAU); c2.fill();
          return;
        }
        branch(x2, y2, dir - angle + sway * d * .14, len * .76, d - 1);
        branch(x2, y2, dir + angle * .86 + sway * d * .14, len * .74, d - 1);
      };
      branch(S.w / 2, S.h - 56, -Math.PI / 2, Math.min(S.h * .24, 165), 10);
      H.label(`分形树:每枝按比例 r≈0.75 缩短、张角 ${S.p.toFixed(0)}°,11 层共 2047 段`,
        26, 36, "#bbf7d0", 16);
    },
    lorenz(S, H) {
      const rho = S.p;
      trajectory(S, H,
        y => [10 * (y[1] - y[0]), y[0] * (rho - y[2]) - y[1], y[0] * y[1] - 8 / 3 * y[2]],
        [1, 1, 20], .008, 5200,
        y => [y[0] / 19, y[1] / 19, (y[2] - 26) / 19], 18, "lorenz" + rho.toFixed(1));
      H.label(`洛伦兹系统 σ=10, β=8/3, ρ=${rho.toFixed(1)}:轨迹被困在双叶吸引子上永不重复`,
        26, S.h - 26, "#fed7aa", 16);
    },
    doublePendulum(S, H) {
      const st = H.once("pend" + S.p.toFixed(2), st => {
        st.y = [2.2, 0, 2.2 + S.p, 0]; st.trail = [];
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
      if (S.playing) for (let i = 0; i < 4; i++) st.y = rk4(f, st.y, .004);
      const L = Math.min(S.w, S.h) * .27, cx = S.w / 2, cy = S.h * .30;
      const [a1, , a2] = st.y;
      const p1 = [cx + L * Math.sin(a1), cy + L * Math.cos(a1)];
      const p2 = [p1[0] + L * Math.sin(a2), p1[1] + L * Math.cos(a2)];
      if (S.playing) { st.trail.push(p2); if (st.trail.length > 420) st.trail.shift(); }
      const c2 = document.getElementById("stage").getContext("2d");
      c2.save(); c2.strokeStyle = "rgba(251,191,36,.55)"; c2.lineWidth = 1.8;
      c2.beginPath();
      st.trail.forEach((p, i) => i ? c2.lineTo(p[0], p[1]) : c2.moveTo(p[0], p[1]));
      c2.stroke(); c2.restore();
      ctxStroke(H, cx, cy, p1[0], p1[1], "#e6ecff", 3.4);
      ctxStroke(H, p1[0], p1[1], p2[0], p2[1], "#e6ecff", 3.4);
      dot2(cx, cy, 6, "#94a3b8"); dot2(p1[0], p1[1], 13, "#38bdf8"); dot2(p2[0], p2[1], 13, "#fb7185");
      H.label(`双摆:初始角差仅 ${S.p.toFixed(2)} rad,轨迹却完全不可预测——确定性混沌`,
        26, S.h - 26, "#fecdd3", 16);
    },
    rossler(S, H) {
      const c = S.p;
      trajectory(S, H,
        y => [-y[1] - y[2], y[0] + .2 * y[1], .2 + y[2] * (y[0] - c)],
        [1, 1, 0], .012, 6500,
        y => [y[0] / 13, y[1] / 13, (y[2] - 6) / 13], 190, "rossler" + c.toFixed(2));
      H.label(`罗斯勒吸引子 a=b=0.2, c=${c.toFixed(2)}:平面螺旋中偶尔被踢向第三维`,
        26, S.h - 26, "#a5f3fc", 16);
    },
    threeBody(S, H) {
      const st = H.once("tb" + S.p.toFixed(3), st => {
        const v = .93240737 / 2, u = .86473146 / 2;
        st.y = [.97000436, -.24308753, 0, 0, -.97000436, .24308753,
                v + S.p, u, -2 * v, -2 * u, v, u];
        st.trails = [[], [], []];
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
      if (S.playing) for (let i = 0; i < 5; i++) st.y = rk4(f, st.y, .0035);
      const R = Math.min(S.w, S.h) * .36, cx = S.w / 2, cy = S.h / 2;
      const pos = [[st.y[0], st.y[1]], [st.y[2], st.y[3]], [st.y[4], st.y[5]]];
      const cols = ["#38bdf8", "#fbbf24", "#fb7185"];
      const c2 = document.getElementById("stage").getContext("2d");
      pos.forEach((p, i) => {
        const sp = [cx + p[0] * R, cy - p[1] * R];
        if (S.playing) { st.trails[i].push(sp); if (st.trails[i].length > 520) st.trails[i].shift(); }
        c2.save(); c2.strokeStyle = cols[i]; c2.globalAlpha = .55; c2.lineWidth = 1.8;
        c2.beginPath();
        st.trails[i].forEach((q, k) => k ? c2.lineTo(q[0], q[1]) : c2.moveTo(q[0], q[1]));
        c2.stroke(); c2.restore();
        dot2(sp[0], sp[1], 10, cols[i]);
      });
      H.label(`三体 8 字轨道:给一颗星的速度加 ${S.p.toFixed(3)} 的扰动,看优美轨道如何瓦解`,
        26, S.h - 26, "#dbe2ff", 16);
    },
    logistic(S, H) {
      const r = S.p;
      const size = Math.min(S.h * .74, S.w * .52), x0 = 70, y0 = S.h - 70;
      const map = (x, y) => [x0 + x * size, y0 - y * size];
      const c2 = document.getElementById("stage").getContext("2d");
      c2.save(); c2.strokeStyle = "rgba(230,236,255,.4)"; c2.lineWidth = 1.4;
      c2.strokeRect(x0, y0 - size, size, size);
      c2.beginPath(); c2.moveTo(...map(0, 0)); c2.lineTo(...map(1, 1)); c2.stroke();
      c2.strokeStyle = "#38bdf8"; c2.lineWidth = 2.8; c2.beginPath();
      for (let i = 0; i <= 160; i++) {
        const x = i / 160, y = r * x * (1 - x);
        const [px, py] = map(x, y); i ? c2.lineTo(px, py) : c2.moveTo(px, py);
      }
      c2.stroke();
      let x = .21;
      const steps = 8 + Math.floor((S.t * 14) % 90);
      c2.strokeStyle = "#fbbf24"; c2.lineWidth = 1.7; c2.beginPath();
      let [px, py] = map(x, 0); c2.moveTo(px, py);
      for (let i = 0; i < steps; i++) {
        const y = r * x * (1 - x);
        [px, py] = map(x, y); c2.lineTo(px, py);
        [px, py] = map(y, y); c2.lineTo(px, py);
        x = y;
      }
      c2.stroke(); c2.restore();
      const tx = x0 + size + 56;
      H.label(`r = ${r.toFixed(3)}`, tx, 92, "#ffe9bd", 24);
      let xx = .21; const seq = [];
      for (let i = 0; i < 260; i++) { xx = r * xx * (1 - xx); if (i > 200) seq.push(xx); }
      seq.forEach((v, i) => {
        const px2 = tx + i * 3.4, py2 = S.h - 90 - v * (S.h * .5);
        dot2(px2, py2, 2.1, "#7dd3fc");
      });
      H.label("右侧:长期迭代的落点分布", tx, S.h - 56, "#a7aecb", 14);
      H.label("蛛网图:每一步先竖直投到抛物线,再水平投到对角线", 26, 36, "#dbe2ff", 16);
    },
  });

  /* 小工具(需访问 ctx 的封装) */
  function ctxStroke(H, x1, y1, x2, y2, color, w) {
    const c2 = document.getElementById("stage").getContext("2d");
    c2.save(); c2.strokeStyle = color; c2.lineWidth = w; c2.lineCap = "round";
    c2.beginPath(); c2.moveTo(x1, y1); c2.lineTo(x2, y2); c2.stroke(); c2.restore();
  }
  function ctxFill(x, y, w, h, color) {
    const c2 = document.getElementById("stage").getContext("2d");
    c2.save(); c2.fillStyle = color; c2.fillRect(x, y, w, h); c2.restore();
  }
  function dot2(x, y, r, color) {
    const c2 = document.getElementById("stage").getContext("2d");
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
