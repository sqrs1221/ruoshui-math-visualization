/* 场景分区 C:EP051–EP075 微积分与场论 / 数学曲面 / 几何入门 */
window.SCENES = window.SCENES || {};
(function () {
  const c2 = () => document.getElementById("stage").getContext("2d");

  /* 曲线与基线之间的渐变填充 */
  function fillUnder(map, f, a, b, baseY, top, bottom) {
    const g = c2(), [, yb] = map(a, baseY), [, yt] = map(a, 2.6);
    const grad = g.createLinearGradient(0, yt, 0, yb);
    grad.addColorStop(0, top); grad.addColorStop(1, bottom);
    g.save(); g.fillStyle = grad; g.beginPath();
    for (let i = 0; i <= 160; i++) {
      const x = lerp(a, b, i / 160), [px, py] = map(x, f(x));
      i ? g.lineTo(px, py) : g.moveTo(px, py);
    }
    const [bx] = map(b, baseY), [ax] = map(a, baseY);
    g.lineTo(bx, yb); g.lineTo(ax, yb); g.closePath(); g.fill(); g.restore();
  }

  /* 参数曲面装饰:参数曲线族 + 沿 u 方向流动的光点 */
  function surfDecor(S, H, fn, u0, u1, v0, v1, scale, hue) {
    const pt = (u, v) => fn(u, v).slice(0, 3);
    for (let k = 0; k <= 8; k++) {
      const v = lerp(v0, v1, k / 8), pts = [];
      for (let i = 0; i <= 56; i++) pts.push(pt(lerp(u0, u1, i / 56), v));
      H.poly3(pts, scale, hsl(hue + 40, 90, 78), 1.1, false, .34);
      const u = lerp(u0, u1, k / 8), pts2 = [];
      for (let i = 0; i <= 40; i++) pts2.push(pt(u, lerp(v0, v1, i / 40)));
      H.poly3(pts2, scale, "rgba(255,243,214,.9)", 1, false, .22);
    }
    const dots = [];
    for (let r = 0; r < 6; r++) {
      const v = lerp(v0, v1, (r + .5) / 6);
      for (let i = 0; i < 7; i++) {
        const ph = fract(i / 7 + S.t * .035 * (r % 2 ? -1 : 1));
        dots.push(pt(lerp(u0, u1, ph), v));
      }
    }
    H.dots3(dots, scale, (i) => hsl(hue + 55, 95, 76, .95), 2.6);
  }

  function ringPts(r, y, n = 80, phase = 0) {
    const pts = [];
    for (let i = 0; i <= n; i++) {
      const a = phase + i / n * TAU;
      pts.push([r * Math.cos(a), y, r * Math.sin(a)]);
    }
    return pts;
  }

  /* 凸多面体:由顶点集求面(共面点集)与棱,缓存于 H.once */
  function hullData(verts) {
    const n = verts.length, faces = [], seen = new Set();
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++)
      for (let k = j + 1; k < n; k++) {
        const a = verts[i], b = verts[j], c = verts[k];
        const u = b.map((x, m) => x - a[m]), w = c.map((x, m) => x - a[m]);
        let nv = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2],
                  u[0] * w[1] - u[1] * w[0]];
        const nl = Math.hypot(...nv);
        if (nl < 1e-9) continue;
        nv = nv.map(x => x / nl);
        let d = nv[0] * a[0] + nv[1] * a[1] + nv[2] * a[2];
        if (d < 0) { nv = nv.map(x => -x); d = -d; }
        if (verts.some(p => nv[0] * p[0] + nv[1] * p[1] + nv[2] * p[2] > d + 1e-6))
          continue;
        const key = nv.map(x => Math.round(x * 60)).join(",") + "|" + Math.round(d * 60);
        if (seen.has(key)) continue;
        seen.add(key);
        const idx = verts.map((p, m) => [p, m])
          .filter(([p]) => Math.abs(nv[0] * p[0] + nv[1] * p[1] + nv[2] * p[2] - d) < 1e-6)
          .map(([, m]) => m);
        if (idx.length < 3) continue;
        const cen = [0, 1, 2].map(m =>
          idx.reduce((s, q) => s + verts[q][m], 0) / idx.length);
        const e1 = norm3(verts[idx[0]].map((x, m) => x - cen[m]));
        const e2 = cross3(nv, e1);
        idx.sort((p, q) => {
          const ang = r => Math.atan2(
            verts[r].reduce((s, x, m) => s + (x - cen[m]) * e2[m], 0),
            verts[r].reduce((s, x, m) => s + (x - cen[m]) * e1[m], 0));
          return ang(p) - ang(q);
        });
        faces.push({ idx, cen });
      }
    let minD = 1e9;
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++)
      minD = Math.min(minD, Math.hypot(...verts[i].map((x, m) => x - verts[j][m])));
    const edges = [];
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++)
      if (Math.hypot(...verts[i].map((x, m) => x - verts[j][m])) < minD * 1.08)
        edges.push([i, j]);
    return { faces, edges };
  }

  function drawPolyhedron(S, H, verts, hue, cacheKey) {
    const scale = Math.min(S.w, S.h) * .33;
    const st = H.once(cacheKey, st => { st.hull = hullData(verts); });
    const { faces, edges } = st.hull;
    /* 外接球三条大圆( faint 参考) */
    const R = Math.hypot(...verts[0]);
    for (let k = 0; k < 3; k++) {
      const pts = [];
      for (let i = 0; i <= 72; i++) {
        const a = i / 72 * TAU, p = [0, 0, 0];
        p[k] = R * Math.cos(a); p[(k + 1) % 3] = R * Math.sin(a);
        pts.push(p);
      }
      H.poly3(pts, scale, hsl(hue, 70, 66), 1, true, .18);
    }
    const g = c2();
    const sorted = faces.map((f, i) => [f, i, H.proj(f.cen, scale)[2]])
      .sort((a, b) => a[2] - b[2]);
    for (const [f, fi] of sorted) {
      g.save(); g.beginPath();
      f.idx.forEach((vi, i) => {
        const s = H.proj(verts[vi], scale);
        i ? g.lineTo(s[0], s[1]) : g.moveTo(s[0], s[1]);
      });
      g.closePath();
      const pulse = .42 + .1 * Math.sin(S.t * 1.4 + fi * 1.7);
      g.fillStyle = hsl(hue + fi * 23, 78, 46, pulse);
      g.fill();
      g.strokeStyle = "rgba(255,255,255,.28)"; g.lineWidth = .8; g.stroke();
      g.restore();
    }
    for (const [i, j] of edges) {
      H.line3(verts[i], verts[j], scale, hsl(hue + 30, 90, 62), 5.5, .16);
      H.line3(verts[i], verts[j], scale, hsl(hue + 30, 95, 74), 2.2, .95);
    }
    H.dots3(verts, scale, "#fff7e0", 3.8);
    /* 沿棱流动的金色光点 */
    const beads = edges.filter((_, i) => i % 3 === 0).map(([i, j], k) => {
      const ph = fract(S.t * .22 + k * .37);
      return verts[i].map((x, m) => lerp(x, verts[j][m], ph));
    });
    H.dots3(beads, scale, "#fbbf24", 2.8);
    return { V: verts.length, E: edges.length, F: faces.length };
  }

  function implicitSurface(S, H, f, freq, hue) {
    const ang = .5 + (S.rotY - .62) * 1.3;
    const cam = [Math.sin(ang) * 4.6, 1.5, Math.cos(ang) * 4.6];
    const fwd = norm3([-cam[0], -1.1, -cam[2]]);
    const right = norm3(cross3(fwd, [0, 1, 0]));
    const up = cross3(right, fwd);
    const rect = H.pixels(164, 123, (u, v) => {
      const bg = () => {
        const glow = Math.exp(-((u - .5) ** 2 + (v - .46) ** 2) * 5);
        return [5 + glow * 26, 7 + glow * 30, 20 + glow * 58];
      };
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
      if (t0 > t1) return bg();
      let dist = t0, hit = -1;
      for (let i = 0; i < 56; i++) {
        const p = cam.map((c, k) => c + dir[k] * dist);
        const d = Math.abs(f(p[0] * freq, p[1] * freq, p[2] * freq)) / (freq * 2.4);
        if (d < .005) { hit = i; break; }
        dist += Math.max(d, .02);
        if (dist > t1) break;
      }
      if (hit < 0) return bg();
      const p = cam.map((c, k) => c + dir[k] * dist);
      const shade = clamp(1.12 - hit / 78, .2, 1);
      /* 沿对角方向的等高条纹 + 高光,增强体积感 */
      const band = .82 + .18 * Math.sin((p[0] + p[1] + p[2]) * freq * 2.2);
      const spec = Math.pow(shade, 7) * .45;
      return H.hsv(hue + shade * 52, .68 - spec * .5,
        clamp(shade * band + spec, 0, 1));
    }, "imp" + hue + "," + freq.toFixed(2) + "," + Math.round((ang % TAU) * 5));
    /* 玻璃画框 */
    const g = c2();
    g.save(); g.strokeStyle = hsl(hue + 30, 80, 66, .45); g.lineWidth = 1.6;
    g.beginPath(); g.roundRect(rect[0] + 2, rect[1] + 2, rect[2] - 4, rect[3] - 4, 16);
    g.stroke(); g.restore();
    H.halo(S.w / 2, S.h / 2, Math.min(S.w, S.h) * .3, hsl(hue + 40, 90, 60), .1);
  }

  Object.assign(window.SCENES, {
    derivative(S, H) {
      const f = x => Math.sin(x) + .22 * x;
      const fp = x => Math.cos(x) + .22;
      const x0 = 1.1 + .8 * Math.sin(S.t * .4);
      const h = Math.pow(10, S.p);
      const map = H.axes2(-3.6, 3.6, -2.1, 2.1);
      fillUnder(map, f, -3.6, 3.6, -2.1, "rgba(56,189,248,.34)", "rgba(56,189,248,.02)");
      /* 过去时刻的切线残影 */
      for (let k = 3; k >= 1; k--) {
        const xk = 1.1 + .8 * Math.sin((S.t - k * .55) * .4);
        H.plotRaw(map, x => f(xk) + fp(xk) * (x - xk), xk - 1.5, xk + 1.5,
          "#fbbf24", 1.6, 40, .14 + .08 * (3 - k));
      }
      H.plot(map, f, -3.6, 3.6, "#7dd3fc", 3.2);
      const slope = (f(x0 + h) - f(x0)) / h;
      H.plot(map, x => f(x0) + fp(x0) * (x - x0), x0 - 1.7, x0 + 1.7, "#fbbf24", 2.8, 60);
      const [ax, ay] = map(x0, f(x0)), [bx, by] = map(x0 + h, f(x0 + h));
      /* Δx / Δy 直角标尺 */
      const g = c2();
      g.save(); g.strokeStyle = "rgba(251,113,133,.75)"; g.lineWidth = 1.5;
      g.setLineDash([5, 5]);
      g.beginPath(); g.moveTo(ax, ay); g.lineTo(bx, ay); g.lineTo(bx, by); g.stroke();
      g.restore();
      H.line2(ax, ay, bx, by, "#fb7185", 3);
      H.halo(ax, ay, 34 + 6 * Math.sin(S.t * 3), "rgba(251,191,36,.8)", .4);
      H.dot2(ax, ay, 6.5, "#ffffff"); H.dot2(bx, by, 6, "#fb7185");
      if (bx - ax > 34) H.label("Δx=h", (ax + bx) / 2, ay + 20, "#fda4af", 14, "center");
      if (Math.abs(by - ay) > 26)
        H.label("Δy", bx + 12, (ay + by) / 2 + 5, "#fda4af", 14);
      /* 局部放大镜 */
      const ix = 20, iy = 54, iw = 204, ih = 134;
      g.save();
      g.fillStyle = "rgba(6,9,22,.72)"; g.strokeStyle = "rgba(125,211,252,.5)";
      g.lineWidth = 1.2; g.beginPath(); g.roundRect(ix, iy, iw, ih, 12);
      g.fill(); g.stroke(); g.clip();
      const rx = clamp(3.2 * h, .05, 1.3), ry = rx * 1.15 + .04;
      const imap = (x, y) => [ix + iw / 2 + (x - x0) / rx * iw / 2,
                               iy + ih / 2 - (y - f(x0)) / ry * ih / 2];
      const curve = [], sec = [];
      for (let i = 0; i <= 80; i++) {
        const x = x0 - rx + 2 * rx * i / 80;
        curve.push(imap(x, f(x)));
        sec.push(imap(x, f(x0) + slope * (x - x0)));
      }
      H.polyline2(sec, "#fb7185", 2.2, .95);
      H.polyline2(curve, "#7dd3fc", 2.6, 1);
      const [pax, pay] = imap(x0, f(x0)), [pbx, pby] = imap(x0 + h, f(x0 + h));
      H.dot2(pax, pay, 4.5, "#ffffff"); H.dot2(pbx, pby, 4.5, "#fb7185");
      g.restore();
      H.label(`放大 ×${(3.6 / rx).toFixed(rx < .2 ? 0 : 1)}`, ix + 12, iy + 22, "#bae6fd", 13);
      H.legend([["#7dd3fc", "f(x)=sin x+0.22x"], ["#fbbf24", "切线"], ["#fb7185", "割线"]]);
      H.caption(`Δy/Δx = ${slope.toFixed(5)}  →  f′(${x0.toFixed(2)}) = ${fp(x0).toFixed(5)}`,
        `h = ${h.toExponential(1)};h 越小,割线越贴合切线,斜率误差 ${Math.abs(slope - fp(x0)).toExponential(1)}`);
    },
    riemann(S, H) {
      const n = Math.round(S.p);
      const f = x => 1.15 + Math.sin(x * 1.7) * .75 + x * .16;
      const a = 0, b = 4.4;
      const map = H.axes2(-.3, 4.9, -.4, 3.1);
      const dx = (b - a) / n;
      let sum = 0;
      const g = c2();
      const hot = Math.floor(fract(S.t * .07) * n);
      for (let i = 0; i < n; i++) {
        const x = a + i * dx, mid = x + dx / 2, y = f(mid);
        sum += y * dx;
        const [px, py] = map(x, y), [qx, qy] = map(x + dx, 0);
        const grad = g.createLinearGradient(0, py, 0, qy);
        const hue = 205 + i * 130 / n;
        grad.addColorStop(0, hsl(hue, 88, i === hot ? 72 : 58, .92));
        grad.addColorStop(1, hsl(hue, 82, 34, .5));
        g.save(); g.fillStyle = grad;
        g.fillRect(px, py, Math.max(1, qx - px - 1), qy - py);
        g.strokeStyle = hsl(hue, 95, 78, i === hot ? 1 : .55);
        g.lineWidth = i === hot ? 2.2 : 1;
        g.strokeRect(px, py, Math.max(1, qx - px - 1), qy - py);
        g.restore();
        if (n <= 40) {
          const [mx, my] = map(mid, y);
          H.dot2(mx, my, i === hot ? 4.5 : 2.6, "#fff7e0", i === hot);
        }
      }
      H.plot(map, f, a, b, "#fbbf24", 3.4);
      /* 扫掠光标 */
      const sx = a + fract(S.t * .07) * (b - a);
      const [spx, spy] = map(sx, f(sx)), [, sby] = map(sx, 0);
      H.line2(spx, spy, spx, sby, "rgba(255,247,224,.65)", 1.6);
      H.halo(spx, spy, 30, "rgba(251,191,36,.85)", .45);
      H.dot2(spx, spy, 5, "#ffffff");
      const exact = 1.15 * b + .75 * (1 - Math.cos(1.7 * b)) / 1.7 + .08 * b * b;
      H.legend([["#38bdf8", "中点矩形"], ["#fbbf24", "f(x) 曲线"], ["#fff7e0", "中点取样"]]);
      H.caption(`Σ f(xᵢ*)Δx ≈ ${sum.toFixed(5)}   ∫₀^4.4 f = ${exact.toFixed(5)}`,
        `${n} 个中点矩形,Δx=${dx.toFixed(3)};误差 ${Math.abs(sum - exact).toExponential(2)},约按 1/n² 衰减`);
    },
    taylor(S, H) {
      const order = Math.round(S.p);
      const map = H.axes2(-3.4, 3.4, -2.4, 2.4);
      const fact = [1];
      for (let i = 1; i <= 30; i++) fact.push(fact[i - 1] * i);
      const poly = ord => x => {
        let s = 0;
        for (let k = 0; k <= ord; k++)
          s += Math.pow(-1, k) * Math.pow(x, 2 * k + 1) / fact[2 * k + 1];
        return s;
      };
      const P = poly(order);
      /* 误差带:|P−sin| 的填充区域 */
      const g = c2();
      g.save(); g.fillStyle = "rgba(251,113,133,.30)"; g.beginPath();
      for (let i = 0; i <= 220; i++) {
        const x = lerp(-3.4, 3.4, i / 220);
        const [px, py] = map(x, clamp(P(x), -2.6, 2.6));
        i ? g.lineTo(px, py) : g.moveTo(px, py);
      }
      for (let i = 220; i >= 0; i--) {
        const x = lerp(-3.4, 3.4, i / 220);
        const [px, py] = map(x, Math.sin(x));
        g.lineTo(px, py);
      }
      g.closePath(); g.fill(); g.restore();
      /* 低阶残影 */
      for (let k = Math.max(0, order - 2); k < order; k++)
        H.plotRaw(map, x => clamp(poly(k)(x), -3, 3), -3.4, 3.4,
          "#fbbf24", 1.6, 300, .16 + .12 * (k - order + 2));
      H.plot(map, Math.sin, -3.4, 3.4, "#e6ecff", 3);
      H.plot(map, x => clamp(P(x), -3, 3), -3.4, 3.4, "#fbbf24", 3.4, 520);
      /* 误差 < 0.01 的可信区间 */
      let trust = 0;
      for (let x = 0; x <= 3.4; x += .01) {
        if (Math.abs(P(x) - Math.sin(x)) > .01) break;
        trust = x;
      }
      const [tx0] = map(-trust, 0), [tx1] = map(trust, 0);
      const [, tyTop] = map(0, 2.4), [, tyBot] = map(0, -2.4);
      g.save(); g.fillStyle = "rgba(74,222,128,.10)";
      g.fillRect(tx0, tyTop, tx1 - tx0, tyBot - tyTop);
      g.strokeStyle = "rgba(74,222,128,.55)"; g.setLineDash([6, 6]); g.lineWidth = 1.4;
      g.beginPath(); g.moveTo(tx0, tyTop); g.lineTo(tx0, tyBot);
      g.moveTo(tx1, tyTop); g.lineTo(tx1, tyBot); g.stroke(); g.restore();
      const xm = 2.9 * Math.sin(S.t * .45);
      const [mx, my] = map(xm, Math.sin(xm)), [, py2] = map(xm, clamp(P(xm), -2.6, 2.6));
      H.line2(mx, my, mx, py2, "#fb7185", 2.2);
      H.dot2(mx, my, 5, "#ffffff"); H.dot2(mx, py2, 5, "#fbbf24");
      let maxErr = 0;
      for (let i = 0; i <= 200; i++) {
        const x = lerp(-2, 2, i / 200);
        maxErr = Math.max(maxErr, Math.abs(P(x) - Math.sin(x)));
      }
      H.legend([["#e6ecff", "sin x"], ["#fbbf24", `${2 * order + 1} 次泰勒多项式`],
                ["#fb7185", "误差带"], ["#4ade80", "误差<0.01 区间"]]);
      H.caption(`|x| ≤ ${trust.toFixed(2)} 时误差 < 0.01;[-2,2] 最大误差 ${maxErr.toExponential(2)}`,
        `展开到 x^${2 * order + 1} 项;阶数越高,可信区间越宽——余项由下一项 x^${2 * order + 3}/${2 * order + 3}! 控制`);
    },
    gradient(S, H) {
      const f = (x, y) => Math.sin(x) * Math.cos(y) + .35 * Math.cos(2 * x + y);
      const rect = H.pixels(300, 225, (u, v) => {
        const x = (u - .5) * 6.6, y = (.5 - v) * 4.95;
        const val = f(x, y);
        const band = .5 + .5 * Math.sin(val * 14);
        const contour = Math.abs(Math.sin(val * Math.PI * 2.5)) < .09 ? .38 : 0;
        return H.hsv(215 + val * 58, .8,
          clamp(.16 + .52 * band * (.5 + .5 * Math.tanh(val)) + contour, 0, 1));
      }, "grad");
      const map = (x, y) => [rect[0] + (x / 6.6 + .5) * rect[2],
                              rect[1] + (.5 - y / 4.95) * rect[3]];
      const grad = (x, y) => [
        Math.cos(x) * Math.cos(y) - .7 * Math.sin(2 * x + y),
        -Math.sin(x) * Math.sin(y) - .35 * Math.sin(2 * x + y)];
      for (let i = -3; i <= 3; i++) for (let j = -2; j <= 2; j++) {
        const x = i * .95, y = j * .95, gv = grad(x, y);
        const mag = Math.hypot(...gv);
        const [px, py] = map(x, y);
        H.arrow2(px, py, gv[0] * 24, -gv[1] * 24,
          hsl(45 - mag * 18, 95, 68, .92), 1.9);
      }
      const climb = start => {
        let p = start.slice();
        const path = [p.slice()];
        for (let i = 0; i < 240; i++) {
          const gv = grad(p[0], p[1]);
          p = [p[0] + gv[0] * .035, p[1] + gv[1] * .035];
          path.push(p.slice());
        }
        return path;
      };
      /* 一圈出发点的上升流线(淡) */
      for (let k = 0; k < 10; k++) {
        const a = k / 10 * TAU + .3;
        const path = climb([2.7 * Math.cos(a), 2.0 * Math.sin(a)]);
        H.polyline2(path.map(q => map(q[0], q[1])), "#fbbf24", 1.4, .3, false);
      }
      const path = climb([2.6 * Math.cos(S.p), 1.9 * Math.sin(S.p)]);
      H.polyline2(path.map(q => map(q[0], q[1])), "#fbbf24", 3.2, 1, true);
      const headI = Math.floor(fract(S.t * .09) * (path.length - 1));
      const head = path[headI];
      const [hx, hy] = map(head[0], head[1]);
      const gv = grad(head[0], head[1]);
      H.halo(hx, hy, 36, "rgba(251,191,36,.9)", .5);
      H.arrow2(hx, hy, gv[0] * 44, -gv[1] * 44, "#ffffff", 3);
      H.dot2(hx, hy, 6.5, "#ffffff");
      const [sx, sy] = map(path[0][0], path[0][1]);
      H.dot2(sx, sy, 5, "#fb7185");
      H.legend([["#fbbf24", "梯度上升路径"], ["#ffffff", "∇f(最陡方向)"],
                ["#fb7185", "出发点"]]);
      H.caption(`f = ${f(head[0], head[1]).toFixed(3)}   |∇f| = ${Math.hypot(...gv).toFixed(3)}`,
        "箭头为 ∇f,处处垂直于等高线;金线沿最陡方向爬向峰顶,|∇f|→0 处即极值点");
    },
    divCurl(S, H) {
      const kind = clamp(Math.round(S.p), 0, 2);
      const names = ["源场 F=(x, y)", "旋转场 F=(−y, x)", "鞍点场 F=(x, −y)"];
      const divCurlVal = [[2, 0], [0, 2], [0, 0]][kind];
      const field = p => kind === 0 ? [p[0], p[1]]
        : kind === 1 ? [-p[1], p[0]] : [p[0], -p[1]];
      const map = H.axes2(-2.6, 2.6, -2, 2);
      const st = H.once("dc" + kind, st => {
        const rnd = mulberry(11);
        st.pts = Array.from({ length: 240 }, () =>
          [(rnd() * 2 - 1) * 2.3, (rnd() * 2 - 1) * 1.75]);
        st.prev = st.pts.map(p => p.slice());
        /* 流线:从一圈种子双向积分 */
        st.lines = [];
        for (let k = 0; k < 20; k++) {
          const a = k / 20 * TAU;
          for (const sgn of [1, -1]) {
            let p = [.55 * Math.cos(a), .55 * Math.sin(a)];
            const line = [p.slice()];
            for (let i = 0; i < 90; i++) {
              const v = field(p);
              p = [p[0] + sgn * v[0] * .022, p[1] + sgn * v[1] * .022];
              if (Math.abs(p[0]) > 2.55 || Math.abs(p[1]) > 1.95) break;
              line.push(p.slice());
            }
            if (line.length > 4) st.lines.push(line);
          }
        }
      });
      for (const line of st.lines)
        H.polyline2(line.map(p => map(p[0], p[1])),
          hsl(205 + kind * 55, 85, 66), 1.3, .3, false);
      for (let i = -4; i <= 4; i++) for (let j = -3; j <= 3; j++) {
        const x = i * .58, y = j * .58, v = field([x, y]);
        const l = Math.hypot(...v) || 1;
        const [px, py] = map(x, y);
        H.arrow2(px, py, v[0] / l * 23, -v[1] / l * 23,
          hsl(200 + l * 42, 88, 68, .92), 1.9);
      }
      /* 单位圆检验环 */
      const g = c2(), [cx, cy] = map(0, 0), [rx] = map(1, 0), [, ry] = map(0, 1);
      g.save(); g.strokeStyle = "rgba(255,247,224,.8)"; g.lineWidth = 1.8;
      g.setLineDash([7, 6]); g.beginPath();
      g.ellipse(cx, cy, Math.abs(rx - cx), Math.abs(ry - cy), 0, 0, TAU);
      g.stroke(); g.restore();
      if (S.playing) {
        st.prev = st.pts.map(p => p.slice());
        st.pts = st.pts.map(p => {
          const v = field(p);
          let np = [p[0] + v[0] * .014, p[1] + v[1] * .014];
          if (Math.abs(np[0]) > 2.55 || Math.abs(np[1]) > 1.95) {
            np = [(Math.random() * 2 - 1) * .7, (Math.random() * 2 - 1) * .55];
          }
          return np;
        });
      }
      st.pts.forEach((p, i) => {
        const [px, py] = map(p[0], p[1]);
        const [qx, qy] = map(st.prev[i][0], st.prev[i][1]);
        H.line2(qx, qy, px, py, "rgba(255,243,214,.55)", 1.6);
        H.dot2(px, py, 2.1, "#fff3d6", false);
      });
      /* 单位圆上的通量与环流(数值积分) */
      let flux = 0, circ = 0;
      const M = 256;
      for (let i = 0; i < M; i++) {
        const a = i / M * TAU, p = [Math.cos(a), Math.sin(a)], v = field(p);
        flux += (v[0] * p[0] + v[1] * p[1]) * TAU / M;
        circ += (-v[0] * p[1] + v[1] * p[0]) * TAU / M;
      }
      H.legend([["#7dd3fc", "流线"], ["#fff3d6", "粒子"], ["#fff7e0", "单位圆检验环"]]);
      H.caption(`${names[kind]}:∇·F = ${divCurlVal[0]},∇×F = ${divCurlVal[1]}`,
        `单位圆通量 ∮F·n ds = ${(Math.abs(flux) < 5e-4 ? 0 : flux).toFixed(3)},环流 ∮F·t ds = ${(Math.abs(circ) < 5e-4 ? 0 : circ).toFixed(3)}(2π≈6.283)`);
    },
    stokes(S, H) {
      const scale = Math.min(S.w, S.h) * .32, strength = S.p, R = 1.35;
      const surfY = r => .34 * (1 - (r / R) ** 2);
      H.surface((u, v) => [v * Math.cos(u), surfY(v), v * Math.sin(u), 205 + v * 30],
        64, 12, scale, { u0: 0, u1: TAU, v0: 0, v1: R, sat: 62, alpha: .55, wire: true });
      /* 曲面上的同心流线与旋转光点 */
      for (const r of [.45, .8, 1.12])
        H.poly3(ringPts(r, surfY(r)), scale, "#7dd3fc", 1.3, true, .4);
      const beads = [];
      for (let k = 0; k < 26; k++) {
        const r = [.45, .8, 1.12][k % 3];
        const a = S.t * .9 * strength + k * 2.4;
        beads.push([r * Math.cos(a), surfY(r) + .02, r * Math.sin(a)]);
      }
      H.dots3(beads, scale, "#bae6fd", 2.6);
      H.glowPoly3(ringPts(R, 0, 110), scale, "#fbbf24", 3.2, true);
      const rimBeads = [];
      for (let k = 0; k < 18; k++) {
        const a = S.t * .9 * strength + k / 18 * TAU;
        rimBeads.push([R * Math.cos(a), 0, R * Math.sin(a)]);
      }
      H.dots3(rimBeads, scale, "#fde68a", 3.4);
      for (let k = 0; k < 14; k++) {
        const a = k / 14 * TAU + S.t * .5 * strength;
        const p = [R * Math.cos(a), 0, R * Math.sin(a)];
        const tang = [-Math.sin(a), 0, Math.cos(a)].map(x => x * .34 * strength);
        H.line3(p, [p[0] + tang[0], p[1] + tang[1], p[2] + tang[2]], scale, "#fde68a", 3);
        H.dots3([[p[0] + tang[0], p[1] + tang[1], p[2] + tang[2]]], scale, "#fde68a", 2.6);
      }
      /* 旋度箭头(竖直向上,长度 ∝ 2·场强) */
      const tips = [];
      for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) {
        const x = i * .5, z = j * .5;
        if (x * x + z * z > 1.55) continue;
        const y = surfY(Math.hypot(x, z));
        H.line3([x, y, z], [x, y + .4 * strength, z], scale, "#7dd3fc", 2.6, .95);
        tips.push([x, y + .4 * strength, z]);
      }
      H.dots3(tips, scale, "#bae6fd", 2.8);
      const circ = TAU * strength * R * R;
      H.legend([["#fbbf24", "边界 ∂S(环流)"], ["#7dd3fc", "∇×F(旋度通量)"],
                ["#bae6fd", "曲面流线"]]);
      H.caption(`∮F·dr = ${circ.toFixed(3)}  =  ∬(∇×F)·n dS`,
        `F=${strength.toFixed(2)}·(−z,0,x),∇×F=(0,${(2 * strength).toFixed(2)},0);两边同为 2π·场强·R²`);
    },
    gauss(S, H) {
      const scale = Math.min(S.w, S.h) * .32, R = 1.15;
      /* 向外扩张的脉冲壳层 */
      for (let k = 0; k < 2; k++) {
        const rr = R + fract(S.t * .16 + k * .5) * .75;
        const al = .16 * (1 - fract(S.t * .16 + k * .5));
        H.surface((u, v) => [rr * Math.sin(v) * Math.cos(u), rr * Math.cos(v),
                              rr * Math.sin(v) * Math.sin(u), 45],
          30, 20, scale, { sat: 85, alpha: al });
      }
      H.surface((u, v) => [R * Math.sin(v) * Math.cos(u), R * Math.cos(v),
                            R * Math.sin(v) * Math.sin(u), 150 + v * 26],
        56, 34, scale, { sat: 58, alpha: .42, wire: true });
      const rnd = mulberry(5), tips = [];
      for (let i = 0; i < 72; i++) {
        const u = rnd() * TAU, v = Math.acos(rnd() * 2 - 1);
        const dir = [Math.sin(v) * Math.cos(u), Math.cos(v), Math.sin(v) * Math.sin(u)];
        const p = dir.map(x => x * R);
        const q = dir.map(x => x * (R + .34 * S.p));
        H.line3(p, q, scale, "#fbbf24", 2.2, .92);
        tips.push(q);
      }
      H.dots3(tips, scale, "#fde68a", 2.4);
      const [cx, cy] = H.proj([0, 0, 0], scale);
      H.halo(cx, cy, 52 + 10 * Math.sin(S.t * 2.6), "rgba(255,233,189,.95)", .55);
      H.dots3([[0, 0, 0]], scale, "#ffffff", 6);
      /* 数值通量:F=x/|x|³,Fibonacci 取样求 ∯F·n dA */
      let flux = 0;
      const N = 400, ga = Math.PI * (3 - Math.sqrt(5));
      for (let i = 0; i < N; i++) {
        const y = 1 - (i + .5) / N * 2, rr = Math.sqrt(1 - y * y), th = ga * i;
        const dir = [rr * Math.cos(th), y, rr * Math.sin(th)];
        flux += (dir[0] ** 2 + dir[1] ** 2 + dir[2] ** 2) / (R * R)
              * (4 * Math.PI * R * R / N);
      }
      H.legend([["#fbbf24", "径向场 F=x/|x|³"], ["#4ade80", "闭曲面 S"],
                ["#ffffff", "内部点源"]]);
      H.caption(`∯F·n dA ≈ ${flux.toFixed(3)} = 4π(数值积分核验)`,
        "通量只由内部源总量决定,与曲面半径、形状无关;箭头长度由滑杆控制");
    },
    surfaceArea(S, H) {
      const n = Math.round(S.p);
      const fn = (x, y) => .55 * Math.sin(x * 1.6) * Math.cos(y * 1.6);
      const scale = Math.min(S.w, S.h) * .30;
      const st = H.once("saTrue", st => {
        let area = 0;
        const M = 90, cell = 2.7 / M;
        for (let i = 0; i < M; i++) for (let j = 0; j < M; j++) {
          const x = -1.35 + (i + .5) * cell, y = -1.35 + (j + .5) * cell;
          const fx = .88 * Math.cos(x * 1.6) * Math.cos(y * 1.6);
          const fy = -.88 * Math.sin(x * 1.6) * Math.sin(y * 1.6);
          area += Math.sqrt(1 + fx * fx + fy * fy) * cell * cell;
        }
        st.trueArea = area;
      });
      /* 投影面网格(影子) */
      for (let i = 0; i <= 6; i++) {
        const c = lerp(-1.35, 1.35, i / 6);
        H.line3([c, -.92, -1.35], [c, -.92, 1.35], scale, "#64748b", 1, .4);
        H.line3([-1.35, -.92, c], [1.35, -.92, c], scale, "#64748b", 1, .4);
      }
      let area = 0;
      const quads = [];
      const triArea = (a, b, c) => {
        const u = b.map((v, k) => v - a[k]), w = c.map((v, k) => v - a[k]);
        return .5 * Math.hypot(u[1] * w[2] - u[2] * w[1],
                               u[2] * w[0] - u[0] * w[2],
                               u[0] * w[1] - u[1] * w[0]);
      };
      for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
        const x0 = lerp(-1.35, 1.35, i / n), x1 = lerp(-1.35, 1.35, (i + 1) / n);
        const y0 = lerp(-1.35, 1.35, j / n), y1 = lerp(-1.35, 1.35, (j + 1) / n);
        const corners = [[x0, fn(x0, y0), y0], [x1, fn(x1, y0), y0],
                         [x1, fn(x1, y1), y1], [x0, fn(x0, y1), y1]];
        area += triArea(corners[0], corners[1], corners[2])
              + triArea(corners[0], corners[2], corners[3]);
        quads.push({ corners, depth: H.proj(corners[0], scale)[2], i, j,
                     hgt: corners[0][1] });
      }
      quads.sort((a, b) => a.depth - b.depth);
      const hot = Math.floor(fract(S.t * .08) * n);
      const g = c2();
      for (const q of quads) {
        g.save(); g.beginPath();
        q.corners.forEach((p, i) => { const s = H.proj(p, scale);
          i ? g.lineTo(s[0], s[1]) : g.moveTo(s[0], s[1]); });
        g.closePath();
        const lift = .5 + q.hgt * .9;
        g.fillStyle = hsl(185 + lift * 95, 80, q.i === hot ? 62 : 34 + lift * 26, .94);
        g.fill();
        g.strokeStyle = q.i === hot ? "rgba(255,247,224,.95)" : "rgba(255,255,255,.3)";
        g.lineWidth = q.i === hot ? 1.6 : .8; g.stroke();
        g.restore();
      }
      /* 边界辉光 */
      const edge = [];
      for (let i = 0; i <= 60; i++) {
        const x = lerp(-1.35, 1.35, i / 60);
        edge.push([x, fn(x, -1.35), -1.35]);
      }
      for (let i = 1; i <= 60; i++) {
        const y = lerp(-1.35, 1.35, i / 60);
        edge.push([1.35, fn(1.35, y), y]);
      }
      H.glowPoly3(edge, scale, "#fbbf24", 2.2, false);
      const errPct = Math.abs(area - st.trueArea) / st.trueArea * 100;
      H.legend([["#38bdf8", "小面片(按高度着色)"], ["#64748b", "投影面"],
                ["#fbbf24", "曲面边界"]]);
      H.caption(`${n}×${n} 面片面积 ≈ ${area.toFixed(4)};真值 ∬√(1+f_x²+f_y²) ≈ ${st.trueArea.toFixed(4)}`,
        `相对误差 ${errPct.toFixed(2)}%;投影面积仅 ${(2.7 * 2.7).toFixed(2)},起伏使真实面积更大`);
    },
    lagrange(S, H) {
      const R = S.p;
      const map = H.axes2(-2.7, 2.7, -2.05, 2.05);
      const center = [1.0, .55];
      const g = c2();
      const ellipse = level => {
        const pts = [];
        for (let i = 0; i <= 110; i++) {
          const a = i / 110 * TAU;
          pts.push(map(center[0] + Math.sqrt(level) * Math.cos(a),
                       center[1] + Math.sqrt(level / 2) * Math.sin(a)));
        }
        return pts;
      };
      /* 等高线填充带(由外向内渐亮) */
      for (let k = 7; k >= 1; k--) {
        g.save(); g.beginPath();
        ellipse(k * .42).forEach(([px, py], i) =>
          i ? g.lineTo(px, py) : g.moveTo(px, py));
        g.closePath();
        g.fillStyle = hsl(212 + k * 13, 82, 30 + (7 - k) * 5, .34);
        g.fill();
        g.strokeStyle = hsl(212 + k * 13, 85, 64, .7); g.lineWidth = 1.5;
        g.stroke(); g.restore();
      }
      const [ccx, ccy] = map(center[0], center[1]);
      H.halo(ccx, ccy, 30, "rgba(125,211,252,.9)", .4);
      H.dot2(ccx, ccy, 4.5, "#bae6fd");
      H.label("f 的中心", ccx + 10, ccy - 8, "#bae6fd", 13);
      const f = p => (p[0] - center[0]) ** 2 + 2 * (p[1] - center[1]) ** 2;
      let best = null, bestVal = 1e9, worst = null, worstVal = -1;
      for (let i = 0; i < 720; i++) {
        const a = i / 720 * TAU;
        const p = [R * Math.cos(a), R * Math.sin(a)];
        if (f(p) < bestVal) { bestVal = f(p); best = p; }
        if (f(p) > worstVal) { worstVal = f(p); worst = p; }
      }
      /* 过最优点的等高线(与约束圆相切) */
      g.save(); g.strokeStyle = "rgba(255,255,255,.9)"; g.lineWidth = 2;
      g.setLineDash([7, 5]); g.beginPath();
      ellipse(bestVal).forEach(([px, py], i) =>
        i ? g.lineTo(px, py) : g.moveTo(px, py));
      g.closePath(); g.stroke(); g.restore();
      /* 约束圆辉光 + 沿圆流动的珠子 */
      const circle = [];
      for (let i = 0; i <= 130; i++) {
        const a = i / 130 * TAU;
        circle.push(map(R * Math.cos(a), R * Math.sin(a)));
      }
      H.polyline2(circle, "#fbbf24", 3.2, 1, true);
      for (let k = 0; k < 12; k++) {
        const a = S.t * .7 + k / 12 * TAU;
        const [px, py] = map(R * Math.cos(a), R * Math.sin(a));
        H.dot2(px, py, 3, "#fde68a", false);
      }
      const [px, py] = map(best[0], best[1]);
      const gradF = [2 * (best[0] - center[0]), 4 * (best[1] - center[1])];
      const gradG = [2 * best[0], 2 * best[1]];
      const lam = (gradF[0] * gradG[0] + gradF[1] * gradG[1])
                / (gradG[0] ** 2 + gradG[1] ** 2);
      const normArrow = (v, color) => {
        const l = Math.hypot(...v) || 1;
        H.arrow2(px, py, v[0] / l * 66, -v[1] / l * 66, color, 3.2);
      };
      normArrow(gradF, "#38bdf8"); normArrow(gradG, "#fbbf24");
      H.halo(px, py, 38 + 7 * Math.sin(S.t * 3), "rgba(255,255,255,.9)", .45);
      H.dot2(px, py, 7, "#ffffff");
      const [wx, wy] = map(worst[0], worst[1]);
      H.dot2(wx, wy, 5.5, "#fb7185");
      H.label("最大值", wx + 10, wy + 4, "#fda4af", 13);
      H.legend([["#fbbf24", "约束圆 g=R²"], ["#38bdf8", "∇f"], ["#ffffff", "最优点(相切)"]]);
      H.caption(`f_min = ${bestVal.toFixed(3)} 于 (${best[0].toFixed(2)}, ${best[1].toFixed(2)});λ = ${lam.toFixed(3)}`,
        `∇f = λ∇g,两梯度平行、曲线相切;圆上 f_max = ${worstVal.toFixed(3)}`);
    },
    vectorField3d(S, H) {
      const strength = S.p;
      const field = p => [
        Math.sin(p[2] * 1.6) + .7 * Math.cos(p[1] * 1.6),
        Math.sin(p[0] * 1.6) + .7 * Math.cos(p[2] * 1.6),
        Math.sin(p[1] * 1.6) + .7 * Math.cos(p[0] * 1.6)];
      const scale = Math.min(S.w, S.h) * .30;
      /* 包围盒 */
      const B = 1.55;
      for (const [a, b] of [[[-B,-B,-B],[B,-B,-B]],[[B,-B,-B],[B,B,-B]],
          [[B,B,-B],[-B,B,-B]],[[-B,B,-B],[-B,-B,-B]],
          [[-B,-B,B],[B,-B,B]],[[B,-B,B],[B,B,B]],
          [[B,B,B],[-B,B,B]],[[-B,B,B],[-B,-B,B]],
          [[-B,-B,-B],[-B,-B,B]],[[B,-B,-B],[B,-B,B]],
          [[B,B,-B],[B,B,B]],[[-B,B,-B],[-B,B,B]]])
        H.line3(a, b, scale, "#475569", 1, .45);
      /* 流线(固定种子 RK 积分) */
      const seeds = H.once("vf3seeds", st => {
        const rnd = mulberry(7);
        st.seeds = Array.from({ length: 14 }, () =>
          [(rnd() * 2 - 1) * 1.3, (rnd() * 2 - 1) * 1.3, (rnd() * 2 - 1) * 1.3]);
      }).seeds;
      seeds.forEach((seed, si) => {
        let p = seed.slice();
        const line = [p.slice()];
        for (let i = 0; i < 80; i++) {
          const v = field(p);
          p = p.map((x, m) => x + v[m] * .028 * strength);
          if (p.some(x => Math.abs(x) > 1.6)) break;
          line.push(p.slice());
        }
        H.poly3(line, scale, hsl(190 + si * 13, 88, 66), 1.6, false, .5);
        const bead = line[Math.floor(fract(S.t * .12 + si * .23) * (line.length - 1))];
        if (bead) H.dots3([bead], scale, hsl(190 + si * 13, 95, 76), 3);
      });
      const tips = [];
      let speedSum = 0, speedMax = 0, cnt = 0;
      for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) for (let k = -2; k <= 2; k++) {
        const p = [i * .62, j * .62, k * .62];
        const v = field(p), l = Math.hypot(...v) || 1;
        speedSum += l; speedMax = Math.max(speedMax, l); cnt++;
        const q = p.map((x, m) => x + v[m] / l * .30 * strength);
        H.line3(p, q, scale, hsl(195 + l * 55, 88, 66), 1.9, .85);
        tips.push(q);
      }
      H.dots3(tips, scale, "#e0f2fe", 1.9);
      const st = H.once("vf3", st => {
        const rnd = mulberry(23);
        st.pts = Array.from({ length: 200 }, () =>
          [(rnd() * 2 - 1) * 1.4, (rnd() * 2 - 1) * 1.4, (rnd() * 2 - 1) * 1.4]);
        st.prev = st.pts.map(p => p.slice());
      });
      if (S.playing) {
        st.prev = st.pts.map(p => p.slice());
        st.pts = st.pts.map(p => {
          const v = field(p);
          return p.map((x, m) => {
            let nv = x + v[m] * .012 * strength;
            if (nv > 1.55) nv -= 3.1; if (nv < -1.55) nv += 3.1;
            return nv;
          });
        });
      }
      st.pts.forEach((p, i) =>
        H.line3(st.prev[i], p, scale, "#fff3d6", 1.4, .5));
      H.dots3(st.pts, scale, "#fff3d6", 2.2);
      H.legend([["#38bdf8", "流线"], ["#e0f2fe", "速度箭头"], ["#fff3d6", "粒子"]]);
      H.caption(`平均速率 ${(speedSum / cnt).toFixed(2)},最大 ${speedMax.toFixed(2)};∇·F = 0`,
        "每分量不依赖自身坐标,故散度恒为零——不可压缩流,粒子沿流线 Ẋ=F(X) 运动");
    },
    helicoid(S, H) {
      const turns = S.p, scale = Math.min(S.w, S.h) * .30;
      const fn = (u, v) => [v * Math.cos(u), u * .30, v * Math.sin(u), 190 + u * 16];
      H.surface(fn, 130, 14, scale,
        { u0: -turns * Math.PI, u1: turns * Math.PI, v0: -1.25, v1: 1.25, sat: 78 });
      surfDecor(S, H, fn, -turns * Math.PI, turns * Math.PI, -1.25, 1.25, scale, 205);
      /* 中心轴 + 扫掠的母线(直纹) */
      H.line3([0, -turns * Math.PI * .3 - .25, 0], [0, turns * Math.PI * .3 + .25, 0],
        scale, "#fbbf24", 3, .95);
      const uNow = -turns * Math.PI + fract(S.t * .06) * 2 * turns * Math.PI;
      H.glowPoly3([fn(uNow, -1.25).slice(0, 3), fn(uNow, 1.25).slice(0, 3)],
        scale, "#fde68a", 3.4, false);
      for (const sgn of [-1, 1]) {
        const edge = [];
        for (let i = 0; i <= 90; i++) {
          const u = lerp(-turns * Math.PI, turns * Math.PI, i / 90);
          edge.push(fn(u, sgn * 1.25).slice(0, 3));
        }
        H.glowPoly3(edge, scale, "#7dd3fc", 2.2, false);
      }
      H.legend([["#38bdf8", "螺旋面"], ["#fbbf24", "中心轴"], ["#fde68a", "扫掠母线"]]);
      H.caption(`平均曲率 H = 0;每转一圈上升 ${(TAU * .3).toFixed(2)}`,
        "一条直线段绕轴匀速旋转并上升扫出的极小曲面,如旋转楼梯;金色母线处处是直的");
    },
    catenoid(S, H) {
      const a = S.p, scale = Math.min(S.w, S.h) * .30;
      const fn = (u, v) => {
        const r = a * Math.cosh(v / a);
        return [r * Math.cos(u), v, r * Math.sin(u), 32 + v * 30];
      };
      H.surface(fn, 80, 30, scale,
        { u0: 0, u1: TAU, v0: -1.25, v1: 1.25, sat: 74 });
      surfDecor(S, H, fn, 0, TAU, -1.25, 1.25, scale, 36);
      /* 腰圆 + 上下口沿 */
      H.glowPoly3(ringPts(a, 0, 90), scale, "#fbbf24", 3.2, true);
      const rTop = a * Math.cosh(1.25 / a);
      H.glowPoly3(ringPts(rTop, 1.25, 90), scale, "#fdba74", 2.2, true);
      H.glowPoly3(ringPts(rTop, -1.25, 90), scale, "#fdba74", 2.2, true);
      /* 旋转的悬链线子午线 */
      const phi = S.t * .45, prof = [];
      for (let i = 0; i <= 50; i++) {
        const v = lerp(-1.25, 1.25, i / 50);
        prof.push(fn(phi, v).slice(0, 3));
      }
      H.glowPoly3(prof, scale, "#fff7e0", 2.6, false);
      const area = TAU * a * (1.25 + a * Math.sinh(2.5 / a) / 2);
      H.legend([["#fb923c", "悬链面"], ["#fbbf24", "腰圆 r=a"], ["#fff7e0", "悬链线剖面"]]);
      H.caption(`腰半径 a = ${a.toFixed(2)},腰周长 2πa = ${(TAU * a).toFixed(2)}`,
        `r=a·cosh(z/a),H=0;截取 |z|≤1.25 的面积 ≈ ${area.toFixed(2)},是两圆环间肥皂膜的形状`);
    },
    enneper(S, H) {
      const d = S.p, scale = Math.min(S.w, S.h) * .32;
      const fn = (u, v) => [
        (u - u ** 3 / 3 + u * v * v) * .52,
        (u * u - v * v) * .52,
        (v - v ** 3 / 3 + v * u * u) * .52, 285 + u * 34];
      H.surface(fn, 52, 52, scale,
        { u0: -d, u1: d, v0: -d, v1: d, sat: 72 });
      surfDecor(S, H, fn, -d, d, -d, d, scale, 292);
      /* 四条边界辉光 */
      const borders = [
        Array.from({ length: 61 }, (_, i) => fn(lerp(-d, d, i / 60), -d).slice(0, 3)),
        Array.from({ length: 61 }, (_, i) => fn(d, lerp(-d, d, i / 60)).slice(0, 3)),
        Array.from({ length: 61 }, (_, i) => fn(lerp(d, -d, i / 60), d).slice(0, 3)),
        Array.from({ length: 61 }, (_, i) => fn(-d, lerp(d, -d, i / 60)).slice(0, 3)),
      ];
      H.glowPoly3(borders.flat(), scale, "#e9d5ff", 2.4, true);
      const [cx, cy] = H.proj([0, 0, 0], scale);
      H.halo(cx, cy, 40 + 8 * Math.sin(S.t * 2.2), "rgba(216,180,254,.9)", .4);
      H.legend([["#c084fc", "恩内珀曲面"], ["#e9d5ff", "参数域边界"],
                ["#f0abfc", "参数曲线族"]]);
      H.caption(`参数域 [−${d.toFixed(2)}, ${d.toFixed(2)}]²,平均曲率 H = 0`,
        "极小曲面自交形成三叶瓣;参数域越大,自交越复杂");
    },
    hyperbolicParaboloid(S, H) {
      const k = S.p, scale = Math.min(S.w, S.h) * .31;
      const fn = (u, v) => [u, k * (u * u - v * v) * .62, v, 205 + u * 36];
      H.surface(fn, 44, 44, scale,
        { u0: -1.3, u1: 1.3, v0: -1.3, v1: 1.3, sat: 72, alpha: .88 });
      for (let i = -3; i <= 3; i++) {
        const c = i * .38, pts1 = [], pts2 = [];
        for (let j = 0; j <= 40; j++) {
          const s = lerp(-1.3, 1.3, j / 40);
          pts1.push(fn(s, s - c).slice(0, 3));
          pts2.push(fn(s, c - s).slice(0, 3));
        }
        H.poly3(pts1, scale, "#fbbf24", 4.5, false, .14);
        H.poly3(pts1, scale, "#fbbf24", 1.9, false, .9);
        H.poly3(pts2, scale, "#fb7185", 4.5, false, .14);
        H.poly3(pts2, scale, "#fb7185", 1.9, false, .9);
      }
      /* 扫掠高亮的一对母线 */
      const cNow = lerp(-1.1, 1.1, fract(S.t * .09));
      const sweep1 = [], sweep2 = [];
      for (let j = 0; j <= 40; j++) {
        const s = lerp(-1.3, 1.3, j / 40);
        sweep1.push(fn(s, s - cNow).slice(0, 3));
        sweep2.push(fn(s, cNow - s).slice(0, 3));
      }
      H.glowPoly3(sweep1, scale, "#fde68a", 3.2, false);
      H.glowPoly3(sweep2, scale, "#fda4af", 3.2, false);
      const [cx, cy] = H.proj([0, 0, 0], scale);
      H.halo(cx, cy, 34, "rgba(255,255,255,.9)", .4);
      H.dots3([[0, 0, 0]], scale, "#ffffff", 4.5);
      H.legend([["#fbbf24", "第一族直母线"], ["#fb7185", "第二族直母线"],
                ["#ffffff", "鞍点"]]);
      H.caption(`鞍点主曲率 κ = ±${(1.24 * k).toFixed(2)},高斯曲率 K = ${(-1.5376 * k * k).toFixed(2)}`,
        "双曲抛物面是直纹面:金、红两族直线都完整躺在曲面上,建筑中常用作屋顶");
    },
    gyroid(S, H) {
      implicitSurface(S, H,
        (x, y, z) => Math.sin(x) * Math.cos(y) + Math.sin(y) * Math.cos(z)
                   + Math.sin(z) * Math.cos(x), S.p, 140);
      H.legend([["#4ade80", "sinx·cosy+siny·cosz+sinz·cosx=0"]]);
      H.caption(`空间频率 ω = ${S.p.toFixed(1)},周期 2π/ω ≈ ${(TAU / S.p).toFixed(2)}`,
        "Gyroid 极小曲面(H≈0):蝴蝶翅膀、骨骼与 3D 打印晶格中都有它;拖动旋转");
    },
    schwarzP(S, H) {
      implicitSurface(S, H,
        (x, y, z) => Math.cos(x) + Math.cos(y) + Math.cos(z), S.p, 205);
      H.legend([["#38bdf8", "cos x + cos y + cos z = 0"]]);
      H.caption(`空间频率 ω = ${S.p.toFixed(1)},周期 2π/ω ≈ ${(TAU / S.p).toFixed(2)}`,
        "Schwarz P 极小曲面把空间分成两个全等的迷宫;拖动旋转查看通道");
    },
    romanSurface(S, H) {
      const sc = S.p, scale = Math.min(S.w, S.h) * .36;
      const fn = (u, v) => {
        const x = Math.sin(v) * Math.cos(u), y = Math.cos(v), z = Math.sin(v) * Math.sin(u);
        return [y * z * 2.6 * sc, x * y * 2.6 * sc, z * x * 2.6 * sc, 320 + v * 30];
      };
      H.surface(fn, 72, 44, scale, { sat: 74 });
      surfDecor(S, H, fn, 0, TAU, 0, Math.PI, scale, 328);
      /* 三条奇异线段的端点(捏点)辉光 */
      const pinch = [[.5, 0, 0], [-.5, 0, 0], [0, .5, 0], [0, -.5, 0],
                     [0, 0, .5], [0, 0, -.5]]
        .map(p => p.map(x => x * 2.6 * sc));
      H.dots3(pinch, scale, "#fbcfe8", 4);
      const [cx, cy] = H.proj([0, 0, 0], scale);
      H.halo(cx, cy, 44 + 8 * Math.sin(S.t * 2.4), "rgba(244,114,182,.9)", .4);
      H.legend([["#f472b6", "罗马曲面"], ["#fbcfe8", "捏点(奇点)"],
                ["#f0abfc", "参数曲线族"]]);
      H.caption(`缩放 ${sc.toFixed(2)};映射 (x,y,z) ↦ (yz, zx, xy)`,
        "球面在此映射下的像是射影平面的浸入,Steiner 1844 年在罗马发现它");
    },
    dupinCyclide(S, H) {
      const tube = S.p, R = 1.05, scale = Math.min(S.w, S.h) * .34;
      const center = [.55, 0, 0], invR2 = 1.75;
      const fn = (u, v) => {
        const p = [(R + tube * Math.cos(v)) * Math.cos(u),
                   tube * Math.sin(v),
                   (R + tube * Math.cos(v)) * Math.sin(u)];
        const d = p.map((x, i) => x - center[i]);
        const den = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
        const q = center.map((c, i) => c + invR2 * d[i] / den);
        return [q[0] - .35, q[1], q[2], 175 + v * 30];
      };
      H.surface(fn, 80, 36, scale, { u0: 0, u1: TAU, v0: 0, v1: TAU, sat: 76 });
      surfDecor(S, H, fn, 0, TAU, 0, TAU, scale, 182);
      /* 两条扫掠的曲率圆 */
      const uNow = fract(S.t * .07) * TAU, vNow = fract(S.t * .05 + .4) * TAU;
      H.glowPoly3(Array.from({ length: 61 }, (_, i) =>
        fn(uNow, i / 60 * TAU).slice(0, 3)), scale, "#fbbf24", 2.8, true);
      H.glowPoly3(Array.from({ length: 91 }, (_, i) =>
        fn(i / 90 * TAU, vNow).slice(0, 3)), scale, "#f0abfc", 2.8, true);
      H.legend([["#2dd4bf", "杜潘旋轮面"], ["#fbbf24", "经线曲率圆"],
                ["#f0abfc", "纬线曲率圆"]]);
      H.caption(`环面管半径 ${tube.toFixed(2)};所有曲率线都是圆`,
        "环面经球面反演得到的曲面;金、粉两族曲率圆扫过整个曲面");
    },
    superquadric(S, H) {
      const p = S.p, e = 2 / p, scale = Math.min(S.w, S.h) * .33;
      const spow = (x, ex) => Math.sign(x) * Math.pow(Math.abs(x), ex);
      const fn = (u, v) => {
        const cv = Math.cos(v), sv = Math.sin(v);
        return [spow(cv, e) * spow(Math.cos(u), e) * 1.22,
                spow(sv, e) * 1.22,
                spow(cv, e) * spow(Math.sin(u), e) * 1.22, 24 + v * 34];
      };
      H.surface(fn, 72, 44, scale,
        { u0: 0, u1: TAU, v0: -Math.PI / 2, v1: Math.PI / 2, sat: 78 });
      surfDecor(S, H, fn, 0, TAU, -Math.PI / 2, Math.PI / 2, scale, 32);
      /* 赤道与子午线辉光 */
      H.glowPoly3(Array.from({ length: 91 }, (_, i) =>
        fn(i / 90 * TAU, 0).slice(0, 3)), scale, "#fbbf24", 2.6, true);
      const uNow = fract(S.t * .06) * TAU;
      H.glowPoly3(Array.from({ length: 61 }, (_, i) =>
        fn(uNow, lerp(-Math.PI / 2, Math.PI / 2, i / 60)).slice(0, 3)),
        scale, "#fff7e0", 2.4, false);
      const vol = Math.pow(2 * gamma(1 + 1 / p), 3) / gamma(1 + 3 / p)
                * Math.pow(1.22, 3);
      H.legend([["#fb923c", "|x|^p+|y|^p+|z|^p=1"], ["#fbbf24", "赤道"]]);
      H.caption(`p = ${p.toFixed(1)};体积 V ≈ ${vol.toFixed(2)}(球 ${(4 / 3 * Math.PI * 1.22 ** 3).toFixed(2)},立方体 ${(2.44 ** 3).toFixed(2)})`,
        "p=2 是球,p 越大越接近立方体,p<2 则向八面体收缩");
    },
    surfaceMorph(S, H) {
      const m = S.p, scale = Math.min(S.w, S.h) * .32;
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
      const fn = (u, v) => [...point(u, v), 200 + m * 70 + v * 16];
      H.surface(fn, 72, 44, scale, { sat: 74 });
      surfDecor(S, H, fn, 0, TAU, 0, Math.PI, scale, 210 + m * 70);
      const names = ["球面(亏格 0)", "环面(亏格 1)", "恩内珀曲面"];
      const stage = m < 1
        ? `${names[0]} → ${names[1]}:${Math.round(m * 100)}%`
        : `${names[1]} → ${names[2]}:${Math.round((m - 1) * 100)}%`;
      /* 变形进度条 */
      const g = c2(), bw = Math.min(360, S.w * .42), bx = (S.w - bw) / 2, by = 58;
      g.save();
      g.fillStyle = "rgba(6,9,22,.6)"; g.beginPath();
      g.roundRect(bx - 8, by - 8, bw + 16, 30, 10); g.fill();
      g.fillStyle = "rgba(255,255,255,.16)"; g.beginPath();
      g.roundRect(bx, by, bw, 8, 4); g.fill();
      const grad = g.createLinearGradient(bx, 0, bx + bw, 0);
      grad.addColorStop(0, "#38bdf8"); grad.addColorStop(.5, "#a78bfa");
      grad.addColorStop(1, "#f472b6");
      g.fillStyle = grad; g.beginPath();
      g.roundRect(bx, by, bw * m / 2, 8, 4); g.fill();
      g.restore();
      for (let k = 0; k < 3; k++)
        H.dot2(bx + bw * k / 2, by + 4, 5, k === Math.round(m) ? "#ffffff" : "#94a3b8");
      H.caption(`t = ${m.toFixed(2)}:${stage}`,
        "X_t=(1−t)X₀+tX₁ 逐点线性插值;注意球面→环面不是同胚,洞是插值中途长出来的");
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
      const hot = Math.floor(fract(S.t * .1) * rects.length);
      rects.forEach(([rx, ry, s], i) => {
        const px = ox + rx * unit, py = oy + ry * unit, ps = s * unit;
        const grad = g.createLinearGradient(px, py, px + ps, py + ps);
        grad.addColorStop(0, hsl(42 + i * 16, 84, i === hot ? 62 : 50, .62));
        grad.addColorStop(1, hsl(42 + i * 16, 78, 32, .4));
        g.save(); g.fillStyle = grad;
        g.fillRect(px, py, ps, ps);
        g.strokeStyle = i === hot ? "#fff7e0" : "rgba(255,243,214,.85)";
        g.lineWidth = i === hot ? 2.6 : 1.5;
        if (i === hot) { g.shadowColor = "rgba(251,191,36,.9)"; g.shadowBlur = 16; }
        g.strokeRect(px, py, ps, ps);
        g.restore();
        if (ps > 26) H.label(String(s), px + ps / 2, py + ps / 2 + 6,
          "#fff7e0", 16, "center");
      });
      /* 对数螺旋(辉光双层) */
      const spiral = [];
      const turns = count / 4;
      for (let i = 0; i <= 500; i++) {
        const th = i / 500 * turns * TAU + S.t * .12;
        const r = Math.pow(1.6180339887, th / (Math.PI / 2)) * unit * .32;
        const px = S.w / 2 + r * Math.cos(th), py = S.h / 2 + r * Math.sin(th) * .82;
        if (px < -60 || px > S.w + 60 || py < -60 || py > S.h + 60) continue;
        spiral.push([px, py]);
      }
      H.polyline2(spiral, "#fbbf24", 3.6, 1, true);
      if (spiral.length) {
        const bead = spiral[Math.floor(fract(S.t * .08) * (spiral.length - 1))];
        H.halo(bead[0], bead[1], 34, "rgba(251,191,36,.95)", .55);
        H.dot2(bead[0], bead[1], 5.5, "#ffffff");
      }
      const ratio = fib[count - 1] / fib[count - 2];
      H.legend([["#fbbf24", "对数螺旋 r=a·e^(bθ)"], ["#fdba74", "斐波那契正方形"]]);
      H.caption(`F_${count - 1}/F_${count - 2} = ${fib[count - 1]}/${fib[count - 2]} = ${ratio.toFixed(6)} → φ = 1.618034`,
        `误差 ${Math.abs(ratio - 1.6180339887).toExponential(1)};螺旋每转 90° 半径放大 φ 倍`);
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
          verts.push([0, a * .8 / phi, b * .8 * phi]);
          verts.push([a * .8 / phi, b * .8 * phi, 0]);
          verts.push([a * .8 * phi, 0, b * .8 / phi]);
        }
      } else { name = "正二十面体"; pq = "{3,5}";
        for (const a of [-1,1]) for (const b of [-1,1]) {
          verts.push(norm([0, a, b * phi])); verts.push(norm([a, b * phi, 0]));
          verts.push(norm([a * phi, 0, b]));
        }
      }
      const { V, E, F } = drawPolyhedron(S, H, verts, 200 + idx * 34, "plat" + idx);
      H.legend([["#7dd3fc", "面(半透明)"], ["#fbbf24", "棱上光点"], ["#fff7e0", "顶点"]]);
      H.caption(`${name} ${pq}:V=${V},E=${E},F=${F};V−E+F=${V - E + F}`,
        "柏拉图立体只有五种,因为每顶点满足 1/p+1/q>1/2;拖动旋转");
    },
    archimedean(S, H) {
      const idx = clamp(Math.round(S.p), 0, 2);
      let verts = [], name = "", faceType = "";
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
      if (idx === 0) { name = "截角立方体"; faceType = "3.8.8"; addPerms([1, 1, Math.SQRT2 - 1]); }
      else if (idx === 1) { name = "截角八面体"; faceType = "4.6.6"; addPerms([0, 1, 2]); }
      else { name = "立方八面体"; faceType = "3.4.3.4"; addPerms([1, 1, 0]); }
      verts = verts.map(v => { const l = Math.hypot(...v); return v.map(x => x / l * 1.3); });
      const { V, E, F } = drawPolyhedron(S, H, verts, 150 + idx * 60, "arch" + idx);
      H.legend([["#4ade80", "面(半透明)"], ["#fbbf24", "棱上光点"], ["#fff7e0", "顶点"]]);
      H.caption(`${name}(${faceType}):V=${V},E=${E},F=${F};V−E+F=${V - E + F}`,
        "阿基米德立体每个顶点处面型相同;欧拉公式对一切凸多面体成立");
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
        const bright = edge < .008 ? 1
          : edge < .02 ? .78
          : .3 + .42 * Math.exp(-bd * 30);
        return H.hsv(best * 137.5, edge < .02 ? .25 : .74, bright);
      }, "vor" + count);
      const g = c2();
      g.save(); g.strokeStyle = "rgba(219,226,255,.5)"; g.lineWidth = 1.6;
      g.beginPath(); g.roundRect(rect[0] + 2, rect[1] + 2, rect[2] - 4, rect[3] - 4, 14);
      g.stroke(); g.restore();
      const hot = Math.floor(fract(S.t * .06) * count);
      seeds.forEach((s, i) => {
        const px = rect[0] + s[0] * rect[2], py = rect[1] + s[1] * rect[3];
        if (i === hot) {
          H.halo(px, py, 46 + 10 * Math.sin(S.t * 3), "rgba(255,255,255,.95)", .5);
          g.save(); g.strokeStyle = "rgba(255,255,255,.85)"; g.lineWidth = 1.6;
          g.setLineDash([5, 5]); g.beginPath();
          g.arc(px, py, 26 + 5 * Math.sin(S.t * 3), 0, TAU); g.stroke(); g.restore();
        }
        H.dot2(px, py, i === hot ? 5 : 3.4, "#ffffff", i === hot);
      });
      H.legend([["#ffffff", "种子点"], ["#e6ecff", "等距边界"]]);
      H.caption(`${count} 个种子,平均胞腔面积 ≈ ${(1 / count).toFixed(3)}(单位正方形)`,
        "每个区域是离该种子最近的点集;边界是两两等距线——细胞、裂纹与领地划分");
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
        st.circums = st.tris.map(t => circum(pts[t[0]], pts[t[1]], pts[t[2]]));
        const es = new Set();
        for (const t of st.tris) for (let e = 0; e < 3; e++) {
          const a = t[e], b = t[(e + 1) % 3];
          es.add(Math.min(a, b) + "-" + Math.max(a, b));
        }
        st.edgeCount = es.size;
      });
      const size = Math.min(S.w - 110, (S.h - 110) * 1.25);
      const ox = (S.w - size) / 2, oy = 40, hh = size * .8;
      const map = p => [ox + p[0] * size, oy + p[1] * hh];
      const g = c2();
      const sweep = fract(S.t * .07);
      st.tris.forEach((t, i) => {
        const cenX = (st.pts[t[0]][0] + st.pts[t[1]][0] + st.pts[t[2]][0]) / 3;
        const lit = Math.abs(cenX - sweep) < .09;
        g.save(); g.beginPath();
        t.forEach((vi, k) => { const [px, py] = map(st.pts[vi]);
          k ? g.lineTo(px, py) : g.moveTo(px, py); });
        g.closePath();
        g.fillStyle = hsl(195 + (i * 47) % 130, 78, lit ? 56 : 38, lit ? .8 : .55);
        g.fill();
        g.strokeStyle = lit ? "rgba(255,247,224,.95)" : "rgba(230,236,255,.7)";
        g.lineWidth = lit ? 2 : 1.3; g.stroke();
        g.restore();
      });
      /* 轮流展示一个三角形的外接圆(空圆性质) */
      const hi = Math.floor(fract(S.t * .05) * st.tris.length);
      const cc = st.circums[hi];
      if (cc) {
        const [ccx, ccy] = map(cc[0]);
        g.save(); g.strokeStyle = "rgba(251,191,36,.95)"; g.lineWidth = 2.2;
        g.setLineDash([8, 6]);
        g.shadowColor = "rgba(251,191,36,.8)"; g.shadowBlur = 10;
        g.beginPath();
        g.ellipse(ccx, ccy, cc[1] * size, cc[1] * hh, 0, 0, TAU);
        g.stroke(); g.restore();
        H.dot2(ccx, ccy, 4, "#fbbf24");
        st.tris[hi].forEach(vi => {
          const [px, py] = map(st.pts[vi]);
          H.dot2(px, py, 5.5, "#fde68a");
        });
      }
      st.pts.forEach(p => { const [px, py] = map(p); H.dot2(px, py, 3.6, "#ffffff"); });
      H.legend([["#38bdf8", "德劳内三角形"], ["#fbbf24", "外接圆(内部无点)"]]);
      H.caption(`${count} 个点,${st.tris.length} 个三角形,${st.edgeCount} 条边`,
        "每个三角形的外接圆内部不含其他点(空圆性质);它是沃罗诺伊图的对偶");
    },
  });

  function norm3(v) { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }
  function cross3(a, b) {
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  }
})();

