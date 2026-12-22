// 学生工作台视图
import { api } from '../core.js';
import { go, state } from '../state.js';
import {
  attachCard, bindGo, bindToolChips, emptyBox, esc, md, openModal, priorityBadge,
  profileRows, progressBar, renderResult, setView, statCard, statusBadge,
  toolChips, toast, viewHead, confirmBox,
} from '../ui.js';

const $ = (sel) => document.querySelector(sel);

function bindAgentButtons(root = document) {
  root.querySelectorAll('[data-agent]').forEach((btn) => {
    if (btn.dataset.bound) return;
    btn.dataset.bound = '1';
    btn.addEventListener('click', () => {
      state.pendingAction = btn.dataset.agent;
      state.pendingParams = btn.dataset.params ? JSON.parse(decodeURIComponent(btn.dataset.params)) : null;
      go('student/agent');
    });
  });
}

function actionButtons() {
  return [
    { agent: 'eligibility', icon: '✓', name: '资格自评', desc: '逐条判定 7 项基本条件' },
    { agent: 'rank', icon: '↗', name: '排名测算', desc: '综合分、入围线与擦边分析' },
    { agent: 'material', icon: '☰', name: '材料核对', desc: 'P0 / P1 / P2 缺口清单' },
    { agent: 'risk', icon: '!', name: '风险扫描', desc: '截止时间与考核冲突' },
    { agent: 'eligibility_file', icon: '⤓', name: '资格自评表', desc: '生成 Excel 并下载' },
    { agent: 'statement', icon: '✎', name: '个人陈述', desc: '生成 Word 初稿' },
  ];
}

/* ---------------- 概览 ---------------- */
export async function studentDashboard() {
  setView(viewHead('概览', '正在加载…'));
  let d;
  try {
    d = await api('/api/student/overview');
  } catch (err) {
    setView(viewHead('概览', '') + emptyBox(err.message));
    return;
  }
  const hour = new Date().getHours();
  const greet = hour < 12 ? '早上好' : hour < 18 ? '下午好' : '晚上好';
  const u = d.user;
  const s = d.stats;

  const deadlineRows = d.deadlines.length ? d.deadlines.map((x) => `
    <div class="list-row">
      <div class="grow">
        <div class="t">${esc(x.school)} <span class="small muted">${esc(x.major)}</span></div>
        <div class="s">材料状态：${esc(x.status)}</div>
      </div>
      <span class="spacer"></span>
      <span class="badge ${x.days_left <= 7 ? 'danger' : x.days_left <= 21 ? 'warn' : 'muted'}">${esc(x.deadline)} · ${x.days_left < 0 ? '已过期' : `剩 ${x.days_left} 天`}</span>
    </div>`).join('') : emptyBox('还没有填写目标院校截止时间', '◎');

  const reviewRows = d.recent_reviews.length ? d.recent_reviews.map((r) => `
    <div class="list-row">
      <div class="grow">
        <div class="t">${esc(r.title)}</div>
        <div class="s">${esc(r.created_at)} · ${esc({ eligibility: '资格判定', risk: '风险复核', statement: '陈述定稿' }[r.type] || r.type)}</div>
      </div>
      ${statusBadge(r.status)}
    </div>`).join('') : emptyBox('暂无复核记录', '☑');

  const fileRows = d.recent_files.length ? d.recent_files.map((f) => `
    <div class="list-row">
      <div class="grow"><div class="t">${esc(f.filename)}</div><div class="s">${esc(f.created_at)}</div></div>
      <button class="btn ghost sm" data-dl="${esc(f.download_url)}" data-name="${esc(f.filename)}">下载</button>
    </div>`).join('') : emptyBox('还没有生成文件', '⤓');

  setView(`
    ${viewHead(`${greet}，${u.name}`, `${esc(u.college)} · ${esc(u.major)} · ${esc(u.class_name)}`,
      `<button class="btn ghost" data-go="student/profile">完善档案</button>
       <button class="btn" data-go="student/agent">进入智能问答</button>`)}
    <div class="grid-stats">
      ${statCard(`${d.completeness}<small>%</small>`, '档案完整度', d.missing_fields.length ? `待补充：${d.missing_fields.join('、')}` : '信息已齐全')}
      ${statCard(`${s.materials_ready}<small>/${s.materials_total}</small>`, '材料已备齐', 'P0 材料优先办理')}
      ${statCard(s.pending_reviews, '待复核任务', `通知未读 ${s.unread}`)}
      ${statCard(s.files, '已生成文件', 'Excel / Word 可下载')}
    </div>

    <div class="panel mb-16">
      <div class="panel-head"><h3>常用动作</h3><span class="spacer small muted">数字判定与文件生成全部由 MCP 工具完成</span></div>
      <div class="panel-body">
        <div class="quick-actions">
          ${actionButtons().map((a) => `
            <button class="qa-btn" data-agent="${a.agent}">
              <div class="k">${a.icon}</div>
              <div class="n">${a.name}</div>
              <div class="d">${a.desc}</div>
            </button>`).join('')}
        </div>
      </div>
    </div>

    <div class="grid-2">
      <div class="stack">
        <div class="panel">
          <div class="panel-head"><h3>关键时间节点</h3><span class="spacer"></span><button class="btn ghost sm" data-go="student/applications">申请追踪</button></div>
          <div class="panel-body">${deadlineRows}</div>
        </div>
        <div class="panel">
          <div class="panel-head"><h3>最近复核</h3><span class="spacer"></span><button class="btn ghost sm" data-go="student/reviews">全部记录</button></div>
          <div class="panel-body">${reviewRows}</div>
        </div>
      </div>
      <div class="stack">
        <div class="panel">
          <div class="panel-head"><h3>档案速览</h3><span class="spacer"></span><button class="btn ghost sm" data-go="student/profile">编辑</button></div>
          <div class="panel-body">
            ${progressBar(d.completeness)}
            <div class="small muted mt-8">完整度 ${d.completeness}%${d.missing_fields.length ? ` · 还差 ${d.missing_fields.join('、')}` : ''}</div>
            <div class="form-grid mt-16">
              <div class="field" style="margin-bottom:8px"><label>平均学分绩点</label><div style="font-weight:800;color:#16324f;font-size:20px">${d.profile.gpa || '-'}</div></div>
              <div class="field" style="margin-bottom:8px"><label>专业排名</label><div style="font-weight:800;color:#16324f;font-size:20px">${d.profile.rank_in_major ? `${d.profile.rank_in_major}/${d.profile.major_total}` : '-'}</div></div>
              <div class="field" style="margin-bottom:8px"><label>英语</label><div style="font-weight:700;color:#16324f">${esc((d.profile.english_type || '').toUpperCase())} ${d.profile.english_score || '-'}</div></div>
              <div class="field" style="margin-bottom:8px"><label>综合加分</label><div style="font-weight:700;color:#16324f">${d.profile.bonus_score || 0}</div></div>
            </div>
          </div>
        </div>
        <div class="panel">
          <div class="panel-head"><h3>最近文件</h3><span class="spacer"></span><button class="btn ghost sm" data-go="student/files">文件中心</button></div>
          <div class="panel-body">${fileRows}</div>
        </div>
      </div>
    </div>`);

  bindGo();
  bindAgentButtons();
}

