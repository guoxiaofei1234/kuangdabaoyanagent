// 视图层公共组件
import { confirmBox, esc, fmtSize, openModal, priorityBadge, statusBadge, md, downloadFile, toast } from './core.js';
import { go } from './state.js';

export { confirmBox, esc, fmtSize, openModal, priorityBadge, statusBadge, md, downloadFile, toast };

export function setView(html) {
  document.getElementById('view').innerHTML = html;
}

export function viewHead(title, sub = '', actions = '') {
  return `<div class="view-head">
    <div><h1>${esc(title)}</h1>${sub ? `<p>${sub}</p>` : ''}</div>
    ${actions ? `<div class="spacer">${actions}</div>` : ''}
  </div>`;
}

export function statCard(num, label, sub = '', tone = '') {
  return `<div class="stat-card">
    ${tone ? `<div class="badge ${tone}" style="margin-bottom:6px">${esc(label)}</div>` : ''}
    <div class="num">${num}</div>
    ${tone ? '' : `<div class="label">${esc(label)}</div>`}
    ${sub ? `<div class="small muted" style="margin-top:2px">${sub}</div>` : ''}
  </div>`;
}

export function emptyBox(text, icon = '◇') {
  return `<div class="empty"><div class="big">${icon}</div>${esc(text)}</div>`;
}

export function attachCard(att) {
  return `<div class="attach">
    <div class="fi">⤓</div>
    <div style="min-width:0">
      <div class="nm">${esc(att.name)}</div>
      <div class="sz">${fmtSize(att.size)} · 48 小时内有效</div>
    </div>
    <button class="btn sm" data-dl="${esc(att.url)}" data-name="${esc(att.name)}">下载</button>
  </div>`;
}

export function toolChips(list = []) {
  if (!list.length) return '';
  return `<div class="tool-chips">${list.map((t) => `
    <span class="tool-chip ${t.ok ? '' : 'err'}" data-tool-json="${encodeURIComponent(JSON.stringify(t))}">
      ${esc(t.tool)}<span class="ms">${t.duration_ms || 0}ms</span>
    </span>`).join('')}</div>`;
}

export function bindToolChips(root = document) {
  root.querySelectorAll('.tool-chip[data-tool-json]').forEach((chip) => {
    if (chip.dataset.bound) return;
    chip.dataset.bound = '1';
    chip.addEventListener('click', () => {
      let payload;
      try { payload = JSON.parse(decodeURIComponent(chip.dataset.toolJson)); } catch { payload = {}; }
      openModal({
        title: `工具调用 · ${payload.tool || ''}`,
        wide: true,
        body: `<div class="flex gap-8 mb-16">
                 <span class="badge ${payload.ok ? 'success' : 'danger'}">${payload.ok ? '成功' : '失败'}</span>
                 <span class="badge muted">${payload.duration_ms || 0} ms</span>
                 ${payload.error ? `<span class="badge danger">${esc(payload.error).slice(0, 80)}</span>` : ''}
               </div>
               <div class="snapshot"><pre>${esc(JSON.stringify(payload.data ?? payload, null, 2))}</pre></div>
               <p class="small muted mt-8 mb-0">该结果由 MCP 工具返回，Agent 只负责解释与串联。</p>`,
      });
    });
  });
}

export function profileRows(profile) {
  if (!profile) return '<div class="empty">暂无档案</div>';
  const rows = [
    ['平均学分绩点', profile.gpa, '≥ 3.00'],
    ['单门最低绩点', profile.min_course_gpa, '≥ 1.00'],
    ['不及格门数', profile.failed_courses, '≤ 2 门'],
    ['通识公选学分', profile.general_credits, '≥ 10'],
    ['高等数学绩点', profile.math_gpa || '未提供', '≥ 3.00'],
    ['发展素质排名', `前 ${profile.dev_rank_percent}%`, '≤ 60%'],
    ['英语', `${(profile.english_type || '').toUpperCase()} ${profile.english_score || '-'}`, '四级 425'],
    ['专业排名', profile.rank_in_major ? `${profile.rank_in_major}/${profile.major_total}` : '-', ''],
    ['综合加分', profile.bonus_score, '0-5 分制'],
  ];
  return `<div class="form-grid">${rows.map(([k, v, tip]) => `
    <div class="field" style="margin-bottom:10px">
      <label>${esc(k)}${tip ? ` <span class="muted small">/ ${esc(tip)}</span>` : ''}</label>
      <div style="font-weight:700;color:#16324f">${esc(v)}</div>
    </div>`).join('')}</div>`;
}

export function progressBar(pct, gold = false) {
  return `<div class="progress ${gold ? 'gold' : ''}"><span style="width:${Math.max(0, Math.min(100, pct))}%"></span></div>`;
}

export function renderResult(result, { showJson = true } = {}) {  if (!result) return '';
  const chips = toolChips(result.tool_calls || []);
  const attachments = (result.attachments || []).map(attachCard).join('');
  const actions = (result.actions || []).length
    ? `<div class="chat-actions">${result.actions.map((a) => `<button data-action="${esc(a.key)}">${esc(a.label)}</button>`).join('')}</div>`
    : '';
  const review = result.review_id
    ? `<p class="small muted mt-8 mb-0">已生成复核任务 #${result.review_id}，政策老师处理后会通知你。</p>` : '';
  return `<div class="panel" style="box-shadow:none">
    <div class="panel-body">
      <div class="article">${md(result.reply || '')}</div>
      ${attachments}${chips}${review}${actions}
    </div>
  </div>`;
}

export function bindGo(root = document) {
  root.querySelectorAll('[data-go]').forEach((btn) => {
    if (btn.dataset.bound) return;
    btn.dataset.bound = '1';
    btn.addEventListener('click', () => go(btn.dataset.go));
  });
}

export function actionChips(result) {
  return (result.actions || []).map((a) => `<button class="btn ghost sm" data-action="${esc(a.key)}">${esc(a.label)}</button>`).join('');
}

