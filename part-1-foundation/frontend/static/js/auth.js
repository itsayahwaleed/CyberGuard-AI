/**
 * Session/route-guard helpers. Every protected page calls
 * `requireAuth()` (and, where relevant, `requireRole('admin')`) at the
 * top of its bootstrap script, before rendering anything sensitive.
 */
const Auth = {
  isLoggedIn(){
    return !!getToken();
  },

  /** Redirects to /login.html if there's no token. Returns the cached user (best-effort) otherwise. */
  requireAuth(){
    if (!this.isLoggedIn()){
      const next = encodeURIComponent(location.pathname + location.search);
      location.href = `/login.html?next=${next}`;
      return null;
    }
    return getCachedUser();
  },

  /** Call after requireAuth(). Redirects to the dashboard with a "forbidden" flag if the role doesn't match. */
  requireRole(...roles){
    const user = getCachedUser();
    if (!user || !roles.includes(user.role)){
      location.href = '/dashboard.html?forbidden=1';
      return false;
    }
    return true;
  },

  async logout(){
    try { await Api.logout(); } catch { /* best-effort - clear local session regardless */ }
    clearSession();
    location.href = '/login.html';
  },

  /** Refreshes the cached user from /auth/me (e.g. after login, or to confirm the token is still valid). */
  async refreshUser(){
    const user = await Api.me();
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
    return user;
  }
};
