// 系统管理后台视图
import { api } from '../core.js';
import { downloadFile, emptyBox, esc, md, openModal, setView, statCard, toast, viewHead } from '../ui.js';

/* ---------------- 概览 ---------------- */
export async function adminDashboard() {
  setView(viewHead('系统概览', '正在加载…'));
  let d;
  try { d = await api('/api/admin/overview'); } catch (err) { setView(viewHead('系统概览', '') + emptyBox(err.message)); return; }
  const s = d.stats;
  const health = d.health;
  setView(`
    ${viewHead('系统概览', '用户、政策库、Agent 任务与工具服务的整体运行情况',
      '<button class="btn ghost" data-go="admin/system">运行状态</button><button class="btn" data-go="admin/mcp">MCP 配置</button>')}
    <div class="grid-stats">
      ${statCard(s.users, '用户总数', `学生 ${s.students} · 老师 ${s.teachers} · 管理员 ${s.admins}`)}
      ${statCard(s.policies, '政策文件', '含草稿与历史版本')}
      ${statCard(s.reviews_pending, '待复核任务', '老师终审队列')}
      ${statCard(s.tasks, 'Agent 任务', `生成文件 ${s.files} 个`)}
      ${statCard(`${s.tool_success_rate}<small>%</small>`, '工具调用成功率', `平均 ${s.tool_avg_ms} ms · 共 ${s.tool_calls} 次`)}
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><h3>服务状态</h3><span class="spacer"></span>
          <span class="badge ${health.ok ? 'success' : 'danger'}">${health.ok ? '运行正常' : '异常'}</span></div>
        <div class="panel-body">
          <div class="list-row"><div class="grow"><div class="t">MCP 工具服务</div><div class="s">${esc(health.detail)}</div></div>
            <span class="badge muted">${esc(health.mode)}</span><span class="badge success">${health.tools} 工具</span></div>
          <div class="list-row"><div class="grow"><div class="t">大模型服务</div><div class="s">${esc(d.llm.mode)}</div></div>
            <span class="badge ${d.llm.enabled ? 'success' : 'muted'}">${d.llm.enabled ? '已启用' : '未启用'}</span></div>
          <div class="list-row"><div class="grow"><div class="t">判断逻辑</div><div class="s">规则计算、资格判定与文件生成由程序完成，模型只做解释</div></div>
            <span class="badge gold">可复现</span></div>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head"><h3>最近操作审计</h3><span class="spacer"></span><button class="btn ghost sm" data-go="admin/audit">全部日志</button></div>
        <div class="panel-body">
          ${d.recent_audit.map((a) => `
            <div class="list-row"><div class="grow"><div class="t">${esc(a.action)}</div>
              <div class="s">${esc(a.username)} · ${esc(a.target)} ${a.detail ? `· ${esc(a.detail)}` : ''}</div></div>
              <span class="small muted">${esc(a.created_at)}</span></div>`).join('') || emptyBox('暂无日志')}
        </div>
      </div>
    </div>`);
  bindGo();
}

function bindGo(root = document) {
  root.querySelectorAll('[data-go]').forEach((btn) => {
    if (btn.dataset.bound) return;
    btn.dataset.bound = '1';
    btn.addEventListener('click', () => { location.hash = `#/${btn.dataset.go}`; });
  });
}

