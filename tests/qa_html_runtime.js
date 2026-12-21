const fs = require('fs');
const vm = require('vm');
const path = require('path');
const dir = process.argv[2];

function makeCtx() {
  const target = {};
  return new Proxy(target, {
    get(t, prop) {
      if (prop === 'createRadialGradient' || prop === 'createLinearGradient')
        return () => ({ addColorStop() {} });
      if (prop === 'createImageData')
        return (w, h) => ({ data: new Uint8ClampedArray(w * h * 4), width: w, height: h });
      if (prop === 'measureText') return () => ({ width: 10 });
      if (prop in t) return t[prop];
      return () => {};
    },
    set(t, prop, v) { t[prop] = v; return true; },
  });
}
function makeEl() {
  return {
    style: {}, dataset: {}, textContent: '', value: '0', width: 300, height: 200,
    classList: { toggle() {}, add() {}, remove() {} },
    addEventListener() {}, setPointerCapture() {},
    getBoundingClientRect: () => ({ width: 1100, height: 640 }),
    getContext: () => makeCtx(),
    requestFullscreen() {},
  };
}
function runPage(file, paramOverride) {
  const htmlText = fs.readFileSync(file, 'utf8');
  const scripts = [...htmlText.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
  if (scripts.length !== 3) throw new Error('script count ' + scripts.length);
  const elements = {};
  let raf = null;
  const sceneErrors = [];
  const sandbox = {
    console: { ...console, error: (...a) => sceneErrors.push(a.map(String).join(' ')) },
    Math, JSON, performance: { now: () => 0 },
    devicePixelRatio: 1,
    addEventListener() {},
    requestAnimationFrame: cb => { raf = cb; },
    document: {
      getElementById: id => elements[id] || (elements[id] = makeEl()),
      querySelector: () => makeEl(),
      createElement: () => makeEl(),
      addEventListener() {},
      fullscreenElement: null,
    },
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(scripts[0], sandbox, { filename: file + '#config' });
  if (paramOverride !== null) sandbox.EP_CONFIG.param.def = paramOverride;
  vm.runInContext(scripts[1], sandbox, { filename: file + '#scenes' });
  vm.runInContext(scripts[2], sandbox, { filename: file + '#engine' });
  let maxMs = 0;
  for (let i = 0; i < 16; i++) {
    const cb = raf; raf = null;
    if (!cb) throw new Error('no raf callback at frame ' + i);
    const t0 = Date.now();
    cb(i * 120);
    maxMs = Math.max(maxMs, Date.now() - t0);
  }
  if (sceneErrors.length) throw new Error('scene error: ' + sceneErrors[0]);
  return maxMs;
}
let failures = 0;
const slow = [];
const only = process.argv[3] ? process.argv[3].split(',').map(Number) : null;
for (let n = 1; n <= 100; n++) { if (only && !only.includes(n)) continue;
  const id = 'EP' + String(n).padStart(3, '0');
  const file = path.join(dir, id + '.html');
  const text = fs.readFileSync(file, 'utf8');
  const cfg = JSON.parse(text.match(/window\.EP_CONFIG = (\{.*?\});/s)[1]);
  for (const [label, val] of [['def', null], ['min', cfg.param.min], ['max', cfg.param.max]]) {
    try {
      const ms = runPage(file, val);
      if (ms > 120) slow.push(`${id} ${label} ${ms}ms`);
    } catch (e) {
      failures++;
      console.log(`FAIL ${id} param=${label}: ${e.message}`);
    }
  }
}
console.log(failures ? `FAILURES=${failures}` : 'ALL 100 EPISODES OK (def/min/max, 16 frames each)');
if (slow.length) console.log('SLOW(>120ms/frame in stub): ' + slow.join(', '));
process.exit(failures ? 1 : 0);
