import type { Job, JobStats, Archive, BackupRun, BackupRunDetails, BackupEvent, EventInfoDetails, PaginatedResponse, JSendResponse, JobConfig, JobConfigRequest, CreateJobRequest } from '@/types'
import { authService } from '@/services/auth'
import router from '@/router'

const API_BASE = '/api/v1'

class ApiService {
  private async request<T>(endpoint: string): Promise<T> {
    const headers = {
      'Content-Type': 'application/json',
      ...authService.getAuthHeaders()
    }

    const response = await fetch(`${API_BASE}${endpoint}`, {
      headers
    })
    
    if (!response.ok) {
      if (response.status === 401) {
        // Unauthorized - token likely expired
        authService.logout()
        // Use the router's base path for login redirect
        const basePath = router.options.history.base.replace(/\/$/, '') // Remove trailing slash
        window.location.href = `${basePath}/login`
        throw new Error('Authentication expired. Please log in again.')
      }
      throw new Error(`API request failed: ${response.statusText}`)
    }
    return response.json()
  }

  // Helper method to unwrap JSend responses
  private async requestJSend<T>(endpoint: string): Promise<T> {
    const jsendResponse: JSendResponse<T> = await this.request(endpoint)
    
    if (jsendResponse.status === 'success') {
      return jsendResponse.data
    } else if (jsendResponse.status === 'fail') {
      throw new Error('Validation failed: ' + JSON.stringify(jsendResponse.data))
    } else {
      throw new Error(jsendResponse.message)
    }
  }

  // Get all jobs with optional search and filter parameters
  async getJobs(queryParams?: string): Promise<Job[]> {
    const endpoint = queryParams ? `/jobs?${queryParams}` : '/jobs'
    return this.request<Job[]>(endpoint)
  }

  // Get specific job details
  async getJob(jobId: string): Promise<Job> {
    return this.request<Job>(`/job/${jobId}`)
  }

  // Get job statistics
  async getJobStats(jobId: string): Promise<JobStats> {
    return this.request<JobStats>(`/job/${jobId}/stats`)
  }

  // Get job archives with pagination and sorting
  async getJobArchives(
    jobId: string, 
    offset: number = 0, 
    limit: number = 15, 
    sortBy: string = 'date', 
    sortOrder: string = 'desc'
  ): Promise<PaginatedResponse<Archive>> {
    const params = new URLSearchParams({
      offset: offset.toString(),
      limit: limit.toString(),
      sort_by: sortBy,
      sort_order: sortOrder
    })
    return this.request<PaginatedResponse<Archive>>(`/job/${jobId}/archives?${params}`)
  }

  // Get job backup runs
  async getJobRuns(jobId: string, limit: number = 15): Promise<BackupRun[]> {
    return this.request<BackupRun[]>(`/job/${jobId}/runs?limit=${limit}`)
  }

  // Get detailed backup run with paginated log
  async getBackupRunDetails(jobId: string, runId: string, offset: number = 0, limit: number = 20): Promise<BackupRunDetails> {
    return this.request<BackupRunDetails>(`/job/${jobId}/run/${runId}?offset=${offset}&limit=${limit}`)
  }

  // Get job events with pagination (sorted by timestamp desc)
  async getJobEvents(jobId: string, offset: number = 0, limit: number = 15): Promise<PaginatedResponse<BackupEvent>> {
    return this.request<PaginatedResponse<BackupEvent>>(`/job/${jobId}/events?offset=${offset}&limit=${limit}`)
  }

  // Get event info content with pagination
  async getEventInfo(jobId: string, eventId: string, offset: number = 0, limit: number = 50): Promise<EventInfoDetails> {
    return this.request<EventInfoDetails>(`/job/${jobId}/event/${eventId}/info?offset=${offset}&limit=${limit}`)
  }

