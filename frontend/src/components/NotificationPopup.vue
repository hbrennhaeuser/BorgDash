<template>
  <Teleport to="body">
    <div
      v-if="notifications.length > 0"
      class="fixed top-4 right-4 z-[9999] space-y-3 max-w-sm"
    >
      <TransitionGroup
        name="notification"
        tag="div"
        class="space-y-3"
      >
        <div
          v-for="notification in notifications"
          :key="notification.id"
          :class="[
            'rounded-lg shadow-lg border p-4 backdrop-blur-sm',
            getNotificationClasses(notification.type)
          ]"
        >
          <div class="flex items-start gap-3">
            <!-- Icon -->
            <div class="flex-shrink-0 mt-0.5">
              <WarningIcon
                v-if="notification.type === 'warning'"
                class="h-5 w-5 text-amber-500"
              />
              <XCircleIcon
                v-else-if="notification.type === 'error'"
                class="h-5 w-5 text-red-500"
              />
              <InformationCircleIcon
                v-else
                class="h-5 w-5 text-blue-500"
              />
            </div>
            
            <!-- Content -->
            <div class="flex-1 min-w-0">
              <h4 class="text-sm font-medium" :class="getTitleClasses(notification.type)">
                {{ notification.title }}
              </h4>
              <p class="mt-1 text-sm" :class="getMessageClasses(notification.type)">
                {{ notification.message }}
              </p>
              
              <!-- Timestamp -->
              <p class="mt-2 text-xs opacity-75" :class="getMessageClasses(notification.type)">
                {{ formatTimestamp(notification.timestamp) }}
              </p>
            </div>
            
            <!-- Close button for non-persistent notifications -->
            <button
              v-if="!notification.persistent"
              @click="removeNotification(notification.id)"
              class="flex-shrink-0 ml-2 p-1 rounded-full hover:bg-black/10 transition-colors"
              :class="getCloseButtonClasses(notification.type)"
            >
              <XMarkIcon class="h-4 w-4" />
            </button>
          </div>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { useNotifications } from '@/composables/useNotifications'
import WarningIcon from '@/components/icons/WarningIcon.vue'
import XMarkIcon from '@/components/icons/XMarkIcon.vue'
import XCircleIcon from '@/components/icons/XCircleIcon.vue'
import InformationCircleIcon from '@/components/icons/InformationCircleIcon.vue'

// You'll need to create these icons or use existing ones
// const XCircleIcon = WarningIcon // Placeholder - replace with actual X circle icon
// const InformationCircleIcon = WarningIcon // Placeholder - replace with actual info icon

const { notifications, removeNotification } = useNotifications()

const getNotificationClasses = (type: string) => {
  switch (type) {
    case 'error':
      return 'bg-red-50/90 border-red-200 text-red-900'
    case 'warning':
      return 'bg-amber-50/90 border-amber-200 text-amber-900'
    case 'info':
    default:
      return 'bg-blue-50/90 border-blue-200 text-blue-900'
  }
}

const getTitleClasses = (type: string) => {
  switch (type) {
    case 'error':
      return 'text-red-900'
    case 'warning':
      return 'text-amber-900'
    case 'info':
    default:
      return 'text-blue-900'
  }
}

const getMessageClasses = (type: string) => {
  switch (type) {
    case 'error':
      return 'text-red-700'
    case 'warning':
      return 'text-amber-700'
    case 'info':
    default:
      return 'text-blue-700'
  }
}

const getCloseButtonClasses = (type: string) => {
  switch (type) {
    case 'error':
      return 'text-red-400 hover:text-red-600'
    case 'warning':
      return 'text-amber-400 hover:text-amber-600'
    case 'info':
    default:
      return 'text-blue-400 hover:text-blue-600'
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
/* Transition animations */
.notification-enter-active,
.notification-leave-active {
  transition: all 0.3s ease;
}

.notification-enter-from {
  opacity: 0;
  transform: translateX(100%);
}

.notification-leave-to {
  opacity: 0;
  transform: translateX(100%);
}

.notification-move {
  transition: transform 0.3s ease;
}
</style>
