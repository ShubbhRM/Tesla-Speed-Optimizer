/* ============================================================
   TESLA-SPEED-OPTIMIZER — Portfolio JS
   Vanilla JS, no frameworks
   ============================================================ */
'use strict';

const REDUCED = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ============================================================
   1. PARTICLE CANVAS — floating EV charge particles
   ============================================================ */
(function initParticles() {
  const canvas = document.getElementById('particle-canvas');
  if (!canvas || REDUCED) return;
  const ctx = canvas.getContext('2d');

  function resize() { canvas.width = canvas.offsetWidth; canvas.height = canvas.offsetHeight; }
  resize();
  window.addEventListener('resize', resize);

  const particles = Array.from({ length: 60 }, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    r: Math.random() * 1.5 + 0.3,
    vx: (Math.random() - 0.5) * 0.4,
    vy: (Math.random() - 0.5) * 0.4,
    alpha: Math.random() * 0.6 + 0.2,
  }));

  function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    particles.forEach(p => {
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(0,212,170,${p.alpha})`;
      ctx.fill();
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > canvas.width)  p.vx *= -1;
      if (p.y < 0 || p.y > canvas.height) p.vy *= -1;
    });

    // Draw faint connecting lines between close particles
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const dx = particles[i].x - particles[j].x;
        const dy = particles[i].y - particles[j].y;
        const dist = Math.sqrt(dx*dx + dy*dy);
        if (dist < 80) {
          ctx.beginPath();
          ctx.strokeStyle = `rgba(0,212,170,${0.08 * (1 - dist/80)})`;
          ctx.lineWidth = 0.5;
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.stroke();
        }
      }
    }
  }

  setInterval(draw, 50);
  window.addEventListener('resize', () => {
    canvas.width = canvas.offsetWidth; canvas.height = canvas.offsetHeight;
  });
})();


/* ============================================================
   2. TYPEWRITER — Hero title + subtitle
   ============================================================ */
(function initTypewriter() {
  const titleEl = document.getElementById('typewriter-title');
  const subEl   = document.getElementById('typewriter-sub');
  if (!titleEl) return;

  const lines = ['Optimal EV Speed', 'via PySpark Telemetry'];
  const sub   = '441K rows · 20 test drives · 143 CAN-bus signals · 10 Hz — Argonne SMART2.0';

  if (REDUCED) {
    lines.forEach((l, i) => {
      const s = document.createElement('span');
      s.textContent = l; titleEl.appendChild(s);
      if (i < lines.length - 1) titleEl.appendChild(document.createElement('br'));
    });
    if (subEl) subEl.textContent = sub;
    return;
  }

  let li = 0, ci = 0;

  function typeTitle() {
    if (li >= lines.length) { setTimeout(() => typeSub(0), 300); return; }
    const line = lines[li];
    if (ci < line.length) {
      let spans = titleEl.querySelectorAll('span.tl');
      if (!spans[li]) {
        const s = document.createElement('span'); s.className = 'tl';
        if (li > 0) titleEl.appendChild(document.createElement('br'));
        titleEl.appendChild(s);
      }
      titleEl.querySelectorAll('span.tl')[li].textContent += line[ci++];
      setTimeout(typeTitle, 50 + Math.random() * 30);
    } else { li++; ci = 0; setTimeout(typeTitle, 100); }
  }

  function typeSub(i) {
    if (!subEl || i >= sub.length) return;
    subEl.textContent += sub[i];
    setTimeout(() => typeSub(i + 1), 22 + Math.random() * 16);
  }

  setTimeout(typeTitle, 700);
})();


/* ============================================================
   3. SPEED COUNTER — animate 0 → 70 km/h
   ============================================================ */
(function initSpeedCounter() {
  const el = document.getElementById('speed-counter');
  if (!el || REDUCED) { if (el) el.textContent = '70'; return; }

  let started = false;
  const observer = new IntersectionObserver(entries => {
    if (entries[0].isIntersecting && !started) {
      started = true;
      let val = 0;
      const target = 70;
      const step = () => {
        val = Math.min(val + 2, target);
        el.textContent = val;
        if (val < target) setTimeout(step, 30);
      };
      setTimeout(step, 800);
      observer.disconnect();
    }
  }, { threshold: 0.5 });

  observer.observe(el);
})();


/* ============================================================
   4. BAR CHART ANIMATIONS — IntersectionObserver
   ============================================================ */
(function initBars() {
  const bars = document.querySelectorAll('.bar-fill, .mode-bar');
  if (!bars.length) return;

  if (REDUCED) {
    bars.forEach(b => { b.style.width = b.style.getPropertyValue('--target-width') || '70%'; });
    return;
  }

  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const bar = entry.target;
        const target = bar.style.getPropertyValue('--target-width') || '70%';
        setTimeout(() => { bar.style.width = target; }, 100);
        observer.unobserve(bar);
      }
    });
  }, { threshold: 0.3 });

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
  }, { threshold: 0.35 });

  sections.forEach(s => spy.observe(s));
})();


/* ============================================================
   6. MOBILE NAV TOGGLE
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
  ['.hero-eyebrow', '.hero-title', '.hero-subtitle', '.optimal-callout', '.hero-cta']
    .forEach((sel, i) => {
      const el = document.querySelector(sel);
      if (!el) return;
      el.style.cssText += `opacity:0;transform:translateY(16px);transition:opacity .6s ease ${i*.13}s,transform .6s ease ${i*.13}s`;
      requestAnimationFrame(() => setTimeout(() => {
        el.style.opacity = '1'; el.style.transform = 'translateY(0)';
      }, 80));
    });
})();
