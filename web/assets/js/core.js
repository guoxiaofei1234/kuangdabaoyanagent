// 平台前端公共层：API、会话、Markdown、弹窗、提示
const TOKEN_KEY = 'cumt_token';
const USER_KEY = 'cumt_user';

export const store = {
  get token() { return localStorage.getItem(TOKEN_KEY) || ''; },
  set token(v) { v ? localStorage.setItem(TOKEN_KEY, v) : localStorage.removeItem(TOKEN_KEY); },
  get user() {
    try { return JSON.parse(localStorage.getItem(USER_KEY) || 'null'); } catch { return null; }
  },
  set user(v) { v ? localStorage.setItem(USER_KEY, JSON.stringify(v)) : localStorage.removeItem(USER_KEY); },
  clear() { localStorage.removeItem(TOKEN_KEY); localStorage.removeItem(USER_KEY); },
};

export async function api(path, { method = 'GET', body, headers = {} } = {}) {
  const opts = { method, headers: { ...headers } };
  if (body !== undefined) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  if (store.token) opts.headers['Authorization'] = `Bearer ${store.token}`;
  const res = await fetch(path, opts);
  const ct = res.headers.get('content-type') || '';
  const data = ct.includes('application/json') ? await res.json() : await res.text();
  if (!res.ok) {
    if (res.status === 401 && !path.includes('/auth/login')) {
      store.clear();
      if (!location.pathname.endsWith('index.html') && location.pathname !== '/') {
        location.href = '/index.html?expired=1';
      }
    }
    const msg = (data && (data.detail || data.error)) || `请求失败（${res.status}）`;
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return data;
}

export async function downloadFile(url, filename = '') {
  const res = await fetch(url, { headers: store.token ? { Authorization: `Bearer ${store.token}` } : {} });
  if (!res.ok) { toast('文件下载失败，可能已过期', 'err'); return; }
  const blob = await res.blob();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename || 'download';
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
}

export const esc = (s) => String(s ?? '')
  .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
  .replaceAll('"', '&quot;').replaceAll("'", '&#39;');

function inline(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+?)`/g, '<code>$1</code>')
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
}

/** 轻量 Markdown：标题、表格、引用、列表、段落 */
export function md(src) {
  const lines = esc(src || '').split('\n');
  const out = [];
  let i = 0;
  const listWrap = (tag, items) => `<${tag}>${items.map((x) => `<li>${inline(x)}</li>`).join('')}</${tag}>`;

  while (i < lines.length) {
    const line = lines[i];
    if (/^\s*\|.*\|\s*$/.test(line) && i + 1 < lines.length && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1])) {
      const heads = line.split('|').slice(1, -1).map((x) => x.trim());
      const rows = [];
      i += 2;
      while (i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i])) {
        rows.push(lines[i].split('|').slice(1, -1).map((x) => x.trim()));
        i += 1;
      }
      out.push(`<table><thead><tr>${heads.map((h) => `<th>${inline(h)}</th>`).join('')}</tr></thead><tbody>${
        rows.map((r) => `<tr>${r.map((c) => `<td>${inline(c)}</td>`).join('')}</tr>`).join('')}</tbody></table>`);
      continue;
    }
    const h = line.match(/^(#{1,4})\s+(.*)$/);
    if (h) {
      const level = Math.min(h[1].length + 1, 4);
      out.push(`<h${level}>${inline(h[2])}</h${level}>`);
      i += 1;
      continue;
    }
    if (/^&gt;\s?/.test(line)) {
      const buf = [];
      while (i < lines.length && /^&gt;\s?/.test(lines[i])) {
        buf.push(lines[i].replace(/^&gt;\s?/, ''));
        i += 1;
      }
      out.push(`<blockquote>${buf.map(inline).join('<br>')}</blockquote>`);
      continue;
    }
    if (/^\s*[-*]\s+/.test(line)) {
      const buf = [];
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        buf.push(lines[i].replace(/^\s*[-*]\s+/, ''));
        i += 1;
      }
      out.push(listWrap('ul', buf));
      continue;
    }
    if (/^\s*\d+\.\s+/.test(line)) {
      const buf = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        buf.push(lines[i].replace(/^\s*\d+\.\s+/, ''));
        i += 1;
      }
      out.push(listWrap('ol', buf));
      continue;
    }
    if (!line.trim()) { i += 1; continue; }
    const buf = [line];
    i += 1;
    while (i < lines.length && lines[i].trim() && !/^(#{1,4}\s|&gt;|\s*[-*]\s|\s*\d+\.\s|\s*\|)/.test(lines[i])) {
      buf.push(lines[i]);
      i += 1;
    }
    out.push(`<p>${inline(buf.join('<br>'))}</p>`);
  }
  return out.join('');
}

/* ---------------- Toast ---------------- */
export function toast(message, type = '') {
  let wrap = document.querySelector('.toast-wrap');
  if (!wrap) {
    wrap = document.createElement('div');
    wrap.className = 'toast-wrap';
    document.body.appendChild(wrap);
  }
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = message;
  wrap.appendChild(el);
  setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity .3s'; }, 3200);
  setTimeout(() => el.remove(), 3600);
}

/* ---------------- 弹窗 ---------------- */
let activeMask = null;

export function openModal({ title, body, footer = '', wide = false, onClose = null }) {
  closeModal();
  const mask = document.createElement('div');
  mask.className = 'modal-mask show';
  mask.innerHTML = `
    <div class="modal ${wide ? 'wide' : ''}">
      <div class="modal-head">
        <h3>${esc(title)}</h3>
        <button class="close" aria-label="关闭">×</button>
      </div>
      <div class="modal-body">${body}</div>
      ${footer ? `<div class="modal-foot">${footer}</div>` : ''}
    </div>`;
  document.body.appendChild(mask);
  activeMask = mask;
  const close = () => { closeModal(); onClose && onClose(); };
  mask.querySelector('.close').addEventListener('click', close);
  mask.addEventListener('click', (e) => { if (e.target === mask) close(); });
  document.addEventListener('keydown', escHandler);
  return mask;
}

function escHandler(e) {
  if (e.key === 'Escape') closeModal();
}

export function closeModal() {
  if (activeMask) {
    activeMask.remove();
    activeMask = null;
    document.removeEventListener('keydown', escHandler);
  }
}

export function confirmBox(message, { danger = false, okText = '确认' } = {}) {
  return new Promise((resolve) => {
    const mask = openModal({
      title: '请确认',
      body: `<p style="margin:0;color:#42506a">${esc(message)}</p>`,
      footer: `<button class="btn ghost" data-cancel>取消</button>
               <button class="btn ${danger ? 'danger' : ''}" data-ok>${esc(okText)}</button>`,
      onClose: () => resolve(false),
    });
    mask.querySelector('[data-cancel]').onclick = () => { closeModal(); resolve(false); };
    mask.querySelector('[data-ok]').onclick = () => { closeModal(); resolve(true); };
  });
}

/* ---------------- 格式化 ---------------- */
export function fmtSize(bytes) {
  if (!bytes) return '-';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}

export const ROLE_LABEL = { student: '学生', teacher: '升学指导老师', admin: '系统管理员' };

export const STATUS_LABEL = {
  pending: '待复核', approved: '复核通过', rejected: '复核不通过', returned: '退回补充',
};

export function statusBadge(status) {
  const map = {
    pending: 'warn', approved: 'success', rejected: 'danger', returned: 'muted',
    completed: 'success', needs_review: 'warn', collecting: 'muted', failed: 'danger', reviewed: 'success',
    ready: 'success', preparing: 'warn', missing: 'muted',
  };
  return `<span class="badge ${map[status] || 'muted'}">${esc(STATUS_LABEL[status] || {
    completed: '已完成', needs_review: '待复核', collecting: '待补充', failed: '失败', reviewed: '已复核',
    ready: '已备齐', preparing: '准备中', missing: '未准备',
  }[status] || status)}</span>`;
}

export function priorityBadge(priority) {
  const cls = priority === 'P0' ? 'danger' : priority === 'P1' ? 'warn' : 'muted';
  return `<span class="badge ${cls}">${esc(priority)}</span>`;
}

export const REVIEW_TYPE = { eligibility: '资格判定', risk: '风险复核', statement: '陈述定稿' };

export function daysLabel(days) {
  if (days === undefined || days === null) return '-';
  if (days < 0) return `已过期 ${Math.abs(days)} 天`;
  if (days === 0) return '今天截止';
  if (days <= 7) return `剩 ${days} 天`;
  return `剩 ${days} 天`;
}

export function debounce(fn, wait = 300) {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), wait); };
}

export function el(html) {
  const tpl = document.createElement('template');
  tpl.innerHTML = html.trim();
  return tpl.content.firstElementChild;
}
