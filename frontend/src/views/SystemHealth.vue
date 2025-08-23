<template>
  <div class="min-h-screen bg-gray-50 flex flex-col">
    <AppHeader />
    
    <div class="pt-16 flex-1">
      <main class="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        <div class="px-4 py-6 sm:px-0">
          <!-- Page Header -->
          <div class="mb-8 flex justify-between items-start">
            <div>
              <h1 class="page-title">System Health</h1>
              <p class="page-subtitle">System status and configuration information</p>
            </div>
            <div class="flex items-center space-x-3">
              <!-- Config Reload Button -->
              <button
                @click="reloadConfiguration"
                class="inline-flex items-center px-4 py-2 border border-gray-300 button-text rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
                title="Reload configuration"
                :disabled="loading"
              >
                <CogIcon class="h-4 w-4 mr-2" />
                Reload Config
              </button>
              <!-- Refresh Button -->
              <button
                @click="loadHealthData"
                class="inline-flex items-center px-4 py-2 border border-gray-300 button-text rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
                title="Refresh system health"
                :disabled="loading"
              >
                <RefreshIcon :class="['h-4 w-4 mr-2', { 'animate-spin': loading }]" />
                Refresh
              </button>
            </div>
          </div>

          <!-- Loading State -->
          <div v-if="loading" class="text-center py-12">
            <div class="bg-white rounded-lg shadow-sm border border-gray-200 p-8 max-w-2xl mx-auto">
              <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
              <p class="text-gray-600">Loading system health information...</p>
            </div>
          </div>

          <!-- Error State -->
          <div v-else-if="error" class="text-center py-12">
            <div class="bg-white rounded-lg shadow-sm border border-red-200 p-8 max-w-2xl mx-auto">
              <div class="flex items-center justify-center w-16 h-16 mx-auto bg-red-100 rounded-full mb-4">
                <WarningIcon class="h-8 w-8 text-red-600" />
              </div>
              <h2 class="section-title text-red-900 mb-2">Health Check Failed</h2>
              <p class="text-red-600 mb-6">{{ error }}</p>
              <button
                @click="loadHealthData"
                class="btn-primary"
              >
                Retry
              </button>
            </div>
          </div>

          <!-- Health Information -->
          <div v-else class="space-y-6">
            <!-- Overall Status Card -->
            <div class="bg-white rounded-lg shadow-sm border border-gray-200">
              <div class="px-6 py-4 border-b border-gray-200">
                <h2 class="section-title">Overall System Status</h2>
              </div>
              <div class="p-6">
                <div class="flex items-center gap-4">
                  <div class="flex items-center justify-center w-12 h-12 rounded-full" :class="statusIndicatorClass">
                    <CheckIcon v-if="healthData?.status === 'healthy'" class="h-6 w-6 text-white" />
                    <WarningIcon v-else class="h-6 w-6 text-white" />
                  </div>
                  <div>
                    <div class="text-lg font-semibold capitalize" :class="statusTextClass">
                      {{ healthData?.status || 'Unknown' }}
                    </div>
                    <div class="text-sm text-gray-600">
                      Last checked: {{ formatTimestamp(healthData?.timestamp) }}
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <!-- System & Version Information -->
            <div class="bg-white rounded-lg shadow-sm border border-gray-200">
              <div class="px-6 py-4 border-b border-gray-200">
                <h2 class="section-title">System & Version Information</h2>
              </div>
              <div class="p-6">
                <dl class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <dt class="label-text">Backend Version</dt>
                    <dd class="mt-1 text-sm text-gray-900 font-mono">{{ backendVersion }}</dd>
                  </div>
                  <div>
                    <dt class="label-text">Frontend Version</dt>
                    <dd class="mt-1 text-sm text-gray-900 font-mono">{{ frontendVersion }}</dd>
                  </div>
                  <div>
                    <dt class="label-text">API Compatibility</dt>
                    <dd class="mt-1 text-sm text-gray-900">
                      <span v-if="backendVersion !== 'N/A'" class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                        Compatible
                      </span>
                      <span v-else class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                        Unknown
                      </span>
                    </dd>
                  </div>
                  <div>
                    <dt class="label-text">Build Environment</dt>
                    <dd class="mt-1 text-sm text-gray-900">Production</dd>
                  </div>
                </dl>
                
                <!-- Separator -->
                <div class="border-t border-gray-200 my-6"></div>
                
                <!-- System Information -->
                <dl class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <dt class="label-text">Total Jobs</dt>
                    <dd class="mt-1 text-sm text-gray-900">{{ healthData?.system_info?.total_jobs ?? 'N/A' }}</dd>
                  </div>
                  <div>
                    <dt class="label-text">Configuration Directory</dt>
                    <dd class="mt-1 text-sm text-gray-900 font-mono">{{ healthData?.system_info?.config_directory || 'N/A' }}</dd>
                  </div>
                  <div>
                    <dt class="label-text">Data Directory</dt>
                    <dd class="mt-1 text-sm text-gray-900 font-mono">{{ healthData?.system_info?.data_directory || 'N/A' }}</dd>
                  </div>
                  <div>
                    <dt class="label-text">Uptime</dt>
                    <dd class="mt-1 text-sm text-gray-900">{{ systemUptime }}</dd>
                  </div>
                </dl>
              </div>
            </div>

            <!-- Configuration Issues -->
            <div v-if="healthData?.has_config_errors" class="bg-white rounded-lg shadow-sm border border-red-500">
              <div class="px-6 py-4 border-b border-red-500 text-white" style="background-color: rgba(220, 38, 38, 0.95);">
                <h2 class="section-title text-white">Configuration Issues</h2>
                <p class="text-sm text-red-100">
                  {{ healthData.config_error_count }} configuration {{ healthData.config_error_count === 1 ? 'error' : 'errors' }} detected
                </p>
              </div>
              <div class="p-6">
                <div class="space-y-3">
                  <div
                    v-for="(error, index) in healthData.config_errors"
                    :key="index"
                    class="flex items-start gap-3 p-3 bg-red-50 rounded-md border border-red-200"
                  >
                    <WarningIcon class="h-5 w-5 text-red-500 mt-0.5 flex-shrink-0" />
                    <div class="flex-1">
                      <p class="text-sm text-red-800">{{ error }}</p>
                    </div>
                  </div>
                </div>
                <div class="mt-4 p-4 bg-red-50 rounded-md border border-red-200">
                  <h4 class="text-sm font-medium text-red-800 mb-2">Recommended Actions:</h4>
                  <ul class="text-sm text-red-700 space-y-1">
                    <li>• Check the configuration files for syntax errors</li>
                    <li>• Ensure all required fields are present and valid</li>
                    <li>• Remove duplicate job IDs if any exist</li>
                    <li>• Restart the application after fixing configuration issues</li>
                  </ul>
                </div>
              </div>
            </div>

            <!-- All Systems Operational -->
            <div v-else class="bg-white rounded-lg shadow-sm border border-green-200">
              <div class="px-6 py-4 border-b border-green-200 bg-green-50">
                <h2 class="section-title text-green-900">System Status</h2>
              </div>
              <div class="p-6">
                <div class="flex items-center gap-3">
                  <CheckIcon class="h-5 w-5 text-green-600" />
                  <span class="text-sm text-green-800">All systems operational. No configuration issues detected.</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
    
    <AppFooter />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import AppHeader from '@/components/AppHeader.vue'
