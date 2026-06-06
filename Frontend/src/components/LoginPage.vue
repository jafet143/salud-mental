<template>
  <div class="login-page">
    <div class="decor decor-top"></div>
    <div class="decor decor-bottom"></div>
    <div class="content-wrapper">
      <div class="illustration">
        <img :src="illustration" alt="Meditación" />
      </div>
      <div class="form-card">
        <div class="logo-wrapper">
          <img :src="logo" alt="Mente Laboral" class="logo" />
        </div>
        <h1 class="title">{{ forgotMode ? 'Recuperar contraseña' : 'Iniciar sesión' }}</h1>
        <form @submit.prevent="forgotMode ? sendReset() : login()" class="login-form">
          <div class="input-group">
            <input v-model="email" type="email"
              :placeholder="forgotMode ? 'Correo para restaurar contraseña' : 'Correo electrónico'" required />
          </div>
          <div v-if="!forgotMode" class="input-group">
            <input v-model="password" type="password" placeholder="Contraseña" required />
          </div>
          <div class="forgot-password">
            <a href="#" @click.prevent="toggleMode">
              {{ forgotMode ? 'Volver al inicio de sesión' : '¿Olvidaste tu contraseña?' }}
            </a>
          </div>
          <button type="submit" class="btn-login">
            {{ forgotMode ? 'Enviar correo' : 'Iniciar sesión' }}
          </button>
        </form>
      </div>
    </div>
  </div>
</template>


<script>
import logo from '@/assets/MENTE LABORAL.png';
import illustration from '@/assets/meditacion.png';

export default {
  name: 'LoginPage',
  computed: {
    logo: () => logo,
    illustration: () => illustration
  },
  data() { return { email: '', password: '' }; },
  methods: {
    login() {
      if (!this.email || !this.password) {
        alert('Por favor ingresa tu correo y contraseña.');
        return;
      }
      localStorage.setItem('auth', '1');              // marca sesión
      localStorage.setItem('userName', this.email);   // opcional
      this.$router.push('/home');                     // ve a Home
    }

  }
}
</script>


<style scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  background-color: #E8FAFF;
  display: flex;
  justify-content: center;
  align-items: center;
  overflow: hidden;
}

.decor {
  position: absolute;
  background: rgba(255, 255, 255, 0.7);
  border-radius: 50%;
  z-index: 1;
}

.decor-top {
  width: 300px;
  height: 300px;
  top: -100px;
  left: -100px;
}

.decor-bottom {
  width: 350px;
  height: 350px;
  bottom: -125px;
  right: -125px;
}

.content-wrapper {
  position: relative;
  display: flex;
  width: 90%;
  max-width: 960px;
  z-index: 2;
}

.illustration {
  flex: 1;
  display: none;
  overflow: hidden;
  background: #ffffff;
  padding: 3rem;
  border-radius: 1.5rem;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  align-items: center;
}

.illustration img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

@media (min-width: 768px) {
  .illustration {
    display: block;
  }
}

.form-card {
  flex: 1;
  background: #ffffff;
  padding: 3rem;
  border-radius: 1.5rem;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  align-items: center;
}

.logo-wrapper {
  text-align: center;
  margin-bottom: 2rem;
}

.logo {
  max-width: 400px;
}

.title {
  font-size: 2.25rem;
  color: #023047;
  margin-bottom: 2rem;
}

.login-form {
  width: 100%;
  max-width: 360px;
}

.input-group {
  margin-bottom: 1.5rem;
}

.input-group input {
  width: 100%;
  padding: 0.75rem 1rem;
  font-size: 1rem;
  border: 1px solid #ccc;
  border-radius: 0.75rem;
  transition: border-color 0.3s;
}

.input-group input:focus {
  border-color: #023047;
  outline: none;
}

.forgot-password {
  text-align: right;
  margin-bottom: 2rem;
}

.forgot-password a {
  color: #023047;
  font-size: 0.9rem;
  text-decoration: none;
  transition: color 0.3s;
}

.forgot-password a:hover {
  color: #005f73;
}

.btn-login {
  width: 100%;
  padding: 0.75rem;
  font-size: 1.15rem;
  background: #0077b6;
  color: #fff;
  border: none;
  border-radius: 0.75rem;
  cursor: pointer;
  transition: background 0.3s;
}

.btn-login:hover {
  background: #005f73;
}
</style>