/* ---------------- 我的档案 ---------------- */
export async function studentProfile() {
  setView(viewHead('我的档案', '正在加载…'));
  let d;
  try {
    d = await api('/api/student/profile');
  } catch (err) {
    setView(viewHead('我的档案', '') + emptyBox(err.message));
    return;
  }
  const p = d.profile;
  const u = d.user;
  const missing = [];
  if (!p.gpa) missing.push('平均学分绩点');
  if (!p.min_course_gpa) missing.push('单门最低绩点');
  if (!p.general_credits) missing.push('通识公选学分');
  if (!p.dev_rank_percent || p.dev_rank_percent >= 100) missing.push('发展素质排名');
  if (!p.english_score) missing.push('英语成绩');
  const completeness = Math.round((1 - missing.length / 5) * 100);

  const numField = (name, label, value, hint = '', step = '0.01') => `
    <div class="field"><label>${label}${hint ? ` <span class="muted small">/ ${hint}</span>` : ''}</label>
      <input type="number" step="${step}" name="${name}" value="${value ?? ''}" /></div>`;

  setView(`
    ${viewHead('我的档案', '档案是所有判定与测算的唯一输入，请按教务系统真实数据填写',
      '<button class="btn" id="saveProfile">保存档案</button>')}
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><h3>学业与推免信息</h3></div>
        <div class="panel-body">
          <form id="profileForm">
            <div class="form-grid">
              ${numField('gpa', '平均学分绩点', p.gpa, '≥ 3.00')}
              ${numField('min_course_gpa', '单门课程最低绩点', p.min_course_gpa, '≥ 1.00')}
              ${numField('failed_courses', '首次考核不及格门数', p.failed_courses, '≤ 2', '1')}
              ${numField('general_credits', '通识公选学分', p.general_credits, '≥ 10')}
              ${numField('math_gpa', '高等数学绩点', p.math_gpa, '理工类 ≥ 3.00')}
              ${numField('dev_rank_percent', '发展素质测评排名', p.dev_rank_percent, '填百分比数值')}
              ${numField('english_score', '英语分数', p.english_score, '四级/六级 425', '1')}
              ${numField('bonus_score', '综合加分（0-5）', p.bonus_score, '按学院细则折算')}
              ${numField('rank_in_major', '专业排名', p.rank_in_major, '', '1')}
              ${numField('major_total', '专业总人数', p.major_total, '', '1')}
              <div class="field"><label>英语类型</label>
                <select name="english_type">
                  ${[['cet4', '英语四级 CET-4'], ['cet6', '英语六级 CET-6'], ['school', '学校英语水平考试'], ['ielts', '雅思 IELTS'], ['toefl', '托福 TOEFL'], ['none', '暂无']]
                    .map(([v, t]) => `<option value="${v}" ${p.english_type === v ? 'selected' : ''}>${t}</option>`).join('')}
                </select>
              </div>
            </div>
            <div class="flex gap-12 wrap" style="margin:4px 0 16px">
              <label class="switch"><input type="checkbox" name="integrity_ok" ${p.integrity_ok ? 'checked' : ''} /> 无作弊 / 违纪记录</label>
              <label class="switch"><input type="checkbox" name="health_ok" ${p.health_ok ? 'checked' : ''} /> 身心健康</label>
              <label class="switch"><input type="checkbox" name="has_research_or_award" ${p.has_research_or_award ? 'checked' : ''} /> 有大创 / 论文 / 省级竞赛</label>
            </div>

            <fieldset class="fieldset">
              <legend>目标院校</legend>
              <div id="targetList" class="stack" style="gap:10px"></div>
              <button type="button" class="btn ghost sm mt-8" id="addTarget">+ 添加目标院校</button>
            </fieldset>

            <div class="flex gap-12 items-center">
              <button type="submit" class="btn">保存档案</button>
              <span class="small muted">保存后可用最新数据做资格判定与排名测算</span>
            </div>
          </form>
        </div>
      </div>

      <div class="stack">
        <div class="panel">
          <div class="panel-head"><h3>档案完整度</h3></div>
          <div class="panel-body">
            <div class="flex items-center gap-12 mb-8"><b style="font-size:24px;color:#16324f">${completeness}%</b>${progressBar(completeness, true)}</div>
            <div class="small muted">${missing.length ? `待补充：${missing.join('、')}` : '档案已完整，可以开始资格判定。'}</div>
            <div class="flex gap-8 mt-16">
              <button class="btn ghost sm" data-agent="eligibility">立即资格自评</button>
              <button class="btn ghost sm" data-agent="rank">排名测算</button>
            </div>
          </div>
        </div>
        <div class="panel">
          <div class="panel-head"><h3>账号信息</h3></div>
          <div class="panel-body">
            <form id="accountForm">
              <div class="form-grid">
                <div class="field"><label>姓名</label><input name="name" value="${esc(u.name)}" /></div>
                <div class="field"><label>学号</label><input name="student_no" value="${esc(u.student_no)}" /></div>
                <div class="field"><label>学院</label><input name="college" value="${esc(u.college)}" /></div>
                <div class="field"><label>专业</label><input name="major" value="${esc(u.major)}" /></div>
                <div class="field"><label>班级</label><input name="class_name" value="${esc(u.class_name)}" /></div>
                <div class="field"><label>邮箱</label><input name="email" value="${esc(u.email)}" /></div>
              </div>
              <button type="submit" class="btn ghost sm">保存账号信息</button>
            </form>
          </div>
        </div>
        ${p.transcript_text ? `
        <div class="panel">
          <div class="panel-head"><h3>成绩单原文</h3><span class="spacer"></span><button class="btn ghost sm" data-go="student/transcript">重新解析</button></div>
          <div class="panel-body"><div class="snapshot"><pre>${esc(p.transcript_text)}</pre></div></div>
        </div>` : ''}
      </div>
    </div>`);

  const targetList = $('#targetList');
  const addTargetRow = (t = {}) => {
    const row = document.createElement('div');
    row.className = 'flex gap-8 items-center';
    row.innerHTML = `
      <input class="t-school" placeholder="院校" value="${esc(t.school || '')}" style="flex:1;border:1px solid #e3e8f0;border-radius:9px;padding:8px 10px" />
      <input class="t-major" placeholder="专业 / 方向" value="${esc(t.major || '')}" style="flex:1.2;border:1px solid #e3e8f0;border-radius:9px;padding:8px 10px" />
      <input class="t-deadline" type="date" value="${esc(t.deadline || '')}" style="border:1px solid #e3e8f0;border-radius:9px;padding:7px 10px" />
      <button type="button" class="btn ghost sm" data-remove>删除</button>`;
    row.querySelector('[data-remove]').onclick = () => row.remove();
    targetList.appendChild(row);
  };
  (p.targets || []).forEach(addTargetRow);
  if (!(p.targets || []).length) addTargetRow();
  $('#addTarget').onclick = () => addTargetRow();

  const collect = () => {
    const f = $('#profileForm');
    const num = (name) => Number(f[name].value || 0);
    return {
      gpa: num('gpa'),
      min_course_gpa: num('min_course_gpa'),
      failed_courses: Number(f.failed_courses.value || 0),
      general_credits: num('general_credits'),
      math_gpa: num('math_gpa'),
      dev_rank_percent: num('dev_rank_percent'),
      english_type: f.english_type.value,
      english_score: num('english_score'),
      bonus_score: num('bonus_score'),
      rank_in_major: Number(f.rank_in_major.value || 0),
      major_total: Number(f.major_total.value || 0),
      integrity_ok: f.integrity_ok.checked,
      health_ok: f.health_ok.checked,
      has_research_or_award: f.has_research_or_award.checked,
      targets: [...targetList.querySelectorAll('.flex')].map((row) => ({
        school: row.querySelector('.t-school').value.trim(),
        major: row.querySelector('.t-major').value.trim(),
        deadline: row.querySelector('.t-deadline').value,
      })).filter((t) => t.school),
    };
  };

  const save = async () => {
    try {
      await api('/api/student/profile', { method: 'PUT', body: collect() });
      toast('档案已保存', 'ok');
      studentProfile();
    } catch (err) { toast(err.message, 'err'); }
  };
  $('#profileForm').addEventListener('submit', (e) => { e.preventDefault(); save(); });
  $('#saveProfile').onclick = save;

  $('#accountForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      await api('/api/student/account', {
        method: 'PUT',
        body: {
          name: f.name.value.trim(), student_no: f.student_no.value.trim(),
          college: f.college.value.trim(), major: f.major.value.trim(),
          class_name: f.class_name.value.trim(), email: f.email.value.trim(),
        },
      });
      toast('账号信息已更新', 'ok');
      const me = await api('/api/auth/me');
      state.user = me.user;
      document.getElementById('userName').textContent = me.user.name;
      document.getElementById('avatar').textContent = me.user.name.slice(0, 1);
    } catch (err) { toast(err.message, 'err'); }
  });

  bindGo();
  bindAgentButtons();
}

