import { api, store, toast, md, esc, openModal, closeModal, ROLE_LABEL } from './core.js';

const $ = (sel) => document.querySelector(sel);

function goWorkspace() {
  if (store.token) location.href = '/app.html';
  else openAuth('login');
}

/* ---------------- 认证弹窗 ---------------- */
function openAuth(tab = 'login') {
  const body = `
    <div class="auth-tabs">
      <button data-tab="login" class="${tab === 'login' ? 'active' : ''}">账号登录</button>
      <button data-tab="register" class="${tab === 'register' ? 'active' : ''}">学生注册</button>
    </div>
    <form id="authForm">
      <div id="loginPane" class="${tab === 'login' ? '' : 'hidden'}">
        <div class="field"><label>用户名 / 学号</label><input name="username" autocomplete="username" placeholder="例如 student" required /></div>
        <div class="field"><label>密码</label><input name="password" type="password" autocomplete="current-password" placeholder="演示密码 123456" required /></div>
        <div class="auth-demo">
          演示账号：<b>student</b> / <b>teacher</b> / <b>admin</b>，密码统一 <b>123456</b>
          <div class="mt-8 flex wrap gap-8">
            <button type="button" class="btn ghost sm" data-fill="student">学生</button>
            <button type="button" class="btn ghost sm" data-fill="teacher">老师</button>
            <button type="button" class="btn ghost sm" data-fill="admin">管理员</button>
          </div>
        </div>
      </div>
      <div id="registerPane" class="${tab === 'register' ? '' : 'hidden'}">
        <div class="form-grid">
          <div class="field"><label>用户名</label><input name="r_username" placeholder="登录账号" required /></div>
          <div class="field"><label>密码</label><input name="r_password" type="password" placeholder="至少 6 位" required /></div>
          <div class="field"><label>姓名</label><input name="r_name" placeholder="真实姓名" required /></div>
          <div class="field"><label>学号</label><input name="r_student_no" placeholder="2023xxxxxxxx" /></div>
          <div class="field"><label>学院</label><input name="r_college" value="安全工程学院" /></div>
          <div class="field"><label>专业</label><input name="r_major" placeholder="安全工程" /></div>
          <div class="field"><label>班级</label><input name="r_class" placeholder="安全工程2301" /></div>
          <div class="field"><label>邮箱</label><input name="r_email" type="email" placeholder="可选" /></div>
        </div>
        <p class="small muted mb-0">注册后为「学生」角色，登录后请先补全推免档案。</p>
      </div>
    </form>`;
  const mask = openModal({
    title: '登录 / 注册',
    body,
    footer: `<button class="btn ghost" data-cancel>取消</button>
             <button class="btn" data-submit>${tab === 'login' ? '登录' : '注册并登录'}</button>`,
  });

  const form = mask.querySelector('#authForm');
  let mode = tab;
  mask.querySelectorAll('.auth-tabs button').forEach((btn) => {
    btn.onclick = () => {
      mode = btn.dataset.tab;
      mask.querySelectorAll('.auth-tabs button').forEach((b) => b.classList.toggle('active', b === btn));
      mask.querySelector('#loginPane').classList.toggle('hidden', mode !== 'login');
      mask.querySelector('#registerPane').classList.toggle('hidden', mode !== 'register');
      mask.querySelector('[data-submit]').textContent = mode === 'login' ? '登录' : '注册并登录';
    };
  });
  mask.querySelectorAll('[data-fill]').forEach((btn) => {
    btn.onclick = () => {
      form.username.value = btn.dataset.fill;
      form.password.value = '123456';
    };
  });
  mask.querySelector('[data-cancel]').onclick = closeModal;

  const submit = async () => {
    const btn = mask.querySelector('[data-submit]');
    btn.disabled = true;
    try {
      let data;
      if (mode === 'login') {
        data = await api('/api/auth/login', {
          method: 'POST',
          body: { username: form.username.value.trim(), password: form.password.value },
        });
      } else {
        if (!form.r_username.value || !form.r_password.value || !form.r_name.value) {
          throw new Error('请填写用户名、密码与姓名');
        }
        data = await api('/api/auth/register', {
          method: 'POST',
          body: {
            username: form.r_username.value.trim(),
            password: form.r_password.value,
            name: form.r_name.value.trim(),
            student_no: form.r_student_no.value.trim(),
            college: form.r_college.value.trim(),
            major: form.r_major.value.trim(),
            class_name: form.r_class.value.trim(),
            email: form.r_email.value.trim(),
          },
        });
      }
      store.token = data.token;
      store.user = data.user;
      toast(`欢迎，${data.user.name}（${ROLE_LABEL[data.user.role] || data.user.role}）`, 'ok');
      setTimeout(() => { location.href = '/app.html'; }, 400);
    } catch (err) {
      toast(err.message, 'err');
      btn.disabled = false;
    }
  };
  mask.querySelector('[data-submit]').onclick = submit;
  form.addEventListener('submit', (e) => { e.preventDefault(); submit(); });
}

/* ---------------- 内容渲染 ---------------- */
function renderAnnouncements(items) {
  const box = $('#announcementList');
  if (!items.length) { box.innerHTML = '<div class="empty">暂无公告</div>'; return; }
  box.innerHTML = items.slice(0, 6).map((a) => `
    <article class="card hover">
      <div class="flex items-center gap-8 mb-8">
        <span class="badge ${a.pinned ? 'gold' : 'muted'}">${a.pinned ? '置顶' : esc(a.category)}</span>
        <span class="small muted">${esc(a.created_at)}</span>
      </div>
      <h3>${esc(a.title)}</h3>
      <p>${esc(a.body)}</p>
    </article>`).join('');
}

