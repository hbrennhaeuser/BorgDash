import { useNotifications } from '@/composables/useNotifications'

class BackendMonitor {
  private checkInterval: number | null = null
  private healthInterval: number | null = null
  private readonly CHECK_INTERVAL_MS = 30000 // 30 seconds
  private readonly HEALTH_INTERVAL_MS = 60000 // 60 seconds
  private notifications = useNotifications()

  start() {
    if (this.checkInterval) {
      return // Already running
    }

    // Run initial checks
    this.performCheck()
    this.performHealthCheck()

    // Set up intervals
    this.checkInterval = window.setInterval(() => {
      this.performCheck()
    }, this.CHECK_INTERVAL_MS)

    this.healthInterval = window.setInterval(() => {
      this.performHealthCheck()
    }, this.HEALTH_INTERVAL_MS)
  }

  stop() {
    if (this.checkInterval) {
      clearInterval(this.checkInterval)
      this.checkInterval = null
    }
    if (this.healthInterval) {
      clearInterval(this.healthInterval)
      this.healthInterval = null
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

  private async performHealthCheck() {
    // Only check health if backend is available
    if (!this.notifications.isBackendAvailable.value) {
      return
    }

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
        
        // Clear any existing system health warnings first
        this.notifications.clearSystemHealthWarnings()
        
        // Check for system health issues
        if (healthData.status !== 'healthy') {
          this.notifications.addSystemHealthWarning(
            `System status is: ${healthData.status}. Please check the system health page for more details.`
          )
        }
        
        // Check for configuration errors
        if (healthData.has_config_errors && healthData.config_error_count > 0) {
          this.notifications.addSystemHealthWarning(
            `${healthData.config_error_count} configuration error${healthData.config_error_count > 1 ? 's' : ''} detected. Please check the system health page.`
          )
        }
      }
    } catch (error) {
      console.warn('System health check failed:', error)
      // Don't show notification for health check failures if backend is already marked as unavailable
      if (this.notifications.isBackendAvailable.value) {
        this.notifications.addSystemHealthWarning(
          'Unable to check system health. Please verify the backend is functioning properly.'
        )
      }
    }
  }

  // Force a health check (useful for manual refresh)
  async forceHealthCheck() {
    await this.performHealthCheck()
  }

  // Force a connectivity check (useful for clearing stale notifications)
  async forceConnectivityCheck() {
    await this.performCheck()
  }
}

// Create singleton instance
export const backendMonitor = new BackendMonitor()
