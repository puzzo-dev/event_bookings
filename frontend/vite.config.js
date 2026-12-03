import path from 'path'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'

export default defineConfig({
	plugins: [
		frappeui({
			frappeProxy: true,
			lucideIcons: true,
			jinjaBootData: true,
			buildConfig: {
				outDir: '../event_bookings/public/frontend',
				emptyOutDir: true,
				indexHtmlPath: '../event_bookings/www/portal.html',
			},
		}),
		vue(),
	],
	resolve: {
		alias: {
			'@': path.resolve(__dirname, 'src'),
		},
	},
	build: {
		outDir: '../event_bookings/public/frontend',
		emptyOutDir: true,
		target: 'esnext',
	},
	optimizeDeps: {
		include: ['feather-icons', 'echarts'],
	},
	server: {
		allowedHosts: true,
	},
})
