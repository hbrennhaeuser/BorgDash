<template>
  <div class="min-h-screen bg-gray-50 flex flex-col">
    <AppHeader />
    
    <!-- Add padding for fixed header -->
    <div class="pt-16 flex-1">
      <main class="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        <div class="px-4 py-6 sm:px-0">
          <!-- Page Header -->
          <div class="mb-8">
            <h1 class="text-3xl ft-bold text-gray-900">Overview</h1>
            <p class="mt-2 text-gray-600">Overview of your backups</p>
          </div>

          <!-- Chart Grid -->
          <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            <!-- Backup Status Donut Chart -->
            <div class="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <h3 class="text-lg font-semibold text-gray-900 mb-2">Backup Status</h3>
              <DonutChart 
                chart-id="backup-status" 
                type="backup-status"
                :tags="[]"
                :search="''"
                class="h-64 cursor-pointer"
                @segment-click="handleChartClick"
              />
            </div>

            <!-- Backup Overdue Donut Chart -->
            <div class="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <h3 class="text-lg font-semibold text-gray-900 mb-2">Backup Schedule Status</h3>
              <DonutChart 
                chart-id="backup-overdue" 
                type="backup-overdue"
                :tags="[]"
                :search="''"
                class="h-64 cursor-pointer"
                @segment-click="handleChartClick"
              />
            </div>

            <!-- Quick Stats Card -->
            <div class="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <h3 class="text-lg font-semibold text-gray-900 mb-4">Quick Stats</h3>
              <div class="space-y-4">
                <div class="flex justify-between items-center">
                  <span class="text-sm text-gray-600">Total Jobs</span>
                  <RouterLink
                    :to="{ path: '/jobs' }"
                    class="text-2xl font-bold text-gray-900 hover:underline focus:outline-none"
                    title="View all jobs"
                  >
                    {{ totalJobs }}
                  </RouterLink>
                </div>
                <div class="flex justify-between items-center">
                  <span class="text-sm text-gray-600">Successful</span>
                  <RouterLink
                    :to="{ path: '/jobs', query: { status: 'success' } }"
                    class="text-2xl font-bold text-green-600 hover:underline focus:outline-none"
                    title="View successful jobs"
                  >
                    {{ successfulJobs }}
                  </RouterLink>
                </div>
                <div class="flex justify-between items-center">
                  <span class="text-sm text-gray-600">Failed</span>
                  <RouterLink
                    :to="{ path: '/jobs', query: { status: 'failed' } }"
                    class="text-2xl font-bold text-red-600 hover:underline focus:outline-none"
                    title="View failed jobs"
                  >
                    {{ failedJobs }}
                  </RouterLink>
                </div>
                <div class="flex justify-between items-center">
                  <span class="text-sm text-gray-600">Warning</span>
                  <RouterLink
                    :to="{ path: '/jobs', query: { status: 'warning' } }"
                    class="text-2xl font-bold text-yellow-600 hover:underline focus:outline-none"
                    title="View warning jobs"
                  >
                    {{ warningJobs }}
                  </RouterLink>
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
import { ref, onMounted } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AppHeader from '@/components/AppHeader.vue'
import AppFooter from '@/components/AppFooter.vue'
import DonutChart from '@/components/charts/DonutChart.vue'
import { apiService } from '@/services/api'
import type { Job } from '@/types'

// Router for navigation
const router = useRouter()

// State
const totalJobs = ref(0)
const successfulJobs = ref(0)
const failedJobs = ref(0)
const warningJobs = ref(0)

// Handle chart segment clicks
const handleChartClick = (filter: { type: string, value: string }) => {
  // Navigate to jobs page with pre-applied filter
  router.push({
    path: '/jobs',
    query: {
      [filter.type]: filter.value
    }
  })
}

// Load dashboard data
const loadDashboardData = async () => {
  try {
    const jobs: Job[] = await apiService.getJobs()
    
    totalJobs.value = jobs.length
    successfulJobs.value = jobs.filter(job => job.status === 'success').length
    failedJobs.value = jobs.filter(job => job.status === 'failed').length
    warningJobs.value = jobs.filter(job => job.status === 'warning').length
  } catch (error) {
    console.error('Failed to load dashboard data:', error)
  }
}

onMounted(() => {
  loadDashboardData()
})
</script>
