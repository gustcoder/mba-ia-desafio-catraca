import '@fontsource/source-sans-pro/400.css'
import '@fontsource/source-sans-pro/700.css'
import './styles/theme.css'
import { createPinia } from 'pinia'
import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router'

createApp(App).use(createPinia()).use(router).mount('#app')
