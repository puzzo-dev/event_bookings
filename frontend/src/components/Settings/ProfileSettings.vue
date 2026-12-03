<template>
	<div class="flex h-full flex-col gap-6 px-6 py-8 text-ink-gray-8">
		<div class="flex items-center justify-between px-2">
			<div class="flex flex-col gap-1">
				<h2 class="text-2xl-semibold leading-none">Profile</h2>
				<p class="text-p-base text-ink-gray-6">Manage your profile and login information.</p>
			</div>
			<Button label="Save" variant="solid" :loading="saving" @click="saveName" />
		</div>
		<div v-if="user" class="flex flex-col gap-8 px-2">
			<div class="flex items-center gap-3">
				<FileUploader
					:upload-args="{ doctype: 'User', docname: user.name, fieldname: 'user_image' }"
					@success="onImage"
				>
					<template #default="{ openFileSelector, uploading }">
						<button type="button" class="relative" @click="openFileSelector">
							<Avatar class="!size-14" :image="user.user_image" :label="fullName" />
							<span v-if="uploading" class="absolute inset-0 rounded-full bg-black/20" />
						</button>
					</template>
				</FileUploader>
				<div class="flex flex-col gap-1">
					<div v-if="!editingName" class="flex items-center gap-1">
						<span class="text-2xl font-semibold text-ink-gray-8">{{ fullName }}</span>
						<Button variant="ghost" icon="edit-2" @click="editingName = true" />
					</div>
					<div v-else class="flex items-center gap-2">
						<FormControl v-model="fullName" type="text" />
						<Button variant="outline" label="Save" :loading="saving" @click="saveName" />
					</div>
					<span class="text-p-sm text-ink-gray-6">{{ user.email || user.name }}</span>
				</div>
			</div>

			<div class="flex items-center justify-between gap-4">
				<div>
					<div class="text-base-medium text-ink-gray-8">Password</div>
					<div class="text-p-sm text-ink-gray-6">Change your account password.</div>
				</div>
				<Button label="Change password" @click="showPassword = true" />
			</div>
		</div>
	</div>

	<Dialog v-model:open="showPassword" title="Change password">
		<template #body-content>
			<div class="space-y-3">
				<FormControl v-model="password.old_password" type="password" label="Current password" />
				<FormControl v-model="password.new_password" type="password" label="New password" />
			</div>
		</template>
		<template #actions>
			<div class="flex justify-end gap-2">
				<Button variant="outline" label="Cancel" @click="showPassword = false" />
				<Button variant="solid" label="Update" :loading="savingPassword" @click="changePassword" />
			</div>
		</template>
	</Dialog>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Avatar, Button, Dialog, FileUploader, FormControl, call } from 'frappe-ui'
import { sessionStore } from '@/stores/session'
import { notifyError, notifySuccess } from '@/utils/notify'

const session = sessionStore()
const user = ref(null)
const editingName = ref(false)
const saving = ref(false)
const showPassword = ref(false)
const savingPassword = ref(false)
const password = reactive({ old_password: '', new_password: '' })

const fullName = computed({
	get: () =>
		[user.value?.first_name, user.value?.last_name].filter(Boolean).join(' ') ||
		session.fullName ||
		'',
	set: (value) => {
		const [first, ...rest] = value.split(' ')
		user.value.first_name = first || ''
		user.value.last_name = rest.join(' ')
	},
})

async function load() {
	user.value = await call('frappe.client.get', {
		doctype: 'User',
		name: session.user,
	})
}

async function saveName() {
	if (!user.value) return
	saving.value = true
	try {
		await call('frappe.client.set_value', {
			doctype: 'User',
			name: session.user,
			fieldname: {
				first_name: user.value.first_name,
				last_name: user.value.last_name,
			},
		})
		editingName.value = false
		notifySuccess('Profile updated')
	} catch (e) {
		notifyError(e, 'Could not update profile')
	} finally {
		saving.value = false
	}
}

async function onImage(file) {
	const fileUrl = file?.file_url
	if (!fileUrl) return
	user.value.user_image = fileUrl
	await call('frappe.client.set_value', {
		doctype: 'User',
		name: session.user,
		fieldname: 'user_image',
		value: fileUrl,
	})
	notifySuccess('Photo updated')
}

async function changePassword() {
	savingPassword.value = true
	try {
		await call('frappe.core.doctype.user.user.update_password', {
			old_password: password.old_password,
			new_password: password.new_password,
		})
		showPassword.value = false
		password.old_password = ''
		password.new_password = ''
		notifySuccess('Password updated')
	} catch (e) {
		notifyError(e, 'Could not change password')
	} finally {
		savingPassword.value = false
	}
}

onMounted(load)
</script>
