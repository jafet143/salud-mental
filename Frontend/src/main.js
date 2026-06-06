// src/main.js
import { createApp } from 'vue';
import { createPinia } from 'pinia';
import App from './App.vue';
import router from './router';
import 'bootstrap/dist/css/bootstrap.min.css';

import axios from 'axios';
import { keycloak } from './keycloak';
import { useAuthStore } from './stores/auth'; // <- el store del usuario/roles

async function bootstrap() {
  try {
    // 1) Inicia Keycloak ANTES de montar Vue
    const authenticated = await keycloak.init({
      onLoad: 'login-required',
      pkceMethod: 'S256',
      checkLoginIframe: false,
    });

    if (!authenticated) {
      return keycloak.login();
    }

    // 2) Marca sesión y prepara datos del usuario/roles
    localStorage.setItem('auth', '1');
    localStorage.setItem('userName', keycloak.tokenParsed?.preferred_username || '');

    // Pinia store: inyecta nombre, roles realm/client, iniciales, etc.
    const pinia = createPinia();
    const app = createApp(App);
    app.use(pinia);
    const auth = useAuthStore(pinia);
    auth.initFromTokenParsed(keycloak.tokenParsed, 'vue-app');

    // (opcional) si no trae 'name' en el token, puedes consultar userinfo:
    // if (!auth.name && keycloak.tokenParsed?.iss) {
    //   await auth.fetchUserInfo(keycloak.tokenParsed.iss, keycloak.token);
    // }

    // 3) Configura Axios con el token
    axios.defaults.headers.common.Authorization = `Bearer ${keycloak.token}`;

    // 4) Refresca el token cada 30s (si faltan <60s para expirar lo renueva)
    setInterval(async () => {
      try {
        const refreshed = await keycloak.updateToken(60);
        if (refreshed) {
          axios.defaults.headers.common.Authorization = `Bearer ${keycloak.token}`;
          // Si quieres, vuelve a sincronizar nombre/roles por si cambiaron:
          auth.initFromTokenParsed(keycloak.tokenParsed, 'vue-app');
        }
      } catch {
        keycloak.login();
      }
    }, 30000);

    // 5) Monta la app UNA sola vez
    app.use(router);
    app.mount('#app');
  } catch (err) {
    console.error('Keycloak init error:', err);
    keycloak.login(); // fallback
  }
}

bootstrap();