/* ---------------- 用户与角色 ---------------- */
export async function adminUsers() {
  setView(viewHead('用户与角色', '正在加载…'));
  let q = '';
  let role = '';
  const load = async () => {
    let d;
    try { d = await api(`/api/admin/users?q=${encodeURIComponent(q)}&role=${role}`); } catch (err) { setView(viewHead('用户与角色', '') + emptyBox(err.message)); return; }
    const rows = d.items.map((u) => `
      <tr>
        <td><b>${esc(u.name)}</b><div class="small muted">${esc(u.username)}</div></td>
        <td>${esc(u.major || '-')}<div class="small muted">${esc(u.college)}</div></td>
        <td>${esc(u.student_no || '-')}</td>
        <td><select class="cell-select" data-role="${u.id}">
          ${['student', 'teacher', 'admin'].map((r) => `<option value="${r}" ${u.role === r ? 'selected' : ''}>${({ student: '学生', teacher: '老师', admin: '管理员' })[r]}</option>`).join('')}
        </select></td>
        <td>${u.active ? '<span class="badge success">正常</span>' : '<span class="badge danger">停用</span>'}</td>
        <td class="muted small">${esc(u.last_login_at || '从未登录')}</td>
        <td>
          <button class="btn ghost sm" data-toggle="${u.id}" data-active="${u.active}">${u.active ? '停用' : '启用'}</button>
          <button class="btn ghost sm" data-reset="${u.id}" data-name="${esc(u.name)}">重置密码</button>
        </td>
      </tr>`).join('') || '<tr><td colspan="7" class="empty">没有匹配用户</td></tr>';

    setView(`
      ${viewHead('用户与角色', '管理员只维护账号与配置，不替老师做业务结论', '<button class="btn" id="newUser">+ 新建用户</button>')}
      <div class="filter-row">
        <input id="uq" placeholder="搜索姓名 / 用户名 / 学号" style="min-width:240px" />
        <select id="urole">
          <option value="">全部角色</option>
          <option value="student">学生</option><option value="teacher">老师</option><option value="admin">管理员</option>
        </select>
      </div>
      <div class="table-wrap"><table class="data" style="min-width:900px">
        <thead><tr><th>用户</th><th>专业 / 学院</th><th>学号</th><th>角色</th><th>状态</th><th>最近登录</th><th>操作</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>`);

    const qi = document.querySelector('#uq');
    qi.value = q;
    qi.onkeydown = (e) => { if (e.key === 'Enter') { q = qi.value.trim(); load(); } };
    const rs = document.querySelector('#urole');
    rs.value = role;
    rs.onchange = () => { role = rs.value; load(); };
    document.querySelector('#newUser').onclick = () => openUserForm(load);

    document.querySelectorAll('[data-role]').forEach((sel) => {
      sel.onchange = async () => {
        try { await api(`/api/admin/users/${sel.dataset.role}`, { method: 'PATCH', body: { role: sel.value } }); toast('角色已更新', 'ok'); load(); }
        catch (err) { toast(err.message, 'err'); }
      };
    });
    document.querySelectorAll('[data-toggle]').forEach((btn) => {
      btn.onclick = async () => {
        const active = btn.dataset.active === 'true';
        try { await api(`/api/admin/users/${btn.dataset.toggle}`, { method: 'PATCH', body: { active: !active } }); toast('状态已更新', 'ok'); load(); }
        catch (err) { toast(err.message, 'err'); }
      };
    });
    document.querySelectorAll('[data-reset]').forEach((btn) => {
      btn.onclick = async () => {
        const pwd = prompt(`为 ${btn.dataset.name} 设置新密码（至少 6 位）`, '123456');
        if (!pwd) return;
        try { await api(`/api/admin/users/${btn.dataset.reset}/reset-password`, { method: 'POST', body: { password: pwd } }); toast('密码已重置', 'ok'); }
        catch (err) { toast(err.message, 'err'); }
      };
    });
  };
  load();
}

function openUserForm(onSaved) {
  const mask = openModal({
    title: '新建用户',
    body: `<form id="userForm"><div class="form-grid">
      <div class="field"><label>用户名</label><input name="username" required /></div>
      <div class="field"><label>初始密码</label><input name="password" value="123456" required /></div>
      <div class="field"><label>姓名</label><input name="name" required /></div>
      <div class="field"><label>角色</label><select name="role"><option value="student">学生</option><option value="teacher">老师</option><option value="admin">管理员</option></select></div>
      <div class="field"><label>学号</label><input name="student_no" /></div>
      <div class="field"><label>学院</label><input name="college" value="安全工程学院" /></div>
      <div class="field"><label>专业</label><input name="major" /></div>
      <div class="field"><label>班级</label><input name="class_name" /></div>
      <div class="field"><label>邮箱</label><input name="email" /></div>
    </div></form>`,
    footer: `<button class="btn ghost" data-cancel>取消</button><button class="btn" data-save>创建</button>`,
  });
  mask.querySelector('[data-cancel]').onclick = () => mask.remove();
  mask.querySelector('[data-save]').onclick = async () => {
    const f = mask.querySelector('#userForm');
    try {
      await api('/api/admin/users', { method: 'POST', body: Object.fromEntries(new FormData(f).entries()) });
      mask.remove(); toast('用户已创建', 'ok'); onSaved();
    } catch (err) { toast(err.message, 'err'); }
  };
}

