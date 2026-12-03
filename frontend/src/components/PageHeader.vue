<template>
	<Teleport to="#app-header">
		<header class="flex h-10.5 items-center justify-between py-[7px] pl-5">
			<div class="flex min-w-0 items-center gap-2">
				<slot name="left" />
			</div>
			<div class="flex items-center gap-2">
				<slot name="right" />
			</div>
		</header>
	</Teleport>
</template>
