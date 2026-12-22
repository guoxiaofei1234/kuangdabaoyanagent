// 智能问答视图
import { api } from '../core.js';
import { state } from '../state.js';
import {
  attachCard, bindToolChips, emptyBox, esc, md, setView, toast, toolChips, viewHead,
} from '../ui.js';

const chat = { sessionId: null, sessions: [], busy: false };

const SUGGESTS = [
  '我的绩点 3.42，符合推免资格吗？',
  '推免对英语四级有什么要求？',
  '帮我按名额 8 人测算综合排名',
  '我只有成绩单和身份证，帮我生成材料准备清单',
  '给一份推免面试题练习表',
  '帮我写一份推免个人陈述',
];

function bindMessageActions(root) {
  root.querySelectorAll('.chat-actions [data-action]').forEach((btn) => {
    if (btn.dataset.bound) return;
    btn.dataset.bound = '1';
    btn.addEventListener('click', () => runAction(btn.dataset.action));
  });
}

function renderMessages(messages, actions = []) {
  const body = document.getElementById('chatBody');
  if (!body) return;
  if (!messages.length) {
    body.innerHTML = `
      <div class="chat-empty">
        <div class="orb">✦</div>
        <h3>今天想从哪里开始？</h3>
        <p>我会先判断任务类型、检查档案是否齐全，再调用对应的 MCP 工具。<br />数字判定、政策条款与文件生成都由工具完成，我不做心算。</p>
        <div class="chat-suggest">
          ${SUGGESTS.map((s) => `<button data-suggest="${esc(s)}">${esc(s)}</button>`).join('')}
        </div>
      </div>`;
    body.querySelectorAll('[data-suggest]').forEach((btn) => {
      btn.addEventListener('click', () => send(btn.dataset.suggest));
    });
    return;
  }

  const bubbles = messages.map((m) => {
    const isUser = m.role === 'user';
    const attachments = (m.attachments || []).map(attachCard).join('');
    return `<div class="msg ${isUser ? 'user' : 'agent'}">
      <div class="ava">${isUser ? esc((state.user?.name || '我').slice(0, 1)) : '✦'}</div>
      <div>
        <div class="bubble">${isUser ? esc(m.content) : md(m.content)}
          ${attachments}
          ${isUser ? '' : toolChips(m.tool_calls || [])}
        </div>
        <div class="time">${esc(m.created_at || '')}</div>
      </div>
    </div>`;
  }).join('');

  body.innerHTML = bubbles + (actions.length
    ? `<div class="chat-actions" style="margin-left:44px">${actions.map((a) => `<button data-action="${esc(a.key)}">${esc(a.label)}</button>`).join('')}</div>`
    : '');
  bindToolChips(body);
  bindMessageActions(body);
  body.scrollTop = body.scrollHeight;
}

async function loadSessions() {
  try {
    const d = await api('/api/agent/sessions');
    chat.sessions = d.items;
    const box = document.getElementById('sessionList');
    if (!box) return;
    box.innerHTML = d.items.map((s) => `
      <div class="session-item ${s.id === chat.sessionId ? 'active' : ''}" data-session="${s.id}">
        <span class="tt">${esc(s.title)}</span>
        <span class="del" data-del-session="${s.id}" title="删除">×</span>
      </div>`).join('') || '<div class="small muted" style="padding:10px">还没有对话</div>';
    box.querySelectorAll('[data-session]').forEach((item) => {
      item.addEventListener('click', (e) => {
        if (e.target.dataset.delSession) return;
        openSession(Number(item.dataset.session));
      });
    });
    box.querySelectorAll('[data-del-session]').forEach((btn) => {
      btn.addEventListener('click', async (e) => {
        e.stopPropagation();
        try {
          await api(`/api/agent/sessions/${btn.dataset.delSession}`, { method: 'DELETE' });
          if (chat.sessionId === Number(btn.dataset.delSession)) { chat.sessionId = null; state.sessionId = null; }
          await loadSessions();
          if (!chat.sessionId) await createSession();
          else await openSession(chat.sessionId);
        } catch (err) { toast(err.message, 'err'); }
      });
    });
  } catch (err) { toast(err.message, 'err'); }
}

async function openSession(id) {
  chat.sessionId = id;
  state.sessionId = id;
  document.querySelectorAll('.session-item').forEach((el) => {
    el.classList.toggle('active', Number(el.dataset.session) === id);
  });
  try {
    const d = await api(`/api/agent/sessions/${id}`);
    const title = document.getElementById('chatTitle');
    if (title) title.textContent = d.session.title;
    renderMessages(d.messages);
  } catch (err) { toast(err.message, 'err'); }
}

async function createSession() {
  const d = await api('/api/agent/sessions', { method: 'POST', body: { title: '新的对话' } });
  chat.sessionId = d.session.id;
  state.sessionId = chat.sessionId;
  await loadSessions();
  renderMessages([]);
  const title = document.getElementById('chatTitle');
  if (title) title.textContent = d.session.title;
}

async function refresh() {
  if (!chat.sessionId) return;
  const d = await api(`/api/agent/sessions/${chat.sessionId}`);
  const title = document.getElementById('chatTitle');
  if (title) title.textContent = d.session.title;
  renderMessages(d.messages, chat.lastActions || []);
  await loadSessions();
}

