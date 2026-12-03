/* 季节飘落装饰：冬雪花 / 春落樱 / 夏萤火虫 / 秋落叶
   用法：<script src="fall.js"></script>，可选网址参数：
   ?season=winter|spring|summer|autumn 固定某个季节（默认按月份自动）
   ?density=1   数量倍数（0.5 稀一点，2 密一点）
   ?speed=1     速度倍数
   ?decor=0     关掉装饰                                                   */
(function () {
  const q = new URLSearchParams(location.search);
  if (q.get('decor') === '0') return;
  const m = new Date().getMonth() + 1;
  const season = q.get('season') ||
    (m === 12 || m <= 2 ? 'winter' : m <= 5 ? 'spring' : m <= 8 ? 'summer' : 'autumn');
  const density = Math.max(0, parseFloat(q.get('density') || '1'));
  const speed = Math.max(0.1, parseFloat(q.get('speed') || '1'));
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  const cv = document.createElement('canvas');
  cv.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:10';
  document.body.appendChild(cv);
  const ctx = cv.getContext('2d');
  let W = 0, H = 0, dpr = 1, parts = [];

  const rnd = (a, b) => a + Math.random() * (b - a);
  const pick = a => a[Math.floor(Math.random() * a.length)];
  // 颜色在白底和深色模式下都看得见
  const PAL = {
    winter: ['#8fb4dc', '#a3c2e6', '#7fa8d6', '#b3cdeb'],
    spring: ['#f7b8c8', '#f4a6bb', '#fbc9d5', '#f19bb2'],
    summer: ['#e9e36a', '#d8f07a', '#f5d96b'],
    autumn: ['#e07b39', '#d9572b', '#e8a33d', '#b5562a', '#c9842f'],
  };

  function make(initial) {
    const p = { x: rnd(0, W), y: initial ? rnd(0, H) : rnd(-40, -10), c: pick(PAL[season]),
      rot: rnd(0, 6.28), vr: rnd(-0.03, 0.03), ph: rnd(0, 6.28) };
    if (season === 'winter') { p.r = rnd(2.5, 6.5); p.vy = rnd(0.35, 0.9); p.vx = rnd(-0.2, 0.2); p.flake = p.r > 4; }
    if (season === 'spring') { p.r = rnd(4, 7); p.vy = rnd(0.5, 1.1); p.vx = rnd(0.2, 0.7); }
    if (season === 'autumn') { p.r = rnd(6, 10); p.vy = rnd(0.6, 1.2); p.vx = rnd(-0.3, 0.4); p.vr = rnd(-0.05, 0.05); }
    if (season === 'summer') { p.x = rnd(0, W); p.y = rnd(0, H); p.r = rnd(1.8, 3); p.vx = rnd(-0.3, 0.3); p.vy = rnd(-0.3, 0.3); }
    return p;
  }

  function resize() {
    dpr = Math.min(2, devicePixelRatio || 1);
    W = innerWidth; H = innerHeight;
    cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    // 数量按面积算，细条也不会太挤
    const base = { winter: 1 / 9000, spring: 1 / 14000, summer: 1 / 16000, autumn: 1 / 16000 }[season];
    // 细条（很矮）时按宽度保底，避免太稀
    const perW = { winter: 1 / 30, spring: 1 / 45, summer: 1 / 60, autumn: 1 / 60 }[season];
    const n = Math.round(Math.min(120, Math.max(6, W * H * base, W * perW)) * density * (reduce ? 0.4 : 1));
    while (parts.length < n) parts.push(make(true));
    parts.length = n;
  }

  function drawFlake(p) {
    ctx.strokeStyle = p.c; ctx.lineWidth = 1.2; ctx.lineCap = 'round';
    for (let i = 0; i < 6; i++) {
      ctx.rotate(Math.PI / 3);
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, p.r);
      ctx.moveTo(0, p.r * .55); ctx.lineTo(p.r * .25, p.r * .8);
      ctx.moveTo(0, p.r * .55); ctx.lineTo(-p.r * .25, p.r * .8); ctx.stroke();
    }
  }
  function drawPetal(p) {
    ctx.fillStyle = p.c; ctx.beginPath();
    ctx.moveTo(0, -p.r);
    ctx.bezierCurveTo(p.r * .9, -p.r * .6, p.r * .7, p.r * .7, 0, p.r);
    ctx.bezierCurveTo(-p.r * .7, p.r * .7, -p.r * .9, -p.r * .6, -p.r * .15, -p.r * .85);
    ctx.lineTo(0, -p.r * .6); ctx.closePath(); ctx.fill();
  }
  function drawLeaf(p) {
    const r = p.r; ctx.fillStyle = p.c; ctx.beginPath();
    for (let i = 0; i < 5; i++) {            // 枫叶形：五个尖
      const a = -Math.PI / 2 + i * 2 * Math.PI / 5, b = a + Math.PI / 5;
      ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r);
      ctx.lineTo(Math.cos(b) * r * .45, Math.sin(b) * r * .45);
    }
    ctx.closePath(); ctx.fill();
    ctx.strokeStyle = p.c; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(0, r * .3); ctx.lineTo(0, r * 1.1); ctx.stroke();
  }

  // 变爱心：window.fallHearts(毫秒) 让飘着的东西一个个变成爱心，过一会儿再变回来
  const HEARTC = ['#f06292', '#ec407a', '#f48fb1', '#e57399', '#ff8fab'];
  let hT0 = -1e9, hEnd = -1e9;
  window.fallHearts = function (ms) {
    const now = performance.now();
    if (now > hEnd) hT0 = now;
    hEnd = Math.max(hEnd, now + (ms || 6000));
  };
  function heartAmt(p, now) {
    const d = (p.ph / 6.28) * 900;                          // 每个错开一点，像涟漪一样变
    const a = (now - hT0 - d) / 500, b = (hEnd - now - d * .6) / 700;
    return Math.max(0, Math.min(1, a, b));
  }
  function drawHeart(r, c) {
    ctx.fillStyle = c; ctx.beginPath();
    ctx.moveTo(0, r * .35);
    ctx.bezierCurveTo(-r * 1.1, -r * .35, -r * .45, -r * 1.05, 0, -r * .45);
    ctx.bezierCurveTo(r * .45, -r * 1.05, r * 1.1, -r * .35, 0, r * .35);
    ctx.lineTo(0, r * .35); ctx.closePath(); ctx.fill();
  }
  let t = 0, last = performance.now();
  function frame(now) {
    const k = Math.min(3, (now - last) / 16.7) * speed; last = now; t += 0.016 * k;
    ctx.clearRect(0, 0, W, H);
    for (const p of parts) {
      if (season === 'summer') {
        p.vx += rnd(-0.03, 0.03); p.vy += rnd(-0.03, 0.03);
        p.vx = Math.max(-0.5, Math.min(0.5, p.vx)); p.vy = Math.max(-0.4, Math.min(0.4, p.vy));
        p.x = (p.x + p.vx * k + W) % W; p.y = (p.y + p.vy * k + H) % H;
        const glow = 0.25 + 0.75 * Math.max(0, Math.sin(t * 1.6 + p.ph));
        const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 5);
        g.addColorStop(0, p.c); g.addColorStop(1, 'rgba(240,220,90,0)');
        const hv = heartAmt(p, now);
        ctx.globalAlpha = glow * (1 - hv); ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r * 5, 0, 6.28); ctx.fill();
        ctx.fillStyle = '#fff6b0'; ctx.beginPath(); ctx.arc(p.x, p.y, p.r * .7, 0, 6.28); ctx.fill();
        if (hv > 0) { ctx.save(); ctx.translate(p.x, p.y); ctx.globalAlpha = hv * .9;
          drawHeart(p.r * 3 * (.5 + .5 * hv), p.hc || (p.hc = pick(HEARTC))); ctx.restore(); }
        continue;
      }
      p.y += p.vy * k;
      p.x += (p.vx + Math.sin(t + p.ph) * 0.4) * k;
      p.rot += p.vr * k;
      if (p.y > H + 20 || p.x < -30 || p.x > W + 30) Object.assign(p, make(false));
      ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rot);
      const base = season === 'winter' ? 0.9 : 0.85, hv = heartAmt(p, now);
      if (hv > 0) {                                           // 爱心（摆正一点，轻轻摇）
        ctx.save(); ctx.rotate(-p.rot + Math.sin(t * 2 + p.ph) * .35);
        ctx.globalAlpha = base * hv;
        drawHeart(Math.max(7, p.r * 1.8) * (.4 + .6 * hv), p.hc || (p.hc = pick(HEARTC)));
        ctx.restore();
        ctx.scale(1 - hv, 1 - hv);
      }
      ctx.globalAlpha = base * (1 - hv);
      if (hv >= 1) { /* 完全变成爱心时不画原来的 */ }
      else if (season === 'winter') {
        if (p.flake) drawFlake(p);
        else { ctx.fillStyle = p.c; ctx.beginPath(); ctx.arc(0, 0, p.r * .6, 0, 6.28); ctx.fill(); }
      } else if (season === 'spring') {
        ctx.scale(1, 0.6 + 0.4 * Math.abs(Math.sin(t * 2 + p.ph)));   // 翻转感
        drawPetal(p);
      } else {
        ctx.scale(0.5 + 0.5 * Math.abs(Math.sin(t * 1.5 + p.ph)), 1);
        drawLeaf(p);
      }
      ctx.restore();
    }
    ctx.globalAlpha = 1;
    requestAnimationFrame(frame);
  }
  addEventListener('resize', resize);
  resize();
  requestAnimationFrame(frame);
})();
