import axios from 'axios';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || 'http://localhost:8001/api/v1';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 90_000, // LLM calls can take a while
});

// ─── Response interceptor for friendly errors ──────────────────────
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const detail = err.response?.data?.detail;
    const message =
      typeof detail === 'object' ? detail?.detail ?? JSON.stringify(detail)
      : typeof detail === 'string' ? detail
      : err.message;
    return Promise.reject(new Error(message));
  }
);

// ─── Types ─────────────────────────────────────────────────────────
export type JobStatus = 'new' | 'reviewed' | 'applied' | 'rejected';
export type DraftStatus = 'pending' | 'confirmed' | 'expired';
export type ApplicationStatus = 'applied' | 'error' | 'manual_submit';

export interface Job {
  id: string;
  title: string;
  company: string;
  source: string;
  url: string;
  status: JobStatus;
  score?: number;
  remote: boolean;
  location?: string;
  salary_raw?: string;
  seniority?: string;
  created_at: string;
  updated_at: string;
}

export interface JobDetail extends Job {
  description: string;
  ai_pros?: string[];
  ai_cons?: string[];
  ai_reasoning?: string;
  ai_keywords_matched?: string[];
  ai_keywords_missing?: string[];
}

export interface PrefillDraft {
  id: string;
  job_id: string;
  created_at: string;
  expires_at: string;
  cv_text: string;
  cover_letter: string;
  form_fields: Record<string, string>;
  portal_detected: string;
  warnings: string[];
  status: DraftStatus;
}

export interface Application {
  id: string;
  job_id: string;
  applied_at: string;
  portal: string;
  status: ApplicationStatus;
  error_detail?: string;
  job_title?: string;
  company?: string;
}

export interface ApplicationDetail extends Application {
  cv_text_used: string;
  cover_letter_used: string;
  fields_filled: Record<string, string>;
}

export interface UserProfile {
  name: string;
  email: string;
  phone: string;
  linkedin_url: string;
  portfolio_url?: string;
  target_salary: string;
  resume_text: string;
  must_haves: string[];
  deal_breakers: string[];
}

export interface ScraperStatus {
  source: string;
  display_name: string;
  last_run?: string;
  last_run_status?: string;
  jobs_found_last_run: number;
  health: string;
  error_detail?: string;
}

// ─── API Functions ─────────────────────────────────────────────────
export const jobsApi = {
  list: (params?: object) => api.get<{ items: Job[]; total: number }>('/jobs', { params }),
  get: (id: string) => api.get<JobDetail>(`/jobs/${id}`),
  updateStatus: (id: string, status: JobStatus) =>
    api.patch<Job>(`/jobs/${id}/status`, { status }),
  createPrefill: (id: string) => api.post<PrefillDraft>(`/jobs/${id}/prefill`),
};

export const prefillApi = {
  get: (id: string) => api.get<PrefillDraft>(`/prefill/${id}`),
  update: (id: string, data: Partial<Pick<PrefillDraft, 'cv_text' | 'cover_letter' | 'form_fields'>>) =>
    api.patch<PrefillDraft>(`/prefill/${id}`, data),
  confirm: (id: string) =>
    api.post<{ application_id: string; status: string; cv_pdf_path: string; message: string }>(
      `/prefill/${id}/confirm`
    ),
};

export const applicationsApi = {
  list: (params?: object) =>
    api.get<{ items: Application[]; total: number }>('/applications', { params }),
  get: (id: string) => api.get<ApplicationDetail>(`/applications/${id}`),
};

export const scraperApi = {
  trigger: (source: string, keyword: string) =>
    api.post('/scraper/trigger', { source, keyword }),
  status: () => api.get<{ scrapers: ScraperStatus[] }>('/scraper/status'),
};

export const configApi = {
  getProfile: () => api.get<UserProfile>('/config/profile'),
  updateProfile: (data: Partial<UserProfile>) => api.put<UserProfile>('/config/profile', data),
};
