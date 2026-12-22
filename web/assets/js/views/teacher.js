// 升学指导老师工作台视图
import { api } from '../core.js';
import {
  bindGo, emptyBox, esc, md, openModal, priorityBadge, profileRows, setView,
  statCard, statusBadge, toast, viewHead, bindToolChips, confirmBox,
} from '../ui.js';

const REVIEW_TYPE = { eligibility: '资格判定', risk: '风险复核', statement: '陈述定稿' };
const STATUS_TEXT = { pending: '待复核', approved: '复核通过', rejected: '不通过', returned: '退回补充' };

/* ---------------- 复核详情 ---------------- */
export async function openReview(id) {
  let d;
  try { d = await api(`/api/teacher/reviews/${id}`); } catch (err) { toast(err.message, 'err'); return; }
  const r = d.review;
  const st = d.student || {};
  const pending = r.status === 'pending';

  const body = `
    <div class="flex items-center gap-8 wrap mb-16">
      ${statusBadge(r.status)}${priorityBadge(r.priority)}
      <span class="badge">${esc(REVIEW_TYPE[r.type] || r.type)}</span>
      <span class="small muted">提交于 ${esc(r.created_at)}</span>
    </div>

    <div class="grid-2 even">
      <div class="panel" style="box-shadow:none">
        <div class="panel-head"><h3>学生信息</h3></div>
        <div class="panel-body">
          <div class="list-row"><div class="grow"><div class="t">${esc(st.name || r.student_name)}</div>
            <div class="s">${esc(st.student_no || '')} · ${esc(st.major || r.student_major)} · ${esc(st.class_name || '')}</div></div></div>
          <div class="list-row"><div class="grow"><div class="s">学院</div><div class="t">${esc(st.college || '-')}</div></div></div>
          <div class="mt-8">${profileRows(d.profile)}</div>
        </div>
      </div>
      <div class="panel" style="box-shadow:none">
        <div class="panel-head"><h3>任务快照</h3><span class="spacer small muted">Agent 提交的依据</span></div>
        <div class="panel-body"><div class="snapshot"><pre>${esc(JSON.stringify(r.snapshot, null, 2))}</pre></div></div>
      </div>
    </div>

    <div class="grid-2 even mt-16">
      <div class="panel" style="box-shadow:none">
        <div class="panel-head"><h3>材料状态</h3></div>
        <div class="panel-body">
          ${(d.materials || []).length ? d.materials.map((m) => `
            <div class="list-row"><div class="grow"><div class="t">${esc(m.name)}</div><div class="s">${esc(m.note)}</div></div>
            ${statusBadge(m.status)}</div>`).join('') : emptyBox('暂无材料记录')}
        </div>
      </div>
      <div class="panel" style="box-shadow:none">
        <div class="panel-head"><h3>目标院校</h3></div>
        <div class="panel-body">
          ${(d.applications || []).length ? d.applications.map((a) => `
            <div class="list-row"><div class="grow"><div class="t">${esc(a.school)} <span class="small muted">${esc(a.major)}</span></div>
              <div class="s">截止 ${esc(a.deadline || '-')} · 材料 ${esc(a.material_status)}</div></div>
              <span class="badge ${a.material_status === '已完成' ? 'success' : 'warn'}">${esc(a.pre_status)}</span></div>`).join('') : emptyBox('暂无申请记录')}
        </div>
      </div>
    </div>

    <div class="panel mt-16" style="box-shadow:none">
      <div class="panel-head"><h3>最近工具调用</h3><span class="spacer small muted">可追溯 Agent 的每一次判定</span></div>
      <div class="panel-body">
        ${(d.tool_logs || []).length ? d.tool_logs.map((t) => `
          <div class="list-row"><span class="badge ${t.ok ? 'success' : 'danger'}">${t.ok ? '成功' : '失败'}</span>
            <div class="grow"><div class="t">${esc(t.tool)}</div><div class="s">${esc(t.summary)}</div></div>
            <span class="small muted">${t.duration_ms} ms · ${esc(t.created_at)}</span></div>`).join('') : emptyBox('暂无调用记录')}
      </div>
    </div>

    ${pending ? `
    <div class="decision-box">
      <div class="decision-options">
        <label><input type="radio" name="decision" value="approved" checked /><span>复核通过</span></label>
        <label><input type="radio" name="decision" value="returned" /><span>退回补充</span></label>
        <label><input type="radio" name="decision" value="rejected" /><span>不通过</span></label>
      </div>
      <div class="field"><label>结论（会展示给学生）</label><input id="dConclusion" placeholder="例如：符合推免基本条件，可按学院细则继续申报" /></div>
      <div class="field"><label>复核意见</label><textarea id="dComment" rows="3" placeholder="指出依据、需要补充的材料或不予通过的原因"></textarea></div>
    </div>` : `
    <div class="decision-box">
      <div class="small muted mb-8">该任务已由 ${esc(r.reviewer_name || '老师')} 于 ${esc(r.reviewed_at)} 处理。</div>
      <div class="field"><label>结论</label><div style="font-weight:700">${esc(r.conclusion || '-')}</div></div>
      <div class="field"><label>意见</label><div class="muted">${esc(r.comment || '-')}</div></div>
    </div>`}
  `;

  const mask = openModal({
    title: r.title,
    wide: true,
    body,
    footer: pending
      ? `<button class="btn ghost" data-cancel>稍后处理</button><button class="btn" data-submit>提交复核结论</button>`
      : '<button class="btn ghost" data-cancel>关闭</button>',
  });
  mask.querySelector('[data-cancel]').onclick = () => mask.remove();

  if (pending) {
    mask.querySelector('[data-submit]').onclick = async () => {
      const decision = mask.querySelector('input[name="decision"]:checked').value;
      const conclusion = mask.querySelector('#dConclusion').value.trim();
      const comment = mask.querySelector('#dComment').value.trim();
      if (!conclusion && decision !== 'approved') { toast('请填写结论，便于学生理解', 'warn'); return; }
      try {
        await api(`/api/teacher/reviews/${r.id}/decision`, { method: 'POST', body: { decision, conclusion, comment } });
        mask.remove();
        toast(`已${STATUS_TEXT[decision] || '提交'}`, 'ok');
        teacherReviews();
      } catch (err) { toast(err.message, 'err'); }
    };
  }
}

