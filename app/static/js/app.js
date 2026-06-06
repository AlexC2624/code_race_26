/* ── AgroMind Frontend ── */

const $ = id => document.getElementById(id);

// ── Marked config ──
marked.setOptions({
  breaks: true,
  gfm: true,
});

// ── State ──
let isStreaming = false;
let currentAssistantBubble = null;
let rawStreamBuffer = '';

// ── Sidebar ──
const sidebar = $('sidebar');
const overlay = $('sidebar-overlay');

$('btn-sidebar').onclick = () => { sidebar.classList.add('open'); overlay.classList.remove('hidden'); };
$('btn-close-sidebar').onclick = closeSidebar;
overlay.onclick = closeSidebar;
function closeSidebar() { sidebar.classList.remove('open'); overlay.classList.add('hidden'); }

// Shortcut buttons
document.querySelectorAll('.shortcut-btn').forEach(btn => {
  btn.onclick = () => {
    const msg = btn.dataset.msg;
    closeSidebar();
    sendMessage(msg);
  };
});

// ── Clear chat ──
$('btn-clear').onclick = async () => {
  if (!confirm('Limpar conversa?')) return;
  await fetch('/chat/clear', { method: 'POST' });
  $('messages').innerHTML = `
    <div class="welcome-msg">
      <div class="welcome-icon">🐄</div>
      <h2>Olá! Sou o AgroMind.</h2>
      <p>Conversa reiniciada. Como posso ajudar?</p>
    </div>`;
};

// ── Input auto-resize ──
const textarea = $('user-input');
textarea.addEventListener('input', () => {
  textarea.style.height = 'auto';
  textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
});
textarea.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    handleSend();
  }
});
$('btn-send').onclick = handleSend;

function handleSend() {
  const msg = textarea.value.trim();
  if (!msg || isStreaming) return;
  sendMessage(msg);
  textarea.value = '';
  textarea.style.height = 'auto';
}

// ── Send message ──
async function sendMessage(text) {
  if (isStreaming) return;
  isStreaming = true;
  $('btn-send').disabled = true;

  // Remove welcome message
  const welcome = document.querySelector('.welcome-msg');
  if (welcome) welcome.remove();

  appendMessage('user', text);
  const assistantEl = appendMessage('assistant', null);
  currentAssistantBubble = assistantEl.querySelector('.msg-bubble');
  currentAssistantBubble.classList.add('streaming-cursor');
  rawStreamBuffer = '';

  scrollToBottom();

  try {
    const resp = await fetch('/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text }),
    });

    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buf = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buf += decoder.decode(value, { stream: true });
      const lines = buf.split('\n');
      buf = lines.pop();

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const payload = line.slice(6).trim();
        if (!payload) continue;
        try {
          const ev = JSON.parse(payload);
          if (ev.chunk) {
            rawStreamBuffer += ev.chunk;
            renderStreamBuffer();
          }
          if (ev.done) {
            currentAssistantBubble.classList.remove('streaming-cursor');
            if (ev.exec_results && ev.exec_results.length > 0) {
              appendExecResults(ev.exec_results);
            }
          }
          if (ev.error) {
            currentAssistantBubble.classList.remove('streaming-cursor');
            currentAssistantBubble.textContent = '❌ ' + ev.error;
          }
        } catch (_) {}
      }
      scrollToBottom();
    }
  } catch (err) {
    if (currentAssistantBubble) {
      currentAssistantBubble.classList.remove('streaming-cursor');
      currentAssistantBubble.textContent = '❌ Erro de conexão: ' + err.message;
    }
  } finally {
    isStreaming = false;
    $('btn-send').disabled = false;
    scrollToBottom();
  }
}

// ── Render streaming markdown ──
function renderStreamBuffer() {
  if (!currentAssistantBubble) return;
  const rendered = renderMarkdownWithTools(rawStreamBuffer);
  currentAssistantBubble.innerHTML = rendered;
  attachCodeActions(currentAssistantBubble);
}

