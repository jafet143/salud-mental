// src/stores/auth.js
import { defineStore } from 'pinia';

export const useAuthStore = defineStore('auth', {
  state: () => ({
    name: '',
    email: '',
    username: '',
    roles: [],       // realm roles
    clientRoles: [], // client roles (vue-app)
    initials: '',
  }),
  getters: {
    displayName: (s) => s.name || s.username || s.email || 'Usuario',
    hasRole: (s) => (role) => s.roles.includes(role),
    hasAnyRole: (s) => (roles = []) => roles.some(r => s.roles.includes(r)),
    hasClientRole: (s) => (role) => s.clientRoles.includes(role),
  },
  actions: {
    initFromTokenParsed(tp, clientId = 'vue-app') {
      this.username = tp?.preferred_username || '';
      this.name = tp?.name || `${tp?.given_name || ''} ${tp?.family_name || ''}`.trim();
      this.email = tp?.email || '';
      this.roles = tp?.realm_access?.roles || [];
      this.clientRoles = tp?.resource_access?.[clientId]?.roles || [];
      const base = this.name || this.username || this.email || '';
      this.initials = base.split(' ').filter(Boolean).map(n => n[0]).join('').slice(0, 2).toUpperCase();
    },
  },
});
