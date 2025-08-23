import { useNotifications } from '@/composables/useNotifications'

class BackendMonitor {
  private checkInterval: number | null = null
  private readonly CHECK_INTERVAL_MS = 30000 // 30 seconds
  private notifications = useNotifications()

  start() {
    if (this.checkInterval) {
      return // Already running
    }

    // Run initial check
    this.performCheck()

    // Set up interval for connectivity checks only
    this.checkInterval = window.setInterval(() => {
      this.performCheck()
    }, this.CHECK_INTERVAL_MS)
  }

  stop() {
    if (this.checkInterval) {
      clearInterval(this.checkInterval)
      this.checkInterval = null
    }
  }

  private async performCheck() {
    try {
      // Simple ping to check if backend is responding
      await fetch('/api/v1/ping', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json'
        },
        // Short timeout for ping
        signal: AbortSignal.timeout(5000)
      })

      // Any response (even error codes) means backend is reachable
      // Only network failures (no response) are critical
      this.notifications.setBackendStatus(true)
      
    } catch (error) {
      // Only network/timeout errors mean backend is truly unavailable
      console.warn('Backend connectivity check failed:', error)
      this.notifications.setBackendStatus(false)
    }
  }

  // Force a health check (useful for manual refresh on SystemHealth page)
  async forceHealthCheck() {
    try {
      // Use the public health endpoint (no auth required)
      const response = await fetch('/api/v1/health/public', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json'
        },
        signal: AbortSignal.timeout(10000)
      })

      if (response.ok) {
        const healthData = await response.json()
        console.log('Health check completed:', healthData)
        // Health data is only used by the SystemHealth page, not for notifications
        return healthData
      }
    } catch (error) {
      console.warn('Manual health check failed:', error)
      throw error
    }
  }

  // Force a connectivity check (useful for clearing stale notifications)
  async forceConnectivityCheck() {
    await this.performCheck()
  }
}

// Create singleton instance
export const backendMonitor = new BackendMonitor()