  // Sync job summary from events
  async syncJobSummary(jobId: string): Promise<{ success: boolean; message: string; events_processed: number; final_status?: string; last_backup?: string; last_successful_backup?: string }> {
    const response = await fetch(`${API_BASE}/job/${jobId}/sync`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...authService.getAuthHeaders()
      }
    })
    
    if (!response.ok) {
      if (response.status === 401) {
        authService.logout()
        const basePath = router.options.history.base.replace(/\/$/, '')
        window.location.href = `${basePath}/login`
        throw new Error('Authentication expired. Please log in again.')
      }
      throw new Error(`Sync failed: ${response.statusText}`)
    }
    
    return response.json()
  }

  // Get chart data for dashboard
  async getChartData(type: string, params: { tags?: string[]; search?: string }): Promise<{ type: string; data: Array<{ name: string; value: number }>; total_jobs: number }> {
    const queryParams = new URLSearchParams()
    queryParams.append('type', type)
    
    if (params.tags && params.tags.length > 0) {
      queryParams.append('tags', params.tags.join(','))
    }
    
    if (params.search) {
      queryParams.append('search', params.search)
    }
    
    // Chart endpoint is under /ui/chart and now uses JSend format
    const headers = {
      'Content-Type': 'application/json',
      ...authService.getAuthHeaders()
    }

    const response = await fetch(`/ui/chart?${queryParams.toString()}`, {
      headers
    })
    
    if (!response.ok) {
      if (response.status === 401) {
        // Unauthorized - token likely expired
        authService.logout()
        // Use the router's base path for login redirect
        const basePath = router.options.history.base.replace(/\/$/, '') // Remove trailing slash
        window.location.href = `${basePath}/login`
        throw new Error('Authentication expired. Please log in again.')
      }
      throw new Error(`Chart API request failed: ${response.statusText}`)
    }
    
    // Parse JSend response
    const jsendResponse: JSendResponse<{ type: string; data: Array<{ name: string; value: number }>; total_jobs: number }> = await response.json()
    
    if (jsendResponse.status === 'success') {
      return jsendResponse.data
    } else if (jsendResponse.status === 'fail') {
      throw new Error('Chart data validation failed: ' + JSON.stringify(jsendResponse.data))
    } else {
      throw new Error(jsendResponse.message)
    }
  }

  // Job Configuration Methods

  // Get specific job configuration
  async getJobConfig(jobId: string): Promise<JobConfig> {
    return this.requestJSend<JobConfig>(`/config/job/${jobId}`)
  }

  // Update job configuration
  async updateJobConfig(jobId: string, config: JobConfigRequest): Promise<{ updated: boolean; job_id: string }> {
    const headers = {
      'Content-Type': 'application/json',
      ...authService.getAuthHeaders()
    }

    const response = await fetch(`${API_BASE}/config/job/${jobId}`, {
      method: 'PUT',
      headers,
      body: JSON.stringify(config)
    })
    
    if (!response.ok) {
      if (response.status === 401) {
        authService.logout()
        const basePath = router.options.history.base.replace(/\/$/, '')
        window.location.href = `${basePath}/login`
        throw new Error('Authentication expired. Please log in again.')
      }
      throw new Error(`Update failed: ${response.statusText}`)
    }
    
    // Parse JSend response
    const jsendResponse: JSendResponse<{ updated: boolean; job_id: string }> = await response.json()
    
    if (jsendResponse.status === 'success') {
      return jsendResponse.data
    } else if (jsendResponse.status === 'fail') {
      throw new Error('Configuration validation failed: ' + JSON.stringify(jsendResponse.data))
    } else {
      throw new Error(jsendResponse.message)
    }
  }

  // Create new job configuration
  async createJobConfig(config: CreateJobRequest): Promise<{ created: boolean; job_id: string; api_key_generated: boolean }> {
    const headers = {
      'Content-Type': 'application/json',
      ...authService.getAuthHeaders()
    }

    const response = await fetch(`${API_BASE}/config/job`, {
      method: 'POST',
      headers,
      body: JSON.stringify(config)
    })
    
    if (!response.ok) {
      if (response.status === 401) {
        authService.logout()
        const basePath = router.options.history.base.replace(/\/$/, '')
        window.location.href = `${basePath}/login`
        throw new Error('Authentication expired. Please log in again.')
      }
      throw new Error(`Creation failed: ${response.statusText}`)
    }
    
    // Parse JSend response
    const jsendResponse: JSendResponse<{ created: boolean; job_id: string; api_key_generated: boolean }> = await response.json()
    
    if (jsendResponse.status === 'success') {
      return jsendResponse.data
    } else if (jsendResponse.status === 'fail') {
      throw new Error('Configuration validation failed: ' + JSON.stringify(jsendResponse.data))
    } else {
      throw new Error(jsendResponse.message)
    }
  }

  // Delete job configuration
  async deleteJobConfig(jobId: string): Promise<{ deleted: boolean; job_id: string }> {
    const headers = {
      'Content-Type': 'application/json',
      ...authService.getAuthHeaders()
    }

    const response = await fetch(`${API_BASE}/config/job/${jobId}`, {
      method: 'DELETE',
      headers
    })
    
    if (!response.ok) {
      if (response.status === 401) {
        authService.logout()
        const basePath = router.options.history.base.replace(/\/$/, '')
        window.location.href = `${basePath}/login`
        throw new Error('Authentication expired. Please log in again.')
      }
      throw new Error(`Deletion failed: ${response.statusText}`)
    }
    
    // Parse JSend response
    const jsendResponse: JSendResponse<{ deleted: boolean; job_id: string }> = await response.json()
    
    if (jsendResponse.status === 'success') {
      return jsendResponse.data
    } else if (jsendResponse.status === 'fail') {
      throw new Error('Configuration validation failed: ' + JSON.stringify(jsendResponse.data))
    } else {
      throw new Error(jsendResponse.message)
    }
  }

  // Health Check Methods

  // Get detailed system health (authenticated)
  async getDetailedHealth(): Promise<any> {
    return this.requestJSend<any>('/health')
  }
}

export const apiService = new ApiService()
