<template>
  <Teleport to="body">
    <div
      v-if="currentNotification"
      class="fixed bottom-0 left-0 right-0 z-[9999] transform transition-transform duration-300"
      :class="{ 'translate-y-0': currentNotification, 'translate-y-full': !currentNotification }"
    >
      <div
        :class="[
          'w-full px-4 py-3 shadow-lg border-t-2 border-t-gray-200 backdrop-blur-sm',
          getBannerClasses(currentNotification.type)
        ]"
        :style="currentNotification.type === 'error' ? { backgroundColor: 'rgba(220, 38, 38, 0.75)' } : {}"
      >
        <div class="max-w-7xl mx-auto flex items-center justify-between gap-4">
          <!-- Icon and content -->
          <div class="flex items-center gap-3 min-w-0 flex-1">
            <!-- Icon -->
            <div class="flex-shrink-0">
              <WarningIcon
                v-if="currentNotification.type === 'warning'"
                class="h-5 w-5"
                :class="getIconClasses(currentNotification.type)"
              />
              <XCircleIcon
                v-else-if="currentNotification.type === 'error'"
                class="h-5 w-5"
                :class="getIconClasses(currentNotification.type)"
              />
              <InformationCircleIcon
                v-else
                class="h-5 w-5"
                :class="getIconClasses(currentNotification.type)"
              />
            </div>
            
            <!-- Content -->
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-2 flex-wrap">
                <span 
                  class="font-medium text-sm"
                  :class="getTitleClasses()"
                >
                  {{ currentNotification.title }}
                </span>
                <span 
                  class="text-sm"
                  :class="getMessageClasses(currentNotification.type)"
                >
                  {{ currentNotification.message }}
                </span>
              </div>
            </div>
          </div>

          <!-- Actions and timestamp -->
          <div class="flex items-center gap-3 flex-shrink-0">
            <!-- Timestamp -->
            <span 
              class="text-xs opacity-75"
              :class="getMessageClasses(currentNotification.type)"
            >
              {{ formatTimestamp(currentNotification.timestamp) }}
            </span>
            
            <!-- Close button for non-persistent notifications -->
            <button
              v-if="!currentNotification.persistent"
              @click="removeNotification(currentNotification.id)"
              class="p-1 rounded-full hover:bg-black/10 transition-colors"
              :class="getCloseButtonClasses(currentNotification.type)"
              title="Dismiss"
            >
              <XMarkIcon class="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useNotifications } from '@/composables/useNotifications'
import WarningIcon from '@/components/icons/WarningIcon.vue'
import XMarkIcon from '@/components/icons/XMarkIcon.vue'
import XCircleIcon from '@/components/icons/XCircleIcon.vue'
import InformationCircleIcon from '@/components/icons/InformationCircleIcon.vue'

const { notifications, removeNotification } = useNotifications()

// Show only the most recent notification
const currentNotification = computed(() => {
  return notifications.value.length > 0 ? notifications.value[notifications.value.length - 1] : null
})

const getBannerClasses = (type: string) => {
  switch (type) {
    case 'error':
      return 'border-red-500 text-white'
    case 'warning':
      return 'bg-amber-600/95 border-amber-500 text-white'
    case 'info':
    default:
      return 'bg-blue-600/95 border-blue-500 text-white'
  }
}

const getIconClasses = (type: string) => {
  switch (type) {
    case 'error':
      return 'text-red-200'
    case 'warning':
      return 'text-amber-200'
    case 'info':
    default:
      return 'text-blue-200'
  }
}

const getTitleClasses = () => {
  return 'text-white'  // All white for better contrast on colored backgrounds
}

const getMessageClasses = (type: string) => {
  switch (type) {
    case 'error':
      return 'text-red-100'
    case 'warning':
      return 'text-amber-100'
    case 'info':
    default:
      return 'text-blue-100'
  }
}

const getCloseButtonClasses = (type: string) => {
  switch (type) {
    case 'error':
      return 'text-red-200 hover:text-white'
    case 'warning':
      return 'text-amber-200 hover:text-white'
    case 'info':
    default:
      return 'text-blue-200 hover:text-white'
  }
}

const formatTimestamp = (timestamp: Date) => {
  const now = new Date()
  const diff = now.getTime() - timestamp.getTime()
  const minutes = Math.floor(diff / 60000)
  
  if (minutes < 1) {
    return 'Just now'
  } else if (minutes < 60) {
    return `${minutes}m ago`
  } else {
    const hours = Math.floor(minutes / 60)
    if (hours < 24) {
      return `${hours}h ago`
    } else {
      return timestamp.toLocaleDateString()
    }
  }
}
</script>

<style scoped>
/* Ensure the banner doesn't interfere with page content */
body {
  padding-bottom: env(safe-area-inset-bottom);
}
</style>
