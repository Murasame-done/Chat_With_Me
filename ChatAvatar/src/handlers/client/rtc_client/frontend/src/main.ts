import { createApp } from 'vue'
import { createPinia } from 'pinia'
import vClickOutside from 'click-outside-vue3'
import 'ant-design-vue/dist/reset.css'
import './style.less'
import App from './App.vue'

const app = createApp(App)
app.use(createPinia())
app.use(vClickOutside)
app.mount('#app')
