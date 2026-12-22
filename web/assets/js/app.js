// 工作台外壳：登录态、侧边导航、路由
import { api, downloadFile, ROLE_LABEL, store, toast } from './core.js';
import { defaultRoute, state } from './state.js';
import * as studentViews from './views/student.js';
import * as agentViews from './views/agent.js';
import * as teacherViews from './views/teacher.js';
import * as adminViews from './views/admin.js';

const NAV = {
  student: [
    { key: 'dashboard', label: '概览', icon: '◈' },
    { key: 'profile', label: '我的档案', icon: '▤' },
    { key: 'agent', label: '智能问答', icon: '✦' },
    { key: 'eligibility', label: '资格自评', icon: '✓' },
    { key: 'rank', label: '排名测算', icon: '↗' },
    { key: 'materials', label: '材料清单', icon: '☰' },
    { key: 'transcript', label: '成绩单解析', icon: '⌘' },
    { key: 'applications', label: '申请追踪', icon: '◎' },
    { key: 'files', label: '文件中心', icon: '⤓' },
    { key: 'reviews', label: '复核与通知', icon: '✉' },
  ],
  teacher: [
    { key: 'dashboard', label: '概览', icon: '◈' },
    { key: 'reviews', label: '待复核任务', icon: '☑' },
    { key: 'students', label: '学生申请', icon: '◍' },
    { key: 'notes', label: '政策解读维护', icon: '✎' },
    { key: 'qa', label: '问答与建议', icon: '✦' },
    { key: 'export', label: '汇总导出', icon: '⤓' },
  ],
  admin: [
    { key: 'dashboard', label: '系统概览', icon: '◈' },
    { key: 'users', label: '用户与角色', icon: '◍' },
    { key: 'policies', label: '政策库与版本', icon: '▤' },
    { key: 'rules', label: '规则参数', icon: '⚙' },
    { key: 'templates', label: '文件模板', icon: '▣' },
    { key: 'mcp', label: 'MCP 与模型', icon: '⚡' },
    { key: 'audit', label: '审计日志', icon: '⌘' },
    { key: 'system', label: '运行状态', icon: '◎' },
  ],
};

const RENDER = {
  student: {
    dashboard: studentViews.studentDashboard,
    profile: studentViews.studentProfile,
    agent: agentViews.studentAgent,
    eligibility: studentViews.studentEligibility,
    rank: studentViews.studentRank,
    materials: studentViews.studentMaterials,
    transcript: studentViews.studentTranscript,
    applications: studentViews.studentApplications,
    files: studentViews.studentFiles,
    reviews: studentViews.studentReviews,
  },
  teacher: {
    dashboard: teacherViews.teacherDashboard,
    reviews: teacherViews.teacherReviews,
    students: teacherViews.teacherStudents,
    notes: teacherViews.teacherNotes,
    qa: teacherViews.teacherQA,
    export: () => teacherViews.teacherExport(),
  },
  admin: {
    dashboard: adminViews.adminDashboard,
    users: adminViews.adminUsers,
    policies: adminViews.adminPolicies,
    rules: adminViews.adminRules,
    templates: adminViews.adminTemplates,
    mcp: adminViews.adminMCP,
    audit: adminViews.adminAudit,
    system: adminViews.adminSystem,
  },
};

function renderShell() {
  const user = state.user;
  document.getElementById('roleTag').textContent = `${ROLE_LABEL[user.role] || user.role}工作台`;
  document.getElementById('userName').textContent = user.name;
  document.getElementById('userRole').textContent = `${ROLE_LABEL[user.role] || user.role} · ${user.major || user.college || ''}`;
  document.getElementById('avatar').textContent = (user.name || '?').slice(0, 1);

  const nav = NAV[user.role] || NAV.student;
  document.getElementById('sideNav').innerHTML = nav.map((item) => `
    <a href="#/${user.role}/${item.key}" data-nav="${item.key}">
      <span class="ico">${item.icon}</span><span>${item.label}</span>
    </a>`).join('');
}

function setActiveNav(view) {
  const nav = NAV[state.role] || [];
  const item = nav.find((x) => x.key === view);
  document.querySelectorAll('[data-nav]').forEach((a) => {
    a.classList.toggle('active', a.dataset.nav === view);
  });
  document.getElementById('crumbTitle').textContent = item ? item.label : '工作台';
  document.getElementById('crumbSub').textContent = item ? ` / ${ROLE_LABEL[state.role] || ''}` : '';
}

function parseRoute() {
  const raw = location.hash.replace(/^#\/?/, '');
  const [role, view] = raw.split('/');
  if (!role || !view || role !== state.role || !RENDER[state.role]?.[view]) {
    location.hash = `#/${defaultRoute(state.role)}`;
    return null;
  }
  return view;
}

async function route() {
  const view = parseRoute();
  if (!view) return;
  state.view = view;
  setActiveNav(view);
  document.getElementById('sidebar').classList.remove('open');
  const fn = RENDER[state.role][view];
  try {
    await fn();
  } catch (err) {
    document.getElementById('view').innerHTML = `<div class="empty">${err.message || '页面加载失败'}</div>`;
  }
  refreshBadge();
}

function bindDownloads() {
  // 由全局事件委托处理，见 init() 中的 click 监听
}

async function refreshBadge() {
  const dot = document.getElementById('bellDot');
  if (!dot) return;
  if (state.role === 'student') {
    try {
      const d = await api('/api/student/notifications');
      state.unread = d.unread || 0;
      dot.classList.toggle('hidden', !state.unread);
    } catch { /* 忽略 */ }
  } else if (state.role === 'teacher') {
    try {
      const d = await api('/api/teacher/overview');
      dot.classList.toggle('hidden', !(d.stats?.unread));
    } catch { /* 忽略 */ }
  }
}

async function init() {
  if (!store.token) { location.href = '/index.html'; return; }
  let me;
  try {
    me = await api('/api/auth/me');
  } catch {
    location.href = '/index.html';
    return;
  }
  state.me = me;
  state.user = me.user;
  state.role = me.user.role;
  store.user = me.user;
  renderShell();

  document.getElementById('btnLogout').onclick = async () => {
    try { await api('/api/auth/logout', { method: 'POST' }); } catch { /* 忽略 */ }
    store.clear();
    location.href = '/index.html';
  };
  document.getElementById('navToggle').onclick = () => {
    document.getElementById('sidebar').classList.toggle('open');
  };
  document.getElementById('btnBell').onclick = () => {
    if (state.role === 'student') location.hash = '#/student/reviews';
    else if (state.role === 'teacher') location.hash = '#/teacher/reviews';
    else location.hash = '#/admin/audit';
  };

  window.addEventListener('hashchange', route);

  // 下载统一走带 token 的请求（文件接口需要鉴权）
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-dl]');
    if (btn) {
      e.preventDefault();
      downloadFile(btn.dataset.dl, btn.dataset.name || '');
      return;
    }
    const link = e.target.closest('a[href^="/api/files/"]');
    if (link) {
      e.preventDefault();
      downloadFile(link.getAttribute('href'), link.textContent.trim());
    }
  });

  if (!location.hash) location.hash = `#/${defaultRoute(state.role)}`;
  await route();
}

document.addEventListener('DOMContentLoaded', () => {
  init().catch((err) => {
    toast(err.message || '初始化失败', 'err');
  });
});
