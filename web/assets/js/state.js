export const state = {
  me: null,
  user: null,
  role: null,
  view: 'dashboard',
  sessionId: null,
  pendingAction: null,
  pendingParams: null,
  unread: 0,
};

export function go(path) {
  location.hash = `#/${path}`;
}

export function defaultRoute(role) {
  return { student: 'student/dashboard', teacher: 'teacher/dashboard', admin: 'admin/dashboard' }[role] || 'student/dashboard';
}