/* ---------------- 概览 ---------------- */
export async function teacherDashboard() {
  setView(viewHead('概览', '正在加载…'));
  let d;
  try { d = await api('/api/teacher/overview'); } catch (err) { setView(viewHead('概览', '') + emptyBox(err.message)); return; }
  const s = d.stats;
  const recent = d.recent.length ? d.recent.map((r) => `
    <div class="review-item" data-review="${r.id}">
      <div class="top">${priorityBadge(r.priority)}<span class="tt">${esc(r.title)}</span><span class="spacer"></span>
        <span class="small muted">${esc(r.created_at)}</span></div>
      <div class="meta"><span>类型：${esc(REVIEW_TYPE[r.type] || r.type)}</span><span>学生：${esc(r.student_name)}（${esc(r.student_major)}）</span></div>
    </div>`).join('') : emptyBox('当前没有待复核任务', '☑');

  setView(`
    ${viewHead('升学指导工作台', '资格结论、风险等级与陈述定稿由你终审', '<button class="btn" data-go="teacher/reviews">进入复核队列</button>')}
    <div class="grid-stats">
      ${statCard(s.pending, '待复核任务', `其中 P0 高风险 ${s.high_priority} 条`)}
      ${statCard(s.approved_today, '今日已处理', '含通过 / 退回 / 不通过')}
      ${statCard(s.students, '在册学生', '含已提交申请')}
      ${statCard(s.tasks, 'Agent 任务', `未读通知 ${s.unread}`)}
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><h3>待处理复核</h3><span class="spacer"></span><span class="badge warn">${s.pending} 条</span></div>
        <div class="panel-body"><div class="stack">${recent}</div></div>
      </div>
      <div class="stack">
        <div class="panel">
          <div class="panel-head"><h3>按类型分布</h3></div>
          <div class="panel-body">
            ${Object.entries(d.by_type).map(([k, v]) => `
              <div class="list-row"><div class="grow"><div class="t">${esc(REVIEW_TYPE[k] || k)}</div></div>
                <span class="badge ${v ? 'warn' : 'muted'}">${v} 条</span></div>`).join('')}
          </div>
        </div>
        <div class="panel">
          <div class="panel-head"><h3>快捷入口</h3></div>
          <div class="panel-body">
            <div class="quick-actions">
              <button class="qa-btn" data-go="teacher/students"><div class="k">◍</div><div class="n">学生档案</div><div class="d">查看本院学生申请</div></button>
              <button class="qa-btn" data-go="teacher/notes"><div class="k">✎</div><div class="n">政策解读</div><div class="d">维护门户内容</div></button>
              <button class="qa-btn" data-go="teacher/qa"><div class="k">✦</div><div class="n">问答记录</div><div class="d">查看 Agent 建议</div></button>
              <button class="qa-btn" data-go="teacher/export"><div class="k">⤓</div><div class="n">汇总导出</div><div class="d">生成 Excel 名单</div></button>
            </div>
          </div>
        </div>
      </div>
    </div>`);
  document.querySelectorAll('[data-review]').forEach((el) => { el.onclick = () => openReview(el.dataset.review); });
  bindGo();
}

