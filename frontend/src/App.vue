<template>
  <div id="app" class="min-h-screen bg-gray-50">
    <RouterView />
    <NotificationBanner />
  </div>
</template>

<script setup lang="ts">
import { RouterView } from 'vue-router'
import { onMounted, onUnmounted } from 'vue'
import NotificationBanner from '@/components/NotificationBanner.vue'
import { backendMonitor } from '@/services/backendMonitor'

// Start backend monitoring when app mounts
onMounted(() => {
  backendMonitor.start()
})

// Stop monitoring when app unmounts
onUnmounted(() => {
  backendMonitor.stop()
})
</script>