import AppFooter from '@/components/AppFooter.vue'
import WarningIcon from '@/components/icons/WarningIcon.vue'
import CheckIcon from '@/components/icons/CheckIcon.vue'
import RefreshIcon from '@/components/icons/RefreshIcon.vue'
import CogIcon from '@/components/icons/CogIcon.vue'
import { apiService } from '@/services/api'

interface DetailedHealthData {
  status: string
  timestamp: string
  version: string
  config_errors: string[]
  config_error_count: number
  has_config_errors: boolean
  uptime?: string
  system_info?: {
    total_jobs: number
    config_directory: string
    data_directory: string
  }
}

// State
const loading = ref(true)
const error = ref<string | null>(null)
const healthData = ref<DetailedHealthData | null>(null)

// Constants
const frontendVersion = '0.0.0' // This should match your package.json version

// Computed
const statusIndicatorClass = computed(() => {
  if (!healthData.value) return 'bg-gray-500'
  return healthData.value.status === 'healthy' ? 'bg-green-500' : 'bg-yellow-500'
})

const statusTextClass = computed(() => {
  if (!healthData.value) return 'text-gray-700'
  return healthData.value.status === 'healthy' ? 'text-green-700' : 'text-yellow-700'
})

const backendVersion = computed(() => {
  return healthData.value?.version || 'N/A'
})

const systemUptime = computed(() => {
  return healthData.value?.uptime || 'N/A'
})

// Methods
const loadHealthData = async () => {
  try {
    loading.value = true
    error.value = null
    
    const health = await apiService.getDetailedHealth()
    healthData.value = health
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Failed to load system health'
  } finally {
    loading.value = false
  }
}

const reloadConfiguration = async () => {
  try {
    loading.value = true
    error.value = null
    
    // Call the config reload endpoint
    const response = await fetch('/api/v1/config/reload', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      }
    })
    
    if (!response.ok) {
      throw new Error(`Configuration reload failed: ${response.statusText}`)
    }
    
    // Refresh health data after reload
    await loadHealthData()
    
    // Force a health check in the background monitor
    const { backendMonitor } = await import('@/services/backendMonitor')
    await backendMonitor.forceHealthCheck()
    
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Failed to reload configuration'
  } finally {
    loading.value = false
  }
}

const formatTimestamp = (timestamp?: string) => {
  if (!timestamp) return 'Unknown'
  
  try {
    const date = new Date(timestamp)
    return date.toLocaleString()
  } catch {
    return 'Invalid date'
  }
}

// Load health data on mount
onMounted(async () => {
  // Load the page data
  await loadHealthData()
  
  // Force an immediate backend connectivity check to clear any stale notifications
  const { backendMonitor } = await import('@/services/backendMonitor')
  await backendMonitor.forceConnectivityCheck()
  
  // Then force a health check
  await backendMonitor.forceHealthCheck()
})
</script>