/* ---------------- 复核队列 ---------------- */
export async function teacherReviews() {
  setView(viewHead('待复核任务', '正在加载…'));
  let status = 'pending';
  let type = '';

  const load = async () => {
    let d;
    try { d = await api(`/api/teacher/reviews?status=${status}&type=${type}`); } catch (err) { setView(viewHead('待复核任务', '') + emptyBox(err.message)); return; }
    const list = d.items.length ? d.items.map((r) => `
      <div class="review-item" data-review="${r.id}">
        <div class="top">${statusBadge(r.status)}${priorityBadge(r.priority)}<span class="tt">${esc(r.title)}</span>
          <span class="spacer"></span><span class="small muted">${esc(r.created_at)}</span></div>
        <div class="meta">
          <span>学生：${esc(r.student_name)}（${esc(r.student_major)}）</span>
          <span>类型：${esc(REVIEW_TYPE[r.type] || r.type)}</span>
          ${r.reviewer_name ? `<span>处理人：${esc(r.reviewer_name)}</span>` : ''}
          ${r.conclusion ? `<span>结论：${esc(r.conclusion)}</span>` : ''}
        </div>
      </div>`).join('') : emptyBox('这个筛选条件下没有任务', '☑');

    setView(`
      ${viewHead('待复核任务', '按优先级排序，点击任务查看学生档案与 Agent 依据',
        `<button class="btn ghost" id="exportBtn">导出复核汇总</button>`)}
      <div class="filter-row">
        <div class="tabs" id="statusTabs">
          ${[['pending', '待复核'], ['approved', '已通过'], ['returned', '已退回'], ['all', '全部']].map(([v, t]) => `<button data-status="${v}" class="${status === v ? 'active' : ''}">${t}</button>`).join('')}
        </div>
        <select id="typeFilter">
          ${[['', '全部类型'], ['eligibility', '资格判定'], ['risk', '风险复核'], ['statement', '陈述定稿']].map(([v, t]) => `<option value="${v}" ${type === v ? 'selected' : ''}>${t}</option>`).join('')}
        </select>
        <span class="spacer"></span>
        <span class="small muted">共 ${d.items.length} 条</span>
      </div>
      <div class="stack">${list}</div>`);

    document.querySelectorAll('#statusTabs [data-status]').forEach((btn) => {
      btn.onclick = () => { status = btn.dataset.status; load(); };
    });
    document.querySelector('#typeFilter').onchange = (e) => { type = e.target.value; load(); };
    document.querySelectorAll('[data-review]').forEach((el) => { el.onclick = () => openReview(el.dataset.review); });
    document.querySelector('#exportBtn').onclick = () => teacherExport('reviews');
  };
  load();
}

