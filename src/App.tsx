import { Route, Routes, Navigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { AppLayout } from "@/layouts/AppLayout";
import { DashboardPage } from "@/pages/dashboard/DashboardPage";
import { LoginPage } from "@/pages/auth/LoginPage";
import { ExamsPage } from "@/pages/examinations/ExamsPage";
import { StudentsPage } from "@/pages/students/StudentsPage";
import { UsersPage } from "@/pages/users/UsersPage";
import { TemplatesPage } from "@/pages/templates/TemplatesPage";
import { GeneratePage } from "@/pages/generator/GeneratePage";
import { ScanPage } from "@/pages/scanner/ScanPage";
import { BackupPage } from "@/pages/settings/BackupPage";
import { AnswerKeysPage } from "@/pages/evaluation/AnswerKeysPage";
import { EvaluationPage } from "@/pages/evaluation/EvaluationPage";
import { VerificationPage } from "@/pages/review/VerificationPage";
import { ResultsPage } from "@/pages/results/ResultsPage";
import { ReportsPage } from "@/pages/reports/ReportsPage";
import { SettingsPage } from "@/pages/settings/SettingsPage";
import { getBackendHealth, api, clearSessionToken, getSessionToken } from "@/services/api";
import type { BackendHealth, User, InstitutionSettingsBundle } from "@/types/app";

export default function App() {
  const [health, setHealth] = useState<BackendHealth | null>(null);
  const [healthStatus, setHealthStatus] = useState<"checking" | "ok" | "error">("checking");
  const [user, setUser] = useState<User | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [instSettings, setInstSettings] = useState<InstitutionSettingsBundle | null>(null);
  const [logoDataUrl, setLogoDataUrl] = useState<string | null>(null);

  const loadBranding = async () => {
    try {
      const s = await api.getInstitutionSettings();
      setInstSettings(s);
      if (s.logo?.has_logo) {
        const l = await api.getLogoBase64();
        if (l.has_logo && l.content_base64) setLogoDataUrl(`data:${l.mime_type || "image/png"};base64,${l.content_base64}`);
        else setLogoDataUrl(null);
      } else {
        setLogoDataUrl(null);
      }
    } catch {
      // keep UI usable if settings endpoint not ready
    }
  };

  useEffect(() => {
    let mounted = true;
    const poll = async () => {
      try {
        const h = await getBackendHealth();
        if (!mounted) return;
        setHealth(h);
        setHealthStatus(h.status === "ok" ? "ok" : "error");
      } catch (e) {
        if (!mounted) return;
        setHealthStatus("error");
        setHealth({ status: "error", service: "backend", version: "unknown", database: "error", timestamp: new Date().toISOString(), message: e instanceof Error ? e.message : "Health check failed" });
      }
    };
    poll();
    const id = window.setInterval(poll, 5000);
    return () => { mounted = false; window.clearInterval(id); };
  }, []);

  useEffect(() => {
    (async () => {
      const token = getSessionToken();
      if (!token) { setAuthChecked(true); return; }
      try { const me = await api.me(); setUser(me); await loadBranding(); } catch { clearSessionToken(); setUser(null); } finally { setAuthChecked(true); }
    })();
  }, []);

  const logout = async () => { try { await api.logout(); } catch {} clearSessionToken(); setUser(null); setInstSettings(null); setLogoDataUrl(null); };
  const onSettingsSaved = (s: InstitutionSettingsBundle, nextLogoDataUrl?: string | null) => { setInstSettings(s); if (nextLogoDataUrl !== undefined) setLogoDataUrl(nextLogoDataUrl); };

  if (!authChecked) return <div className="min-h-screen flex items-center justify-center text-slate-600">Loading...</div>;
  if (!user) return <LoginPage onLoggedIn={async (u)=>{ setUser(u); await loadBranding(); }} />;

  return (
    <Routes>
      <Route element={<AppLayout healthStatus={healthStatus} healthMessage={health?.message} user={user} onLogout={logout} settings={instSettings} logoDataUrl={logoDataUrl} />}>
        <Route path="/" element={<DashboardPage health={health} settings={instSettings} />} />
        <Route path="/examinations" element={<ExamsPage />} />
        <Route path="/students" element={<StudentsPage />} />
        <Route path="/templates" element={<TemplatesPage />} />
        <Route path="/generate" element={<GeneratePage />} />
        <Route path="/answer-keys" element={<AnswerKeysPage />} />
        <Route path="/scans" element={<ScanPage />} />
        <Route path="/evaluation" element={<EvaluationPage />} />
        <Route path="/verification" element={<VerificationPage />} />
        <Route path="/results" element={<ResultsPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/users" element={<UsersPage />} />
        <Route path="/backup" element={<BackupPage />} />
        <Route path="/settings" element={<SettingsPage settings={instSettings} logoDataUrl={logoDataUrl} onSaved={onSettingsSaved} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
