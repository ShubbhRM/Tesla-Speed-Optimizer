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
   7. HERO ENTRANCE STAGGER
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