/* ---------------- 资格自评 ---------------- */
function renderEligibility(data) {
  const items = data.items || [];
  const passed = items.filter((i) => i.status === 'pass').length;
  const ok = data.eligible_basic;
  const rows = items.map((i) => {
    const flag = { pass: ['success', '达标'], fail: ['danger', '不达标'], warn: ['warn', '需关注'], unknown: ['muted', '待补充'] }[i.status] || ['muted', i.status];
    return `<tr>
      <td><span class="check-dot ${esc(i.status)}"></span>${esc(i.item)}</td>
      <td class="muted">${esc(i.requirement)}</td>
      <td><b>${esc(i.actual)}</b></td>
      <td><span class="badge ${flag[0]}">${flag[1]}</span></td>
      <td class="small muted">${esc(i.advice || i.basis || '')}</td>
    </tr>`;
  }).join('');
  const advice = items.filter((i) => i.status === 'fail' || i.status === 'unknown');
  return `
    <div class="result-head ${ok ? 'pass' : 'fail'}">
      <div class="big">${ok ? '✓' : '!'}</div>
      <div>
        <b>${esc(data.conclusion || (ok ? '符合推免基本条件' : '暂不符合推免基本条件'))}</b>
        <div class="sub">依据：${esc(data.basis_doc || '')}</div>
      </div>
      <div class="score">${passed}/${items.length}</div>
    </div>
    <div class="table-wrap">
      <table class="data">
        <thead><tr><th>检查项</th><th>政策要求</th><th>实际情况</th><th>判定</th><th>建议 / 依据</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
    ${advice.length ? `<div class="panel mt-16" style="box-shadow:none"><div class="panel-head"><h3>需要注意的项</h3></div><div class="panel-body">
      ${advice.map((i) => `<div class="list-row"><span class="check-dot ${esc(i.status)}"></span><div class="grow"><div class="t">${esc(i.item)}</div><div class="s">${esc(i.advice || i.requirement)}</div></div></div>`).join('')}
    </div></div>` : ''}
    <p class="small muted mt-16">${esc(data.disclaimer || '')} 资格结论已进入人工复核队列，最终以政策老师审核为准。</p>`;
}