function renderGuides(items) {
  const box = $('#guideList');
  if (!items.length) { box.innerHTML = '<div class="empty">暂无内容</div>'; return; }
  box.innerHTML = items.map((g) => `
    <article class="card hover" data-note="${g.id}" style="cursor:pointer">
      <div class="flex items-center gap-8 mb-8"><span class="badge">升学指南</span></div>
      <h3>${esc(g.title)}</h3>
      <p>${esc(g.summary || '')}</p>
      <div class="meta"><span>${esc(g.author || '政策老师')}</span><span class="spacer"></span><span>阅读全文 →</span></div>
    </article>`).join('');
  box.querySelectorAll('[data-note]').forEach((card) => {
    card.onclick = async () => {
      try {
        const note = await api(`/api/portal/notes/${card.dataset.note}`);
        openModal({
          title: note.title,
          wide: true,
          body: `<div class="small muted mb-16">${esc(note.category)} · ${esc(note.author || '政策老师')} · 浏览 ${note.views}</div>
                 <div class="article">${md(note.content)}</div>`,
          footer: '<button class="btn ghost" onclick="this.closest(\'.modal-mask\').remove()">关闭</button>',
        });
      } catch (err) { toast(err.message, 'err'); }
    };
  });
}

function renderSchools(items) {
  const box = $('#schoolRows');
  if (!items.length) { box.innerHTML = '<tr><td colspan="5" class="empty">暂无数据</td></tr>'; return; }
  box.innerHTML = items.map((s) => `
    <tr>
      <td><b>${esc(s.name)}</b></td>
      <td><span class="badge ${s.level === '985' ? 'gold' : 'muted'}">${esc(s.level)}</span></td>
      <td>${esc(s.major)}</td>
      <td class="num">${esc(s.deadline || '-')}</td>
      <td class="muted small">${esc(s.note || '')}</td>
    </tr>`).join('');
}

function renderFaqs(items) {
  $('#faqList').innerHTML = items.map((f) => `
    <details class="qa-item">
      <summary>${esc(f.q)}</summary>
      <div class="a">${esc(f.a)}</div>
    </details>`).join('');
}

async function loadOverview() {
  try {
    const data = await api('/api/portal/overview');
    $('#heroClauses').textContent = `${data.stats.clauses} 条`;
    $('#heroStudents').textContent = `${data.stats.students} 人`;
    $('#heroTools').textContent = `${data.stats.tools} 个工具`;
    renderAnnouncements(data.announcements);
    renderGuides(data.guides);
    renderSchools(data.schools);
    renderFaqs(data.faqs);
  } catch (err) {
    toast(err.message, 'err');
  }
}

/* ---------------- 政策库弹窗 ---------------- */
async function openPolicies() {
  const mask = openModal({
    title: '政策库',
    wide: true,
    body: '<div class="empty">加载中…</div>',
  });
  try {
    const data = await api('/api/portal/policies');
    mask.querySelector('.modal-body').innerHTML = `
      <div class="list">
        ${data.items.map((p) => `
          <div class="list-row">
            <div class="grow">
              <div class="t">${esc(p.title)}</div>
              <div class="s">${esc(p.doc_no || '')} · ${esc(p.version)} · 生效 ${esc(p.effective_date || '-')} · ${p.clause_count} 条条款</div>
            </div>
            <button class="btn ghost sm" data-policy="${p.id}">查看条款</button>
          </div>`).join('') || '<div class="empty">暂无已发布政策</div>'}
      </div>`;
    mask.querySelectorAll('[data-policy]').forEach((btn) => {
      btn.onclick = async () => {
        const doc = await api(`/api/portal/policies/${btn.dataset.policy}`);
        openModal({
          title: doc.title,
          wide: true,
          body: `<div class="small muted mb-16">${esc(doc.doc_no)} · ${esc(doc.version)} · 生效 ${esc(doc.effective_date || '-')}</div>
                 <div class="stack">${doc.clauses.map((c) => `
                   <div class="card" style="box-shadow:none">
                     <div class="flex items-center gap-8 mb-8"><span class="badge">${esc(c.clause_id)}</span><b>${esc(c.title)}</b></div>
                     <p style="color:#42506a">${esc(c.text)}</p>
                   </div>`).join('')}</div>`,
        });
      };
    });
  } catch (err) {
    mask.querySelector('.modal-body').innerHTML = `<div class="empty">${esc(err.message)}</div>`;
  }
}

/* ---------------- 初始化 ---------------- */
document.addEventListener('DOMContentLoaded', () => {
  loadOverview();
  const now = new Date();
  $('#heroTime').textContent = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;

  $('#btnLogin').onclick = () => openAuth('login');
  $('#btnRegister').onclick = () => openAuth('register');
  $('#ctaEnter').onclick = goWorkspace;
  $('#btnPolicies').onclick = openPolicies;

  if (store.token && store.user) {
    $('#btnLogin').textContent = '进入工作台';
    $('#btnLogin').onclick = () => { location.href = '/app.html'; };
    $('#btnRegister').textContent = `退出（${store.user.name}）`;
    $('#btnRegister').onclick = () => {
      store.clear();
      location.reload();
    };
    $('#ctaEnter').textContent = '继续我的工作台';
  }

  if (new URLSearchParams(location.search).get('expired')) {
    toast('登录状态已失效，请重新登录', 'warn');
  }
});
