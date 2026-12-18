import type { BackendHealth, Exam, Student, User, OmrTemplate, TemplateVersion, InstitutionSettingsBundle } from "@/types/app";

const SESSION_KEY = "omr_session_token";

export function getSessionToken(): string | null {
  return localStorage.getItem(SESSION_KEY);
}
export function setSessionToken(token: string) {
  localStorage.setItem(SESSION_KEY, token);
}
export function clearSessionToken() {
  localStorage.removeItem(SESSION_KEY);
}

async function request<T>(method: string, path: string, body?: unknown, auth = true): Promise<T> {
  if (!window.omrApi) throw new Error("Desktop bridge unavailable");
  const sessionToken = auth ? getSessionToken() || undefined : undefined;
  return window.omrApi.request<T>({ method, path, body, sessionToken });
}

export async function getBackendHealth(): Promise<BackendHealth> {
  if (!window.omrApi) {
    return { status: "error", service: "backend", version: "unknown", database: "error", timestamp: new Date().toISOString(), message: "Desktop bridge unavailable" };
  }
  return window.omrApi.getBackendHealth();
}

export const api = {
  login: (username: string, password: string) => request<{ access_token: string; user: User }>("POST", "/api/auth/login", { username, password }, false),
  me: () => request<User>("GET", "/api/auth/me"),
  logout: () => request<{ status: string }>("POST", "/api/auth/logout"),
  listUsers: () => request<User[]>("GET", "/api/auth/users"),
  createUser: (data: { username: string; full_name: string; password: string; role: User["role"]; is_active: boolean }) => request<User>("POST", "/api/auth/users", data),
  listExams: () => request<Exam[]>("GET", "/api/exams"),
  createExam: (data: Partial<Exam>) => request<Exam>("POST", "/api/exams", data),
  updateExam: (id: string, data: Partial<Exam>) => request<Exam>("PUT", `/api/exams/${id}`, data),
  deleteExam: (id: string) => request<{ status: string }>("DELETE", `/api/exams/${id}`),
  listExamRegistrations: (examId: string) => request<any[]>("GET", `/api/exams/${examId}/registrations`),
  listStudents: (q = "") => request<Student[]>("GET", `/api/students${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  createStudent: (data: Partial<Student>) => request<Student>("POST", "/api/students", data),
  updateStudent: (id: string, data: Partial<Student>) => request<Student>("PUT", `/api/students/${id}`, data),
  deleteStudent: (id: string) => request<{ status: string }>("DELETE", `/api/students/${id}`),
  importStudents: async (dryRun = false) => {
    const file = await window.omrApi?.openFile({ filters: [{ name: "Excel", extensions: ["xlsx"] }] });
    if (!file) return null;
    return request<any>("POST", `/api/students/import-base64?dry_run=${dryRun ? "true" : "false"}`, { filename: file.name, content_base64: file.dataBase64 });
  },
  exportStudents: async () => {
    const res = await request<{ filename: string; content_base64: string }>("GET", "/api/students/export-base64");
    if (!window.omrApi) throw new Error("Desktop bridge unavailable");
    return window.omrApi.saveFile({ defaultPath: res.filename, filters: [{ name: "Excel", extensions: ["xlsx"] }], dataBase64: res.content_base64 });
  },
  registerStudent: (examId: string, studentId: string) => request<any>("POST", `/api/students/${examId}/register/${studentId}`),
  listTemplates: (examId?: string) => request<OmrTemplate[]>("GET", `/api/templates${examId ? `?exam_id=${encodeURIComponent(examId)}` : ""}`),
  createTemplate: (data: any) => request<OmrTemplate>("POST", "/api/templates", data),
  listTemplateVersions: (templateId: string) => request<TemplateVersion[]>("GET", `/api/templates/${templateId}/versions`),
  createTemplateVersion: (templateId: string, data: any) => request<TemplateVersion>("POST", `/api/templates/${templateId}/versions`, data),
  publishTemplateVersion: (versionId: string) => request<TemplateVersion>("POST", `/api/templates/versions/${versionId}/publish`),
  validateTemplateLayout: (data: any) => request<any>("POST", "/api/templates/validate-layout", data),
  listGeneratedSheets: (examId?: string) => request<any[]>("GET", `/api/generate/sheets${examId ? `?exam_id=${encodeURIComponent(examId)}` : ""}`),
  generateSheets: (data: { exam_id: string; template_version_id: string; student_ids?: string[] }) => request<any>("POST", "/api/generate/sheets", data),
  generateCalibration: (data: { exam_id: string; template_version_id: string }) => request<any>("POST", "/api/generate/calibration", data),
  saveGeneratedSheet: async (sheetId: string) => {
    const res = await request<{ filename: string; content_base64: string }>("GET", `/api/generate/sheets/${sheetId}/file-base64`);
    if (!window.omrApi) throw new Error("Desktop bridge unavailable");
    return window.omrApi.saveFile({ defaultPath: res.filename, filters: [{ name: "PDF", extensions: ["pdf"] }], dataBase64: res.content_base64 });
  },
  saveCalibrationPdf: async (path: string) => {
    const res = await request<{ filename: string; content_base64: string }>("GET", `/api/generate/calibration/file-base64?path=${encodeURIComponent(path)}`);
    if (!window.omrApi) throw new Error("Desktop bridge unavailable");
    return window.omrApi.saveFile({ defaultPath: res.filename, filters: [{ name: "PDF", extensions: ["pdf"] }], dataBase64: res.content_base64 });
  },
  listScanBatches: (examId?: string) => request<any[]>("GET", `/api/scans/batches${examId ? `?exam_id=${encodeURIComponent(examId)}` : ""}`),
  listScanPages: (batchId: string) => request<any[]>("GET", `/api/scans/batches/${batchId}/pages`),
  uploadScan: async (examId: string) => {
    const file = await window.omrApi?.openFile({ filters: [{ name: "Scans", extensions: ["pdf", "jpg", "jpeg", "png"] }] });
    if (!file) return null;
    return request<any>("POST", "/api/scans/batches/upload-base64", { exam_id: examId, filename: file.name, content_base64: file.dataBase64 });
  },
  processScanBatch: (batchId: string) => request<any>("POST", `/api/scans/batches/${batchId}/process`),
  getScanPageResponses: (pageId: string) => request<any[]>("GET", `/api/scans/pages/${pageId}/responses-full`),
  patchScanResponse: (responseId: string, payload: any) => request<any>("PATCH", `/api/scans/responses/${responseId}`, payload),
  getScanPageImage: (pageId: string, variant: "processed" | "original") => request<{ mime: string; filename: string; content_base64: string }>("GET", `/api/scans/pages/${pageId}/image?variant=${variant}`),
  getCalibrationThresholds: () => request<any>("GET", "/api/evaluation/calibration/thresholds"),
  analyzeCalibration: (payload: any) => request<any>("POST", "/api/evaluation/calibration/analyze", payload),
  listBackups: () => request<any[]>("GET", "/api/backups"),
  createBackup: (payload: any) => request<any>("POST", "/api/backups/create", payload),
  validateBackup: (path: string) => request<any>("POST", "/api/backups/validate", { path }),
  restoreBackup: (path: string) => request<any>("POST", "/api/backups/restore", { path }),
  downloadBackup: async (path: string, name: string) => {
    const res = await request<{ filename: string; content_base64: string }>("GET", `/api/backups/file-base64?path=${encodeURIComponent(path)}`);
    if (!window.omrApi) throw new Error("Desktop bridge unavailable");
    return window.omrApi.saveFile({ defaultPath: name || res.filename, filters: [{ name: "ZIP", extensions: ["zip"] }], dataBase64: res.content_base64 });
  },
  restoreBackupUpload: async () => {
    const file = await window.omrApi?.openFile({ filters: [{ name: "Backup ZIP", extensions: ["zip"] }] });
    if (!file) return null;
    return request<any>("POST", "/api/backups/restore-upload", { filename: file.name, content_base64: file.dataBase64 });
  },
  listAnswerKeys: (examId: string) => request<any[]>("GET", `/api/evaluation/answer-keys?exam_id=${encodeURIComponent(examId)}`),
  getAnswerKey: (keyId: string) => request<any>("GET", `/api/evaluation/answer-keys/${keyId}`),
  createAnswerKey: (payload: any) => request<any>("POST", "/api/evaluation/answer-keys", payload),
  scorePage: (payload: any) => request<any>("POST", "/api/evaluation/score-page", payload),
  listResults: (examId: string) => request<any[]>("GET", `/api/evaluation/results?exam_id=${encodeURIComponent(examId)}`),
  getAnalytics: (examId: string) => request<any>("GET", `/api/evaluation/analytics?exam_id=${encodeURIComponent(examId)}`),
  getCalibration: (examId: string) => request<any>("GET", `/api/evaluation/calibration?exam_id=${encodeURIComponent(examId)}`),
  exportResults: async (examId: string, format: "xlsx" | "pdf") => {
    const path = format === "xlsx" ? "export-base64" : "report-base64";
    const res = await request<{ filename: string; content_base64: string }>("GET", `/api/evaluation/results/${path}?exam_id=${encodeURIComponent(examId)}`);
    if (!window.omrApi) throw new Error("Desktop bridge unavailable");
    return window.omrApi.saveFile({ defaultPath: res.filename, filters: format === "xlsx" ? [{ name: "Excel", extensions: ["xlsx"] }] : [{ name: "PDF", extensions: ["pdf"] }], dataBase64: res.content_base64 });
  },
  // Settings / Branding
  getInstitutionSettings: () => request<InstitutionSettingsBundle>("GET", "/api/settings/institution"),
  saveInstitutionProfile: (data: any) => request<InstitutionSettingsBundle>("PUT", "/api/settings/institution", data),
  saveBrandingSettings: (data: any) => request<InstitutionSettingsBundle>("PUT", "/api/settings/branding", data),
  savePrintSettings: (data: any) => request<InstitutionSettingsBundle>("PUT", "/api/settings/print", data),
  savePreferences: (data: any) => request<InstitutionSettingsBundle>("PUT", "/api/settings/preferences", data),
  uploadLogo: async () => {
    const file = await window.omrApi?.openFile({ filters: [{ name: "Logo", extensions: ["png", "jpg", "jpeg", "svg"] }] });
    if (!file) return null;
    const mime = file.name.toLowerCase().endsWith(".png") ? "image/png" : file.name.toLowerCase().endsWith(".svg") ? "image/svg+xml" : "image/jpeg";
    return request<InstitutionSettingsBundle>("POST", "/api/settings/institution/logo", { filename: file.name, content_base64: file.dataBase64, mime_type: mime });
  },
  removeLogo: () => request<InstitutionSettingsBundle>("DELETE", "/api/settings/institution/logo"),
  getLogoBase64: () => request<{ has_logo: boolean; mime_type?: string; filename?: string; content_base64?: string; missing?: boolean }>("GET", "/api/settings/institution/logo-base64"),
  // Dashboard
  getDashboardSummary: (fromDate?: string, toDate?: string) => {
    const p = new URLSearchParams();
    if (fromDate) p.set("from_date", fromDate);
    if (toDate) p.set("to_date", toDate);
    const qs = p.toString();
    return request<any>("GET", `/api/dashboard/summary${qs ? `?${qs}` : ""}`);
  },
  getDashboardExaminations: () => request<any[]>("GET", "/api/dashboard/examinations"),
  getDashboardActivities: () => request<any[]>("GET", "/api/dashboard/activities"),
  getDashboardProcessingStats: (fromDate?: string, toDate?: string) => {
    const p = new URLSearchParams();
    if (fromDate) p.set("from_date", fromDate);
    if (toDate) p.set("to_date", toDate);
    const qs = p.toString();
    return request<any>("GET", `/api/dashboard/processing-stats${qs ? `?${qs}` : ""}`);
  },
};
