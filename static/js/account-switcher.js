/* ============================================================
   Solivana — Gmail-Style Instant Account Switcher Popover
   Works on Homepage, every inner page, and Admin Console.
   ============================================================ */
(function () {
  if (window.__solivanaSwitcherLoaded) return;
  window.__solivanaSwitcherLoaded = true;

  const style = document.createElement('style');
  style.textContent = `
    .sv-acc-pop {
      position: fixed;
      top: 64px;
      right: 24px;
      width: 310px;
      max-width: calc(100vw - 24px);
      background: rgba(255, 255, 255, 0.96);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border: 1px solid rgba(79, 99, 103, 0.16);
      border-radius: 22px;
      box-shadow: 0 22px 54px rgba(79, 99, 103, 0.22);
      padding: 14px;
      z-index: 10050;
      display: none;
      font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
      color: #2F3E42;
    }
    .sv-acc-pop.open { display: block; }
    .sv-acc-head {
      display: flex;
      align-items: center;
      gap: 11px;
      padding: 10px;
      border-radius: 14px;
      background: #F2F7F4;
      margin-bottom: 10px;
    }
    .sv-acc-av {
      width: 38px;
      height: 38px;
      border-radius: 50%;
      background: linear-gradient(135deg, #4F6367 0%, #7A9E9F 100%);
      color: #fff;
      font-weight: 700;
      font-size: 0.95rem;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }
    .sv-acc-av.admin {
      background: linear-gradient(135deg, #C95B42 0%, #E07A5F 100%);
    }
    .sv-acc-meta { min-width: 0; flex: 1; }
    .sv-acc-name {
      font-size: 0.88rem; font-weight: 700; color: #2F3E42;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .sv-acc-email {
      font-size: 0.74rem; color: #5E7074;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
    .sv-acc-badge {
      font-size: 0.64rem; font-weight: 700; text-transform: uppercase;
      padding: 2px 7px; border-radius: 999px;
      background: #EAF2EE; color: #3B4D51;
    }
    .sv-acc-badge.admin { background: #FFF1EC; color: #B44830; }
    .sv-acc-item {
      width: 100%; border: none; background: transparent;
      display: flex; align-items: center; gap: 10px;
      padding: 9px 10px; border-radius: 12px;
      cursor: pointer; text-align: left; color: #2F3E42;
      transition: background 0.14s ease;
    }
    .sv-acc-item:hover { background: #EEF4F1; }
    .sv-acc-divider { height: 1px; background: rgba(79, 99, 103, 0.10); margin: 8px 0; }
    .sv-acc-action {
      width: 100%; border: none; background: transparent;
      display: flex; align-items: center; gap: 9px;
      padding: 9px 10px; border-radius: 11px;
      font-size: 0.82rem; font-weight: 600; color: #3B4D51;
      text-decoration: none; cursor: pointer;
    }
    .sv-acc-action:hover { background: #EEF4F1; }
    .sv-acc-action.danger { color: #B44830; }
    .sv-acc-action.danger:hover { background: #FDECE7; }
  `;
  document.head.appendChild(style);

  const pop = document.createElement('div');
  pop.className = 'sv-acc-pop';
  pop.id = 'svAccountPopover';

  function mount() {
    document.body.appendChild(pop);

    // Intercept clicks on any /switch-account link to open instant Gmail-style switcher
    document.addEventListener('click', (e) => {
      const trigger = e.target.closest('a[href="/switch-account"], [data-account-switcher]');
      if (trigger) {
        e.preventDefault();
        e.stopPropagation();
        if (pop.classList.contains('open')) {
          pop.classList.remove('open');
        } else {
          openPopover();
        }
        return;
      }
      if (!e.target.closest('#svAccountPopover')) {
        pop.classList.remove('open');
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') pop.classList.remove('open');
    });
  }

  async function openPopover() {
    pop.innerHTML = '<div style="padding:12px;font-size:0.82rem;color:#5E7074;text-align:center;">Loading accounts…</div>';
    pop.classList.add('open');
    try {
      const res = await fetch('/api/accounts');
      if (!res.ok) throw new Error();
      const data = await res.json();
      const activeEmail = (data.active_email || '').toLowerCase();
      const activeIsAdmin = Boolean(data.active_is_admin);
      const list = data.accounts || [];

      const active = list.find(a => a.email.toLowerCase() === activeEmail && Boolean(a.is_admin) === activeIsAdmin) || list[0];
      const others = list.filter(a => a !== active);

      let html = '';
      if (active) {
        const init = (active.name || active.email || 'S')[0].toUpperCase();
        html += `
          <div class="sv-acc-head">
            <div class="sv-acc-av ${active.is_admin ? 'admin' : ''}">${init}</div>
            <div class="sv-acc-meta">
              <div class="sv-acc-name">${active.name || 'Account'}</div>
              <div class="sv-acc-email">${active.email}</div>
            </div>
            <span class="sv-acc-badge ${active.is_admin ? 'admin' : ''}">${active.is_admin ? 'Admin' : 'Member'}</span>
          </div>
        `;
      }

      if (others.length) {
        html += '<div style="font-size:0.68rem;font-weight:700;text-transform:uppercase;letter-spacing:0.6px;color:#5E7074;padding:2px 10px 6px;">Switch instantly</div>';
        others.forEach(a => {
          const init = (a.name || a.email || 'U')[0].toUpperCase();
          html += `
            <button type="button" class="sv-acc-item" data-sw-email="${a.email}" data-sw-admin="${a.is_admin ? '1' : '0'}">
              <div class="sv-acc-av ${a.is_admin ? 'admin' : ''}" style="width:32px;height:32px;font-size:0.8rem;">${init}</div>
              <div class="sv-acc-meta">
                <div class="sv-acc-name" style="font-size:0.83rem;">${a.name || a.email}</div>
                <div class="sv-acc-email">${a.email}</div>
              </div>
              <span class="sv-acc-badge ${a.is_admin ? 'admin' : ''}">${a.is_admin ? 'Admin' : 'Member'}</span>
            </button>
          `;
        });
      }

      html += `
        <div class="sv-acc-divider"></div>
        <a href="/login.html?add=1" class="sv-acc-action"><i class="fa-solid fa-user-plus"></i> Add another account</a>
        <a href="/logout" class="sv-acc-action danger"><i class="fa-solid fa-right-from-bracket"></i> Sign out of all accounts</a>
      `;

      pop.innerHTML = html;
      pop.querySelectorAll('.sv-acc-item').forEach(btn => {
        btn.addEventListener('click', async () => {
          const email = btn.dataset.swEmail;
          const is_admin = btn.dataset.swAdmin === '1';
          const sw = await fetch('/api/accounts/switch', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, is_admin }),
          });
          if (sw.ok) {
            const d = await sw.json();
            window.location.href = d.redirect || '/';
          }
        });
      });
    } catch (e) {
      pop.innerHTML = '<a href="/login.html?add=1" class="sv-acc-action"><i class="fa-solid fa-user-plus"></i> Add / switch account</a>';
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount);
  else mount();
})();