/* ---------------- 学生查看 ---------------- */
export async function teacherStudents() {
  setView(viewHead('学生申请', '正在加载…'));
  let q = '';
  let major = '';
  const load = async () => {
    let d;
    try { d = await api(`/api/teacher/students?q=${encodeURIComponent(q)}&major=${encodeURIComponent(major)}`); } catch (err) { setView(viewHead('学生申请', '') + emptyBox(err.message)); return; }
    const rows = d.items.map((s) => `
      <tr data-student="${s.id}" style="cursor:pointer">
        <td><b>${esc(s.name)}</b><div class="small muted">${esc(s.student_no)}</div></td>
        <td>${esc(s.major)}<div class="small muted">${esc(s.class_name)}</div></td>
        <td class="num">${s.gpa || '-'}</td>
        <td class="num">${esc(s.rank)}</td>
        <td class="num">${s.bonus}</td>
        <td>${s.materials_ready}/${s.materials_total}</td>
        <td>${s.pending_reviews ? `<span class="badge warn">${s.pending_reviews}</span>` : '<span class="badge success">0</span>'}</td>
      </tr>`).join('') || '<tr><td colspan="7" class="empty">没有匹配的学生</td></tr>';

    setView(`
      ${viewHead('学生申请', '查看本院学生的档案、材料与复核记录',
        '<button class="btn ghost" id="exportStudents">导出学生汇总</button>')}
      <div class="filter-row">
        <input id="qInput" placeholder="搜索姓名 / 学号 / 专业" value="${esc(q)}" style="min-width:240px" />
        <select id="majorFilter">
          <option value="">全部专业</option>
          ${(d.majors || []).map((m) => `<option ${major === m ? 'selected' : ''}>${esc(m)}</option>`).join('')}
        </select>
      </div>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>学生</th><th>专业 / 班级</th><th>绩点</th><th>排名</th><th>加分</th><th>材料</th><th>待复核</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>`);

    const input = document.querySelector('#qInput');
    input.onkeydown = (e) => { if (e.key === 'Enter') { q = input.value.trim(); load(); } };
    document.querySelector('#majorFilter').onchange = (e) => { major = e.target.value; load(); };
    document.querySelector('#exportStudents').onclick = () => teacherExport('students');
    document.querySelectorAll('[data-student]').forEach((tr) => {
      tr.onclick = () => openStudent(tr.dataset.student);
    });
  };
  load();
}

async function openStudent(id) {
  let d;
  try { d = await api(`/api/teacher/students/${id}`); } catch (err) { toast(err.message, 'err'); return; }
  const s = d.student;
  const body = `
    <div class="flex items-center gap-8 mb-16">
      <span class="badge">${esc(s.major)}</span><span class="badge muted">${esc(s.class_name)}</span>
      <span class="small muted">${esc(s.student_no)} · ${esc(s.email || '')}</span>
    </div>
    <div class="grid-2 even">
      <div class="panel" style="box-shadow:none"><div class="panel-head"><h3>推免档案</h3></div>
        <div class="panel-body">${profileRows(d.profile)}</div></div>
      <div class="panel" style="box-shadow:none"><div class="panel-head"><h3>复核记录</h3></div>
        <div class="panel-body">${d.reviews.length ? d.reviews.map((r) => `
          <div class="list-row"><div class="grow"><div class="t">${esc(r.title)}</div><div class="s">${esc(r.created_at)}</div></div>
          ${statusBadge(r.status)}</div>`).join('') : emptyBox('暂无记录')}</div></div>
    </div>
    <div class="grid-2 even mt-16">
      <div class="panel" style="box-shadow:none"><div class="panel-head"><h3>材料</h3></div>
        <div class="panel-body">${d.materials.map((m) => `<div class="list-row"><div class="grow"><div class="t">${esc(m.name)}</div></div>${statusBadge(m.status)}</div>`).join('')}</div></div>
      <div class="panel" style="box-shadow:none"><div class="panel-head"><h3>Agent 任务</h3></div>
        <div class="panel-body">${d.tasks.length ? d.tasks.map((t) => `
          <div class="list-row"><div class="grow"><div class="t">${esc(t.title)}</div><div class="s">${esc(t.created_at)}</div></div>${statusBadge(t.status)}</div>`).join('') : emptyBox('暂无任务')}</div></div>
    </div>`;
  openModal({ title: `${s.name} · 学生详情`, wide: true, body, footer: '<button class="btn ghost" data-cancel>关闭</button>' })
    .querySelector('[data-cancel]').onclick = (e) => e.target.closest('.modal-mask').remove();
}