function renderMarkdownWithTools(text) {
  // Split on code fences to handle them specially
  const parts = [];
  const regex = /```(\w*)\n([\s\S]*?)```/g;
  let last = 0;
  let match;

  while ((match = regex.exec(text)) !== null) {
    if (match.index > last) {
      parts.push({ type: 'md', content: text.slice(last, match.index) });
    }
    parts.push({ type: 'code', lang: match[1], content: match[2] });
    last = match.index + match[0].length;
  }
  if (last < text.length) {
    parts.push({ type: 'md', content: text.slice(last) });
  }

  return parts.map(part => {
    if (part.type === 'md') {
      return marked.parse(part.content);
    }
    if (part.lang === 'html') {
      return buildHtmlRender(part.content);
    }
    const isExec = part.content.trimStart().startsWith('#!exec');
    const code = part.content.replace(/^#!exec\n?/, '');
    return buildCodeBlock(part.lang || 'python', code, isExec);
  }).join('');
}

function buildCodeBlock(lang, code, isExec) {
  const escaped = escapeHtml(code);
  const execBtn = isExec
    ? `<button class="btn-exec" data-code="${escapeAttr(code)}">▶ Executar</button>`
    : (lang === 'python' ? `<button class="btn-exec" data-code="${escapeAttr(code)}">▶ Executar</button>` : '');
  return `<div class="code-block-wrap">
    <div class="code-block-header">
      <span class="code-block-lang">${lang || 'code'}</span>
      <div class="code-block-actions">
        ${execBtn}
        <button class="btn-copy" data-code="${escapeAttr(code)}">Copiar</button>
      </div>
    </div>
    <pre><code>${escaped}</code></pre>
  </div>`;
}

function buildHtmlRender(html) {
  const encoded = btoa(unescape(encodeURIComponent(html)));
  return `<div class="html-render-wrap">
    <div class="html-render-header">
      <span>🖥️ Visualização HTML</span>
      <button class="btn-fullscreen" data-html="${escapeAttr(encoded)}">⛶ Tela cheia</button>
    </div>
    <iframe srcdoc="${escapeAttr(html)}" sandbox="allow-scripts" style="min-height:300px" onload="autoResizeIframe(this)"></iframe>
  </div>`;
}

function autoResizeIframe(iframe) {
  try {
    const h = iframe.contentDocument.body.scrollHeight;
    if (h > 100) iframe.style.height = Math.min(h + 20, 600) + 'px';
  } catch (_) {}
}

// ── Attach code actions ──
function attachCodeActions(container) {
  container.querySelectorAll('.btn-exec').forEach(btn => {
    btn.onclick = async () => {
      const code = btn.dataset.code;
      btn.textContent = '⏳ Executando...';
      btn.disabled = true;
      try {
        const res = await fetch('/chat/execute', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ code }),
        });
        const data = await res.json();
        const wrap = btn.closest('.code-block-wrap');
        let resultEl = wrap.nextElementSibling;
        if (!resultEl || !resultEl.classList.contains('exec-result')) {
          resultEl = document.createElement('div');
          wrap.parentNode.insertBefore(resultEl, wrap.nextSibling);
        }
        if (data.success) {
          resultEl.className = 'exec-result success';
          resultEl.innerHTML = `<div class="exec-result-header">✓ Resultado</div><pre>${escapeHtml(data.output || '(sem saída)')}</pre>`;
        } else {
          resultEl.className = 'exec-result error';
          resultEl.innerHTML = `<div class="exec-result-header">✗ Erro</div><pre>${escapeHtml(data.error)}</pre>`;
        }
        btn.textContent = '▶ Executar';
        btn.disabled = false;
        scrollToBottom();
      } catch (err) {
        btn.textContent = '▶ Executar';
        btn.disabled = false;
      }
    };
  });

  container.querySelectorAll('.btn-copy').forEach(btn => {
    btn.onclick = () => {
      navigator.clipboard.writeText(btn.dataset.code).then(() => {
        const orig = btn.textContent;
        btn.textContent = '✓ Copiado';
        setTimeout(() => { btn.textContent = orig; }, 1500);
      });
    };
  });

  container.querySelectorAll('.btn-fullscreen').forEach(btn => {
    btn.onclick = () => {
      const html = decodeURIComponent(escape(atob(btn.dataset.html)));
      openModal(html);
    };
  });
}

// ── Append exec results below the message ──
function appendExecResults(results) {
  const msgEl = currentAssistantBubble?.closest('.msg');
  if (!msgEl) return;
  results.forEach(r => {
    const el = document.createElement('div');
    el.className = 'exec-result ' + (r.success ? 'success' : 'error');
    if (r.success) {
      el.innerHTML = `<div class="exec-result-header">✓ Resultado Python</div><pre>${escapeHtml(r.output || '(sem saída)')}</pre>`;
    } else {
      el.innerHTML = `<div class="exec-result-header">✗ Erro Python</div><pre>${escapeHtml(r.error)}</pre>`;
    }
    msgEl.parentNode.insertBefore(el, msgEl.nextSibling);
  });
}