export async function studentEligibility() {
  setView(viewHead('资格自评', '正在读取档案…'));
  try {
    const d = await api('/api/student/eligibility');
    setView(`
      ${viewHead('资格自评', '按《推免办法》基本条件逐条判定，边缘情况自动转老师复核',
        `<button class="btn ghost" data-go="student/profile">修改档案</button>
         <button class="btn" id="genReport">生成资格自评表</button>`)}
      <div id="eligResult">${renderEligibility(d.result)}</div>`);
    $('#genReport').onclick = async () => {
      state.pendingAction = 'eligibility_file';
      go('student/agent');
    };
  } catch (err) {
    setView(`
      ${viewHead('资格自评', '按《推免办法》基本条件逐条判定')}
      <div class="panel"><div class="panel-body">
        <div class="empty"><div class="big">◔</div>${esc(err.message)}<div class="mt-16"><button class="btn" data-go="student/profile">去完善档案</button></div></div>
      </div></div>`);
  }
  bindGo();
  bindToolChips();
}

/* ---------------- 排名测算 ---------------- */
export async function studentRank() {
  setView(`
    ${viewHead('排名测算', '按绩点与综合加分权重测算本专业排名、入围线与擦边提分空间')}
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><h3>测算参数</h3><span class="spacer small muted">默认取学院规则参数</span></div>
        <div class="panel-body">
          <div class="form-grid">
            <div class="field"><label>推免名额</label><input type="number" id="rSlots" value="8" min="1" /></div>
            <div class="field"><label>绩点权重（%）</label><input type="number" id="rGpaW" value="85" min="0" max="100" /></div>
            <div class="field"><label>综合加分权重（%）</label><input type="number" id="rBonusW" value="15" min="0" max="100" /></div>
            <div class="field"><label>导出测算表</label>
              <label class="switch"><input type="checkbox" id="rExport" checked /> 生成 Excel</label>
            </div>
          </div>
          <button class="btn" id="runRank">开始测算</button>
          <span class="small muted" style="margin-left:10px">数据来源：本专业已填写档案的同学</span>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head"><h3>测算说明</h3></div>
        <div class="panel-body small muted">
          <p>综合分 = 平均学分绩点 × 学业权重 + 综合加分 × 加分权重。</p>
          <p>排名为模拟测算，不代表学校正式结果；名额与加分细则以学院当年文件为准。</p>
          <p class="mb-0">测算结果会保存为 Agent 任务，老师可在工作台查看。</p>
        </div>
      </div>
    </div>
    <div id="rankResult" class="mt-16"></div>`);

  $('#runRank').onclick = async () => {
    const box = $('#rankResult');
    box.innerHTML = '<div class="panel"><div class="panel-body"><span class="spinner dark"></span> 正在测算…</div></div>';
    try {
      const res = await api(`/api/agent/chat`, {
        method: 'POST',
        body: { content: `按名额 ${$('#rSlots').value}、绩点权重 ${$('#rGpaW').value}%、加分权重 ${$('#rBonusW').value}% 帮我测算推免综合排名` },
      });
      const tool = (res.tool_calls || []).find((t) => t.tool === 'calc_recommend_rank');
      const data = tool?.data;
      if (!data) { box.innerHTML = renderResult(res); bindToolChips(box); return; }
      const mine = (data.ranking || []).find((r) => r.name === state.user?.name);
      const rows = (data.ranking || []).map((r) => `
        <tr style="${r.name === state.user?.name ? 'background:#f4f8ff' : ''}">
          <td class="num">${r.rank}</td>
          <td><b>${esc(r.name)}</b>${r.name === state.user?.name ? ' <span class="badge">我</span>' : ''}</td>
          <td class="num">${r.gpa}</td>
          <td class="num">${r.bonus}</td>
          <td class="num">${r.composite_score}</td>
          <td>${r.gap_to_cutoff === null || r.gap_to_cutoff === undefined ? '-' : r.gap_to_cutoff > 0 ? `+${r.gap_to_cutoff}` : r.gap_to_cutoff}</td>
          <td><span class="badge ${r.status === '预计入围' ? 'success' : r.status === '擦边候补' ? 'warn' : 'muted'}">${esc(r.status)}</span></td>
        </tr>`).join('');
      const borderline = (data.borderline_analysis || []).map((b) => `
        <div class="list-row"><div class="grow"><div class="t">第 ${b.rank} 名 · ${esc(b.name)}</div><div class="s">${esc(b.advice)}</div></div>
        <span class="badge ${b.feasible ? 'warn' : 'danger'}">${b.feasible ? '可追平' : '难度大'}</span></div>`).join('');
      const atts = (res.attachments || []).map(attachCard).join('');
      box.innerHTML = `
        <div class="panel">
          <div class="panel-head"><h3>测算结果</h3><span class="spacer"></span>
            <span class="badge muted">名额 ${data.model?.slots} · 权重 ${data.model?.gpa_weight}/${data.model?.bonus_weight}</span></div>
          <div class="panel-body">
            ${mine ? `<div class="result-head ${mine.status === '预计入围' ? 'pass' : 'fail'}">
              <div class="big">${mine.status === '预计入围' ? '✓' : '!'}</div>
              <div><b>第 ${mine.rank} 名 · ${esc(mine.status)}</b><div class="sub">综合分 ${mine.composite_score}${mine.gap_to_cutoff < 0 ? `，距入围线还差 ${Math.abs(mine.gap_to_cutoff)}` : ''}</div></div>
              <div class="score">${data.model?.cutoff_score ?? '-'}</div>
            </div>` : ''}
            <div class="table-wrap"><table class="data">
              <thead><tr><th>排名</th><th>姓名</th><th>绩点</th><th>加分</th><th>综合分</th><th>与入围线</th><th>状态</th></tr></thead>
              <tbody>${rows}</tbody>
            </table></div>
            ${borderline ? `<h3 style="font-size:14px;color:#16324f;margin:18px 0 8px">擦边学生提分空间</h3>${borderline}` : ''}
            ${atts}
            <p class="small muted mt-16 mb-0">${esc(data.disclaimer || '')}</p>
          </div>
        </div>`;
      bindToolChips(box);
    } catch (err) {
      box.innerHTML = emptyBox(err.message);
    }
  };
}