/* ---------------- 政策解读维护 ---------------- */
export async function teacherNotes() {
  setView(viewHead('政策解读维护', '正在加载…'));
  const load = async () => {
    let d;
    try { d = await api('/api/teacher/notes'); } catch (err) { setView(viewHead('政策解读维护', '') + emptyBox(err.message)); return; }
    const cards = d.items.map((n) => `
      <div class="panel">
        <div class="panel-head">
          <span class="badge ${n.published ? 'success' : 'muted'}">${n.published ? '已发布' : '草稿'}</span>
          <h3>${esc(n.title)}</h3><span class="spacer"></span>
          <button class="btn ghost sm" data-edit-note="${n.id}">编辑</button>
          <button class="btn ghost sm" data-del-note="${n.id}">删除</button>
        </div>
        <div class="panel-body">
          <div class="small muted mb-8">${esc(n.category)} · ${esc(n.author)} · 浏览 ${n.views} · ${esc(n.updated_at)}</div>
          <p class="muted mb-0">${esc(n.summary || '')}</p>
        </div>
      </div>`).join('') || emptyBox('还没有内容');

    setView(`
      ${viewHead('政策解读维护', '发布后同步展示在公共门户的升学指南与政策解读版块',
        '<button class="btn" id="newNote">+ 新建内容</button>')}
      <div class="stack">${cards}</div>`);

    document.querySelector('#newNote').onclick = () => editNote(null);
    document.querySelectorAll('[data-edit-note]').forEach((btn) => {
      btn.onclick = () => editNote(d.items.find((x) => x.id === Number(btn.dataset.editNote)));
    });
    document.querySelectorAll('[data-del-note]').forEach((btn) => {
      btn.onclick = async () => {
        if (!(await confirmBox('确定删除这条内容？', { danger: true }))) return;
        try { await api(`/api/teacher/notes/${btn.dataset.delNote}`, { method: 'DELETE' }); toast('已删除', 'ok'); load(); } catch (err) { toast(err.message, 'err'); }
      };
    });
  };

  const editNote = (note) => {
    const mask = openModal({
      title: note ? '编辑内容' : '新建内容',
      wide: true,
      body: `<form id="noteForm">
        <div class="form-grid">
          <div class="field span-2"><label>标题</label><input name="title" value="${esc(note?.title || '')}" required /></div>
          <div class="field"><label>分类</label><select name="category">
            ${['政策解读', '升学指南', '院校信息'].map((v) => `<option ${note?.category === v ? 'selected' : ''}>${v}</option>`).join('')}
          </select></div>
          <div class="field"><label>发布状态</label><select name="published">
            <option value="true" ${note?.published !== false ? 'selected' : ''}>发布</option>
            <option value="false" ${note?.published === false ? 'selected' : ''}>草稿</option>
          </select></div>
          <div class="field span-2"><label>摘要</label><input name="summary" value="${esc(note?.summary || '')}" /></div>
          <div class="field span-2"><label>正文</label><textarea name="content" rows="14">${esc(note?.content || '')}</textarea></div>
        </div>
      </form>`,
      footer: `<button class="btn ghost" data-cancel>取消</button><button class="btn" data-save>保存</button>`,
    });
    mask.querySelector('[data-cancel]').onclick = () => mask.remove();
    mask.querySelector('[data-save]').onclick = async () => {
      const f = mask.querySelector('#noteForm');
      const body = {
        title: f.title.value.trim(), category: f.category.value, summary: f.summary.value.trim(),
        content: f.content.value, published: f.published.value === 'true',
      };
      if (!body.title) { toast('请填写标题', 'warn'); return; }
      try {
        if (note) await api(`/api/teacher/notes/${note.id}`, { method: 'PATCH', body });
        else await api('/api/teacher/notes', { method: 'POST', body });
        mask.remove();
        toast('已保存', 'ok');
        load();
      } catch (err) { toast(err.message, 'err'); }
    };
  };

  load();
}

