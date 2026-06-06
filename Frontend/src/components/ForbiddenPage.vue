<!-- src/components/ForbiddenPage.vue -->
<template>
    <div class="forbi-page">
        <div class="page">
            <h1>403 · Acceso denegado</h1>
            <p>No tienes permisos para ver esta sección.</p>
            <button class="btn-primary" @click="$router.push('/home')">Volver al inicio</button>
        </div>
    </div>
</template>

<style scoped>
.forbi-page {
    background-color: #E8FAFF;
    min-height: 100vh;
    padding: 1rem;
    font-family: 'Poppins', sans-serif, system-ui;
}

.page {
    max-width: 1200px;
    margin: 0 auto;
    align-items: center;
    align-content: center;
    text-align: center;
}


/* BOTONES Y DETALLES */
.btn-primary {
    background: #0077b6;
    color: #fff;
    border: none;
    padding: 0.75rem 1.5rem;
    border-radius: 8px;
    cursor: pointer;
    transition: background 0.2s;
}

.btn-primary:hover {
    background: #005f73;
}

</style>