/* ---------------- 政策库 ---------------- */
export async function adminPolicies() {
  setView(viewHead('政策库与版本', '正在加载…'));
  const load = async () => {
    let d;
    try { d = await api('/api/admin/policies'); } catch (err) { setView(viewHead('政策库', '') + emptyBox(err.message)); return; }
    const rows = d.items.map((p) => `
      <tr>
        <td><b>${esc(p.title)}</b><div class="small muted">${esc(p.doc_no || '-')}</div></td>
        <td>${esc(p.version)}</td>
        <td><span class="badge ${p.status === 'published' ? 'success' : 'warn'}">${p.status === 'published' ? '已发布' : '草稿'}</span></td>
        <td class="num">${p.clause_count}</td>
        <td class="muted small">${esc(p.effective_date || '-')}</td>
        <td class="muted small">${esc(p.updated_at)}</td>
        <td>
          <button class="btn ghost sm" data-edit="${p.id}">编辑</button>
          ${p.status !== 'published' ? `<button class="btn ghost sm" data-publish="${p.id}">发布</button>` : ''}
          <button class="btn ghost sm" data-version="${p.id}">新版本</button>
        </td>
      </tr>`).join('') || '<tr><td colspan="7" class="empty">暂无政策文件</td></tr>';

    setView(`
      ${viewHead('政策库与版本', '政策库用于门户展示与条款留档；Agent 检索优先调用 MCP search_policy 工具',
        '<button class="btn" id="newPolicy">+ 新建政策文件</button>')}
      <div class="table-wrap"><table class="data" style="min-width:960px">
        <thead><tr><th>文件</th><th>版本</th><th>状态</th><th>条款</th><th>生效日期</th><th>更新时间</th><th>操作</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
      <p class="small muted mt-16">提示：政策条款的精确检索由 MCP 服务内置的 data.py 提供；平台侧修改用于展示与版本管理，重大变更请同步更新 MCP 政策数据并重启服务。</p>`);

    document.querySelector('#newPolicy').onclick = () => openPolicyForm(null, load);
    document.querySelectorAll('[data-edit]').forEach((btn) => {
      btn.onclick = async () => {
        const doc = await api(`/api/admin/policies/${btn.dataset.edit}`);
        openPolicyForm(doc, load);
      };
    });
    document.querySelectorAll('[data-publish]').forEach((btn) => {
      btn.onclick = async () => {
        try { await api(`/api/admin/policies/${btn.dataset.publish}/publish`, { method: 'POST' }); toast('已发布', 'ok'); load(); }
        catch (err) { toast(err.message, 'err'); }
      };
    });
    document.querySelectorAll('[data-version]').forEach((btn) => {
      btn.onclick = async () => {
        try {
          const d2 = await api(`/api/admin/policies/${btn.dataset.version}/new-version`, { method: 'POST' });
          toast(`已创建草稿版本 ${d2.policy.version}`, 'ok');
          load();
        } catch (err) { toast(err.message, 'err'); }
      };
    });
  };
  load();
}