/* ---------------- 材料清单 ---------------- */
export async function studentMaterials() {
  setView(viewHead('材料清单', '正在加载…'));
  let d;
  try { d = await api('/api/student/materials'); } catch (err) { setView(viewHead('材料清单', '') + emptyBox(err.message)); return; }
  const items = d.items;
  const ready = items.filter((m) => m.status === 'ready').length;
  const pct = items.length ? Math.round((ready / items.length) * 100) : 0;
  const groups = ['P0', 'P1', 'P2'];
  const groupName = { P0: 'P0 硬性材料（先办）', P1: 'P1 常规材料', P2: 'P2 完善项' };
  const rows = groups.map((g) => {
    const list = items.filter((m) => m.priority === g);
    if (!list.length) return '';
    return `<tr><td colspan="5" style="background:#f8fafd;font-weight:700;color:#16324f">${groupName[g]}</td></tr>
      ${list.map((m) => `
        <tr>
          <td><b>${esc(m.name)}</b><div class="small muted">${esc(m.group)}</div></td>
          <td>${priorityBadge(m.priority)}</td>
          <td class="small muted">${esc(m.note)}</td>
          <td>
            <select class="cell-select" data-material="${m.id}">
              ${[['missing', '未准备'], ['preparing', '准备中'], ['ready', '已备齐']].map(([v, t]) => `<option value="${v}" ${m.status === v ? 'selected' : ''}>${t}</option>`).join('')}
            </select>
          </td>
          <td>${statusBadge(m.status)}</td>
        </tr>`).join('')}`;
  }).join('');

  setView(`
    ${viewHead('材料清单', '勾选状态会同步到材料核对与风险扫描',
      `<button class="btn ghost" data-agent="risk">风险扫描</button>
       <button class="btn" data-agent="material_file">生成材料清单</button>`)}
    <div class="panel mb-16">
      <div class="panel-body">
        <div class="flex items-center gap-12 mb-8"><b style="font-size:22px;color:#16324f">${ready}/${items.length}</b>
          <div style="flex:1">${progressBar(pct)}</div><span class="small muted">${pct}%</span></div>
        <div class="small muted">P0 材料最容易卡在盖章与流程排队，建议第一周内办完。</div>
      </div>
    </div>
    <div class="table-wrap">
      <table class="data">
        <thead><tr><th>材料</th><th>优先级</th><th>办理说明</th><th>状态</th><th></th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
    <div id="materialResult" class="mt-16"></div>`);

  document.querySelectorAll('[data-material]').forEach((sel) => {
    sel.addEventListener('change', async () => {
      try {
        await api(`/api/student/materials/${sel.dataset.material}`, { method: 'PATCH', body: { status: sel.value } });
        toast('材料状态已更新', 'ok');
        studentMaterials();
      } catch (err) { toast(err.message, 'err'); }
    });
  });
  bindAgentButtons();
}