/* ---------------- 问答与建议 ---------------- */
export async function teacherQA() {
  setView(viewHead('问答与建议', '正在加载…'));
  let d;
  try { d = await api('/api/teacher/qa'); } catch (err) { setView(viewHead('问答与建议', '') + emptyBox(err.message)); return; }
  const taskRows = d.tasks.map((t) => `
    <tr>
      <td><b>${esc(t.student_name || '-')}</b></td>
      <td>${esc(t.title)}</td>
      <td><span class="badge muted">${esc(t.type)}</span></td>
      <td>${statusBadge(t.status)}</td>
      <td class="muted small">${esc(t.created_at)}</td>
    </tr>`).join('') || '<tr><td colspan="5" class="empty">暂无任务</td></tr>';
  const logRows = d.tool_logs.map((t) => `
    <tr><td>${esc(t.tool)}</td><td>${esc(t.user || '-')}</td>
      <td><span class="badge ${t.ok ? 'success' : 'danger'}">${t.ok ? '成功' : '失败'}</span></td>
      <td class="num">${t.duration_ms} ms</td><td class="muted small">${esc(t.created_at)}</td></tr>`).join('')
    || '<tr><td colspan="5" class="empty">暂无调用</td></tr>';

  setView(`
    ${viewHead('问答与建议', '学生与 Agent 的每一次交互、每一次工具调用都可追溯')}
    <div class="stack">
      <div class="panel">
        <div class="panel-head"><h3>最近 Agent 任务</h3><span class="spacer small muted">共 ${d.tasks.length} 条</span></div>
        <div class="panel-body flush"><div class="table-wrap" style="border:none">
          <table class="data"><thead><tr><th>学生</th><th>任务</th><th>类型</th><th>状态</th><th>时间</th></tr></thead>
          <tbody>${taskRows}</tbody></table>
        </div></div>
      </div>
      <div class="panel">
        <div class="panel-head"><h3>最近工具调用</h3><span class="spacer small muted">MCP 服务调用日志</span></div>
        <div class="panel-body flush"><div class="table-wrap" style="border:none">
          <table class="data"><thead><tr><th>工具</th><th>学生</th><th>结果</th><th>耗时</th><th>时间</th></tr></thead>
          <tbody>${logRows}</tbody></table>
        </div></div>
      </div>
    </div>`);
}

/* ---------------- 汇总导出 ---------------- */
export async function teacherExport(preset = '') {
  setView(`
    ${viewHead('汇总导出', '用 MCP 的 export_table 生成规范 Excel，可交给学院归档')}
    <div class="grid-2 even">
      <div class="panel">
        <div class="panel-head"><h3>学生资格汇总</h3></div>
        <div class="panel-body">
          <p class="muted">包含姓名、学号、专业、绩点、加分、排名、材料完成度与待复核数量。</p>
          <button class="btn" data-export="students">生成并下载</button>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head"><h3>复核任务汇总</h3></div>
        <div class="panel-body">
          <p class="muted">包含任务类型、优先级、状态、结论、意见与处理时间，用于过程留痕。</p>
          <button class="btn" data-export="reviews">生成并下载</button>
        </div>
      </div>
    </div>
    <div id="exportResult" class="mt-16"></div>`);

  document.querySelectorAll('[data-export]').forEach((btn) => {
    btn.onclick = () => runExport(btn.dataset.export);
  });
  if (preset) runExport(preset);
}

async function runExport(type) {
  const box = document.getElementById('exportResult') || document.querySelector('.view');
  box.innerHTML = '<div class="panel"><div class="panel-body"><span class="spinner dark"></span> 正在生成 Excel…</div></div>';
  try {
    const d = await api(`/api/teacher/export?type=${type}`);
    const f = d.file;
    box.innerHTML = `<div class="panel"><div class="panel-body">
      <div class="flex items-center gap-12">
        <div class="fi" style="width:38px;height:38px;border-radius:10px;background:#e6f6ef;color:#0f8a5f;display:grid;place-items:center">⤓</div>
        <div><div style="font-weight:700">${esc(f.file_name)}</div><div class="small muted">${f.row_count} 行 · 已由 MCP 工具生成</div></div>
        <span class="spacer"></span>
        <button class="btn" data-dl="${esc(f.download_url)}" data-name="${esc(f.file_name)}">下载</button>
      </div>
    </div></div>`;
  } catch (err) {
    box.innerHTML = `<div class="panel"><div class="panel-body">${emptyBox(err.message)}</div></div>`;
  }
}