function typing(on) {
  const body = document.getElementById('chatBody');
  if (!body) return;
  const existing = document.getElementById('typingRow');
  if (existing) existing.remove();
  if (on) {
    const row = document.createElement('div');
    row.id = 'typingRow';
    row.className = 'msg agent';
    row.innerHTML = `<div class="ava">✦</div><div class="bubble"><span class="typing">正在调用工具<i></i><i></i><i></i></span></div>`;
    body.appendChild(row);
    body.scrollTop = body.scrollHeight;
  }
}

async function send(text) {
  if (!text.trim() || chat.busy) return;
  if (!chat.sessionId) await createSession();
  chat.busy = true;
  chat.lastActions = [];
  const input = document.getElementById('chatInput');
  if (input) { input.value = ''; input.style.height = 'auto'; }
  const body = document.getElementById('chatBody');
  if (body) {
    const row = document.createElement('div');
    row.className = 'msg user';
    row.innerHTML = `<div class="ava">${esc((state.user?.name || '我').slice(0, 1))}</div><div><div class="bubble">${esc(text)}</div></div>`;
    body.appendChild(row);
  }
  typing(true);
  try {
    const res = await api(`/api/agent/sessions/${chat.sessionId}/messages`, { method: 'POST', body: { content: text } });
    chat.lastActions = res.actions || [];
    typing(false);
    await refresh();
    if ((res.attachments || []).length) toast('已生成文件，可在消息中下载', 'ok');
    if (res.needs_review) toast('已提交政策老师复核', 'warn');
  } catch (err) {
    typing(false);
    toast(err.message, 'err');
  } finally {
    chat.busy = false;
  }
}

async function runAction(action, params = {}) {
  if (chat.busy) return;
  if (!chat.sessionId) await createSession();
  chat.busy = true;
  chat.lastActions = [];
  typing(true);
  try {
    const res = await api(`/api/agent/sessions/${chat.sessionId}/actions`, { method: 'POST', body: { action, params } });
    chat.lastActions = res.actions || [];
    typing(false);
    await refresh();
    if ((res.attachments || []).length) toast('已生成文件', 'ok');
    if (res.needs_review) toast('已提交政策老师复核', 'warn');
  } catch (err) {
    typing(false);
    toast(err.message, 'err');
  } finally {
    chat.busy = false;
  }
}

export async function studentAgent() {
  setView(`
    ${viewHead('智能问答', 'Agent 负责理解与编排，判定与文件由 15 个 MCP 工具完成',
      `<span class="badge muted" id="agentModeBadge">规则编排</span>`)}
    <div class="chat-shell">
      <aside class="chat-side">
        <div class="head"><button class="btn block sm" id="newSession">+ 新建对话</button></div>
        <div class="sessions" id="sessionList"></div>
      </aside>
      <section class="chat-main">
        <div class="chat-top">
          <b id="chatTitle">新的对话</b>
          <span id="chatHint">资格结论、风险等级与陈述定稿会转老师复核</span>
        </div>
        <div class="chat-body" id="chatBody"></div>
        <div class="composer">
          <div class="box">
            <textarea id="chatInput" rows="1" placeholder="描述你的情况，例如：我的绩点 3.42，能保研吗？"></textarea>
            <button class="btn" id="sendBtn">发送</button>
          </div>
          <div class="hintrow">
            <span>Enter 发送 · Shift + Enter 换行</span>
            <span class="spacer"></span>
            <button class="btn link sm" id="ruleAsk">推免有哪些硬性条件？</button>
          </div>
        </div>
      </section>
    </div>`);

  document.getElementById('newSession').onclick = async () => {
    try { await createSession(); } catch (err) { toast(err.message, 'err'); }
  };
  const input = document.getElementById('chatInput');
  const autoGrow = () => {
    input.style.height = 'auto';
    input.style.height = `${Math.min(input.scrollHeight, 140)}px`;
  };
  input.addEventListener('input', autoGrow);
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(input.value); }
  });
  document.getElementById('sendBtn').onclick = () => send(input.value);
  document.getElementById('ruleAsk').onclick = () => send('推免有哪些硬性条件？');

  api('/api/agent/tools').then((d) => {
    const badge = document.getElementById('agentModeBadge');
    if (!badge) return;
    badge.textContent = d.llm?.enabled ? '大模型润色 + 规则判定' : `纯规则编排 · ${d.health?.tools || 15} 工具在线`;
    badge.className = `badge ${d.health?.ok ? 'success' : 'danger'}`;
  }).catch(() => {});

  await loadSessions();
  if (state.sessionId && chat.sessions.some((s) => s.id === state.sessionId)) {
    await openSession(state.sessionId);
  } else if (chat.sessions.length) {
    await openSession(chat.sessions[0].id);
  } else {
    await createSession();
  }

  if (state.pendingAction) {
    const action = state.pendingAction;
    const params = state.pendingParams || {};
    state.pendingAction = null;
    state.pendingParams = null;
    await runAction(action, params);
  }
  input.focus();
}