/* ---------------- 成绩单解析 ---------------- */
export async function studentTranscript() {
  setView(`
    ${viewHead('成绩单解析', '粘贴成绩单文本，自动计算加权绩点并写回档案')}
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><h3>成绩单文本</h3><span class="spacer small muted">每行一门课程</span></div>
        <div class="panel-body">
          <div class="field"><textarea id="tsText" rows="14" placeholder="高等数学 5 3.3&#10;大学英语 3 3.5&#10;线性代数 3 2.8&#10;通识导论 1 3.7"></textarea></div>
          <div class="flex gap-12 items-center">
            <button class="btn" id="parseBtn">解析成绩单</button>
            <span class="small muted">支持空格、竖线、逗号分隔</span>
          </div>
        </div>
      </div>
      <div id="tsResult" class="stack">
        <div class="panel"><div class="panel-head"><h3>解析结果</h3></div><div class="panel-body">${emptyBox('解析后会显示加权绩点、最低单科与不及格门数', '⌘')}</div></div>
      </div>
    </div>`);

  $('#parseBtn').onclick = async () => {
    const text = $('#tsText').value.trim();
    if (!text) { toast('请先粘贴成绩单文本', 'warn'); return; }
    const box = $('#tsResult');
    box.innerHTML = '<div class="panel"><div class="panel-body"><span class="spinner dark"></span> 正在解析…</div></div>';
    try {
      const d = await api('/api/student/transcript', { method: 'POST', body: { text } });
      const r = d.result;
      const s = r.summary_for_check_eligibility || {};
      const courses = (r.courses || []).map((c) => `
        <tr><td>${esc(c.name)}</td><td class="num">${c.credits}</td><td class="num">${c.gpa}</td>
        <td>${(c.tags || []).map((t) => `<span class="badge muted">${esc(t)}</span>`).join(' ')}</td></tr>`).join('');
      box.innerHTML = `
        <div class="grid-stats" style="grid-template-columns:repeat(2,1fr)">
          ${statCard(s.avg_gpa ?? '-', '加权平均学分绩点', '要求 ≥ 3.00')}
          ${statCard(s.min_course_gpa ?? '-', '单门最低绩点', '要求 ≥ 1.00')}
          ${statCard(s.failed_courses ?? 0, '不及格门数', '不超过 2 门')}
          ${statCard(s.general_credits ?? 0, '通识公选学分', '要求 ≥ 10')}
        </div>
        <div class="panel">
          <div class="panel-head"><h3>识别到 ${r.course_count} 门课程</h3></div>
          <div class="panel-body flush"><div class="table-wrap" style="border:none"><table class="data">
            <thead><tr><th>课程</th><th>学分</th><th>绩点</th><th>标签</th></tr></thead><tbody>${courses}</tbody>
          </table></div></div>
        </div>
        <div class="panel"><div class="panel-body">
          <div class="flex gap-8 wrap">
            <button class="btn ghost sm" data-go="student/eligibility">去资格自评</button>
            <button class="btn ghost sm" data-agent="eligibility_file">生成资格自评表</button>
          </div>
          ${(r.warnings || []).length ? `<div class="small muted mt-16">${r.warnings.map((w) => `· ${esc(w)}`).join('<br />')}</div>` : ''}
        </div></div>`;
      bindGo(box);
      bindAgentButtons(box);
      toast('解析完成，已写回档案', 'ok');
    } catch (err) {
      box.innerHTML = `<div class="panel"><div class="panel-body">${emptyBox(err.message)}</div></div>`;
    }
  };
}

/* ---------------- 申请追踪 ---------------- */
const CAMP = ['未报名', '已报名', '已入营', '优营', '未入营'];
const PRE = ['未开始', '已报名', '复试中', '待录取', '未通过'];
const SYS = ['未填报', '已填报', '待录取', '已录取', '已放弃'];
const MAT = ['准备中', '待补充', '已完成'];