function openPolicyForm(doc, onSaved) {
  const clauses = (doc?.clauses || []).map((c) => `${c.clause_id || ''} | ${c.title || ''} | ${c.text || ''} | ${(c.tags || []).join(',')}`).join('\n');
  const mask = openModal({
    title: doc ? '编辑政策文件' : '新建政策文件',
    wide: true,
    body: `<form id="policyForm">
      <div class="form-grid">
        <div class="field span-2"><label>文件标题</label><input name="title" value="${esc(doc?.title || '')}" required /></div>
        <div class="field"><label>文号</label><input name="doc_no" value="${esc(doc?.doc_no || '')}" /></div>
        <div class="field"><label>版本</label><input name="version" value="${esc(doc?.version || 'v1.0')}" /></div>
        <div class="field"><label>状态</label><select name="status">
          <option value="published" ${doc?.status === 'published' ? 'selected' : ''}>发布</option>
          <option value="draft" ${doc?.status === 'draft' ? 'selected' : ''}>草稿</option>
        </select></div>
        <div class="field"><label>生效日期</label><input name="effective_date" value="${esc(doc?.effective_date || '')}" placeholder="2026-09-01" /></div>
        <div class="field span-2"><label>摘要</label><input name="summary" value="${esc(doc?.summary || '')}" /></div>
        <div class="field span-2"><label>正文</label><textarea name="content" rows="6">${esc(doc?.content || '')}</textarea></div>
        <div class="field span-2"><label>条款（每行一条：条款ID | 标题 | 原文 | 标签,逗号分隔）</label>
          <textarea name="clauses" rows="10" placeholder="basic-5 | 基本条件（五）学习成绩 | 必修课平均学分绩点不低于 3.00…… | 绩点,3.00,不及格">${esc(clauses)}</textarea></div>
      </div>
    </form>`,
    footer: `<button class="btn ghost" data-cancel>取消</button><button class="btn" data-save>保存</button>`,
  });
  mask.querySelector('[data-cancel]').onclick = () => mask.remove();
  mask.querySelector('[data-save]').onclick = async () => {
    const f = mask.querySelector('#policyForm');
    const body = {
      title: f.title.value.trim(), doc_no: f.doc_no.value.trim(), version: f.version.value.trim(),
      status: f.status.value, effective_date: f.effective_date.value.trim(),
      summary: f.summary.value.trim(), content: f.content.value,
      clauses: f.clauses.value.split('\n').map((line) => line.trim()).filter(Boolean).map((line) => {
        const [clauseId, title, text, tags] = line.split('|').map((x) => (x || '').trim());
        return { clause_id: clauseId || '', title: title || '', text: text || '', tags: tags ? tags.split(',').map((t) => t.trim()).filter(Boolean) : [] };
      }),
    };
    if (!body.title) { toast('请填写标题', 'warn'); return; }
    try {
      if (doc) await api(`/api/admin/policies/${doc.id}`, { method: 'PUT', body });
      else await api('/api/admin/policies', { method: 'POST', body });
      mask.remove(); toast('已保存', 'ok'); onSaved();
    } catch (err) { toast(err.message, 'err'); }
  };
}

/* ---------------- 规则参数 ---------------- */
export async function adminRules() {
  setView(viewHead('规则参数', '正在加载…'));
  try {
    const d = await api('/api/admin/rules');
    const groups = { rank: '排名与名额', eligibility: '资格门槛', review: '复核策略', material: '材料优先级' };
    const sections = Object.entries(groups).map(([g, label]) => {
      const items = d.items.filter((x) => x.group === g);
      if (!items.length) return '';
      return `<div class="panel mb-16">
        <div class="panel-head"><h3>${label}</h3></div>
        <div class="panel-body"><div class="form-grid">
          ${items.map((x) => `<div class="field"><label>${esc(x.label)}</label>
            <input data-rule="${esc(x.key)}" value="${esc(x.value)}" />
            <span class="hint">参数键：${esc(x.key)}${x.updated_at ? ` · 更新于 ${esc(x.updated_at)}` : ''}</span></div>`).join('')}
        </div></div>
      </div>`;
    }).join('');

    setView(`
      ${viewHead('规则参数', '修改后立即作用于排名测算、资格判定提示与复核策略',
        '<button class="btn" id="saveRules">保存全部参数</button>')}
      ${sections}`);
    document.querySelector('#saveRules').onclick = async () => {
      const values = {};
      document.querySelectorAll('[data-rule]').forEach((input) => { values[input.dataset.rule] = input.value; });
      try { await api('/api/admin/rules', { method: 'PUT', body: { values } }); toast('规则参数已保存', 'ok'); adminRules(); }
      catch (err) { toast(err.message, 'err'); }
    };
  } catch (err) {
    setView(viewHead('规则参数', '') + emptyBox(err.message));
  }
}