// ── Append message ──
function appendMessage(role, text) {
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  const avatar = role === 'user' ? '👤' : '🐄';
  div.innerHTML = `
    <div class="msg-avatar">${avatar}</div>
    <div class="msg-body">
      <div class="msg-bubble">${text === null ? buildTypingIndicator() : (role === 'user' ? escapeHtml(text) : '')}</div>
    </div>`;
  $('messages').appendChild(div);
  return div;
}

function buildTypingIndicator() {
  return `<div class="typing-indicator">
    <div class="typing-dot"></div>
    <div class="typing-dot"></div>
    <div class="typing-dot"></div>
  </div>`;
}

// ── Modal for fullscreen HTML ──
let modal = null;
function openModal(html) {
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'modal';
    modal.innerHTML = `
      <div class="modal-header">
        <button class="btn-modal-close">✕ Fechar</button>
      </div>
      <iframe sandbox="allow-scripts"></iframe>`;
    modal.querySelector('.btn-modal-close').onclick = () => modal.classList.remove('open');
    document.body.appendChild(modal);
  }
  modal.querySelector('iframe').srcdoc = html;
  modal.classList.add('open');
}

// ── Scroll ──
function scrollToBottom() {
  const c = $('chat-container');
  c.scrollTop = c.scrollHeight;
}

// ── Utils ──
function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}
function escapeAttr(str) {
  return String(str).replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// ── Load dashboard stats ──
async function loadStats() {
  try {
    const data = await fetch('/chat/context').then(r => r.json());
    $('stat-animais').textContent = `${data.animais_ativos} animais`;
    const lucro = data.lucro_total;
    $('stat-lucro').textContent = `R$ ${formatNum(lucro)}`;
    $('stat-lucro').style.color = lucro >= 0 ? 'var(--green)' : 'var(--red)';
    if (data.estoque_alertas > 0) {
      $('stat-alerta').textContent = `⚠️ ${data.estoque_alertas} estoque`;
      $('stat-alerta').classList.remove('hidden');
    }
    renderSidebar(data);
  } catch (_) {}
}

function formatNum(n) {
  return new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(n);
}

function renderSidebar(d) {
  const lucroColor = d.lucro_total >= 0 ? 'green' : 'red';
  const lucroMesColor = d.lucro_mes >= 0 ? 'green' : 'red';
  $('sidebar-content').innerHTML = `
    <div class="panel-card">
      <h4>Animais</h4>
      <div class="kpi-row"><span class="kpi-label">Ativos</span><span class="kpi-value accent">${d.animais_ativos}</span></div>
      <div class="kpi-row"><span class="kpi-label">Peso médio</span><span class="kpi-value">${d.peso_medio} kg</span></div>
      <div class="kpi-row"><span class="kpi-label">Lotes ativos</span><span class="kpi-value">${d.lotes_ativos}</span></div>
    </div>
    <div class="panel-card">
      <h4>Financeiro — Este mês</h4>
      <div class="kpi-row"><span class="kpi-label">Receitas</span><span class="kpi-value green">R$ ${formatNum(d.receitas_mes)}</span></div>
      <div class="kpi-row"><span class="kpi-label">Despesas</span><span class="kpi-value red">R$ ${formatNum(d.despesas_mes)}</span></div>
      <div class="kpi-row"><span class="kpi-label">Resultado</span><span class="kpi-value ${lucroMesColor}">R$ ${formatNum(d.lucro_mes)}</span></div>
    </div>
    <div class="panel-card">
      <h4>Financeiro — Total</h4>
      <div class="kpi-row"><span class="kpi-label">Receitas</span><span class="kpi-value green">R$ ${formatNum(d.receitas_total)}</span></div>
      <div class="kpi-row"><span class="kpi-label">Despesas</span><span class="kpi-value red">R$ ${formatNum(d.despesas_total)}</span></div>
      <div class="kpi-row"><span class="kpi-label">Lucro real</span><span class="kpi-value ${lucroColor}">R$ ${formatNum(d.lucro_total)}</span></div>
    </div>
    ${d.estoque_alertas > 0 ? `
    <div class="panel-card">
      <h4>⚠️ Estoque crítico</h4>
      ${d.insumos_criticos.map(i => `
        <div class="kpi-row">
          <span class="kpi-label">${i.nome}</span>
          <span class="kpi-value yellow">${i.quantidade_atual} ${i.unidade}</span>
        </div>`).join('')}
    </div>` : ''}
  `;
}

// ── Init ──
loadStats();
setInterval(loadStats, 30000);
