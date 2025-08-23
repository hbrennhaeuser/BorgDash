import { ref } from 'vue'

export interface Notification {
  id: string
  type: 'error' | 'warning' | 'info'
  title: string
  message: string
  persistent: boolean
  timestamp: Date
}

// Global notification state
const notifications = ref<Notification[]>([])
const isBackendAvailable = ref(true) // Start optimistic
const lastBackendCheck = ref<Date | null>(null)

export function useNotifications() {
  const addNotification = (notification: Omit<Notification, 'id' | 'timestamp'>) => {
    const newNotification: Notification = {
      ...notification,
      id: Date.now().toString() + Math.random().toString(36).substr(2, 9),
      timestamp: new Date()
    }
    
    // For persistent notifications, remove any existing ones with the same title
    if (notification.persistent) {
      notifications.value = notifications.value.filter(n => n.title !== notification.title)
    }
    
    notifications.value.push(newNotification)
  }

  const removeNotification = (id: string) => {
    const index = notifications.value.findIndex(n => n.id === id)
    if (index > -1) {
      notifications.value.splice(index, 1)
    }
  }

  const clearNotifications = () => {
    notifications.value = []
  }

  const setBackendStatus = (available: boolean) => {
    isBackendAvailable.value = available
    lastBackendCheck.value = new Date()
    
    if (!available) {
      addNotification({
        type: 'error',
        title: 'Backend Connection Lost',
        message: 'Unable to connect to the backend server. Some features may not work properly.',
        persistent: true
      })
    } else {
      // Remove backend unavailable notification if backend is back online
      notifications.value = notifications.value.filter(n => n.title !== 'Backend Connection Lost')
    }
  }

  const addSystemHealthWarning = (message: string) => {
    // No longer adding system health warnings to notifications
    // Config errors should only be visible on the SystemHealth page
    console.log('System health warning (not shown in banner):', message)
  }

  const clearSystemHealthWarnings = () => {
    // Remove any existing system health warnings if they exist
    notifications.value = notifications.value.filter(n => n.title !== 'System Health Issue')
  }

  return {
    notifications: notifications,
    isBackendAvailable,
    lastBackendCheck,
    addNotification,
    removeNotification,
    clearNotifications,
    setBackendStatus,
    addSystemHealthWarning,
    clearSystemHealthWarnings
  }
}