/* ---------------- 文件模板 ---------------- */
export async function adminTemplates() {
  setView(viewHead('文件模板', '正在加载…'));
  let items = [];
  const load = async () => {
    try { items = (await api('/api/admin/templates')).items; } catch (err) { setView(viewHead('文件模板', '') + emptyBox(err.message)); return; }
    setView(`
      ${viewHead('文件模板', '控制学生端可用的文件生成入口，模板由 MCP 生成工具实现',
        '<button class="btn ghost" id="addTpl">+ 新增模板</button><button class="btn" id="saveTpl">保存</button>')}
      <div class="table-wrap"><table class="data">
        <thead><tr><th>模板名称</th><th>类型</th><th>对应工具</th><th>启用</th></tr></thead>
        <tbody>${items.map((t, i) => `
          <tr>
            <td><input data-tpl-name="${i}" value="${esc(t.name)}" style="border:1px solid #e3e8f0;border-radius:8px;padding:6px 9px;width:100%" /></td>
            <td><select data-tpl-type="${i}" class="cell-select">${['Excel', 'Word', 'CSV'].map((v) => `<option ${t.type === v ? 'selected' : ''}>${v}</option>`).join('')}</select></td>
            <td class="mono small">${esc(t.tool)}</td>
            <td><label class="switch"><input type="checkbox" data-tpl-on="${i}" ${t.enabled ? 'checked' : ''} /> ${t.enabled ? '启用' : '停用'}</label></td>
          </tr>`).join('')}</tbody>
      </table></div>`);

    document.querySelector('#addTpl').onclick = () => {
      items.push({ key: `custom_${Date.now()}`, name: '新模板', type: 'Excel', tool: 'export_table', enabled: false });
      load();
    };
    document.querySelector('#saveTpl').onclick = async () => {
      items.forEach((t, i) => {
        t.name = document.querySelector(`[data-tpl-name="${i}"]`).value;
        t.type = document.querySelector(`[data-tpl-type="${i}"]`).value;
        t.enabled = document.querySelector(`[data-tpl-on="${i}"]`).checked;
      });
      try { await api('/api/admin/templates', { method: 'PUT', body: { items } }); toast('模板配置已保存', 'ok'); }
      catch (err) { toast(err.message, 'err'); }
    };
  };
  load();
}

