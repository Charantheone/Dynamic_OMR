import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { InstitutionSettingsBundle, AppInfo } from "@/types/app";
import { UsersPage } from "@/pages/users/UsersPage";
import { BackupPage } from "@/pages/settings/BackupPage";


const emptyProfile = {
  institution_name: "", short_name: "", institution_code: "", institution_type: "", affiliated_university: "", accreditation: "", established_year: "",
  address_line_1: "", address_line_2: "", area: "", city: "", district: "", state: "", pin_code: "", country: "India",
  phone: "", alternate_phone: "", email: "", website: "", contact_person: "", tagline: "", footer_text: "", default_document_title: "", additional_notes: ""
};
const emptyBranding: { primary_color: string; secondary_color: string; logo_alignment: "left" | "center" | "right"; name_alignment: "left" | "center" | "right"; header_style: string; footer_style: string; show_address: boolean; show_contact: boolean; show_website: boolean; show_logo: boolean } = { primary_color: "#1e3a8a", secondary_color: "#0f766e", logo_alignment: "left", name_alignment: "center", header_style: "standard", footer_style: "standard", show_address: true, show_contact: true, show_website: true, show_logo: true };
const emptyPrint = { paper_size: "A4", orientation: "portrait" as const, margin_top_mm: 10, margin_bottom_mm: 10, margin_left_mm: 10, margin_right_mm: 10, header_height_mm: 22, footer_height_mm: 12, logo_width_mm: 18, logo_height_mm: 18, logo_position: "top-left", name_position: "center", show_address: true, show_contact: true, show_website: false, qr_position: "top-right", registration_mark_style: "standard", default_bubble_radius_mm: 3, default_columns: 4, print_scale_percent: 100 };
const emptyPrefs = { default_exam_status: "draft", date_format: "DD-MM-YYYY", default_pass_percentage: 35, autosave_backups: false };

type Tab = "profile" | "branding" | "print" | "preferences" | "system" | "users" | "backup";


