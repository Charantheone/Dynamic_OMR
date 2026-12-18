export type BackendHealth = {
  status: "ok" | "error";
  service: string;
  version: string;
  database: "ok" | "error";
  timestamp: string;
  message?: string;
};

export type AppInfo = {
  name: string;
  version: string;
  dataDir: string;
  backendUrl: string;
};

export type User = {
  id: string;
  username: string;
  full_name: string;
  role: "admin" | "operator" | "viewer";
  is_active: boolean;
};

export type Exam = {
  id: string;
  name: string;
  code: string;
  academic_year: string;
  exam_date?: string | null;
  start_time?: string | null;
  duration_minutes?: number | null;
  total_marks: number;
  total_questions: number;
  sections_count: number;
  instructions: string;
  status: string;
  is_deleted: boolean;
};

export type Student = {
  id: string;
  registration_number: string;
  hall_ticket_number: string;
  name: string;
  class_name: string;
  group_name: string;
  institution_name: string;
  mobile_number?: string | null;
  email?: string | null;
  is_active: boolean;
};

export interface DesktopApi {
  getAppInfo: () => Promise<AppInfo>;
  getBackendHealth: () => Promise<BackendHealth>;
  request: <T = any>(payload: { method: string; path: string; body?: unknown; sessionToken?: string }) => Promise<T>;
  openFile: (options?: { filters?: { name: string; extensions: string[] }[] }) => Promise<{ name: string; path: string; dataBase64: string } | null>;
  saveFile: (options: { defaultPath?: string; filters?: { name: string; extensions: string[] }[]; dataBase64: string }) => Promise<{ path: string } | null>;
}

declare global {
  interface Window {
    omrApi?: DesktopApi;
  }
}
export type TemplateVersion = {
  id: string;
  template_id: string;
  version_number: number;
  status: string;
  page_size: string;
  orientation: string;
  total_questions: number;
  options_per_question: number;
  columns_count: number;
  bubble_radius_mm: number;
  layout_json: string;
  is_locked: boolean;
};

export type OmrTemplate = {
  id: string;
  exam_id: string;
  name: string;
  description: string;
  is_active: boolean;
};
export type GeneratedSheet = {
  id: string;
  exam_id: string;
  student_id: string;
  template_version_id: string;
  sheet_code: string;
  pdf_path: string;
  status: string;
  created_at: string;
};
export type ScanBatch = { id:string; exam_id?:string; name:string; source_type:string; status:string; total_pages:number; processed_pages:number; failed_pages:number; created_at:string; };
export type ScanPage = { id:string; batch_id:string; page_number:number; original_path:string; processed_path?:string|null; sheet_code_detected?:string|null; status:string; error_message?:string|null; };

export type InstitutionProfile = {
  institution_name: string; short_name: string; institution_code: string; institution_type: string;
  affiliated_university: string; accreditation: string; established_year: string;
  address_line_1: string; address_line_2: string; area: string; city: string; district: string; state: string; pin_code: string; country: string;
  phone: string; alternate_phone: string; email: string; website: string; contact_person: string;
  tagline: string; footer_text: string; default_document_title: string; additional_notes: string;
};
export type BrandingSettings = {
  primary_color: string; secondary_color: string; logo_alignment: "left"|"center"|"right"; name_alignment: "left"|"center"|"right";
  header_style: string; footer_style: string; show_address: boolean; show_contact: boolean; show_website: boolean; show_logo: boolean;
};
export type PrintSettings = {
  paper_size: string; orientation: "portrait"|"landscape"; margin_top_mm: number; margin_bottom_mm: number; margin_left_mm: number; margin_right_mm: number;
  header_height_mm: number; footer_height_mm: number; logo_width_mm: number; logo_height_mm: number; logo_position: string; name_position: string;
  show_address: boolean; show_contact: boolean; show_website: boolean; qr_position: string; registration_mark_style: string;
  default_bubble_radius_mm: number; default_columns: number; print_scale_percent: number;
};
export type AppPreferences = { default_exam_status: string; date_format: string; default_pass_percentage: number; autosave_backups: boolean; };
export type InstitutionSettingsBundle = {
  profile: InstitutionProfile; branding: BrandingSettings; print: PrintSettings; preferences: AppPreferences;
  logo: { has_logo: boolean; url?: string|null; original_name?: string; mime_type?: string; size?: number; path_exists?: boolean; missing?: boolean };
  updated_at?: string | null;
};