/* ---------------- MCP 与模型 ---------------- */
export async function adminMCP() {
  setView(viewHead('MCP 工具与模型服务', '正在加载…'));
  let d;
  try { d = await api('/api/admin/mcp'); } catch (err) { setView(viewHead('MCP 配置', '') + emptyBox(err.message)); return; }

  const toolOptions = d.tools.map((t) => `<option value="${t.name}">${t.name} · ${t.label}</option>`).join('');
  const rows = d.tools.map((t) => `
    <tr><td class="mono">${esc(t.name)}</td><td>${esc(t.label)}</td>
      <td><span class="badge muted">${esc(t.group)}</span></td>
      <td class="muted small">${esc(t.desc)}</td></tr>`).join('');

  setView(`
    ${viewHead('MCP 工具与模型服务', '工具服务地址、运行模式与模型润色开关都在这里维护')}
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><h3>连接配置</h3><span class="spacer"></span>
          <span class="badge ${d.health.ok ? 'success' : 'danger'}">${d.health.ok ? '可用' : '不可用'}</span></div>
        <div class="panel-body">
          <div class="form-grid">
            <div class="field"><label>运行模式</label>
              <select id="mcpMode">
                <option value="local" ${d.mode === 'local' ? 'selected' : ''}>local · 进程内调用</option>
                <option value="http" ${d.mode === 'http' ? 'selected' : ''}>http · MCP 协议远程调用</option>
              </select>
              <span class="hint">local 零依赖；http 需先启动 MCP 服务</span>
            </div>
            <div class="field"><label>MCP 服务地址</label><input id="mcpUrl" value="${esc(d.url)}" placeholder="http://127.0.0.1:8000/mcp" /></div>
          </div>
          <div class="flex gap-8">
            <button class="btn" id="saveMcp">保存配置</button>
            <button class="btn ghost" id="testHealth">重新探测</button>
          </div>
          <div class="small muted mt-16">状态：${esc(d.health.detail)} · 模式 ${esc(d.health.mode)} · ${d.health.tools} 个工具</div>
          <div class="small muted">文件缓存目录：<span class="mono">${esc(d.gen_dir)}</span></div>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head"><h3>模型服务</h3></div>
        <div class="panel-body">
          <div class="list-row"><div class="grow"><div class="t">${esc(d.llm.mode)}</div><div class="s">${esc(d.llm.base_url || '')}</div></div>
            <span class="badge ${d.llm.enabled ? 'success' : 'muted'}">${d.llm.enabled ? esc(d.llm.model) : '未配置'}</span></div>
          <p class="small muted mt-16 mb-8">未配置大模型时，平台使用规则编排完成意图识别、工具选择与结论生成，全流程可复现；配置 LLM_API_KEY 后仅用于润色表达，判定与数字仍来自 MCP 工具。</p>
          <p class="small muted mb-0">如需启用：在 .env 中设置 LLM_ENABLED=true、LLM_API_KEY、LLM_MODEL 后重启服务。</p>
        </div>
      </div>
    </div>

    <div class="panel mt-16">
      <div class="panel-head"><h3>工具测试</h3><span class="spacer small muted">直接调用 MCP 工具，验证返回结构</span></div>
      <div class="panel-body">
        <div class="form-grid">
          <div class="field"><label>工具</label><select id="testTool">${toolOptions}</select></div>
          <div class="field span-2"><label>参数（JSON）</label><textarea id="testArgs" rows="3">{"query": "绩点", "top_k": 2}</textarea></div>
        </div>
        <button class="btn" id="runTest">调用工具</button>
        <div id="testResult" class="mt-16"></div>
      </div>
    </div>

    <div class="panel mt-16">
      <div class="panel-head"><h3>工具清单（15 个）</h3></div>
      <div class="panel-body flush"><div class="table-wrap" style="border:none">
        <table class="data"><thead><tr><th>工具名</th><th>名称</th><th>分组</th><th>说明</th></tr></thead>
        <tbody>${rows}</tbody></table>
      </div></div>
    </div>`);

  const save = async () => {
    try {
      await api('/api/admin/mcp', { method: 'PUT', body: { mode: document.getElementById('mcpMode').value, url: document.getElementById('mcpUrl').value } });
      toast('配置已保存', 'ok');
      adminMCP();
    } catch (err) { toast(err.message, 'err'); }
  };
  document.getElementById('saveMcp').onclick = save;
  document.getElementById('testHealth').onclick = save;

  document.getElementById('runTest').onclick = async () => {
    const box = document.getElementById('testResult');
    let args = {};
    try { args = JSON.parse(document.getElementById('testArgs').value || '{}'); } catch { toast('参数不是合法 JSON', 'err'); return; }
    box.innerHTML = '<span class="spinner dark"></span> 调用中…';
    try {
      const res = await api('/api/admin/mcp/test', { method: 'POST', body: { tool: document.getElementById('testTool').value, args } });
      box.innerHTML = `<div class="flex gap-8 mb-8">
          <span class="badge ${res.ok ? 'success' : 'danger'}">${res.ok ? '成功' : '失败'}</span>
          <span class="badge muted">${res.duration_ms} ms</span></div>
        <div class="snapshot"><pre>${esc(JSON.stringify(res.data ?? res.error, null, 2))}</pre></div>`;
    } catch (err) { box.innerHTML = emptyBox(err.message); }
  };
}

/* ---------------- 审计日志 ---------------- */
export async function adminAudit() {
  setView(viewHead('审计日志', '正在加载…'));
  let action = '';
  let q = '';
  const load = async () => {
    let d;
    try { d = await api(`/api/admin/audit?action=${encodeURIComponent(action)}&q=${encodeURIComponent(q)}`); }
    catch (err) { setView(viewHead('审计日志', '') + emptyBox(err.message)); return; }
    const rows = d.items.map((a) => `
      <tr><td class="muted small">${esc(a.created_at)}</td><td><b>${esc(a.username)}</b></td>
        <td><span class="badge muted">${esc(a.action)}</span></td><td>${esc(a.target)}</td>
        <td class="small muted">${esc(a.detail)}</td><td class="mono small">${esc(a.ip || '-')}</td></tr>`).join('')
      || '<tr><td colspan="6" class="empty">暂无日志</td></tr>';

    setView(`
      ${viewHead('审计日志', '登录、Agent 调用、复核、配置变更全部留痕')}
      <div class="filter-row">
        <select id="aAction"><option value="">全部动作</option>${d.actions.map((x) => `<option ${action === x ? 'selected' : ''}>${esc(x)}</option>`).join('')}</select>
        <input id="aQuery" placeholder="搜索用户 / 目标 / 详情" value="${esc(q)}" style="min-width:240px" />
        <button class="btn ghost sm" id="aSearch">查询</button>
        <span class="spacer"></span><span class="small muted">共 ${d.items.length} 条</span>
      </div>
      <div class="table-wrap"><table class="data" style="min-width:900px">
        <thead><tr><th>时间</th><th>操作人</th><th>动作</th><th>对象</th><th>详情</th><th>IP</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>`);

    document.querySelector('#aAction').onchange = (e) => { action = e.target.value; load(); };
    document.querySelector('#aSearch').onclick = () => { q = document.querySelector('#aQuery').value.trim(); load(); };
    document.querySelector('#aQuery').onkeydown = (e) => { if (e.key === 'Enter') { q = e.target.value.trim(); load(); } };
  };
  load();
}