export function SettingsPage(props: { settings: InstitutionSettingsBundle | null; logoDataUrl?: string | null; onSaved: (s: InstitutionSettingsBundle, logoDataUrl?: string | null) => void }) {
  const [tab, setTab] = useState<Tab>("profile");
  const [s, setS] = useState<InstitutionSettingsBundle | null>(props.settings);
  const [profile, setProfile] = useState({ ...emptyProfile });
  const [branding, setBranding] = useState({ ...emptyBranding });
  const [print, setPrint] = useState({ ...emptyPrint });
  const [prefs, setPrefs] = useState({ ...emptyPrefs });
  const [logoPreview, setLogoPreview] = useState<string | null>(props.logoDataUrl ?? null);
  const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  const [info, setInfo] = useState<AppInfo | null>(null);
  const [thresholds, setThresholds] = useState<any>(null);

  const load = async () => {
    const data = await api.getInstitutionSettings();
    applyBundle(data);
    try {
      if (data.logo?.has_logo) {
        const l = await api.getLogoBase64();
        const url = l.has_logo && l.content_base64 ? `data:${l.mime_type || "image/png"};base64,${l.content_base64}` : null;
        setLogoPreview(url);
        props.onSaved(data, url);
      } else { setLogoPreview(null); props.onSaved(data, null); }
    } catch { props.onSaved(data); }
  };

  const applyBundle = (data: InstitutionSettingsBundle) => {
    setS(data);
    setProfile({ ...emptyProfile, ...data.profile });
    setBranding({ ...emptyBranding, ...data.branding } as any);
    setPrint({ ...emptyPrint, ...data.print } as any);
    setPrefs({ ...emptyPrefs, ...data.preferences } as any);
  };

  useEffect(() => { load().catch((e:any)=>setError(e.message)); }, []);
  useEffect(() => { (async()=>{ try{ if(window.omrApi) setInfo(await window.omrApi.getAppInfo()); } catch{} try{ setThresholds(await api.getCalibrationThresholds()); } catch{} })(); }, []);

  const run = async (fn: () => Promise<InstitutionSettingsBundle | null>, ok: string, logo?: string | null) => {
    setBusy(true); setError(""); setMsg("");
    try { const r = await fn(); if (r) { applyBundle(r); props.onSaved(r, logo !== undefined ? logo : logoPreview); setMsg(ok); } }
    catch(e:any){ setError(e.message || "Action failed"); } finally { setBusy(false); }
  };

  const onUploadLogo = async () => {
    setBusy(true); setError(""); setMsg("");
    try {
      const r = await api.uploadLogo();
      if (!r) return;
      applyBundle(r);
      let url: string | null = null;
      if (r.logo?.has_logo) {
        const l = await api.getLogoBase64();
        url = l.has_logo && l.content_base64 ? `data:${l.mime_type || "image/png"};base64,${l.content_base64}` : null;
      }
      setLogoPreview(url); props.onSaved(r, url); setMsg("Logo uploaded.");
    } catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };
  const onRemoveLogo = async () => {
    if (!confirm("Remove the institution logo?")) return;
    setBusy(true); setError(""); setMsg("");
    try { const r = await api.removeLogo(); applyBundle(r); setLogoPreview(null); props.onSaved(r, null); setMsg("Logo removed."); }
    catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };

  const tabs: [Tab, string][] = [["profile","College Profile"],["branding","Branding"],["print","Print & Header"],["preferences","Preferences"],["system","System"],["users","Users"],["backup","Backup & Restore"]];

  const input = "border rounded px-3 py-2 text-sm w-full";
  const label = "text-sm text-slate-700";
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold">Settings</h1>
        <p className="text-slate-600 text-sm">College profile, branding, print defaults, and application settings. Saved values are used across the app.</p>
      </div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}

      <div className="flex gap-2 flex-wrap">
        {tabs.map(([k,l]) => <button key={k} onClick={()=>setTab(k)} className={`px-3 py-2 rounded text-sm border ${tab===k?"bg-brand-700 text-white border-brand-700":"bg-white text-slate-700 border-slate-200 hover:bg-slate-50"}`}>{l}</button>)}
      </div>

      {tab === "profile" && (
        <div className="bg-white border border-slate-200 rounded p-4 space-y-4">
          <div className="flex items-start justify-between gap-4 flex-wrap">
            <div>
              <div className="font-medium">College / Institution Profile</div>
              <div className="text-xs text-slate-500 mt-1">This information is saved in the local database and used for branding and future report/print headers.</div>
            </div>
            <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy} onClick={()=>run(()=>api.saveInstitutionProfile(profile), "Institution profile saved.")}>Save Profile</button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            <Field label="Institution Name *"><input className={input} value={profile.institution_name} onChange={e=>setProfile({...profile,institution_name:e.target.value})} /></Field>
            <Field label="Short Name"><input className={input} value={profile.short_name} onChange={e=>setProfile({...profile,short_name:e.target.value})} /></Field>
            <Field label="Institution Code"><input className={input} value={profile.institution_code} onChange={e=>setProfile({...profile,institution_code:e.target.value})} /></Field>
            <Field label="Institution Type"><input className={input} value={profile.institution_type} onChange={e=>setProfile({...profile,institution_type:e.target.value})} placeholder="College / School / Institute" /></Field>
            <Field label="Affiliated University / Board"><input className={input} value={profile.affiliated_university} onChange={e=>setProfile({...profile,affiliated_university:e.target.value})} /></Field>
            <Field label="Accreditation"><input className={input} value={profile.accreditation} onChange={e=>setProfile({...profile,accreditation:e.target.value})} placeholder="NAAC / NBA / etc." /></Field>
            <Field label="Established Year"><input className={input} value={profile.established_year} onChange={e=>setProfile({...profile,established_year:e.target.value})} /></Field>
            <Field label="Contact Person"><input className={input} value={profile.contact_person} onChange={e=>setProfile({...profile,contact_person:e.target.value})} /></Field>
            <Field label="Phone"><input className={input} value={profile.phone} onChange={e=>setProfile({...profile,phone:e.target.value})} /></Field>
            <Field label="Alternate Phone"><input className={input} value={profile.alternate_phone} onChange={e=>setProfile({...profile,alternate_phone:e.target.value})} /></Field>
            <Field label="Email"><input className={input} value={profile.email} onChange={e=>setProfile({...profile,email:e.target.value})} /></Field>
            <Field label="Website"><input className={input} value={profile.website} onChange={e=>setProfile({...profile,website:e.target.value})} /></Field>
          </div>

          <div className="border-t pt-4">
            <div className="font-medium text-sm mb-3">Address</div>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
              <Field label="Address Line 1"><input className={input} value={profile.address_line_1} onChange={e=>setProfile({...profile,address_line_1:e.target.value})} /></Field>
              <Field label="Address Line 2"><input className={input} value={profile.address_line_2} onChange={e=>setProfile({...profile,address_line_2:e.target.value})} /></Field>
              <Field label="Area / Landmark"><input className={input} value={profile.area} onChange={e=>setProfile({...profile,area:e.target.value})} /></Field>
              <Field label="City"><input className={input} value={profile.city} onChange={e=>setProfile({...profile,city:e.target.value})} /></Field>
              <Field label="District"><input className={input} value={profile.district} onChange={e=>setProfile({...profile,district:e.target.value})} /></Field>
              <Field label="State"><input className={input} value={profile.state} onChange={e=>setProfile({...profile,state:e.target.value})} /></Field>
              <Field label="PIN Code"><input className={input} value={profile.pin_code} onChange={e=>setProfile({...profile,pin_code:e.target.value})} /></Field>
              <Field label="Country"><input className={input} value={profile.country} onChange={e=>setProfile({...profile,country:e.target.value})} /></Field>
            </div>
          </div>

          <div className="border-t pt-4">
            <div className="font-medium text-sm mb-3">Branding / Document Text</div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <Field label="Tagline"><input className={input} value={profile.tagline} onChange={e=>setProfile({...profile,tagline:e.target.value})} /></Field>
              <Field label="Default Document Title"><input className={input} value={profile.default_document_title} onChange={e=>setProfile({...profile,default_document_title:e.target.value})} placeholder="e.g. OMR Answer Sheet / Evaluation Report" /></Field>
              <Field label="Footer Text"><input className={input} value={profile.footer_text} onChange={e=>setProfile({...profile,footer_text:e.target.value})} /></Field>
              <div>
                <div className={label}>Additional Notes</div>
                <textarea className={input + " min-h-[90px]"} value={profile.additional_notes} onChange={e=>setProfile({...profile,additional_notes:e.target.value})} />
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === "branding" && (
        <div className="grid grid-cols-1 xl:grid-cols-[1.1fr_0.9fr] gap-4">
          <div className="bg-white border border-slate-200 rounded p-4 space-y-4">
            <div className="flex items-start justify-between gap-4 flex-wrap">
              <div><div className="font-medium">Logo & Branding</div><div className="text-xs text-slate-500 mt-1">Logo is stored locally in the app data Config/Branding folder. PNG/JPG/SVG supported.</div></div>
              <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy} onClick={()=>run(()=>api.saveBrandingSettings(branding), "Branding settings saved.")}>Save Branding</button>
            </div>

            <div className="flex items-start gap-4 flex-wrap">
              <div className="w-40 h-40 border border-slate-200 rounded bg-slate-50 flex items-center justify-center overflow-hidden">
                {logoPreview ? <img src={logoPreview} alt="Institution logo preview" className="max-w-full max-h-full object-contain" /> : <div className="text-xs text-slate-400 text-center px-3">No logo uploaded</div>}
              </div>
              <div className="space-y-2 text-sm">
                <div className="text-slate-700">Current logo: <span className="text-slate-500">{s?.logo?.original_name || "None"}</span></div>
                <div className="text-slate-500 text-xs">{s?.logo?.mime_type ? `${s.logo.mime_type} • ${Math.round((s.logo.size||0)/1024)} KB` : "Accepted: PNG, JPG, SVG (max 2 MB)"}</div>
                <div className="flex gap-2 flex-wrap">
                  <button className="border rounded px-3 py-2 text-sm" disabled={busy} onClick={onUploadLogo}>Upload / Replace Logo</button>
                  <button className="border rounded px-3 py-2 text-sm text-red-700" disabled={busy || !s?.logo?.has_logo} onClick={onRemoveLogo}>Remove Logo</button>
                </div>
                {s?.logo?.has_logo && s.logo.path_exists === false && <div className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded p-2">Logo record exists but file is missing from disk. Upload again.</div>}
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <Field label="Primary Color"><div className="flex gap-2"><input type="color" className="h-10 w-14 border rounded" value={branding.primary_color} onChange={e=>setBranding({...branding,primary_color:e.target.value})} /><input className={input} value={branding.primary_color} onChange={e=>setBranding({...branding,primary_color:e.target.value})} /></div></Field>
              <Field label="Secondary Color"><div className="flex gap-2"><input type="color" className="h-10 w-14 border rounded" value={branding.secondary_color} onChange={e=>setBranding({...branding,secondary_color:e.target.value})} /><input className={input} value={branding.secondary_color} onChange={e=>setBranding({...branding,secondary_color:e.target.value})} /></div></Field>
              <Field label="Logo Alignment"><select className={input} value={branding.logo_alignment} onChange={e=>setBranding({...branding,logo_alignment:e.target.value as any})}><option value="left">Left</option><option value="center">Center</option><option value="right">Right</option></select></Field>
              <Field label="Name Alignment"><select className={input} value={branding.name_alignment} onChange={e=>setBranding({...branding,name_alignment:e.target.value as any})}><option value="left">Left</option><option value="center">Center</option><option value="right">Right</option></select></Field>
              <Field label="Header Style"><select className={input} value={branding.header_style} onChange={e=>setBranding({...branding,header_style:e.target.value})}><option value="standard">Standard</option><option value="compact">Compact</option></select></Field>
              <Field label="Footer Style"><select className={input} value={branding.footer_style} onChange={e=>setBranding({...branding,footer_style:e.target.value})}><option value="standard">Standard</option><option value="minimal">Minimal</option></select></Field>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-sm">
              <label className="flex items-center gap-2"><input type="checkbox" checked={branding.show_logo} onChange={e=>setBranding({...branding,show_logo:e.target.checked})} /> Show logo</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={branding.show_address} onChange={e=>setBranding({...branding,show_address:e.target.checked})} /> Show address</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={branding.show_contact} onChange={e=>setBranding({...branding,show_contact:e.target.checked})} /> Show contact</label>
              <label className="flex items-center gap-2"><input type="checkbox" checked={branding.show_website} onChange={e=>setBranding({...branding,show_website:e.target.checked})} /> Show website</label>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded p-4 space-y-3">
            <div className="font-medium">Header Preview</div>
            <div className="border rounded p-4 bg-white" style={{ borderColor: branding.primary_color }}>
              <div className={`flex gap-3 items-start ${branding.logo_alignment === "right" ? "flex-row-reverse" : branding.logo_alignment === "center" ? "flex-col items-center" : ""}`}>
                {branding.show_logo && logoPreview ? <img src={logoPreview} alt="logo" className="w-16 h-16 object-contain" /> : branding.show_logo ? <div className="w-16 h-16 bg-slate-100 border rounded flex items-center justify-center text-[10px] text-slate-400">LOGO</div> : null}
                <div className={`flex-1 min-w-0 ${branding.name_alignment === "center" ? "text-center" : branding.name_alignment === "right" ? "text-right" : "text-left"}`}>
                  <div className="text-lg font-semibold" style={{ color: branding.primary_color }}>{profile.institution_name || "Institution Name"}</div>
                  {profile.affiliated_university && <div className="text-xs text-slate-600">{profile.affiliated_university}</div>}
                  {branding.show_address && (profile.address_line_1 || profile.city) && <div className="text-xs text-slate-600 mt-1">{[profile.address_line_1, profile.address_line_2, profile.area, profile.city, profile.state, profile.pin_code].filter(Boolean).join(", ")}</div>}
                  {branding.show_contact && (profile.phone || profile.email) && <div className="text-xs text-slate-600">{[profile.phone, profile.email].filter(Boolean).join(" | ")}</div>}
                  {branding.show_website && profile.website && <div className="text-xs text-slate-600">{profile.website}</div>}
                  {profile.tagline && <div className="text-xs mt-1" style={{ color: branding.secondary_color }}>{profile.tagline}</div>}
                </div>
              </div>
              <div className="mt-3 pt-2 border-t text-xs text-slate-500 flex justify-between gap-2">
                <span>{profile.default_document_title || "Document Title"}</span>
                <span>{profile.footer_text || "Footer text"}</span>
              </div>
            </div>
            <div className="text-xs text-slate-500">Preview is for branding/header layout. OMR bubble geometry and alignment marks remain controlled by template layout rules.</div>
          </div>
        </div>
      )}

      {tab === "print" && (
        <div className="bg-white border border-slate-200 rounded p-4 space-y-4">
          <div className="flex items-start justify-between gap-4 flex-wrap">
            <div><div className="font-medium">Print & OMR Header Settings</div><div className="text-xs text-slate-500 mt-1">Defaults for print/header placement. Saved values are used by future branded print/report flows; template geometry validation still controls OMR safety.</div></div>
            <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy} onClick={()=>run(()=>api.savePrintSettings(print), "Print settings saved.")}>Save Print Settings</button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
            <Num label="Top margin (mm)" value={print.margin_top_mm} onChange={v=>setPrint({...print,margin_top_mm:v})} />
            <Num label="Bottom margin (mm)" value={print.margin_bottom_mm} onChange={v=>setPrint({...print,margin_bottom_mm:v})} />
            <Num label="Left margin (mm)" value={print.margin_left_mm} onChange={v=>setPrint({...print,margin_left_mm:v})} />
            <Num label="Right margin (mm)" value={print.margin_right_mm} onChange={v=>setPrint({...print,margin_right_mm:v})} />
            <Num label="Header height (mm)" value={print.header_height_mm} onChange={v=>setPrint({...print,header_height_mm:v})} />
            <Num label="Footer height (mm)" value={print.footer_height_mm} onChange={v=>setPrint({...print,footer_height_mm:v})} />
            <Num label="Logo width (mm)" value={print.logo_width_mm} onChange={v=>setPrint({...print,logo_width_mm:v})} />
            <Num label="Logo height (mm)" value={print.logo_height_mm} onChange={v=>setPrint({...print,logo_height_mm:v})} />
            <Num label="Default bubble radius (mm)" value={print.default_bubble_radius_mm} onChange={v=>setPrint({...print,default_bubble_radius_mm:v})} step={0.1} />
            <Num label="Default columns" value={print.default_columns} onChange={v=>setPrint({...print,default_columns:v})} />
            <Num label="Print scale (%)" value={print.print_scale_percent} onChange={v=>setPrint({...print,print_scale_percent:v})} />
            <Field label="Paper size"><select className={input} value={print.paper_size} onChange={e=>setPrint({...print,paper_size:e.target.value})}><option value="A4">A4</option></select></Field>
            <Field label="Orientation"><select className={input} value={print.orientation} onChange={e=>setPrint({...print,orientation:e.target.value as any})}><option value="portrait">Portrait</option><option value="landscape">Landscape</option></select></Field>
            <Field label="QR position"><select className={input} value={print.qr_position} onChange={e=>setPrint({...print,qr_position:e.target.value})}><option value="top-right">Top right</option><option value="top-left">Top left</option></select></Field>
            <Field label="Logo position"><select className={input} value={print.logo_position} onChange={e=>setPrint({...print,logo_position:e.target.value})}><option value="top-left">Top left</option><option value="top-center">Top center</option><option value="top-right">Top right</option></select></Field>
            <Field label="Name position"><select className={input} value={print.name_position} onChange={e=>setPrint({...print,name_position:e.target.value})}><option value="center">Center</option><option value="left">Left</option><option value="right">Right</option></select></Field>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-sm">
            <label className="flex items-center gap-2"><input type="checkbox" checked={print.show_address} onChange={e=>setPrint({...print,show_address:e.target.checked})} /> Show address</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={print.show_contact} onChange={e=>setPrint({...print,show_contact:e.target.checked})} /> Show contact</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={print.show_website} onChange={e=>setPrint({...print,show_website:e.target.checked})} /> Show website</label>
          </div>
        </div>
      )}

      {tab === "preferences" && (
        <div className="bg-white border border-slate-200 rounded p-4 space-y-4">
          <div className="flex items-start justify-between gap-4 flex-wrap">
            <div><div className="font-medium">Application Preferences</div><div className="text-xs text-slate-500 mt-1">Local UI/operational defaults stored in the database.</div></div>
            <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy} onClick={()=>run(()=>api.savePreferences(prefs), "Preferences saved.")}>Save Preferences</button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
            <Field label="Default exam status"><select className={input} value={prefs.default_exam_status} onChange={e=>setPrefs({...prefs,default_exam_status:e.target.value})}><option value="draft">Draft</option><option value="active">Active</option><option value="completed">Completed</option></select></Field>
            <Field label="Date format"><select className={input} value={prefs.date_format} onChange={e=>setPrefs({...prefs,date_format:e.target.value})}><option value="DD-MM-YYYY">DD-MM-YYYY</option><option value="YYYY-MM-DD">YYYY-MM-DD</option><option value="MM/DD/YYYY">MM/DD/YYYY</option></select></Field>
            <Num label="Default pass percentage" value={prefs.default_pass_percentage} onChange={v=>setPrefs({...prefs,default_pass_percentage:v})} />
            <label className="flex items-center gap-2 text-sm mt-6"><input type="checkbox" checked={prefs.autosave_backups} onChange={e=>setPrefs({...prefs,autosave_backups:e.target.checked})} /> Auto backup reminders (preference)</label>
          </div>
        </div>
      )}

      {tab === "system" && (
        <div className="space-y-4">
          <div className="bg-white border border-slate-200 rounded p-4 space-y-2 text-sm">
            <div className="font-medium">Application</div>
            <Row label="Name" value={info?.name || "Dynamic OMR Evaluation System"} />
            <Row label="Version" value={info?.version || "dev"} />
            <Row label="Backend" value={info?.backendUrl || "http://127.0.0.1:8000"} />
            <Row label="Data directory" value={info?.dataDir || "%LOCALAPPDATA%\\OMREvaluation"} />
          </div>
          <div className="bg-white border border-slate-200 rounded p-4 space-y-2 text-sm">
            <div className="font-medium">OMR detection thresholds</div>
            <Row label="Filled threshold" value={String(thresholds?.thresholds?.filled_thr ?? "-")} />
            <Row label="Secondary threshold" value={String(thresholds?.thresholds?.second_thr ?? "-")} />
            <Row label="Defaults" value={thresholds?.defaults ? `filled ${thresholds.defaults.filled_thr}, secondary ${thresholds.defaults.second_thr}` : "-"} />
            <div className="text-xs text-slate-500">Thresholds are calibrated from Scan Management. Manual numeric editing can be added later.</div>
          </div>
        </div>
      )}

      {tab === "users" && <UsersPage />}
      {tab === "backup" && <BackupPage />}

    </div>
  );
}

function Field({label, children}:{label:string; children:any}) { return <div><div className="text-sm text-slate-700 mb-1">{label}</div>{children}</div>; }
function Num({label, value, onChange, step}:{label:string; value:number; onChange:(v:number)=>void; step?:number}) {
  return <Field label={label}><input className="border rounded px-3 py-2 text-sm w-full" type="number" step={step ?? 1} value={value} onChange={e=>onChange(Number(e.target.value))} /></Field>;
}
function Row({label,value}:{label:string;value:string}){ return <div className="flex gap-3"><div className="w-40 text-slate-500">{label}</div><div className="text-slate-800 break-all">{value}</div></div>; }
