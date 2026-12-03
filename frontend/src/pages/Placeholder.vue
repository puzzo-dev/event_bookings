<template>
	<div class="rounded-xl border border-dashed border-gray-300 bg-white p-8">
		<h1 class="text-xl font-semibold text-gray-900">{{ title }}</h1>
		<p class="mt-2 max-w-xl text-sm text-gray-600">
			{{ message }}
		</p>
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const title = computed(() => route.meta.title || 'Coming soon')
const message = computed(
	() => route.meta.placeholder || 'This screen is not built yet.',
)
</script>