/* ---------------- 运行状态与备份 ---------------- */
export async function adminSystem() {
  setView(viewHead('运行状态', '正在加载…'));
  let d;
  let backups;
  try {
    [d, backups] = await Promise.all([api('/api/admin/system'), api('/api/admin/backups')]);
  } catch (err) { setView(viewHead('运行状态', '') + emptyBox(err.message)); return; }

  const toolRows = d.tools.map((t) => `
    <tr><td class="mono">${esc(t.tool)}</td><td class="num">${t.count}</td>
      <td>${t.success_rate}%</td><td class="num">${t.avg_ms} ms</td></tr>`).join('')
    || '<tr><td colspan="4" class="empty">暂无调用记录</td></tr>';

  const backupRows = backups.items.map((b) => `
    <div class="list-row"><div class="grow"><div class="t">${esc(b.name)}</div>
      <div class="s">${esc(b.created_at)} · ${(b.size / 1024).toFixed(1)} KB</div></div>
      <button class="btn ghost sm" data-dl="${esc(b.download_url)}" data-name="${esc(b.name)}">下载</button></div>`).join('')
    || emptyBox('还没有备份');

  setView(`
    ${viewHead('运行状态', '运行时信息、工具调用统计与数据备份',
      '<button class="btn" id="doBackup">立即备份</button>')}
    <div class="grid-stats">
      ${statCard(esc(d.app.version), '平台版本', `运行 ${Math.floor(d.app.uptime_seconds / 60)} 分钟`)}
      ${statCard(d.database.users, '数据库用户', esc(d.database.url))}
      ${statCard(d.database.tasks, 'Agent 任务', '含工具调用记录')}
      ${statCard(`${d.mcp.tools}<small> 个</small>`, 'MCP 工具', esc(d.mcp.mode))}
    </div>
    <div class="grid-2">
      <div class="panel">
        <div class="panel-head"><h3>工具调用统计</h3></div>
        <div class="panel-body flush"><div class="table-wrap" style="border:none">
          <table class="data"><thead><tr><th>工具</th><th>调用次数</th><th>成功率</th><th>平均耗时</th></tr></thead>
          <tbody>${toolRows}</tbody></table>
        </div></div>
      </div>
      <div class="stack">
        <div class="panel">
          <div class="panel-head"><h3>运行环境</h3></div>
          <div class="panel-body">
            <div class="list-row"><div class="grow"><div class="t">Python</div></div><span class="badge muted">${esc(d.app.python)}</span></div>
            <div class="list-row"><div class="grow"><div class="t">系统</div><div class="s">${esc(d.app.platform)}</div></div></div>
            <div class="list-row"><div class="grow"><div class="t">MCP 服务</div><div class="s">${esc(d.mcp.detail)}</div></div>
              <span class="badge ${d.mcp.ok ? 'success' : 'danger'}">${d.mcp.ok ? '正常' : '异常'}</span></div>
            <div class="list-row"><div class="grow"><div class="t">大模型</div><div class="s">${esc(d.llm.mode)}</div></div></div>
          </div>
        </div>
        <div class="panel">
          <div class="panel-head"><h3>数据备份</h3><span class="spacer"></span><span class="badge muted">${backups.items.length} 份</span></div>
          <div class="panel-body">${backupRows}</div>
        </div>
      </div>
    </div>`);

  document.getElementById('doBackup').onclick = async () => {
    try {
      const b = await api('/api/admin/backup', { method: 'POST' });
      toast(`备份完成：${b.name}`, 'ok');
      adminSystem();
    } catch (err) { toast(err.message, 'err'); }
  };
}
