# app/settings.py
KEYCLOAK_ISSUER = "http://localhost:8180/realms/Mente Laboral"
KEYCLOAK_AUDIENCE = "vue-app"
JWKS_URL = f"{KEYCLOAK_ISSUER}/protocol/openid-connect/certs"