export async function studentApplications() {
  setView(viewHead('申请追踪', '正在加载…'));
  let d;
  try { d = await api('/api/student/applications'); } catch (err) { setView(viewHead('申请追踪', '') + emptyBox(err.message)); return; }
  const today = new Date();
  const days = (s) => {
    if (!s) return null;
    const t = new Date(s + 'T00:00:00');
    return Math.round((t - new Date(today.getFullYear(), today.getMonth(), today.getDate())) / 86400000);
  };
  const rows = d.items.map((a) => {
    const dl = days(a.deadline);
    return `<tr>
      <td><b>${esc(a.school)}</b><div class="small muted">${esc(a.major)}</div></td>
      <td><span class="badge gold">${esc(a.level)}</span></td>
      <td>${a.deadline ? `<b>${esc(a.deadline)}</b><div class="small ${dl <= 7 ? '' : 'muted'}" style="${dl <= 7 ? 'color:#c0392b' : ''}">${dl === null ? '' : dl < 0 ? '已过期' : `剩 ${dl} 天`}</div>` : '-'}</td>
      <td><select class="cell-select" data-apply="${a.id}" data-field="camp_status">${CAMP.map((v) => `<option ${a.camp_status === v ? 'selected' : ''}>${v}</option>`).join('')}</select></td>
      <td><select class="cell-select" data-apply="${a.id}" data-field="pre_status">${PRE.map((v) => `<option ${a.pre_status === v ? 'selected' : ''}>${v}</option>`).join('')}</select></td>
      <td><select class="cell-select" data-apply="${a.id}" data-field="system_status">${SYS.map((v) => `<option ${a.system_status === v ? 'selected' : ''}>${v}</option>`).join('')}</select></td>
      <td><select class="cell-select" data-apply="${a.id}" data-field="material_status">${MAT.map((v) => `<option ${a.material_status === v ? 'selected' : ''}>${v}</option>`).join('')}</select></td>
      <td><button class="btn ghost sm" data-edit="${a.id}">编辑</button>
          <button class="btn ghost sm" data-del="${a.id}">删除</button></td>
    </tr>`;
  }).join('') || `<tr><td colspan="8" class="empty">还没有目标院校，先添加一条</td></tr>`;

  setView(`
    ${viewHead('申请追踪', '夏令营 / 预推免 / 推免系统状态一处维护',
      `<button class="btn ghost" data-agent="tracker">生成追踪表</button><button class="btn" id="addApp">+ 新增院校</button>`)}
    <div class="table-wrap">
      <table class="data" style="min-width:900px">
        <thead><tr><th>院校 / 专业</th><th>层次</th><th>材料截止</th><th>夏令营</th><th>预推免</th><th>推免系统</th><th>材料</th><th>操作</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
    <div id="appResult" class="mt-16"></div>`);

  const formHTML = (a = {}) => `
    <div class="form-grid">
      <div class="field"><label>院校</label><input name="school" value="${esc(a.school || '')}" required /></div>
      <div class="field"><label>专业 / 方向</label><input name="major" value="${esc(a.major || '')}" /></div>
      <div class="field"><label>层次</label><select name="level">${['985', '211', '双一流', '普通院校', '本校'].map((v) => `<option ${a.level === v ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
      <div class="field"><label>材料截止</label><input type="date" name="deadline" value="${esc(a.deadline || '')}" /></div>
      <div class="field"><label>夏令营状态</label><select name="camp_status">${CAMP.map((v) => `<option ${a.camp_status === v ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
      <div class="field"><label>预推免状态</label><select name="pre_status">${PRE.map((v) => `<option ${a.pre_status === v ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
      <div class="field"><label>推免系统</label><select name="system_status">${SYS.map((v) => `<option ${a.system_status === v ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
      <div class="field"><label>材料状态</label><select name="material_status">${MAT.map((v) => `<option ${a.material_status === v ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
      <div class="field span-2"><label>备注</label><textarea name="note" rows="3">${esc(a.note || '')}</textarea></div>
    </div>`;

  const openEditor = (a = null) => {
    const mask = openModal({
      title: a ? '编辑申请' : '新增目标院校',
      body: `<form id="appForm">${formHTML(a || {})}</form>`,
      footer: `<button class="btn ghost" data-cancel>取消</button><button class="btn" data-save>保存</button>`,
    });
    mask.querySelector('[data-cancel]').onclick = () => mask.remove();
    mask.querySelector('[data-save]').onclick = async () => {
      const f = mask.querySelector('#appForm');
      const body = Object.fromEntries(new FormData(f).entries());
      if (!body.school) { toast('请填写院校', 'warn'); return; }
      try {
        if (a) await api(`/api/student/applications/${a.id}`, { method: 'PATCH', body });
        else await api('/api/student/applications', { method: 'POST', body });
        mask.remove();
        toast('已保存', 'ok');
        studentApplications();
      } catch (err) { toast(err.message, 'err'); }
    };
  };

  $('#addApp').onclick = () => openEditor();
  document.querySelectorAll('[data-edit]').forEach((btn) => {
    btn.onclick = () => openEditor(d.items.find((x) => x.id === Number(btn.dataset.edit)));
  });
  document.querySelectorAll('[data-del]').forEach((btn) => {
    btn.onclick = async () => {
      if (!(await confirmBox('确定删除这条院校记录？', { danger: true }))) return;
      try {
        await api(`/api/student/applications/${btn.dataset.del}`, { method: 'DELETE' });
        toast('已删除', 'ok');
        studentApplications();
      } catch (err) { toast(err.message, 'err'); }
    };
  });
  document.querySelectorAll('[data-apply]').forEach((sel) => {
    sel.addEventListener('change', async () => {
      const a = d.items.find((x) => x.id === Number(sel.dataset.apply));
      try {
        await api(`/api/student/applications/${a.id}`, { method: 'PATCH', body: { ...a, [sel.dataset.field]: sel.value } });
        toast('状态已更新', 'ok');
      } catch (err) { toast(err.message, 'err'); }
    });
  });
  bindAgentButtons();
}

/* ---------------- 文件中心 ---------------- */
export async function studentFiles() {
  setView(viewHead('文件中心', '正在加载…'));
  try {
    const d = await api('/api/student/files');
    const rows = d.items.map((f) => `
      <tr>
        <td><b>${esc(f.filename)}</b></td>
        <td>${esc(f.tool)}</td>
        <td class="num">${(f.size / 1024).toFixed(1)} KB</td>
        <td class="muted">${esc(f.created_at)}</td>
        <td><button class="btn ghost sm" data-dl="${esc(f.download_url)}" data-name="${esc(f.filename)}">下载</button></td>
      </tr>`).join('') || '<tr><td colspan="5" class="empty">还没有生成文件，去智能问答里试试</td></tr>';
    setView(`
      ${viewHead('文件中心', 'Agent 生成的 Excel / Word 全部归档在这里', '<button class="btn" data-go="student/agent">去生成文件</button>')}
      <div class="table-wrap"><table class="data">
        <thead><tr><th>文件名</th><th>生成工具</th><th>大小</th><th>生成时间</th><th></th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>`);
    bindGo();
  } catch (err) {
    setView(viewHead('文件中心', '') + emptyBox(err.message));
  }
}

/* ---------------- 复核与通知 ---------------- */
export async function studentReviews() {
  setView(viewHead('复核与通知', '正在加载…'));
  let reviews;
  let notes;
  try {
    [reviews, notes] = await Promise.all([api('/api/student/reviews'), api('/api/student/notifications')]);
  } catch (err) { setView(viewHead('复核与通知', '') + emptyBox(err.message)); return; }

  const typeName = { eligibility: '资格判定', risk: '风险复核', statement: '陈述定稿' };
  const reviewCards = reviews.items.map((r) => `
    <div class="review-item">
      <div class="top">
        ${statusBadge(r.status)}${priorityBadge(r.priority)}
        <span class="tt">${esc(r.title)}</span>
        <span class="spacer"></span>
        <span class="small muted">${esc(r.created_at)}</span>
      </div>
      <div class="meta">
        <span>类型：${esc(typeName[r.type] || r.type)}</span>
        <span>复核老师：${esc(r.reviewer_name || '待分配')}</span>
        ${r.reviewed_at ? `<span>处理时间：${esc(r.reviewed_at)}</span>` : ''}
      </div>
      ${r.conclusion || r.comment ? `<div class="why"><b>老师结论：</b>${esc(r.conclusion || '-')}<br /><b>意见：</b>${esc(r.comment || '-')}</div>` : ''}
      ${r.status !== 'pending' && !r.ack_at ? '<button class="btn ghost sm mt-8" data-ack="' + r.id + '">确认已知悉</button>' : ''}
      ${r.ack_at ? `<div class="small muted mt-8">已确认 ${esc(r.ack_at)}</div>` : ''}
    </div>`).join('') || emptyBox('还没有复核记录，做一次资格自评就会生成', '☑');

  const noteCards = notes.items.map((n) => `
    <div class="notif ${n.read ? '' : 'unread'}">
      <div class="tt">${esc(n.title)}</div>
      <div class="bd">${esc(n.body || '')}</div>
      <div class="tm">${esc(n.created_at)}</div>
    </div>`).join('') || emptyBox('暂无通知', '✉');

  setView(`
    ${viewHead('复核与通知', '资格结论、风险等级与陈述定稿都由政策老师终审',
      `<button class="btn ghost" id="readAll">全部标为已读</button><button class="btn" data-agent="eligibility">发起资格自评</button>`)}
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><h3>复核记录</h3><span class="spacer"></span><span class="badge">${reviews.items.filter((r) => r.status === 'pending').length} 条待处理</span></div>
        <div class="panel-body"><div class="stack">${reviewCards}</div></div>
      </div>
      <div class="panel">
        <div class="panel-head"><h3>消息通知</h3><span class="spacer"></span><span class="badge muted">未读 ${notes.unread}</span></div>
        <div class="panel-body"><div class="notif-list">${noteCards}</div></div>
      </div>
    </div>`);

  $('#readAll').onclick = async () => {
    try { await api('/api/student/notifications/read-all', { method: 'POST' }); toast('已全部标为已读', 'ok'); studentReviews(); } catch (err) { toast(err.message, 'err'); }
  };
  document.querySelectorAll('[data-ack]').forEach((btn) => {
    btn.onclick = async () => {
      try { await api(`/api/student/reviews/${btn.dataset.ack}/ack`, { method: 'POST' }); toast('已确认', 'ok'); studentReviews(); } catch (err) { toast(err.message, 'err'); }
    };
  });
  bindAgentButtons();
}
