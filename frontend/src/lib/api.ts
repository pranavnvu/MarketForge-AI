import axios from "axios";
import type {
  AuthResponse,
  BillingTransaction,
  Campaign,
  CampaignBrief,
  CampaignFile,
  CampaignTask,
  ChatMessage,
  LLMSettings,
  SEOReport,
  SEOReportPayload,
  TaskStatus,
  TokenBalance,
  UsageSummary,
  User,
} from "../types";

export const TOKEN_KEY = "marketforge_jwt";
const rawBaseUrl = (
  import.meta.env.VITE_API_URL || "http://localhost:8000/api"
).replace(/\/+$/, "");
// Normalize legacy DevForge /api/v1 URLs if present in an old shell environment
export const API_BASE_URL = rawBaseUrl.endsWith("/api/v1")
  ? rawBaseUrl.slice(0, -3)
  : rawBaseUrl;

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const reqUrl = String(error.config?.url || "");
    const isAuthEndpoint =
      reqUrl.includes("/auth/login") ||
      reqUrl.includes("/auth/register") ||
      reqUrl.includes("/auth/reset-password");
    if (error.response?.status === 401 && !isAuthEndpoint) {
      localStorage.removeItem(TOKEN_KEY);
      window.dispatchEvent(new Event("marketforge:unauthorized"));
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  register: (payload: { name: string; email: string; password: string }) =>
    api.post<AuthResponse>("/auth/register", payload).then((r) => r.data),
  login: (payload: { email: string; password: string }) =>
    api.post<AuthResponse>("/auth/login", payload).then((r) => r.data),
  logout: () => api.post("/auth/logout").then((r) => r.data),
  me: () => api.get<User>("/auth/me").then((r) => r.data),
  updateProfile: (name: string) => api.put<User>("/auth/me", { name }).then((r) => r.data),
  forgotPassword: (email: string) =>
    api
      .post<{ message: string; reset_token_preview?: string | null }>("/auth/forgot-password", {
        email,
      })
      .then((r) => r.data),
  resetPassword: (token: string, new_password: string) =>
    api.post<{ message: string }>("/auth/reset-password", { token, new_password }).then((r) => r.data),
};

export const campaignsApi = {
  list: () => api.get<Campaign[]>("/campaigns").then((r) => r.data),
  get: (id: number) => api.get<Campaign>(`/campaigns/${id}`).then((r) => r.data),
  create: (payload: CampaignBrief & { campaign_name?: string; auto_generate?: boolean }) =>
    api.post<Campaign>("/campaigns", payload).then((r) => r.data),
  update: (id: number, payload: { campaign_name?: string; brand_name?: string }) =>
    api.put<Campaign>(`/campaigns/${id}`, payload).then((r) => r.data),
  remove: (id: number) => api.delete(`/campaigns/${id}`),
  generate: (id: number) =>
    api.post<{ campaign_id: number; status: string; message: string }>(`/campaigns/${id}/generate`).then((r) => r.data),
  status: (id: number) =>
    api.get(`/campaigns/${id}/status`).then((r) => r.data),
  tasks: (id: number) => api.get<CampaignTask[]>(`/campaigns/${id}/tasks`).then((r) => r.data),
  createTask: (id: number, payload: { agent_name: string; task_description: string; task_status?: TaskStatus }) =>
    api.post<CampaignTask>(`/campaigns/${id}/tasks`, payload).then((r) => r.data),
  updateTask: (taskId: number, payload: { task_status?: TaskStatus; task_description?: string }) =>
    api.put<CampaignTask>(`/tasks/${taskId}`, payload).then((r) => r.data),
  files: (id: number) => api.get<CampaignFile[]>(`/campaigns/${id}/files`).then((r) => r.data),
  createFile: (id: number, payload: { filename: string; file_content: string }) =>
    api.post<CampaignFile>(`/campaigns/${id}/files`, payload).then((r) => r.data),
  seoReport: (id: number) => api.get<SEOReportPayload>(`/campaigns/${id}/seo-report`).then((r) => r.data),
  chatHistory: (id: number) => api.get<ChatMessage[]>(`/campaigns/${id}/chat`).then((r) => r.data),
  sendChat: (id: number, message: string) =>
    api
      .post<{
        user_message: ChatMessage;
        assistant_message: ChatMessage;
        updated_files: CampaignFile[];
      }>(`/campaigns/${id}/chat`, { message }, { timeout: 180000 })
      .then((r) => r.data),
  downloadPdf: async (id: number, filename: string) => {
    const res = await api.get(`/campaigns/${id}/export/pdf`, { responseType: "blob" });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  downloadZip: async (id: number, filename: string) => {
    const res = await api.get(`/campaigns/${id}/export/zip`, { responseType: "blob" });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
};

export const filesApi = {
  listAll: () => api.get<CampaignFile[]>("/files").then((r) => r.data),
  get: (id: number) => api.get<CampaignFile>(`/files/${id}`).then((r) => r.data),
  update: (id: number, payload: { filename?: string; file_content: string }) =>
    api.put<CampaignFile>(`/files/${id}`, payload).then((r) => r.data),
  remove: (id: number) => api.delete(`/files/${id}`),
};

export const analyticsApi = {
  seoReports: () => api.get<SEOReport[]>("/seo-reports").then((r) => r.data),
  usage: () => api.get<UsageSummary>("/usage").then((r) => r.data),
  llmSettings: () => api.get<LLMSettings>("/settings/llm").then((r) => r.data),
};

export const billingApi = {
  balance: () => api.get<TokenBalance>("/billing/balance").then((r) => r.data),
  createCheckout: (pack_id: string) =>
    api
      .post<{ checkout_url: string; session_id: string }>("/billing/checkout", { pack_id })
      .then((r) => r.data),
  verifySession: (session_id: string) =>
    api
      .get<BillingTransaction>("/billing/verify", { params: { session_id } })
      .then((r) => r.data),
};

export function createCampaignStream(campaignId: number): EventSource | null {
  const token = localStorage.getItem(TOKEN_KEY);
  if (!token) return null;
  const url = `${API_BASE_URL}/campaigns/${campaignId}/stream?token=${encodeURIComponent(token)}`;
  return new EventSource(url);
}
