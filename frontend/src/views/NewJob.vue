<template>
  <div class="min-h-screen bg-gray-50 flex flex-col">
    <AppHeader />
    
    <div class="pt-16 flex-1">
      <main class="max-w-2xl mx-auto py-6 sm:px-6 lg:px-8">
        <div class="px-4 py-6 sm:px-0">
          <!-- Page Header -->
          <div class="mb-8">
            <h1 class="page-title">Create New Backup Job</h1>
            <p class="page-subtitle">Set up a new backup job with basic configuration</p>
          </div>

          <!-- Wizard Form -->
          <div class="bg-white rounded-lg shadow-sm border border-gray-200">
            <div class="px-6 py-4 border-b border-gray-200">
              <h2 class="section-title">Basic Configuration</h2>
            </div>
            
            <form @submit.prevent="createBackupJob" class="p-6 space-y-6">
              <!-- Display Name -->
              <div>
                <label for="displayName" class="label-text">Display Name</label>
                <div class="mt-1">
                  <input
                    id="displayName"
                    v-model="form.displayName"
                    type="text"
                    required
                    class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
                    :class="{ 'border-red-300 text-red-900 placeholder-red-300 focus:border-red-500 focus:ring-red-500': errors.displayName }"
                    placeholder="e.g., Home Server Backup"
                  />
                  <p v-if="errors.displayName" class="mt-2 text-sm text-red-600">{{ errors.displayName }}</p>
                </div>
              </div>

              <!-- Job ID -->
              <div>
                <label for="jobId" class="label-text">Job ID</label>
                <div class="mt-1">
                  <input
                    id="jobId"
                    v-model="form.jobId"
                    type="text"
                    required
                    class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm font-mono"
                    :class="{ 'border-red-300 text-red-900 placeholder-red-300 focus:border-red-500 focus:ring-red-500': errors.jobId }"
                    placeholder="e.g., home-server-backup"
                    @input="validateJobId"
                  />
                  <p v-if="errors.jobId" class="mt-2 text-sm text-red-600">{{ errors.jobId }}</p>
                  <p v-else class="mt-2 text-sm text-gray-500">
                    Only letters, numbers, hyphens, and underscores are allowed
                  </p>
                </div>
              </div>

              <!-- API Key -->
              <div>
                <label for="apiKey" class="label-text">API Key</label>
                <div class="mt-1 flex">
                  <input
                    id="apiKey"
                    v-model="form.apiKey"
                    type="text"
                    readonly
                    class="block w-full rounded-l-md border-gray-300 bg-gray-50 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm font-mono"
                  />
                  <button
                    type="button"
                    @click="copyApiKey"
                    class="inline-flex items-center px-3 py-2 border border-l-0 border-gray-300 rounded-r-md bg-gray-50 text-gray-500 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    title="Copy to clipboard"
                  >
                    <ClipboardIcon v-if="!copied" class="h-4 w-4" />
                    <CheckIcon v-else class="h-4 w-4 text-green-600" />
                  </button>
                </div>
                <p class="mt-2 text-sm text-gray-500">
                  This API key is auto-generated and will be used for this job
                </p>
              </div>

              <!-- Info Box -->
              <div class="bg-blue-50 border border-blue-200 rounded-md p-4">
                <div class="flex">
                  <InformationCircleIcon class="h-5 w-5 text-blue-400 mt-0.5 mr-3 flex-shrink-0" />
                  <div class="text-sm text-blue-700">
                    <strong>Note:</strong> This wizard creates a basic backup job configuration. 
                    All configuration options such as backup paths, schedules, retention policies, 
                    and advanced settings can be configured in the job settings page after creation.
                  </div>
                </div>
              </div>

              <!-- Form Actions -->
              <div class="flex justify-between pt-6">
                <button
                  type="button"
                  @click="$router.go(-1)"
                  class="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                >
                  Cancel
                </button>
                
                <button
                  type="submit"
                  :disabled="!isFormValid || creating"
                  class="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <div v-if="creating" class="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                  {{ creating ? 'Creating...' : 'Create Backup Job' }}
                </button>
              </div>
            </form>
          </div>
        </div>
      </main>
    </div>
    
    <AppFooter />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import AppHeader from '@/components/AppHeader.vue'
import AppFooter from '@/components/AppFooter.vue'
import InformationCircleIcon from '@/components/icons/InformationCircleIcon.vue'
import ClipboardIcon from '@/components/icons/ClipboardIcon.vue'
import CheckIcon from '@/components/icons/CheckIcon.vue'
import { apiService } from '@/services/api'
import type { CreateJobRequest } from '@/types'

const router = useRouter()

// Form state
const form = ref({
  displayName: '',
  jobId: '',
  apiKey: ''
})

const errors = ref({
  displayName: '',
  jobId: ''
})

const creating = ref(false)
const copied = ref(false)

// Job ID validation pattern
const JOB_ID_PATTERN = /^[a-zA-Z0-9_-]+$/

// Computed
const isFormValid = computed(() => {
  return form.value.displayName.trim() !== '' &&
         form.value.jobId.trim() !== '' &&
         form.value.apiKey.trim() !== '' &&
         !errors.value.displayName &&
         !errors.value.jobId
})

// Methods
const generateApiKey = () => {
  // Generate a secure 32-character API key
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
  let result = ''
  for (let i = 0; i < 32; i++) {
    result += chars.charAt(Math.floor(Math.random() * chars.length))
  }
  return result
}

const validateJobId = () => {
  const jobId = form.value.jobId.trim()
  
  if (!jobId) {
    errors.value.jobId = 'Job ID is required'
    return
  }
  
  if (!JOB_ID_PATTERN.test(jobId)) {
    errors.value.jobId = 'Job ID can only contain letters, numbers, hyphens, and underscores'
    return
  }
  
  errors.value.jobId = ''
}

const copyApiKey = async () => {
  try {
    await navigator.clipboard.writeText(form.value.apiKey)
    copied.value = true
    setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch (err) {
    console.error('Failed to copy API key:', err)
  }
}

const createBackupJob = async () => {
  // Validate form
  if (!form.value.displayName.trim()) {
    errors.value.displayName = 'Display name is required'
    return
  } else {
    errors.value.displayName = ''
  }
  
  validateJobId()
  if (errors.value.jobId) {
    return
  }
  
  if (!isFormValid.value) {
    return
  }
  
  creating.value = true
  
  try {
    // Create the backup job configuration
    const configData: CreateJobRequest = {
      job_id: form.value.jobId,
      display_name: form.value.displayName,
      backup_type: 'borgmatic',
      max_age: '24h',
      api_keys: [form.value.apiKey],
      tags: [],
      description: undefined
    }
    
    await apiService.createJobConfig(configData)
    
    // Success - redirect to job settings page
    router.push(`/jobs/${form.value.jobId}/settings`)
    
  } catch (error) {
    console.error('Failed to create backup job:', error)
    
    // Handle specific error cases
    if (error instanceof Error) {
      if (error.message.includes('duplicate') || error.message.includes('exists') || error.message.includes('409')) {
        errors.value.jobId = 'A job with this ID already exists'
      } else {
        errors.value.jobId = error.message
      }
    } else {
      errors.value.jobId = 'Failed to create backup job. Please try again.'
    }
  } finally {
    creating.value = false
  }
}

// Initialize
onMounted(() => {
  form.value.apiKey = generateApiKey()
})
</script>
