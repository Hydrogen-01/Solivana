/* ============================================================
   Solivana — Unified Floating Pill Navigation Shell
   Replaces legacy solid navbars/headers on every inner page
   with the same minimal frosted-glass aesthetic as the hero.
   ============================================================ */
(function () {
  if (window.__solivanaShellLoaded) return;
  window.__solivanaShellLoaded = true;

  const path = window.location.pathname.toLowerCase();
  if (path === '/' || path === '/index.html' || path.includes('login') || path.includes('admin')) {
    return;
  }

  // Inject Google Font Inter once
  if (!document.querySelector('link[href*="fonts.googleapis.com/css2?family=Inter"]')) {
    const font = document.createElement('link');
    font.rel = 'stylesheet';
    font.href = 'https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap';
    document.head.appendChild(font);
  }

  const style = document.createElement('style');
  style.textContent = `
    body.solivana-inner {
      font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif !important;
      padding-top: 0 !important;
      margin: 0 !important;
      min-height: 100vh !important;
      background:
        radial-gradient(110% 80% at 15% 8%, #CFE0DD 0%, transparent 55%),
        radial-gradient(95% 75% at 88% 12%, #DCE6E1 0%, transparent 55%),
        radial-gradient(90% 80% at 82% 88%, #EFE0D8 0%, transparent 60%),
        linear-gradient(165deg, #F2F7F4 0%, #E7F0EC 50%, #F7F9F7 100%) !important;
      color: #2F3E42 !important;
    }

    .sv-shell-nav {
      position: sticky;
      top: 0;
      z-index: 900;
      padding: 16px clamp(18px, 4vw, 48px);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      background: rgba(242, 247, 244, 0.55);
      backdrop-filter: blur(16px);
      -webkit-backdrop-filter: blur(16px);
      border-bottom: 1px solid rgba(79, 99, 103, 0.08);
    }

    .sv-brand {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      text-decoration: none;
      color: #3B4D51;
      font-size: 1.15rem;
      font-weight: 600;
      letter-spacing: -0.02em;
      flex-shrink: 0;
    }
    .sv-brand img {
      width: 34px;
      height: 34px;
      border-radius: 50%;
      background: #ffffff;
      object-fit: cover;
      box-shadow: 0 3px 12px rgba(79, 99, 103, 0.14);
    }

    .sv-pill-bar {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 5px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.58);
      border: 1px solid rgba(79, 99, 103, 0.12);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      overflow-x: auto;
      max-width: 100%;
    }
    .sv-pill-bar a {
      color: #4F6367;
      text-decoration: none;
      font-size: 0.81rem;
      font-weight: 500;
      padding: 7px 12px;
      border-radius: 999px;
      white-space: nowrap;
      transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), background 0.2s ease, color 0.2s ease, box-shadow 0.2s ease;
    }
    .sv-pill-bar a:hover {
      background: rgba(122, 158, 159, 0.20);
      color: #2F3E42;
      transform: translateY(-1px);
    }
    .sv-pill-bar a.active {
      background: #4F6367;
      color: #F7F9F7;
      box-shadow: 0 4px 12px rgba(79, 99, 103, 0.26);
    }

    .sv-actions {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
    }
    .sv-btn-white {
      background: #FFFFFF;
      color: #3B4D51;
      text-decoration: none;
      font-size: 0.82rem;
      font-weight: 600;
      padding: 8px 16px;
      border-radius: 999px;
      border: 1px solid rgba(79, 99, 103, 0.12);
      box-shadow: 0 3px 12px rgba(79, 99, 103, 0.08);
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: transform 0.16s ease, box-shadow 0.16s ease;
    }
    .sv-btn-white:hover {
      transform: translateY(-1px);
      box-shadow: 0 6px 16px rgba(79, 99, 103, 0.14);
    }
    .sv-btn-back {
      background: rgba(79, 99, 103, 0.10);
      color: #3B4D51;
    }

    /* Calm unified styling for inner page cards & typography */
    body.solivana-inner h1,
    body.solivana-inner h2,
    body.solivana-inner h3 {
      color: #3B4D51 !important;
      letter-spacing: -0.02em;
    }
    body.solivana-inner .doctor-card,
    body.solivana-inner .resource-card,
    body.solivana-inner .contact-card,
    body.solivana-inner .about-card,
    body.solivana-inner .sound-card,
    body.solivana-inner .podcast-card,
    body.solivana-inner .book-card,
    body.solivana-inner .blog-card,
    body.solivana-inner .sleep-card,
    body.solivana-inner .meditation-card,
    body.solivana-inner .asmr-card,
    body.solivana-inner .journal-container {
      background: rgba(255, 255, 255, 0.86) !important;
      border: 1px solid rgba(79, 99, 103, 0.12) !important;
      border-radius: 22px !important;
      box-shadow: 0 12px 30px rgba(79, 99, 103, 0.08) !important;
      backdrop-filter: blur(8px);
    }
    body.solivana-inner .book-btn,
    body.solivana-inner button.submit-btn,
    body.solivana-inner .btn-primary {
      background: #4F6367 !important;
      color: #FFFFFF !important;
      border-radius: 999px !important;
      border: none !important;
    }
    body.solivana-inner .book-btn:hover,
    body.solivana-inner button.submit-btn:hover,
    body.solivana-inner .btn-primary:hover {
      background: #E07A5F !important;
    }

    .sv-burger {
      display: none;
      width: 38px;
      height: 38px;
      border-radius: 999px;
      border: 1px solid rgba(79, 99, 103, 0.16);
      background: rgba(255, 255, 255, 0.85);
      color: #3B4D51;
      align-items: center;
      justify-content: center;
      font-size: 1rem;
      cursor: pointer;
      flex-shrink: 0;
    }
    .sv-mobile-drawer {
      display: none;
      position: sticky;
      top: 67px;
      z-index: 890;
      padding: 12px 18px 16px;
      background: rgba(242, 247, 244, 0.96);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border-bottom: 1px solid rgba(79, 99, 103, 0.12);
      box-shadow: 0 14px 32px rgba(79, 99, 103, 0.12);
      flex-direction: column;
      gap: 6px;
    }
    .sv-mobile-drawer.open { display: flex; }
    .sv-mobile-links {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 6px;
    }
    .sv-mobile-links a {
      padding: 9px 12px;
      border-radius: 12px;
      text-decoration: none;
      color: #3B4D51;
      font-size: 0.85rem;
      font-weight: 500;
      background: rgba(255, 255, 255, 0.72);
      border: 1px solid rgba(79, 99, 103, 0.10);
    }
    .sv-mobile-links a.active {
      background: #4F6367;
      color: #F7F9F7;
      border-color: #4F6367;
    }
    .sv-mobile-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      padding-top: 8px;
      border-top: 1px solid rgba(79, 99, 103, 0.10);
    }

    @media (max-width: 960px) {
      .sv-pill-bar { display: none; }
      .sv-burger { display: inline-flex; }
    }
    @media (max-width: 640px) {
      .sv-shell-nav { padding: 12px 16px; }
      .sv-actions { display: none; }
      .sv-mobile-drawer { top: 61px; }
    }
  `;
  document.head.appendChild(style);

  function buildUnifiedNav() {
    document.body.classList.add('solivana-inner');

    // High-to-low priority order based on student mental-health needs
    const links = [
      { href: '/index.html', label: 'Home', match: ['/', '/index.html'] },
      { href: '/doctors.html', label: 'Doctors', match: ['/doctors', '/doctors.html', '/counselling', '/counselling.html'] },
      { href: '/resources.html', label: 'Resources', match: ['/resources', '/resources.html'] },
      { href: '/meditation.html', label: 'Meditation', match: ['/meditation', '/meditation.html'] },
      { href: '/sleep.html', label: 'Sleep', match: ['/sleep', '/sleep.html'] },
      { href: '/asmr.html', label: 'ASMR', match: ['/asmr', '/asmr.html'] },
      { href: '/journal.html', label: 'Journal', match: ['/journal', '/journal.html'] },
      { href: '/podcast.html', label: 'Podcasts', match: ['/podcast', '/podcast.html'] },
      { href: '/ebook.html', label: 'Library', match: ['/ebook', '/ebook.html'] },
      { href: '/blog.html', label: 'Stories', match: ['/blog', '/blog.html'] },
      { href: '/about.html', label: 'About', match: ['/about', '/about.html'] },
      { href: '/contact.html', label: 'Contact', match: ['/contact', '/contact.html'] },
    ];

    const nav = document.createElement('header');
    nav.className = 'sv-shell-nav';

    const pillLinksHtml = links.map(l => {
      const isActive = l.match.includes(path);
      return `<a href="${l.href}" class="${isActive ? 'active' : ''}">${l.label}</a>`;
    }).join('');

    const isChatbotPage = path.includes('chatbot');
    const rightHtml = isChatbotPage
      ? `<a href="javascript:if(history.length>1){history.back()}else{location.href='/'}" class="sv-btn-white sv-btn-back"><i class="fa-solid fa-xmark"></i> Close</a>`
      : `<a href="/switch-account" class="sv-btn-white" title="Switch account or sign out"><i class="fa-solid fa-right-left" style="font-size:0.72rem;"></i> Switch Account</a>`;

    const fromSol = new URLSearchParams(window.location.search).get('from') === 'sol' ||
                    (document.referrer && document.referrer.includes('chatbot'));
    const backSolHtml = (fromSol && !isChatbotPage)
      ? `<a href="/#sol-chat" class="sv-btn-white" style="background:#4F6367;color:#fff;border-color:#4F6367;" title="Return to SOL Chat"><i class="fa-solid fa-arrow-left" style="font-size:0.72rem;"></i> Back to SOL</a>`
      : '';

    nav.innerHTML = `
      <a href="/" class="sv-brand">
        <img src="/static/images/logo.png" alt="Solivana">
        <span>Solivana</span>
      </a>
      <nav class="sv-pill-bar" aria-label="Page Navigation">${pillLinksHtml}</nav>
      <div class="sv-actions">${backSolHtml}${rightHtml}</div>
      <button type="button" class="sv-burger" aria-label="Toggle navigation menu" aria-expanded="false">
        <i class="fa-solid fa-bars"></i>
      </button>
    `;

    const drawer = document.createElement('div');
    drawer.className = 'sv-mobile-drawer';
    drawer.innerHTML = `
      <div class="sv-mobile-links">${pillLinksHtml}</div>
      <div class="sv-mobile-actions">${backSolHtml}${rightHtml}</div>
    `;

    const burger = nav.querySelector('.sv-burger');
    burger.addEventListener('click', () => {
      const open = drawer.classList.toggle('open');
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
      burger.innerHTML = open ? '<i class="fa-solid fa-xmark"></i>' : '<i class="fa-solid fa-bars"></i>';
    });

    // Remove legacy navbar/header if present (only top-level ones)
    const legacyNav = document.querySelector('body > nav.navbar, body > header:not(.sv-shell-nav)');
    if (legacyNav) {
      legacyNav.replaceWith(nav);
    } else {
      document.body.prepend(nav);
    }
    nav.insertAdjacentElement('afterend', drawer);

    // Show Admin Console switch button on EVERY inner page when logged in as admin
    if (!isChatbotPage) {
      fetch('/api/me')
        .then(r => r.ok ? r.json() : null)
        .then(me => {
          if (me && me.is_admin) {
            const actions = nav.querySelector('.sv-actions');
            if (actions && !actions.querySelector('.sv-btn-admin')) {
              const adminLink = document.createElement('a');
              adminLink.href = '/admin';
              adminLink.className = 'sv-btn-white sv-btn-admin';
              adminLink.style.background = 'rgba(79, 99, 103, 0.14)';
              adminLink.style.color = '#3B4D51';
              adminLink.innerHTML = '<i class="fa-solid fa-user-shield"></i> Admin';
              actions.prepend(adminLink);
            }
            const mActions = drawer.querySelector('.sv-mobile-actions');
            if (mActions && !mActions.querySelector('.sv-btn-admin')) {
              const mAdmin = document.createElement('a');
              mAdmin.href = '/admin';
              mAdmin.className = 'sv-btn-white sv-btn-admin';
              mAdmin.style.background = 'rgba(79, 99, 103, 0.14)';
              mAdmin.style.color = '#3B4D51';
              mAdmin.innerHTML = '<i class="fa-solid fa-user-shield"></i> Admin';
              mActions.prepend(mAdmin);
            }
          }
        })
        .catch(() => {});
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', buildUnifiedNav);
  } else {
    buildUnifiedNav();
  }
})();
