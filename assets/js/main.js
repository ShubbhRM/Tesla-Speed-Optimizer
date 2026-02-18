/* ============================================================
   TESLA SPEED OPTIMIZER — Cockpit UI JavaScript
   ============================================================ */
'use strict';

const REDUCED = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ============================================================
   1. FLOATING PARTICLE NETWORK (energy nodes)
   ============================================================ */
(function initParticles() {
  const canvas = document.getElementById('particle-canvas');
  if (!canvas || REDUCED) return;
  const ctx = canvas.getContext('2d');

  function resize() { canvas.width = canvas.offsetWidth; canvas.height = canvas.offsetHeight; }
  resize();
  window.addEventListener('resize', resize);

  const count = 55;
  const particles = Array.from({ length: count }, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    r: Math.random() * 1.2 + 0.3,
    vx: (Math.random() - 0.5) * 0.35,
    vy: (Math.random() - 0.5) * 0.35,
    alpha: Math.random() * 0.4 + 0.1,
  }));

  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Connections
    for (let i = 0; i < count; i++) {
      for (let j = i + 1; j < count; j++) {
        const dx = particles[i].x - particles[j].x;
        const dy = particles[i].y - particles[j].y;
        const d = Math.sqrt(dx * dx + dy * dy);
        if (d < 100) {
          ctx.beginPath();
          ctx.strokeStyle = `rgba(227,25,55,${0.07 * (1 - d / 100)})`;
          ctx.lineWidth = 0.5;
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.stroke();
        }
      }
    }

    // Dots
    particles.forEach(p => {
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(227,25,55,${p.alpha})`;
      ctx.fill();
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > canvas.width)  p.vx *= -1;
      if (p.y < 0 || p.y > canvas.height) p.vy *= -1;
    });
  }

  setInterval(draw, 50);
  window.addEventListener('resize', () => {
    canvas.width = canvas.offsetWidth;
    canvas.height = canvas.offsetHeight;
  });
})();


/* ============================================================
   2. TYPEWRITER — minimal, fast, professional
   ============================================================ */
(function initTypewriter() {
  const titleEl = document.getElementById('typewriter-title');
  const subEl   = document.getElementById('typewriter-sub');
  if (!titleEl) return;

  const lines = ['Optimal EV Speed', 'via PySpark Telemetry'];
  const sub   = '441,771 rows · 20 test drives · 143 CAN-bus signals · 10 Hz · Argonne SMART 2.0';

  if (REDUCED) {
    lines.forEach((l, i) => {
      const s = document.createElement('span'); s.textContent = l;
      titleEl.appendChild(s);
      if (i < lines.length - 1) titleEl.appendChild(document.createElement('br'));
    });
    if (subEl) subEl.textContent = sub;
    return;
  }

  let li = 0, ci = 0;
  function typeTitle() {
    if (li >= lines.length) { setTimeout(() => typeSub(0), 250); return; }
    const line = lines[li];
    if (ci < line.length) {
      let spans = titleEl.querySelectorAll('span.tl');
      if (!spans[li]) {
        const s = document.createElement('span'); s.className = 'tl';
        if (li > 0) titleEl.appendChild(document.createElement('br'));
        titleEl.appendChild(s);
      }
      titleEl.querySelectorAll('span.tl')[li].textContent += line[ci++];
      setTimeout(typeTitle, 45 + Math.random() * 25);
    } else { li++; ci = 0; setTimeout(typeTitle, 100); }
  }
  function typeSub(i) {
    if (!subEl || i >= sub.length) return;
    subEl.textContent += sub[i];
    setTimeout(() => typeSub(i + 1), 18 + Math.random() * 12);
  }
  setTimeout(typeTitle, 600);
})();


/* ============================================================
   3. SPEEDOMETER — animate arc + counter to 70
   ============================================================ */
(function initSpeedometer() {
  const counter = document.getElementById('speed-counter');
  const arc     = document.getElementById('speed-arc');
  if (!counter) return;

  // Arc params: total dasharray = 283 (circumference fraction for 210° sweep)
  // 70 km/h on a 0–130 km/h scale = ~54% → dashoffset = 283 - (283 * 0.54) = ~130
  const TOTAL   = 283;
  const TARGET_SPEED = 70;
  const MAX_SPEED    = 130;
  const targetOffset = TOTAL - (TOTAL * (TARGET_SPEED / MAX_SPEED));

  if (REDUCED) {
    counter.textContent = TARGET_SPEED;
    if (arc) arc.style.strokeDashoffset = targetOffset;
    return;
  }

  let started = false;
  const observer = new IntersectionObserver(entries => {
    if (entries[0].isIntersecting && !started) {
      started = true;

      // Animate the arc
      if (arc) {
        setTimeout(() => {
          arc.style.transition = `stroke-dashoffset 2.2s cubic-bezier(0.4, 0, 0.2, 1)`;
          arc.style.strokeDashoffset = targetOffset;
        }, 400);
      }

      // Animate the number counter
      let val = 0;
      const step = () => {
        val = Math.min(val + 2, TARGET_SPEED);
        counter.textContent = val;
        if (val < TARGET_SPEED) setTimeout(step, 28);
      };
      setTimeout(step, 600);

      observer.disconnect();
    }
  }, { threshold: 0.4 });

  observer.observe(counter);
})();


/* ============================================================
   4. BAR CHART ANIMATIONS
   ============================================================ */
(function initBars() {
  const bars = document.querySelectorAll('.bar-fill, .mode-bar');
  if (!bars.length) return;

  if (REDUCED) {
    bars.forEach(b => {
      const tw = b.style.getPropertyValue('--target-width');
      if (tw) b.style.width = tw;
    });
    return;
  }

  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const bar = entry.target;
        const tw  = bar.style.getPropertyValue('--target-width');
        if (tw) setTimeout(() => { bar.style.width = tw; }, 120);
        observer.unobserve(bar);
      }
    });
  }, { threshold: 0.25 });

  bars.forEach(b => observer.observe(b));
})();


/* ============================================================
   5. SMOOTH SCROLL + SCROLL SPY
   ============================================================ */
(function initScrollBehavior() {
  document.querySelectorAll('a[href^="#"]').forEach(a => {
    a.addEventListener('click', function(e) {
      const id = this.getAttribute('href');
      if (id === '#') return;
      const target = document.querySelector(id);
      if (!target) return;
      e.preventDefault();
      target.scrollIntoView({ behavior: REDUCED ? 'auto' : 'smooth', block: 'start' });
      document.getElementById('nav-links')?.classList.remove('open');
    });
  });

  const sections = document.querySelectorAll('section[id]');
  const navLinks = document.querySelectorAll('.nav-links a[href^="#"]');
  if (!sections.length) return;

  const spy = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const id = entry.target.id;
        navLinks.forEach(l => l.classList.toggle('active', l.getAttribute('href') === '#' + id));
      }
    });
  }, { threshold: 0.3 });

  sections.forEach(s => spy.observe(s));
})();


/* ============================================================
   6. MOBILE NAV
   ============================================================ */
(function initMobileNav() {
  const toggle = document.querySelector('.nav-toggle');
  const links  = document.getElementById('nav-links');
  if (!toggle || !links) return;
  toggle.addEventListener('click', () => {
    const open = links.classList.toggle('open');
    toggle.setAttribute('aria-expanded', open.toString());
  });
})();


/* ============================================================
   7. CANVAS CHARTS — Bar, Donut, Cost Curve
   ============================================================ */
(function initCharts() {

  /* ── helpers ── */
  function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }

  function animateOnce(el, draw) {
    if (!el) return;
    const observer = new IntersectionObserver(entries => {
      if (entries[0].isIntersecting) {
        observer.disconnect();
        /* rAF ensures layout is settled before we read offsetWidth/Height */
        requestAnimationFrame(() => {
          const start = performance.now();
          const dur   = REDUCED ? 0 : 1500;
          function frame(now) {
            const p = Math.min((now - start) / dur, 1);
            draw(easeOutCubic(p));
            if (p < 1) requestAnimationFrame(frame);
          }
          requestAnimationFrame(frame);
        });
      }
    }, { threshold: 0.1 });
    observer.observe(el);
  }

  /* ── shared colours ── */
  const RED   = '#E31937';
  const RED2  = '#ff4d6a';
  const DIM   = '#5a5a62';
  const BLUE  = '#4a9eff';
  const WHITE = '#e8e8ec';
  const MUTED = '#a0a0a8';
  const BG    = '#161619';

  function dpr() { return window.devicePixelRatio || 1; }

  function setupCanvas(canvas) {
    const d = dpr();
    /* Use offsetWidth/Height — reliable even for position:absolute canvases */
    const w = canvas.offsetWidth  || canvas.parentElement.offsetWidth  || 400;
    const h = canvas.offsetHeight || canvas.parentElement.offsetHeight || 240;
    canvas.width  = w * d;
    canvas.height = h * d;
    const ctx = canvas.getContext('2d');
    ctx.scale(d, d);
    return { ctx, w, h };
  }

  /* ════════════════════════════════════════════
     CHART 1: Animated Bar Chart — Energy by Speed Bin
     ════════════════════════════════════════════ */
  const barCanvas = document.getElementById('chart-speed');
  if (barCanvas) {
    const bins = [
      { label: '< 40',  val: 356.0, optimal: false },
      { label: '40–60', val: 369.1, optimal: false },
      { label: '60–80', val: 202.2, optimal: true  },
      { label: '80–100',val: 295.5, optimal: false },
      { label: '> 100', val: 401.8, optimal: false },
    ];
    const maxVal = Math.max(...bins.map(b => b.val));

    animateOnce(barCanvas, function(p) {
      const { ctx, w, h } = setupCanvas(barCanvas);
      ctx.clearRect(0, 0, w, h);

      const padL = 62, padR = 18, padT = 22, padB = 48;
      const chartW = w - padL - padR;
      const chartH = h - padT - padB;
      const barCount = bins.length;
      const barW = (chartW / barCount) * 0.55;
      const gap  = chartW / barCount;

      /* Y-axis grid lines */
      const gridLines = 4;
      for (let i = 0; i <= gridLines; i++) {
        const y = padT + chartH - (chartH * i / gridLines);
        ctx.beginPath();
        ctx.strokeStyle = 'rgba(255,255,255,0.05)';
        ctx.lineWidth = 1;
        ctx.moveTo(padL, y); ctx.lineTo(padL + chartW, y);
        ctx.stroke();
        /* Y labels */
        const labelVal = Math.round((maxVal * i / gridLines) / 50) * 50;
        ctx.fillStyle = MUTED;
        ctx.font = '10px Arial, sans-serif';
        ctx.textAlign = 'right';
        ctx.fillText(labelVal, padL - 6, y + 4);
      }

      /* Bars */
      bins.forEach((bin, i) => {
        const x    = padL + gap * i + (gap - barW) / 2;
        const barH = chartH * (bin.val / maxVal) * p;
        const y    = padT + chartH - barH;

        if (bin.optimal) {
          /* Glowing red gradient for optimal bin */
          const grad = ctx.createLinearGradient(0, y, 0, y + barH);
          grad.addColorStop(0, RED2);
          grad.addColorStop(1, RED);
          ctx.fillStyle = grad;
          ctx.shadowColor = RED;
          ctx.shadowBlur  = 16;
        } else {
          ctx.fillStyle   = DIM;
          ctx.shadowBlur  = 0;
        }
        ctx.fillRect(x, y, barW, barH);
        ctx.shadowBlur = 0;

        /* Value label on top of bar */
        if (p > 0.6) {
          const labelAlpha = Math.min(1, (p - 0.6) / 0.4);
          ctx.fillStyle = bin.optimal
            ? `rgba(255,77,106,${labelAlpha})`
            : `rgba(160,160,168,${labelAlpha})`;
          ctx.font = `bold 11px Arial, sans-serif`;
          ctx.textAlign = 'center';
          ctx.fillText(Math.round(bin.val * p), x + barW / 2, y - 5);
        }

        /* X-axis labels */
        ctx.fillStyle = bin.optimal ? WHITE : MUTED;
        ctx.font = `${bin.optimal ? 'bold ' : ''}10px Arial, sans-serif`;
        ctx.textAlign = 'center';
        ctx.fillText(bin.label + ' km/h', x + barW / 2, padT + chartH + 16);
      });

      /* X axis line */
      ctx.beginPath();
      ctx.strokeStyle = 'rgba(255,255,255,0.08)';
      ctx.lineWidth = 1;
      ctx.moveTo(padL, padT + chartH);
      ctx.lineTo(padL + chartW, padT + chartH);
      ctx.stroke();

      /* "Optimal" badge */
      if (p > 0.8) {
        const optBin = bins.findIndex(b => b.optimal);
        const bx = padL + gap * optBin + gap / 2;
        const alpha = Math.min(1, (p - 0.8) / 0.2);
        ctx.fillStyle = `rgba(227,25,55,${alpha * 0.12})`;
        ctx.fillRect(padL + gap * optBin, padT, gap, chartH);
        ctx.fillStyle = `rgba(255,77,106,${alpha})`;
        ctx.font = 'bold 9px Arial, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('OPTIMAL', bx, padT + 10);
      }
    });
  }

  /* ════════════════════════════════════════════
     CHART 2: Donut Chart — Driving Mode Efficiency
     ════════════════════════════════════════════ */
  const donutCanvas = document.getElementById('chart-modes');
  if (donutCanvas) {
    const modes = [
      { label: 'Autopilot', val: 276.6, color: RED,  share: 0.42 },
      { label: 'ACC Only',  val: 389.2, color: BLUE, share: 0.35 },
      { label: 'Manual',    val: 421.5, color: DIM,  share: 0.23 },
    ];
    const total = modes.reduce((s, m) => s + m.share, 0);
    let cumulative = 0;

    animateOnce(donutCanvas, function(p) {
      const { ctx, w, h } = setupCanvas(donutCanvas);
      ctx.clearRect(0, 0, w, h);

      const cx = w / 2, cy = h / 2;
      const outerR = Math.min(cx, cy) - 10;
      const innerR = outerR * 0.62;
      const startAngle = -Math.PI / 2;

      cumulative = 0;
      modes.forEach((mode, i) => {
        const slice = (mode.share / total) * Math.PI * 2 * p;
        const start = startAngle + cumulative;
        const end   = start + slice;

        /* Arc segment */
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.arc(cx, cy, outerR, start, end);
        ctx.closePath();
        ctx.fillStyle = mode.color;
        if (i === 0) {
          ctx.shadowColor = RED;
          ctx.shadowBlur  = 20;
        }
        ctx.fill();
        ctx.shadowBlur = 0;

        /* Separator gap */
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.arc(cx, cy, outerR + 1, end - 0.002, end + 0.002);
        ctx.strokeStyle = '#0d0d0f';
        ctx.lineWidth = 3;
        ctx.stroke();

        cumulative += slice;
      });

      /* Inner circle cutout */
      ctx.beginPath();
      ctx.arc(cx, cy, innerR, 0, Math.PI * 2);
      ctx.fillStyle = BG;
      ctx.fill();

      /* Subtle inner ring */
      ctx.beginPath();
      ctx.arc(cx, cy, innerR, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(227,25,55,0.15)';
      ctx.lineWidth = 1.5;
      ctx.stroke();

      /* Wh/km labels on segments (show after 80% progress) */
      if (p > 0.8) {
        const labelAlpha = Math.min(1, (p - 0.8) / 0.2);
        cumulative = 0;
        modes.forEach(mode => {
          const slice = (mode.share / total) * Math.PI * 2 * p;
          const mid   = startAngle + cumulative + slice / 2;
          const labelR = (outerR + innerR) / 2;
          const lx = cx + Math.cos(mid) * labelR;
          const ly = cy + Math.sin(mid) * labelR;
          ctx.fillStyle = `rgba(255,255,255,${labelAlpha * 0.9})`;
          ctx.font = 'bold 10px Arial, sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(mode.val, lx, ly);
          cumulative += slice;
        });
        ctx.textBaseline = 'alphabetic';
      }
    });
  }

  /* ════════════════════════════════════════════
     CHART 3: Cost Curve — Multi-line with optimal marker
     ════════════════════════════════════════════ */
  const costCanvas = document.getElementById('chart-cost');
  if (costCanvas) {
    const speeds = [40, 50, 60, 70, 80, 90, 100, 110, 120];
    /* Normalised cost data (energy_cost, time_cost, combined) */
    const data = {
      energy:   [0.356, 0.361, 0.369, 0.202, 0.296, 0.338, 0.379, 0.415, 0.448],
      time:     [0.250, 0.200, 0.167, 0.143, 0.125, 0.111, 0.100, 0.091, 0.083],
      combined: [0.303, 0.280, 0.268, 0.173, 0.210, 0.225, 0.240, 0.253, 0.266],
    };
    const OPTIMAL_IDX = 3; /* 70 km/h */

    function drawCostCurve(p) {
      const { ctx, w, h } = setupCanvas(costCanvas);
      ctx.clearRect(0, 0, w, h);

      const padL = 56, padR = 20, padT = 24, padB = 50;
      const chartW = w - padL - padR;
      const chartH = h - padT - padB;
      const n    = speeds.length;
      const maxY = 0.55;

      /* Grid */
      const yTicks = [0, 0.1, 0.2, 0.3, 0.4, 0.5];
      yTicks.forEach(tick => {
        const y = padT + chartH - (tick / maxY) * chartH;
        ctx.beginPath();
        ctx.strokeStyle = 'rgba(255,255,255,0.05)';
        ctx.lineWidth = 1;
        ctx.moveTo(padL, y); ctx.lineTo(padL + chartW, y);
        ctx.stroke();
        ctx.fillStyle = MUTED;
        ctx.font = '10px Arial, sans-serif';
        ctx.textAlign = 'right';
        ctx.fillText(tick.toFixed(1), padL - 6, y + 4);
      });

      /* X axis ticks & labels */
      speeds.forEach((spd, i) => {
        const x = padL + (i / (n - 1)) * chartW;
        ctx.beginPath();
        ctx.strokeStyle = 'rgba(255,255,255,0.08)';
        ctx.lineWidth = 1;
        ctx.moveTo(x, padT + chartH); ctx.lineTo(x, padT + chartH + 5);
        ctx.stroke();
        ctx.fillStyle = spd === 70 ? WHITE : MUTED;
        ctx.font = `${spd === 70 ? 'bold ' : ''}10px Arial, sans-serif`;
        ctx.textAlign = 'center';
        ctx.fillText(spd, x, padT + chartH + 18);
      });
      /* X axis label */
      ctx.fillStyle = MUTED;
      ctx.font = '9px Arial, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('Speed (km/h)', padL + chartW / 2, padT + chartH + 34);

      /* Helper: draw animated line */
      function drawLine(arr, color, lineW, dashed) {
        const pts = Math.floor((n - 1) * p) + 1;
        ctx.beginPath();
        ctx.strokeStyle = color;
        ctx.lineWidth   = lineW;
        ctx.lineJoin    = 'round';
        if (dashed) ctx.setLineDash([5, 4]);
        else        ctx.setLineDash([]);

        for (let i = 0; i < Math.min(pts + 1, n); i++) {
          const x = padL + (i / (n - 1)) * chartW;
          const frac = Math.min(1, (p * (n - 1) - i + 1));
          const yVal = i < pts
            ? arr[i]
            : arr[i - 1] + (arr[i] - arr[i - 1]) * Math.max(0, frac);
          const y = padT + chartH - (yVal / maxY) * chartH;
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
        ctx.setLineDash([]);
      }

      /* Area fill under combined line */
      if (p > 0.2) {
        const alpha = Math.min(0.08, 0.08 * (p - 0.2) / 0.8);
        ctx.save();
        ctx.beginPath();
        speeds.forEach((spd, i) => {
          const x = padL + (i / (n - 1)) * chartW;
          const y = padT + chartH - (data.combined[i] / maxY) * chartH;
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        });
        ctx.lineTo(padL + chartW, padT + chartH);
        ctx.lineTo(padL, padT + chartH);
        ctx.closePath();
        ctx.fillStyle = `rgba(227,25,55,${alpha * p})`;
        ctx.fill();
        ctx.restore();
      }

      /* Draw the three lines */
      drawLine(data.energy,   RED,   2,   false);
      drawLine(data.time,     BLUE,  2,   false);
      drawLine(data.combined, WHITE, 2.5, false);

      /* Optimal point marker */
      if (p > 0.5) {
        const markerAlpha = Math.min(1, (p - 0.5) / 0.5);
        const ox = padL + (OPTIMAL_IDX / (n - 1)) * chartW;
        const oy = padT + chartH - (data.combined[OPTIMAL_IDX] / maxY) * chartH;

        /* Vertical dashed line */
        ctx.beginPath();
        ctx.setLineDash([4, 3]);
        ctx.strokeStyle = `rgba(227,25,55,${markerAlpha * 0.5})`;
        ctx.lineWidth = 1;
        ctx.moveTo(ox, padT); ctx.lineTo(ox, padT + chartH);
        ctx.stroke();
        ctx.setLineDash([]);

        /* Glowing dot */
        ctx.beginPath();
        ctx.arc(ox, oy, 6, 0, Math.PI * 2);
        ctx.fillStyle = RED;
        ctx.shadowColor = RED2;
        ctx.shadowBlur = 20 * markerAlpha;
        ctx.fill();
        ctx.shadowBlur = 0;

        /* Outer ring */
        ctx.beginPath();
        ctx.arc(ox, oy, 9, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(227,25,55,${markerAlpha * 0.6})`;
        ctx.lineWidth = 1.5;
        ctx.stroke();

        /* Label */
        ctx.fillStyle = `rgba(255,107,107,${markerAlpha})`;
        ctx.font = 'bold 11px Arial, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('70 km/h  OPTIMAL', ox, oy - 18);
        ctx.fillStyle = `rgba(160,160,168,${markerAlpha * 0.8})`;
        ctx.font = '10px Arial, sans-serif';
        ctx.fillText('0.173', ox, oy - 6);
      }
    }

    animateOnce(costCanvas, drawCostCurve);
  }

})();


/* ============================================================
   8. HERO ENTRANCE STAGGER
   ============================================================ */
(function initEntrance() {
  if (REDUCED) return;
  const els = ['.hero-eyebrow', '.hero-title', '.hero-subtitle',
               '.speedometer-wrap', '.hud-row', '.hero-cta'];
  els.forEach((sel, i) => {
    const el = document.querySelector(sel);
    if (!el) return;
    el.style.opacity = '0';
    el.style.transform = 'translateY(18px)';
    el.style.transition = `opacity .65s ease ${i * 0.11}s, transform .65s ease ${i * 0.11}s`;
    requestAnimationFrame(() => setTimeout(() => {
      el.style.opacity = '1';
      el.style.transform = 'translateY(0)';
    }, 60));
  });
})();
