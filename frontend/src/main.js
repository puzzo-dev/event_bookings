import './index.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import {
	FrappeUI,
	Button,
	Input,
	TextInput,
	FormControl,
	ErrorMessage,
	Dialog,
	Alert,
	Badge,
	setConfig,
	frappeRequest,
	FeatherIcon,
} from 'frappe-ui'

import App from './App.vue'
import router from './router'
import { sessionStore } from './stores/session'

let app = createApp(App)
const pinia = createPinia()

setConfig('resourceFetcher', frappeRequest)

app.use(FrappeUI)
app.use(pinia)
app.use(router)

for (const [name, component] of Object.entries({
	Button,
	TextInput,
	Input,
	FormControl,
	ErrorMessage,
	Dialog,
	Alert,
	Badge,
	FeatherIcon,
})) {
	app.component(name, component)
}

app.mount('#app')

const session = sessionStore()
session.initialize()
