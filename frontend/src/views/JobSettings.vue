<template>
  <div class="min-h-screen bg-gray-50 flex flex-col">
    <AppHeader />
    
    <div class="pt-16 flex-1">
      <main class="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
        <div class="px-4 py-6 sm:px-0">
          <!-- Loading State -->
          <div v-if="loading" class="text-center py-12">
            <div class="bg-white rounded-lg shadow-sm border border-gray-200 p-8 max-w-2xl mx-auto">
              <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
              <p class="text-gray-600">Loading job configuration...</p>
            </div>
          </div>

          <!-- Error State -->
          <div v-else-if="error" class="text-center py-12">
            <div class="bg-white rounded-lg shadow-sm border border-red-200 p-8 max-w-2xl mx-auto">
              <div class="flex items-center justify-center w-16 h-16 mx-auto bg-red-100 rounded-full mb-4">
                <WarningIcon class="h-8 w-8 text-red-600" />
              </div>
              <h1 class="page-title mb-2">Configuration Error</h1>
              <p class="text-red-600 mb-6">{{ error }}</p>
              <div class="flex gap-4 justify-center">
                <RouterLink
                  to="/"
                  class="btn-secondary"
                >
                  Back to Dashboard
                </RouterLink>
                <button
                  @click="loadJobConfig"
                  class="btn-primary"
                >
                  Retry
                </button>
              </div>
            </div>
          </div>

          <!-- Configuration Form -->
          <div v-else class="max-w-4xl mx-auto">
            <div class="bg-white rounded-lg shadow-sm border border-gray-200">
              <!-- Header -->
              <div class="px-6 py-4 border-b border-gray-200">
                <div class="flex items-center justify-between">
                  <div>
                    <h1 class="page-title">Job Configuration</h1>
                    <p class="text-gray-600">
                      Settings for job: <span class="font-mono text-sm bg-gray-100 px-2 py-1 rounded">{{ jobName }}</span>
                    </p>
                  </div>
                  <div class="flex items-center gap-2">
                    <span v-if="config?.has_api_keys" class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      {{ config.api_key_count }} API Key{{ config.api_key_count !== 1 ? 's' : '' }}
                    </span>
                    <span v-else class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
                      No API Keys
                    </span>
                  </div>
                </div>
              </div>

              <!-- Form -->
              <form @submit.prevent="saveConfig" class="p-6 space-y-6">
                <!-- Display Name -->
                <div>
                  <label for="display_name" class="form-label">Display Name</label>
                  <input
                    id="display_name"
                    v-model="formData.display_name"
                    type="text"
                    required
                    class="form-input"
                    placeholder="Human-readable job name"
                  />
                  <p class="form-hint">The name displayed in the dashboard and job lists.</p>
                </div>

                <!-- Backup Type -->
                <div>
                  <label for="backup_type" class="form-label">Backup Type</label>
                  <select
                    id="backup_type"
                    v-model="formData.backup_type"
                    class="form-select"
                  >
                    <option value="borgmatic">Borgmatic</option>
                    <option value="borg">Borg (Direct)</option>
                  </select>
                  <p class="form-hint">The backup tool being used for this job.</p>
                </div>

                <!-- Maximum Age -->
                <div>
                  <label for="max_age" class="form-label">Maximum Age</label>
                  <div class="flex gap-3">
                    <input
                      id="max_age"
                      v-model="formData.max_age"
                      type="text"
                      required
                      class="form-input"
                      placeholder="e.g., 24h, 2d, 1w"
                      pattern="^\d+[hdwmy]$"
                    />
                    <select
                      v-model="selectedTimeUnit"
                      @change="updateMaxAgeFromUnit"
                      class="form-select w-24"
                    >
                      <option value="h">Hours</option>
                      <option value="d">Days</option>
                      <option value="w">Weeks</option>
                      <option value="m">Months</option>
                      <option value="y">Years</option>
                    </select>
                  </div>
                  <p class="form-hint">Maximum time between backups before job is considered overdue. Format: number + unit (h/d/w/m/y).</p>
                </div>

                <!-- Tags -->
                <div>
                  <label for="tags" class="form-label">Tags</label>
                  <div class="space-y-2">
                    <div class="flex flex-wrap gap-2 mb-2" v-if="formData.tags.length > 0">
                      <span
                        v-for="(tag, index) in formData.tags"
                        :key="index"
                        class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800"
                      >
                        {{ tag }}
                        <button
                          type="button"
                          @click="removeTag(index)"
                          class="ml-1.5 h-4 w-4 rounded-full inline-flex items-center justify-center text-blue-400 hover:bg-blue-200 hover:text-blue-500 focus:outline-none focus:bg-blue-500 focus:text-white"
                        >
                          <XMarkIcon class="h-3 w-3" />
                        </button>
                      </span>
                    </div>
                    <div class="flex gap-2">
                      <input
                        id="tags"
                        v-model="newTag"
                        @keyup.enter="addTag"
                        type="text"
                        class="form-input"
                        placeholder="Add a tag"
                      />
                      <button
                        type="button"
                        @click="addTag"
                        :disabled="!newTag.trim()"
                        class="btn-secondary"
                      >
                        Add
                      </button>
                    </div>
                  </div>
                  <p class="form-hint">Tags help organize and filter jobs in the dashboard.</p>
                </div>

                <!-- Description -->
                <div>
                  <label for="description" class="form-label">Description</label>
                  <textarea
                    id="description"
                    v-model="formData.description"
                    rows="3"
                    class="form-textarea"
                    placeholder="Optional description for this backup job"
                  />
                  <p class="form-hint">Optional description providing more context about this backup job.</p>
                </div>

                <!-- Form Actions -->
                <div class="flex items-center justify-between pt-4 border-t border-gray-200">
                  <div class="flex gap-3">
                    <RouterLink
                      to="/"
                      class="btn-secondary"
                    >
                      Cancel
                    </RouterLink>
                    <RouterLink
                      :to="`/job/${jobName}`"
                      class="btn-secondary"
                    >
                      View Job
                    </RouterLink>
                  </div>
                  <div class="flex gap-3">
                    <button
                      type="button"
                      @click="resetForm"
                      :disabled="saving"
                      class="btn-secondary"
                    >
                      Reset
                    </button>
                    <button
                      type="submit"
                      :disabled="saving || !hasChanges"
                      class="btn-primary"
                    >
                      <span v-if="saving" class="flex items-center">
                        <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                        Saving...
                      </span>
                      <span v-else>Save Changes</span>
                    </button>
                  </div>
                </div>
              </form>
            </div>

            <!-- Danger Zone -->
            <div class="mt-8 bg-white rounded-lg shadow-sm border border-red-200">
              <div class="px-6 py-4 border-b border-red-200 bg-red-50">
                <h3 class="section-title text-red-900">Danger Zone</h3>
                <p class="text-red-700 text-sm">Irreversible and destructive actions.</p>
              </div>
              <div class="p-6">
                <div class="flex items-center justify-between">
                  <div>
                    <h4 class="text-sm font-medium text-gray-900 mb-1">Delete this job configuration</h4>
                    <p class="text-sm text-gray-600">
                      This will permanently delete the job configuration and all associated API keys. 
                      Historical backup data will be preserved but no new data can be submitted.
                    </p>
                  </div>
                  <button
                    type="button"
                    @click="showDeleteConfirm = true"
                    class="btn-danger"
                  >
                    Delete Job
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- Success Message -->
          <div
            v-if="successMessage"
            class="fixed bottom-4 right-4 bg-green-500 text-white px-6 py-3 rounded-lg shadow-lg z-50"
          >
            {{ successMessage }}
          </div>

          <!-- Delete Confirmation Modal -->
          <div
            v-if="showDeleteConfirm"
            class="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50"
            @click="showDeleteConfirm = false"
          >
            <div
              class="relative top-20 mx-auto p-5 border w-96 shadow-lg rounded-md bg-white"
              @click.stop
            >
              <div class="mt-3 text-center">
                <div class="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-red-100 mb-4">
                  <WarningIcon class="h-6 w-6 text-red-600" />
                </div>
                <h3 class="text-lg font-medium text-gray-900 mb-2">Delete Job Configuration</h3>
                <div class="mt-2 px-7 py-3">
                  <p class="text-sm text-gray-500 mb-4">
                    Are you sure you want to delete the configuration for job 
                    <span class="font-mono font-semibold">{{ jobName }}</span>?
                  </p>
                  <p class="text-sm text-red-600 mb-4">
                    This action cannot be undone. All API keys will be revoked and no new backup data can be submitted.
                  </p>
                </div>
                <div class="flex gap-3 justify-center">
                  <button
                    @click="showDeleteConfirm = false"
                    class="btn-secondary"
                  >
                    Cancel
                  </button>
                  <button
                    @click="deleteJob"
                    :disabled="deleting"
                    class="btn-danger"
                  >
                    <span v-if="deleting" class="flex items-center">
                      <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                      Deleting...
                    </span>
                    <span v-else>Delete Job</span>
                  </button>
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
import { ref, onMounted, computed, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import AppHeader from '@/components/AppHeader.vue'
import AppFooter from '@/components/AppFooter.vue'
import WarningIcon from '@/components/icons/WarningIcon.vue'
import XMarkIcon from '@/components/icons/XMarkIcon.vue'
import { apiService } from '@/services/api'
import type { JobConfig, JobConfigRequest } from '@/types'

interface Props {
  jobName: string
}

const props = defineProps<Props>()
const router = useRouter()

// State
const loading = ref(true)
const saving = ref(false)
const deleting = ref(false)
const error = ref<string | null>(null)
const config = ref<JobConfig | null>(null)
const successMessage = ref<string | null>(null)
const showDeleteConfirm = ref(false)
const newTag = ref('')
const selectedTimeUnit = ref('h')

// Form data
const formData = ref<JobConfigRequest>({
  job_id: props.jobName,
  display_name: '',
  backup_type: 'borgmatic',
  max_age: '24h',
  tags: [],
  description: ''
})

// Original data for change detection
const originalData = ref<JobConfigRequest | null>(null)

// Computed
const hasChanges = computed(() => {
  if (!originalData.value) return false
  return JSON.stringify(formData.value) !== JSON.stringify(originalData.value)
})

// Methods
const loadJobConfig = async () => {
  try {
    loading.value = true
    error.value = null
    
    const jobConfig = await apiService.getJobConfig(props.jobName)
    config.value = jobConfig
    
    // Populate form data
    formData.value = {
      job_id: jobConfig.job_id,
      display_name: jobConfig.display_name,
      backup_type: jobConfig.backup_type,
      max_age: jobConfig.max_age,
      tags: [...jobConfig.tags],
      description: jobConfig.description || ''
    }
    
    // Store original data for change detection
    originalData.value = { ...formData.value, tags: [...formData.value.tags] }
    
    // Parse time unit from max_age
    const match = jobConfig.max_age.match(/^(\d+)([hdwmy])$/)
    if (match) {
      selectedTimeUnit.value = match[2]
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Failed to load job configuration'
  } finally {
    loading.value = false
  }
}

const saveConfig = async () => {
  try {
    saving.value = true
    
    await apiService.updateJobConfig(props.jobName, formData.value)
    
    // Update original data
    originalData.value = { ...formData.value, tags: [...formData.value.tags] }
    
    successMessage.value = 'Configuration saved successfully!'
    setTimeout(() => {
      successMessage.value = null
    }, 3000)
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Failed to save configuration'
  } finally {
    saving.value = false
  }
}

const resetForm = () => {
  if (originalData.value) {
    formData.value = { ...originalData.value, tags: [...originalData.value.tags] }
  }
}

const addTag = () => {
  const tag = newTag.value.trim()
  if (tag && !formData.value.tags.includes(tag)) {
    formData.value.tags.push(tag)
    newTag.value = ''
  }
}

const removeTag = (index: number) => {
  formData.value.tags.splice(index, 1)
}

const updateMaxAgeFromUnit = () => {
  const match = formData.value.max_age.match(/^(\d+)[hdwmy]$/)
  if (match) {
    formData.value.max_age = match[1] + selectedTimeUnit.value
  }
}

const deleteJob = async () => {
  try {
    deleting.value = true
    
    await apiService.deleteJobConfig(props.jobName)
    
    // Redirect to dashboard
    router.push('/')
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Failed to delete job configuration'
  } finally {
    deleting.value = false
    showDeleteConfirm.value = false
  }
}

// Watch for time unit changes
watch(() => formData.value.max_age, (newValue) => {
  const match = newValue.match(/^(\d+)([hdwmy])$/)
  if (match) {
    selectedTimeUnit.value = match[2]
  }
})

// Load config on mount
onMounted(() => {
  loadJobConfig()
})
</script>
