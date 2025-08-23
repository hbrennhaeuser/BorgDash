<template>
  <header class="fixed top-0 left-0 right-0 z-50 bg-white/80 shadow-sm border-b border-gray-200 backdrop-blur-md supports-[backdrop-filter]:bg-white/75">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div class="flex justify-between items-center h-16">
        <!-- Left: Logo/Title -->
        <div class="flex items-center space-x-6">
          <RouterLink to="/" class="text-2xl font-bold text-gray-900 hover:text-blue-600 transition-colors">
            BorgDash
          </RouterLink>
          <RouterLink to="/" class="label-text text-gray-500 hover:text-gray-700 transition-colors">
            Overview
          </RouterLink>
          <RouterLink to="/jobs" class="label-text text-gray-500 hover:text-gray-700 transition-colors">
            Jobs
          </RouterLink>
        </div>
        
        <!-- Right: Action Buttons -->
        <div class="flex items-center space-x-3">
          <!-- New Job Button -->
          <RouterLink
            to="/jobs/new"
            class="inline-flex items-center px-4 py-2 border border-transparent button-text rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
          >
            <PlusIcon class="h-4 w-4 mr-2" />
            New Job
          </RouterLink>

          <!-- Refresh Button -->
          <button
            @click="handleRefresh"
            class="inline-flex items-center px-4 py-2 border border-gray-300 button-text rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
            title="Refresh all repositories"
            :disabled="refreshing"
          >
            <RefreshIcon :class="['h-4 w-4', { 'animate-spin': refreshing }]" />
          </button>

          <!-- User Dropdown (rightmost) -->
          <div class="relative" ref="userDropdownRef">
            <button
              @click="showUserDropdown = !showUserDropdown"
              class="inline-flex items-center justify-between border border-gray-300 button-text rounded-full text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors px-2 py-1"
              style="width: 120px; height: 40px; min-width: 120px; max-width: 120px;"
              title="User menu"
            >
              <span class="flex flex-row justify-between items-center w-full">
                <span class="truncate pr-1 pl-0.5 text-left flex-1">
                  {{ truncatedUsername }}
                </span>
                <span class="flex items-center justify-center rounded-full bg-gray-200 text-gray-700 font-semibold h-8 w-8 ml-1">
                  <svg class="h-5 w-5 text-gray-500 m-auto" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5.121 17.804A13.937 13.937 0 0112 15c2.5 0 4.847.657 6.879 1.804M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                  </svg>
                </span>
              </span>
            </button>
            <div
              v-if="showUserDropdown"
              class="absolute right-0 mt-2 w-56 bg-white rounded-lg shadow-lg border border-gray-200 py-2 z-50"
              @click.stop
            >
              <button
                @click="goToPreferences"
                class="flex items-center w-full px-4 py-2 button-text text-gray-700 hover:bg-gray-100 transition-colors"
              >
                <svg class="w-4 h-4 mr-2 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5.121 17.804A13.937 13.937 0 0112 15c2.5 0 4.847.657 6.879 1.804M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
                Preferences
              </button>
              <button
                @click="goToAdminSettings"
                class="flex items-center w-full px-4 py-2 button-text text-gray-700 hover:bg-gray-100 transition-colors"
              >
                <svg class="w-4 h-4 mr-2 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
                Configuration
              </button>
              <button
                @click="goToSystemHealth"
                class="flex items-center w-full px-4 py-2 button-text text-gray-700 hover:bg-gray-100 transition-colors"
              >
                <svg class="w-4 h-4 mr-2 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                </svg>
                System Health
              </button>
              <button
                @click="handleLogout"
                class="flex items-center w-full px-4 py-2 button-text text-red-600 hover:bg-red-50 transition-colors"
              >
                <svg class="w-4 h-4 mr-2 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
                Logout
              </button>
              <div class="px-4 py-2 text-xs text-gray-400 border-t border-gray-100 mt-2">
                Welcome {{ currentUser.username }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </header>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { RouterLink, useRouter, useRoute } from 'vue-router'
import PlusIcon from '@/components/icons/PlusIcon.vue'
import RefreshIcon from '@/components/icons/RefreshIcon.vue'
import { authService, currentUser } from '@/services/auth'

const router = useRouter()
const route = useRoute()
const refreshing = ref(false)
const showUserDropdown = ref(false)
const userDropdownRef = ref<HTMLElement | null>(null)

const truncatedUsername = computed(() => {
  const name = currentUser.value?.username || ''
  if (name.length <= 13) return name
  return name.length > 13 ? name.slice(0, 10) + '...' : name
})

const handleLogout = () => {
  authService.logout()
  router.push('/login')
}

const goToPreferences = () => {
  router.push('/preferences')
  showUserDropdown.value = false
}

const goToAdminSettings = () => {
  router.push('/configuration')
  showUserDropdown.value = false
}

const goToSystemHealth = () => {
  router.push('/system/health')
  showUserDropdown.value = false
}

const handleRefresh = async () => {
  if (refreshing.value) return
  refreshing.value = true
  try {
    if (route.name === 'Dashboard' || route.path === '/') {
      window.dispatchEvent(new CustomEvent('refresh-repositories'))
    }
    await new Promise(resolve => setTimeout(resolve, 1000))
  } finally {
    refreshing.value = false
  }
}

// Click outside handler for user dropdown
const handleClickOutside = (event: Event) => {
  const target = event.target as HTMLElement
  if (userDropdownRef.value && !userDropdownRef.value.contains(target)) {
    showUserDropdown.value = false
  }
}
onMounted(() => {
  document.addEventListener('click', handleClickOutside)
})
onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside)
})
</script>
