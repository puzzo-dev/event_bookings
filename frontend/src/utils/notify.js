import { toast } from 'frappe-ui'

export function errorText(error, fallback = 'Something went wrong') {
	return error?.messages?.[0] || error?.message || fallback
}

export function notifySuccess(message) {
	toast.success(message)
}

export function notifyError(error, fallback) {
	toast.error(typeof error === 'string' ? error : errorText(error, fallback))
}
