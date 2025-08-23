export interface Job {
  jobId: string
  name: string
  status: 'success' | 'warning' | 'failed' | 'running' | 'unknown' | 'no-data'
  scheduleStatus: 'on-time' | 'overdue' | 'unknown'
  lastBackup: string
  lastBackupRelative?: string
  lastSuccessfulBackup?: string
  lastSuccessfulBackupRelative?: string
  tags?: string[]
  stats: JobStats
}

export interface JobStats {
  archiveCount: number
  fullSize: string
  compressedSize: string
  deduplicatedSize: string
  compressionRatio: string
}

export interface Archive {
  name: string
  createdAt: string
  originalSize: string
  compressedSize: string
  deduplicatedSize: string
  tags?: string[]
}

export interface BackupEvent {
  id: string
  type: 'start' | 'stop' | 'success' | 'failed' | 'log' | 'info'
  timestamp: string
  timestampRelative?: string
  message: string
  hasInfo: boolean
  extra?: Record<string, any>
}

export interface EventInfoDetails {
  lines: string[]
  totalLines: number
  hasMore: boolean
  nextOffset?: number
}

export interface BackupRun {
  id: string
  status: 'success' | 'warning' | 'failed' | 'running'
  timestamp: string
  timestampRelative?: string
  duration: string
  logPreview?: string
}

export interface BackupRunDetails extends BackupRun {
  logLines: string[]
  totalLines: number
  hasMore: boolean
  nextOffset?: number
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  hasMore: boolean
  nextOffset?: number
}

// JSend API Response Types
export interface JSendSuccessResponse<T = any> {
  status: 'success'
  data: T
}

export interface JSendFailResponse {
  status: 'fail'
  data: Record<string, any>
}

export interface JSendErrorResponse {
  status: 'error'
  message: string
}

export type JSendResponse<T = any> = JSendSuccessResponse<T> | JSendFailResponse | JSendErrorResponse

// Auth response data types
export interface AuthTokenData {
  valid: boolean
  user: string
}

// Job Configuration Types
export interface JobConfig {
  job_id: string
  display_name: string
  backup_type: string
  max_age: string
  tags: string[]
  description?: string
  has_api_keys: boolean
  api_key_count: number
  created_at?: string
  updated_at?: string
}

export interface JobConfigRequest {
  job_id: string
  display_name: string
  backup_type: string
  max_age: string
  tags: string[]
  description?: string
}

export interface CreateJobRequest {
  job_id: string
  display_name?: string
  backup_type: string
  max_age: string
  tags: string[]
  description?: string
  api_keys: string[]
}
