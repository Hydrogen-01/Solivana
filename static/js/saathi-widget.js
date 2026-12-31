/* ============================================================
   Saathi AI — Floating Calm Pop-up Chat Widget
   Includes smooth in-page Fullscreen Expand, Minimize, & Close!
   Connects to existing /chat and /chat/reset Flask endpoints
   ============================================================ */
(function () {
  if (window.__saathiWidgetLoaded) return;
  window.__saathiWidgetLoaded = true;

  const path = window.location.pathname.toLowerCase();
  if (path.includes('chatbot') || path.includes('login')) return;

  const style = document.createElement('style');
  style.textContent = `
    .saathi-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(59, 77, 81, 0.28);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      z-index: 9997;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.22s ease;
    }
    .saathi-backdrop.open {
      opacity: 1;
      pointer-events: auto;
    }

    .saathi-fab {
      position: fixed;
      right: 24px;
      bottom: 24px;
      z-index: 9996;
      border: none;
      border-radius: 999px;
      padding: 13px 20px;
      background: linear-gradient(135deg, #4F6367 0%, #7A9E9F 100%);
      color: #F7F9F7;
      font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
      font-size: 0.92rem;
      font-weight: 600;
      display: inline-flex;
      align-items: center;
      gap: 10px;
      cursor: pointer;
      box-shadow: 0 10px 28px rgba(79, 99, 103, 0.30);
      transition: transform 0.22s ease, box-shadow 0.22s ease;
    }
    .saathi-fab:hover {
      transform: translateY(-2px);
      box-shadow: 0 14px 32px rgba(79, 99, 103, 0.38);
    }
    .saathi-fab-dot {
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: #E07A5F;
      box-shadow: 0 0 0 3px rgba(224, 122, 95, 0.28);
      flex-shrink: 0;
    }

    /* Fullscreen Gemini Workspace Overlay (iframe backed by /chatbot.html?embed=1) */
    .saathi-fs-modal {
      position: fixed;
      inset: 18px;
      max-width: 1380px;
      max-height: calc(100vh - 36px);
      margin: 0 auto;
      border-radius: 26px;
      overflow: hidden;
      z-index: 10001;
      background: #F7F9F7;
      border: 1px solid rgba(79, 99, 103, 0.16);
      box-shadow: 0 30px 90px rgba(59, 77, 81, 0.36);
      opacity: 0;
      pointer-events: none;
      overscroll-behavior: contain;
      transform: scale(0.97);
      transition: opacity 0.22s ease, transform 0.22s ease;
    }
    .saathi-fs-modal.open {
      opacity: 1;
      pointer-events: auto;
      transform: scale(1);
    }
    .saathi-fs-modal iframe {
      width: 100%;
      height: 100%;
      border: none;
      display: block;
    }

    .saathi-popup {
      position: fixed;
      right: 24px;
      bottom: 84px;
      width: 390px;
      max-width: calc(100vw - 32px);
      height: 540px;
      max-height: calc(100vh - 116px);
      background: #F7F9F7;
      border: 1px solid rgba(79, 99, 103, 0.16);
      border-radius: 24px;
      box-shadow: 0 24px 60px rgba(79, 99, 103, 0.24);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      z-index: 9999;
      opacity: 0;
      pointer-events: none;
      transform: translateY(14px) scale(0.97);
      transition: all 0.24s cubic-bezier(0.22, 1, 0.36, 1);
      font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
    }
    .saathi-popup.open {
      opacity: 1;
      pointer-events: auto;
      transform: translateY(0) scale(1);
    }
    /* TRUE In-Page Fullscreen Mode (always closable with X, Minimize, backdrop, or Escape!) */
    .saathi-popup.fullscreen {
      inset: 22px;
      right: 22px;
      bottom: 22px;
      width: auto;
      height: auto;
      max-width: 1100px;
      max-height: calc(100vh - 44px);
      margin: 0 auto;
      border-radius: 28px;
      box-shadow: 0 30px 80px rgba(59, 77, 81, 0.34);
    }

    .saathi-header {
      background: linear-gradient(135deg, #4F6367 0%, #6D8E8F 100%);
      color: #F7F9F7;
      padding: 15px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }
    .saathi-header-left {
      display: flex;
      align-items: center;
      gap: 11px;
      min-width: 0;
    }
    .saathi-avatar {
      width: 36px;
      height: 36px;
      border-radius: 50%;
      background: rgba(247, 249, 247, 0.20);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 1rem;
      flex-shrink: 0;
    }
    .saathi-title {
      font-size: 0.98rem;
      font-weight: 600;
      line-height: 1.15;
    }
    .saathi-sub {
      font-size: 0.72rem;
      color: rgba(247, 249, 247, 0.85);
    }
    .saathi-header-actions {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .saathi-icon-btn {
      width: 32px;
      height: 32px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.22);
      background: rgba(247, 249, 247, 0.14);
      color: #F7F9F7;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 0.82rem;
      transition: background 0.15s ease, transform 0.15s ease;
    }
    .saathi-icon-btn:hover {
      background: rgba(247, 249, 247, 0.28);
      transform: scale(1.05);
    }
    .saathi-icon-btn.close-btn:hover {
      background: #E07A5F;
      border-color: #E07A5F;
    }

    .saathi-messages {
      flex: 1;
      overflow-y: auto;
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 11px;
      background:
        radial-gradient(90% 60% at 80% 10%, #E7F0EC 0%, transparent 60%),
        linear-gradient(180deg, #F0F6F3 0%, #F7F9F7 100%);
    }
    .saathi-msg {
      max-width: 82%;
      padding: 11px 14px;
      border-radius: 16px;
      font-size: 0.9rem;
      line-height: 1.5;
      white-space: pre-wrap;
      word-wrap: break-word;
    }
    .saathi-msg.bot {
      align-self: flex-start;
      background: #ffffff;
      color: #2F3E42;
      border: 1px solid rgba(79, 99, 103, 0.12);
      border-bottom-left-radius: 5px;
      box-shadow: 0 4px 12px rgba(79, 99, 103, 0.05);
    }
    .saathi-msg.user {
      align-self: flex-end;
      background: linear-gradient(135deg, #4F6367 0%, #7A9E9F 100%);
      color: #F7F9F7;
      border-bottom-right-radius: 5px;
    }
    .saathi-msg.crisis {
      background: #FFF5F2;
      border: 1px solid #E07A5F;
      color: #4F2B21;
    }
    .saathi-support-box {
      align-self: flex-start;
      max-width: 92%;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .saathi-support-card {
      background: #FFFFFF;
      border: 1px solid rgba(79, 99, 103, 0.16);
      border-radius: 12px;
      padding: 8px 10px;
      font-size: 0.78rem;
      color: #2F3E42;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }
    .saathi-support-card.hl {
      background: #FFF8F5;
      border-color: rgba(224, 122, 95, 0.45);
    }
    .saathi-support-link {
      padding: 4px 9px;
      border-radius: 999px;
      background: #4F6367;
      color: #fff;
      text-decoration: none;
      font-size: 0.72rem;
      font-weight: 600;
      white-space: nowrap;
    }
    .saathi-support-card.hl .saathi-support-link {
      background: #E07A5F;
    }

    .saathi-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      padding: 10px 16px 4px;
      background: #F7F9F7;
      border-top: 1px solid rgba(79, 99, 103, 0.08);
    }
    .saathi-chip {
      padding: 6px 12px;
      border-radius: 999px;
      border: 1px solid rgba(122, 158, 159, 0.42);
      background: #EEF4F2;
      color: #4F6367;
      font-size: 0.77rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .saathi-chip:hover {
      background: #7A9E9F;
      color: #F7F9F7;
      border-color: #7A9E9F;
    }

    .saathi-form {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 10px 14px 14px;
      background: #F7F9F7;
    }
    .saathi-input {
      flex: 1;
      border: 1.5px solid rgba(79, 99, 103, 0.20);
      background: #ffffff;
      border-radius: 999px;
      padding: 10px 16px;
      font-size: 0.9rem;
      color: #2F3E42;
      outline: none;
    }
    .saathi-input:focus {
      border-color: #7A9E9F;
      box-shadow: 0 0 0 3px rgba(122, 158, 159, 0.18);
    }
    .saathi-send {
      width: 40px;
      height: 40px;
      border-radius: 50%;
      border: none;
      background: #E07A5F;
      color: #ffffff;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      transition: transform 0.15s ease, opacity 0.15s ease;
    }
    .saathi-send:hover { transform: scale(1.06); }
    .saathi-send:disabled { opacity: 0.5; cursor: not-allowed; }

    @media (max-width: 640px) {
      .saathi-fab {
        right: 14px;
        bottom: 14px;
        padding: 11px 16px;
        font-size: 0.86rem;
      }
      .saathi-popup {
        right: 12px;
        left: 12px;
        bottom: 74px;
        width: auto;
        max-width: none;
        height: 72vh;
        max-height: calc(100vh - 96px);
        border-radius: 20px;
      }
      .saathi-fs-modal {
        inset: 0;
        border-radius: 0;
        max-width: none;
        max-height: 100vh;
      }
    }
  `;
  document.head.appendChild(style);

  function mountWidget() {
    const backdrop = document.createElement('div');
    backdrop.className = 'saathi-backdrop';
    backdrop.id = 'saathiBackdrop';

    const fab = document.createElement('button');
    fab.type = 'button';
    fab.className = 'saathi-fab';
    fab.id = 'saathiFab';
    fab.setAttribute('aria-label', 'Open SOL Chat');
    fab.innerHTML = '<span class="saathi-fab-dot"></span><span>Talk to SOL</span><i class="fa-solid fa-comments"></i>';

    const popup = document.createElement('div');
    popup.className = 'saathi-popup';
    popup.id = 'saathiPopup';
    popup.innerHTML = `
      <div class="saathi-header">
        <div class="saathi-header-left">
          <div class="saathi-avatar"><i class="fa-solid fa-seedling"></i></div>
          <div>
            <div class="saathi-title">SOL</div>
            <div class="saathi-sub" id="saathiWidgetStatus">SOL (Live)</div>
          </div>
        </div>
        <div class="saathi-header-actions">
          <a href="/chatbot.html" class="saathi-icon-btn" title="Open full chat history"><i class="fa-solid fa-clock-rotate-left"></i></a>
          <button type="button" class="saathi-icon-btn" id="saathiResetBtn" title="Clear chat"><i class="fa-solid fa-rotate-right"></i></button>
          <button type="button" class="saathi-icon-btn" id="saathiExpandBtn" title="Toggle fullscreen"><i class="fa-solid fa-expand"></i></button>
          <button type="button" class="saathi-icon-btn close-btn" id="saathiCloseBtn" title="Close chat"><i class="fa-solid fa-xmark"></i></button>
        </div>
      </div>
      <div class="saathi-messages" id="saathiMessages">
        <div class="saathi-msg bot">Hi, I'm SOL — a quiet, confidential space to talk things through. How are you holding up today?</div>
      </div>
      <div class="saathi-chips">
        <button type="button" class="saathi-chip" data-msg="I'm feeling really stressed about college">Feeling stressed</button>
        <button type="button" class="saathi-chip" data-msg="I can't sleep well lately">Can't sleep</button>
        <button type="button" class="saathi-chip" data-msg="Can we do a quick breathing exercise?">Breathing tip</button>
      </div>
      <form class="saathi-form" id="saathiForm">
        <input type="text" class="saathi-input" id="saathiInput" placeholder="Share what's on your mind..." autocomplete="off">
        <button type="submit" class="saathi-send" id="saathiSendBtn" aria-label="Send message"><i class="fa-solid fa-paper-plane"></i></button>
      </form>
    `;

    document.body.appendChild(backdrop);
    document.body.appendChild(popup);
    document.body.appendChild(fab);

    const fsModal = document.createElement('div');
    fsModal.className = 'saathi-fs-modal';
    fsModal.id = 'saathiFsModal';
    const fsFrame = document.createElement('iframe');
    fsFrame.title = 'Saathi AI Workspace';
    fsModal.appendChild(fsFrame);
    document.body.appendChild(fsModal);

    const msgsEl = popup.querySelector('#saathiMessages');
    const form = popup.querySelector('#saathiForm');
    const input = popup.querySelector('#saathiInput');
    const sendBtn = popup.querySelector('#saathiSendBtn');
    const statusEl = popup.querySelector('#saathiWidgetStatus');
    const expandBtn = popup.querySelector('#saathiExpandBtn');
    let popupConvId = '';

    function addMessage(text, role, isCrisis) {
      const div = document.createElement('div');
      div.className = 'saathi-msg ' + role + (isCrisis ? ' crisis' : '');
      div.textContent = text;
      msgsEl.appendChild(div);
      msgsEl.scrollTop = msgsEl.scrollHeight;
      return div;
    }

    function openGeminiFullscreen() {
      if (!fsFrame.getAttribute('src')) {
        fsFrame.setAttribute('src', '/chatbot.html?embed=1');
      }
      popup.classList.remove('open');
      backdrop.classList.add('open');
      fsModal.classList.add('open');
      fab.style.display = 'none';
      document.documentElement.style.overflow = 'hidden';
      document.body.style.overflow = 'hidden';
      if (history.replaceState) history.replaceState(null, '', '#sol-chat');
    }

    function closeGeminiFullscreen(reopenPopup = false) {
      fsModal.classList.remove('open');
      backdrop.classList.remove('open');
      fab.style.display = 'inline-flex';
      document.documentElement.style.overflow = '';
      document.body.style.overflow = '';
      if (reopenPopup) {
        popup.classList.add('open');
        if (history.replaceState) history.replaceState(null, '', '#sol-popup');
        setTimeout(() => input.focus(), 160);
      } else if (history.replaceState && (location.hash === '#sol-chat' || location.hash === '#sol-popup')) {
        history.replaceState(null, '', location.pathname + location.search);
      }
    }

    function toggleOpen(force) {
      const shouldOpen = typeof force === 'boolean' ? force : !popup.classList.contains('open');
      if (shouldOpen && fsModal.classList.contains('open')) {
        closeGeminiFullscreen(true);
        return;
      }
      popup.classList.toggle('open', shouldOpen);
      if (shouldOpen) {
        if (history.replaceState) history.replaceState(null, '', '#sol-popup');
        setTimeout(() => input.focus(), 180);
        fetch('/api/chat-status')
          .then(r => r.ok ? r.json() : null)
          .then(st => { if (st && st.label) statusEl.textContent = st.label; })
          .catch(() => {});
      } else if (history.replaceState && location.hash === '#sol-popup') {
        history.replaceState(null, '', location.pathname + location.search);
      }
    }

    async function sendMessage(text) {
      const trimmed = (text || '').trim();
      if (!trimmed) return;
      addMessage(trimmed, 'user', false);
      input.value = '';
      sendBtn.disabled = true;
      const typing = addMessage('Thinking...', 'bot', false);

      try {
        const res = await fetch('/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: trimmed, conversation_id: popupConvId }),
        });
        const data = await res.json();
        if (data.conversation_id) popupConvId = data.conversation_id;
        typing.remove();
        addMessage(
          (data.response || "I'm here with you. Could you tell me a little more?").replace(/\*\*/g, ''),
          'bot',
          Boolean(data.is_crisis)
        );
        if ((data.is_crisis || data.is_serious) && (data.helplines || data.specialists)) {
          const box = document.createElement('div');
          box.className = 'saathi-support-box';
          (data.helplines || []).slice(0, 3).forEach(h => {
            const c = document.createElement('div');
            c.className = 'saathi-support-card hl';
            c.innerHTML = '<span><strong>' + (h.name || '') + '</strong></span>' +
              '<a class="saathi-support-link" href="tel:' + (h.tel || h.number || '') + '">' + (h.number || 'Call') + '</a>';
            box.appendChild(c);
          });
          (data.specialists || []).slice(0, 2).forEach(sp => {
            const c = document.createElement('div');
            c.className = 'saathi-support-card';
            c.innerHTML = '<span><strong>' + (sp.name || '') + '</strong></span>' +
              '<a class="saathi-support-link" href="' + (sp.url || '/doctors.html') + '">Book</a>';
            box.appendChild(c);
          });
          if (data.needs_warning_ack && data.conversation_id) {
            const ack = document.createElement('div');
            ack.style.cssText = 'background:#FFF9F3;border:1px solid rgba(224,122,95,0.45);border-radius:12px;padding:9px 11px;font-size:0.75rem;color:#4F2B21;line-height:1.45;display:flex;flex-direction:column;gap:7px;';
            ack.innerHTML =
              '<div><strong>Terms &amp; Care Notice:</strong> It is better to consult a doctor or specialist above.</div>' +
              '<label style="display:flex;gap:6px;align-items:flex-start;cursor:pointer;"><input type="checkbox" class="pop-ack-cb" style="margin-top:2px;"><span>I agree to the terms and conditions — I choose to stick with SOL and continue anyway.</span></label>' +
              '<button type="button" class="pop-ack-btn" disabled style="align-self:flex-start;padding:5px 11px;border-radius:999px;border:none;background:#4F6367;color:#fff;font-size:0.72rem;font-weight:600;cursor:pointer;opacity:0.45;">Continue anyway</button>';
            input.disabled = true;
            sendBtn.disabled = true;
            input.placeholder = 'Accept notice above to continue…';
            const cb = ack.querySelector('.pop-ack-cb');
            const btn = ack.querySelector('.pop-ack-btn');
            cb.addEventListener('change', () => {
              btn.disabled = !cb.checked;
              btn.style.opacity = cb.checked ? '1' : '0.45';
            });
            btn.addEventListener('click', async () => {
              btn.disabled = true;
              try {
                await fetch('/api/conversations/' + encodeURIComponent(data.conversation_id) + '/acknowledge-warning', { method: 'POST' });
              } catch (e) {}
              input.disabled = false;
              sendBtn.disabled = false;
              input.placeholder = "Share what's on your mind...";
              ack.innerHTML = '<div style="color:#2F5D46;font-size:0.73rem;">Acknowledged. You can continue chatting with SOL.</div>';
              input.focus();
            });
            box.appendChild(ack);
          }
          msgsEl.appendChild(box);
          msgsEl.scrollTop = msgsEl.scrollHeight;
        } else {
          if (data.navigate && data.navigate.url) {
            const navBox = document.createElement('div');
            navBox.style.cssText = 'align-self:flex-start;max-width:92%;display:flex;align-items:center;flex-wrap:wrap;gap:7px;padding:8px 11px;border-radius:12px;background:#FFFFFF;border:1px solid rgba(122,158,159,0.45);font-size:0.78rem;color:#3B4D51;';
            const msgSpan = document.createElement('span');
            msgSpan.innerHTML = 'Opening <strong></strong>…';
            msgSpan.querySelector('strong').textContent = data.navigate.label || 'page';
            const goA = document.createElement('a');
            goA.href = data.navigate.url;
            goA.target = '_top';
            goA.textContent = 'Open now';
            goA.style.cssText = 'padding:4px 10px;border-radius:999px;background:#4F6367;color:#fff;text-decoration:none;font-weight:600;font-size:0.72rem;';
            const cancelBtn = document.createElement('button');
            cancelBtn.type = 'button';
            cancelBtn.textContent = 'Cancel';
            cancelBtn.style.cssText = 'padding:4px 9px;border-radius:999px;background:transparent;border:1px solid rgba(79,99,103,0.22);color:#5E7074;font-weight:600;font-size:0.72rem;cursor:pointer;';
            navBox.appendChild(msgSpan);
            navBox.appendChild(goA);
            navBox.appendChild(cancelBtn);
            msgsEl.appendChild(navBox);
            msgsEl.scrollTop = msgsEl.scrollHeight;
            let cancelled = false;
            const navTimer = setTimeout(() => {
              if (!cancelled) window.location.href = data.navigate.url;
            }, 1200);
            cancelBtn.addEventListener('click', () => {
              cancelled = true;
              clearTimeout(navTimer);
              msgSpan.textContent = 'Navigation cancelled.';
              cancelBtn.remove();
            });
          }
          if (Array.isArray(data.suggestions) && data.suggestions.length) {
            const box = document.createElement('div');
            box.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;align-self:flex-start;max-width:92%;';
            data.suggestions.forEach(s => {
              const a = document.createElement('a');
              a.href = s.url || '/';
              a.style.cssText = 'padding:5px 10px;border-radius:999px;background:#FFFFFF;border:1px solid rgba(79,99,103,0.22);color:#3B4D51;font-size:0.74rem;font-weight:600;text-decoration:none;display:inline-flex;align-items:center;gap:5px;';
              a.innerHTML = '<i class="fa-solid ' + (s.icon || 'fa-arrow-right') + '" style="color:#7A9E9F;"></i>' + (s.label || 'Open');
              box.appendChild(a);
            });
            msgsEl.appendChild(box);
            msgsEl.scrollTop = msgsEl.scrollHeight;
          }
        }
      } catch (err) {
        typing.remove();
        addMessage("I'm having trouble connecting right now. Please try again in a moment.", 'bot', false);
      } finally {
        if (!input.disabled) sendBtn.disabled = false;
      }
    }

    fab.addEventListener('click', () => toggleOpen());
    popup.querySelector('#saathiCloseBtn').addEventListener('click', () => toggleOpen(false));
    backdrop.addEventListener('click', () => {
      if (fsModal.classList.contains('open')) {
        closeGeminiFullscreen(false);
      } else {
        toggleOpen(false);
      }
    });
    expandBtn.addEventListener('click', openGeminiFullscreen);
    window.addEventListener('message', (event) => {
      if (!event.data || typeof event.data !== 'object') return;
      if (event.data.type === 'saathi-close-fullscreen') {
        closeGeminiFullscreen(false);
      } else if (event.data.type === 'saathi-minimize-fullscreen') {
        closeGeminiFullscreen(true);
      }
    });
    popup.querySelector('#saathiResetBtn').addEventListener('click', async () => {
      try { await fetch('/chat/reset', { method: 'POST' }); } catch (e) {}
      popupConvId = '';
      input.disabled = false;
      sendBtn.disabled = false;
      input.placeholder = "Share what's on your mind...";
      msgsEl.innerHTML = '';
      addMessage("Chat cleared. Whenever you're ready, I'm here to listen.", 'bot', false);
    });
    popup.querySelectorAll('.saathi-chip').forEach(chip => {
      chip.addEventListener('click', () => sendMessage(chip.dataset.msg));
    });
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      sendMessage(input.value);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        if (fsModal.classList.contains('open')) {
          closeGeminiFullscreen(false);
        } else if (popup.classList.contains('open')) {
          toggleOpen(false);
        }
      }
    });

    window.openSaathiPopup = () => toggleOpen(true);

    // Restore exact open state (fullscreen SOL or pop-up) after page refresh
    if (location.hash === '#sol-chat') {
      openGeminiFullscreen();
    } else if (location.hash === '#sol-popup') {
      toggleOpen(true);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountWidget);
  } else {
    mountWidget();
  }
})();
