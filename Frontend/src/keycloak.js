// src/keycloak.js
import Keycloak from 'keycloak-js';

export const keycloak = new Keycloak({
  url: 'http://localhost:8180',
  realm: 'Mente Laboral',       // EXACTO al nombre del realm
  clientId: 'vue-app',
});
