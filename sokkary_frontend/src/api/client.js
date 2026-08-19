import axios from "axios";

// Vite dev proxy forwards /api/* to the FastAPI backend (see vite.config.js).
// In production, set VITE_API_BASE_URL to the real backend URL.
const baseURL = import.meta.env.VITE_API_BASE_URL || "/api";

export const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("sokkary_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Central place to react to an expired/invalid token — every page relies
// on this instead of handling 401s individually.
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("sokkary_token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

// ---- Auth ----
export const register = (payload) => api.post("/auth/register", payload);
export const login = (email, password) => {
  const form = new URLSearchParams();
  form.append("username", email);
  form.append("password", password);
  return api.post("/auth/login", form, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
};
export const me = () => api.get("/auth/me");

// ---- Patient ----
export const getProfile = () => api.get("/patients/profile");
export const upsertProfile = (payload) => api.post("/patients/profile", payload);

// ---- Chat ----
export const sendChatQuery = (payload) => api.post("/chat/query", payload);
export const getChatHistory = (conversationId) => api.get(`/chat/history/${conversationId}`);
export const listConversations = () => api.get("/chat/conversations");
export const deleteConversation = (conversationId) => api.delete(`/chat/conversations/${conversationId}`);

// Streaming chat using Server-Sent Events
export const streamChat = async (payload, onMessage, onError, onComplete) => {
  try {
    const response = await fetch(`${baseURL}/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem("sokkary_token")}`,
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop(); // Keep incomplete line in buffer

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data.trim() === '') continue;
          
          try {
            const parsed = JSON.parse(data);
            
            if (parsed.type === 'start') {
              onMessage({ type: 'start', message: parsed.message });
            } else if (parsed.type === 'retrieval_complete') {
              onMessage({ type: 'retrieval_complete', latency_ms: parsed.latency_ms });
            } else if (parsed.type === 'token') {
              onMessage({ type: 'token', token: parsed.token, index: parsed.index });
            } else if (parsed.type === 'complete') {
              onComplete(parsed);
              return;
            } else if (parsed.type === 'error') {
              onError(parsed.error);
              return;
            }
          } catch (e) {
            console.error('Error parsing SSE data:', e);
          }
        }
      }
    }
  } catch (error) {
    onError(error);
  }
};

// ---- Doctor ----
export const getLinkedPatients = () => api.get("/doctor/patients");
export const getEscalations = () => api.get("/doctor/escalations");
export const markEscalationReviewed = (id) => api.post(`/doctor/escalations/${id}/mark-reviewed`);

// ---- Caregiver ----
export const addCaregiver = (payload) => api.post("/caregiver/add", payload);
export const getCaregiverView = () => api.get("/caregiver/my-patients");

// ---- Judge mode ----
export const getTrace = (messageId) => api.get(`/judge/trace/${messageId}`);

// ---- Tracking: glucose, meals, trends, patterns, reminders, reports ----
export const addGlucoseReading = (payload) => api.post("/tracking/glucose", payload);
export const listGlucoseReadings = (days = 14) => api.get(`/tracking/glucose?days=${days}`);
export const addMeal = (payload) => api.post("/tracking/meals", payload);
export const listMeals = (days = 14) => api.get(`/tracking/meals?days=${days}`);
export const getTrends = (days = 14) => api.get(`/tracking/trends?days=${days}`);
export const getPatterns = () => api.get("/tracking/patterns");
export const addReminder = (payload) => api.post("/tracking/reminders", payload);
export const listReminders = () => api.get("/tracking/reminders");
export const toggleReminderActive = (id) => api.post(`/tracking/reminders/${id}/toggle-active`);
export const confirmReminder = (id) => api.post(`/tracking/reminders/${id}/confirm`);
export const getMyReport = () => api.get("/tracking/report");

// ---- Doctor connection & care circle ----
export const connectDoctor = (doctor_email) => api.post("/patients/connect-doctor", { doctor_email });
export const getMyDoctor = () => api.get("/patients/my-doctor");
export const getPatientSummary = (patientId) => api.get(`/doctor/patients/${patientId}/summary`);

// ---- Dashboard ----
export const getPatientDashboard = () => api.get("/dashboard/patient");
export const getDoctorDashboard = () => api.get("/dashboard/doctor");
export const getCaregiverDashboard = () => api.get("/dashboard/caregiver");

// ---- Admin & Super Admin ----
export const listUsers = (role) => api.get(role ? `/admin/users?role=${role}` : "/admin/users");
export const updateUserRole = (userId, role) => api.put(`/admin/users/${userId}/role`, { role });
export const updateUserStatus = (userId, is_active) => api.put(`/admin/users/${userId}/status`, { is_active });
export const getAdminAnalytics = () => api.get("/admin/analytics/overview");
export const getKBStats = () => api.get("/admin/knowledge-base/stats");
export const getAuditLogs = (limit = 50, action = null) => api.get(action ? `/admin/audit-logs?limit=${limit}&action=${action}` : `/admin/audit-logs?limit=${limit}`);
export const listSystemSettings = () => api.get("/admin/settings");
export const updateSystemSetting = (payload) => api.post("/admin/settings", payload);

