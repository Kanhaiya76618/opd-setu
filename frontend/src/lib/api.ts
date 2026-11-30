// Typed client for the OPD Setu API (docs/ARCHITECTURE.md sections 5 and 6).
// This file is the single source of API types for the frontend and mirrors
// backend/app/models.py 1:1. Feature code should import from here and should not need
// to edit it, except to fix a bug or follow a contract change (change the contract first).

import { getPatientToken, getStaffToken, setPatientToken, setStaffToken, type StaffDoctor, type StaffRole } from "./auth";

export type { StaffDoctor, StaffRole };

// ---------------------------------------------------------------------------- section 6

export type Language = "ta" | "hi" | "en";
export type Stage =
  | "consent"
  | "name"
  | "complaint"
  | "followups"
  | "readback"
  | "emergency"
  | "token"
  | "civic"
  | "waiting"
  | "consult"
  | "teachback"
  | "done";
export type DepartmentId = "general" | "dental" | "derm" | "ent" | "eye" | "ortho" | "paeds" | "obg";
export type Expects = "speech" | "yes_no" | "choice" | "none";
export type AgeGroup = "child" | "adult" | "elder";
export type DecidedBy = "rules" | "llm" | "rules+llm";
export type TokenStatus = "waiting" | "called" | "done";
export type Food = "before" | "after" | "any";
export type Scheme = "PM-JAY" | "CMCHIS";
export type GrievanceStatus = "draft" | "filed";
export type UtteranceSource = "browser_stt" | "server_stt" | "typed" | "sample";

/** ISO 8601 UTC timestamp, e.g. "2026-11-28T07:30:00Z". */
export type IsoDateTime = string;

export interface Prompt {
  text_native: string;
  text_en: string;
  expects: Expects;
  choices?: string[] | null;
}

export interface Intake {
  name?: string | null;
  age?: number | null;
  age_group?: AgeGroup | null;
  complaint_text?: string | null;
  symptoms: string[];
  body_site?: string | null;
  duration_days?: number | null;
  severity_1to5?: number | null;
  medicines: string[];
  allergies: string[];
  pregnant?: boolean | null;
  extra: Record<string, unknown>;
  transcript_native: string[];
}

export interface RedFlag {
  code: string;
  label_en: string;
  label_native: string;
  matched: string;
}

export interface Triage {
  department: DepartmentId;
  /** 0..1 */
  confidence: number;
  reasons: string[];
  decided_by: DecidedBy;
  needs_review: boolean;
  red_flags: RedFlag[];
}

export interface Token {
  /** e.g. "DN-012" */
  token: string;
  department: DepartmentId;
  /** e.g. "Room 4" */
  room: string;
  status: TokenStatus;
  created_at: IsoDateTime;
}

export interface PlanItem {
  medicine: string;
  dose: string;
  morning: boolean;
  noon: boolean;
  night: boolean;
  food: Food;
  days: number;
}

export interface TeachBack {
  passed: boolean;
  attempts: number;
  mismatches: string[];
}

export interface Session {
  id: string;
  /** Set when the red-flag stop fires, e.g. "EM-1042". The patient shows it at Counter 1. */
  emergency_ref?: string | null;
  /** Counter number the patient must go to (1..3); null while waitlisted or not an emergency. */
  emergency_counter?: number | null;
  /** 1-based place in the emergency waitlist when all counters are busy; null otherwise. */
  emergency_wait_position?: number | null;
  /** The real doctor who approved the prescription. The AI never prescribes. */
  approved_by?: { id: string; name: string } | null;
  language: Language;
  stage: Stage;
  prompt: Prompt;
  intake: Intake;
  triage?: Triage | null;
  token?: Token | null;
  plan: PlanItem[];
  instructions_native?: string | null;
  teachback?: TeachBack | null;
  created_at: IsoDateTime;
  updated_at: IsoDateTime;
}

export interface TraceEvent {
  ts: IsoDateTime;
  session_id?: string | null;
  agent: string;
  action: string;
  input_summary: string;
  output_summary: string;
  provider: string;
  decided_by: string;
  latency_ms: number;
}

export interface TurnResult {
  session: Session;
  transcript: string;
  trace: TraceEvent[];
}

export interface DoctorSummary {
  session_id: string;
  token: string;
  department: DepartmentId;
  summary_en: string;
  fields: Intake;
  red_flags: RedFlag[];
  transcript_native: string[];
}

export interface QueueItem {
  token: string;
  department: DepartmentId;
  room: string;
  session_id: string;
  patient_name?: string | null;
  status: TokenStatus;
  summary_en?: string | null;
  needs_review: boolean;
  created_at: IsoDateTime;
}

export interface EligibilityResult {
  scheme: Scheme;
  likely_eligible: boolean | null;
  reasons: string[];
  next_steps_native: string;
  next_steps_en: string;
}

export interface Grievance {
  id: string;
  session_id?: string | null;
  category: string;
  fields: Record<string, unknown>;
  missing_fields: string[];
  /** 0..1 */
  completeness: number;
  draft_en: string;
  draft_native: string;
  status: GrievanceStatus;
  created_at: IsoDateTime;
}

// ---------------------------------------------------------------------------- section 5 bodies

export interface HealthResponse {
  ok: boolean;
}

export interface StatusResponse {
  providers: {
    stt: "sarvam" | "browser";
    tts: "sarvam" | "piper" | "browser";
    translate: "sarvam" | "gemini" | "openai" | "none";
    llm: "gemini" | "openai" | "sarvam" | "rules";
  };
  keys: { sarvam: boolean; gemini: boolean; openai: boolean };
  version: string;
}

export interface SttResponse {
  text: string;
  provider: string;
}

export interface InterpretResponse {
  text: string;
  provider: string;
}

export interface PlanResponse {
  instructions_native: string;
  instructions_en: string;
}

/** POST /api/sessions/{id}/audio response. */
export interface AudioUploadResponse {
  clip_id: string;
}

/** A scripted demo patient (works with no microphone). */
export interface Sample {
  id: string;
  language: Language;
  label: string;
  utterances: string[];
}

/** Error body: {"error": "<code>", "message": "..."}; missing key -> 503 key_not_set + service. */
export interface ErrorBody {
  error: string;
  message?: string;
  service?: string | null;
  details?: unknown;
}

// ---------------------------------------------------------------------------- WS /ws/hospital

export type HospitalEventType =
  | "queue.updated"
  | "token.called"
  | "redflag.alert"
  | "counter.updated"
  | "grievance.created"
  | "trace";

export interface RedFlagAlert {
  session_id: string;
  language: Language;
  patient_name?: string | null;
  red_flags: RedFlag[];
  ts: IsoDateTime;
  age?: number | null;
  card?: { what: string; since: string; who: string };
  emergency_ref?: string | null;
  mobile_masked?: string | null;
  transcript_native?: string[];
  ack_at?: IsoDateTime | null;
  counter?: number | null;
}

// ---------------------------------------------------------------------------- patients and staff

export interface Patient {
  id: string;
  name: string;
  mobile_masked: string;
  created_at: IsoDateTime;
}

export interface PatientLoginResponse {
  patient: Patient;
  token: string;
}

export interface PatientVisit {
  session_id: string;
  created_at: IsoDateTime;
  stage: Stage;
  department?: DepartmentId | null;
  token?: string | null;
  room?: string | null;
  red_flags: RedFlag[];
  emergency_ref?: string | null;
  summary_en?: string | null;
  instructions_native?: string | null;
  instructions_en?: string | null;
  teachback_passed?: boolean | null;
  approved_by_name?: string | null;
}

export interface PatientMe {
  patient: Patient;
  visits: PatientVisit[];
}

export interface StaffLoginResponse {
  token: string;
  expires_at: IsoDateTime;
  role: StaffRole;
  doctor?: StaffDoctor | null;
}

export interface StaffMe {
  role: StaffRole;
  doctor?: StaffDoctor | null;
}

export interface CounterInfo {
  id: number;
  status: "free" | "busy";
  session_id?: string | null;
  assigned_at?: IsoDateTime | null;
  emergency_ref?: string | null;
  patient_name?: string | null;
  age?: number | null;
  mobile_masked?: string | null;
  card?: { what: string; since: string; who: string } | null;
  red_flags?: RedFlag[] | null;
  transcript_native?: string[] | null;
}

export interface WaitlistEntry {
  position: number;
  session_id: string;
  emergency_ref?: string | null;
  patient_name?: string | null;
  since_ts?: IsoDateTime | null;
}

export interface CountersResponse {
  counters: CounterInfo[];
  waitlist: WaitlistEntry[];
}

/** Payload per event type (documented in backend/app/api/ws.py). */
export interface HospitalEventMap {
  "queue.updated": QueueItem;
  "token.called": QueueItem;
  "redflag.alert": RedFlagAlert;
  "counter.updated": { counters: CounterInfo[]; waitlist_count: number };
  "grievance.created": Grievance;
  trace: TraceEvent;
}

export type HospitalEvent = {
  [K in HospitalEventType]: { type: K; data: HospitalEventMap[K] };
}[HospitalEventType];

// ---------------------------------------------------------------------------- fixed data

export const LANGUAGES: Record<Language, { label: string; english: string; bcp47: string }> = {
  ta: { label: "தமிழ்", english: "Tamil", bcp47: "ta-IN" },
  hi: { label: "हिन्दी", english: "Hindi", bcp47: "hi-IN" },
  en: { label: "English", english: "English", bcp47: "en-IN" },
};

/** Section 6: fixed departments, token prefixes and rooms. Emergency -> Counter 1. */
export const DEPARTMENTS: Record<DepartmentId, { code: string; room: string; name: string }> = {
  general: { code: "GM", room: "Room 1", name: "General Medicine" },
  paeds: { code: "PD", room: "Room 2", name: "Paediatrics" },
  ent: { code: "EN", room: "Room 3", name: "ENT (Ear, Nose, Throat)" },
  dental: { code: "DN", room: "Room 4", name: "Dental" },
  eye: { code: "EY", room: "Room 5", name: "Eye" },
  derm: { code: "DR", room: "Room 6", name: "Skin (Dermatology)" },
  ortho: { code: "OR", room: "Room 7", name: "Bones & Joints (Orthopaedics)" },
  obg: { code: "OG", room: "Room 8", name: "Women's Health (Obstetrics & Gynaecology)" },
};

export const EMERGENCY_COUNTER = "Counter 1";

export const SAFETY_COPY =
  "OPD Setu does not diagnose or prescribe. Research prototype, not a medical device.";

// ---------------------------------------------------------------------------- client

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly service?: string | null;
  readonly body?: ErrorBody;

  constructor(status: number, body: ErrorBody | undefined, fallback: string) {
    super(body?.message || body?.error || fallback);
    this.name = "ApiError";
    this.status = status;
    this.code = body?.error ?? "http_error";
    this.service = body?.service;
    this.body = body;
  }
}

/** True for HTTP 503 {"error":"key_not_set"}: show the "key not set" state, not a crash. */
export function isKeyNotSet(err: unknown): err is ApiError {
  return err instanceof ApiError && err.code === "key_not_set";
}

async function parseError(res: Response): Promise<ApiError> {
  let body: ErrorBody | undefined;
  try {
    body = (await res.json()) as ErrorBody;
  } catch {
    body = undefined;
  }
  return new ApiError(res.status, body, `${res.status} ${res.statusText}`);
}

/**
 * 401 staff_login_required: forget the staff token; StaffGate then shows the login screen.
 * 403 doctor_only / desk_only / wrong_department are NOT logouts: the screen explains who it is for.
 */
async function handleAuth(err: ApiError, path: string): Promise<ApiError> {
  if (err.status === 401) {
    if (err.code === "staff_login_required") setStaffToken(null);
    else if (err.code === "patient_login_required" || path.startsWith("/api/patients/me")) setPatientToken(null);
  }
  return err;
}

async function request<T>(method: string, path: string, body?: unknown, signal?: AbortSignal, opts?: { guest?: boolean }): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  const patientToken = getPatientToken();
  const staffToken = getStaffToken();
  if (patientToken && !opts?.guest) headers["X-Patient-Token"] = patientToken;
  if (staffToken) headers["X-Staff-Token"] = staffToken;
  const init: RequestInit = { method, signal, headers };
  if (body instanceof FormData) {
    init.body = body;
  } else if (body !== undefined) {
    init.body = JSON.stringify(body);
    init.headers = { ...init.headers, "Content-Type": "application/json" };
  }
  const res = await fetch(path, init);
  if (!res.ok) throw await handleAuth(await parseError(res), path);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

function query(params: Record<string, string | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") search.set(key, value);
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

const enc = encodeURIComponent;

export const api = {
  /** GET /api/alerts: recent red-flag alerts (newest first), so the desk survives a reload. */
  listAlerts: () => request<RedFlagAlert[]>("GET", "/api/alerts"),

  /** GET /api/health */
  health: (signal?: AbortSignal) => request<HealthResponse>("GET", "/api/health", undefined, signal),

  /** GET /api/status: which provider serves stt/tts/translate/llm. */
  getStatus: (signal?: AbortSignal) => request<StatusResponse>("GET", "/api/status", undefined, signal),

  /** POST /api/sessions. Real visits need a patient token; "demo" is for the scripted samples. */
  createSession: (language: Language, channel = "kiosk", demo = false) =>
    request<Session>("POST", "/api/sessions", demo ? { language, channel, demo: true } : { language, channel }, undefined, { guest: demo }),

  /** POST /api/patients/login */
  patientLogin: (mobile: string, name: string) =>
    request<PatientLoginResponse>("POST", "/api/patients/login", { mobile, name }),

  /** GET /api/patients/me (X-Patient-Token); 401 clears the stored token */
  patientMe: (signal?: AbortSignal) => request<PatientMe>("GET", "/api/patients/me", undefined, signal),

  /** POST /api/patients/logout */
  patientLogout: () => request<unknown>("POST", "/api/patients/logout"),

  /** GET /api/staff/doctors (open): the doctors who can log in. */
  staffDoctors: (signal?: AbortSignal) => request<StaffDoctor[]>("GET", "/api/staff/doctors", undefined, signal),

  /** POST /api/staff/login: {role:"doctor", doctor_id, pin} or {role:"desk", pin}. 401 invalid_pin. */
  staffLogin: (body: { role: "doctor"; doctor_id: string; pin: string } | { role: "desk"; pin: string }) =>
    request<StaffLoginResponse>("POST", "/api/staff/login", body),

  /** GET /api/staff/me (X-Staff-Token) */
  staffMe: (signal?: AbortSignal) => request<StaffMe>("GET", "/api/staff/me", undefined, signal),

  /** GET /api/counters (desk only) */
  getCounters: (signal?: AbortSignal) => request<CountersResponse>("GET", "/api/counters", undefined, signal),

  /** GET /api/counters/{id} (desk only) */
  getCounter: (id: number | string, signal?: AbortSignal) => request<CounterInfo | { counter: CounterInfo }>("GET", `/api/counters/${enc(String(id))}`, undefined, signal),

  /** POST /api/counters/{id}/release (desk only): the next waitlisted patient is assigned. */
  releaseCounter: (id: number | string) => request<unknown>("POST", `/api/counters/${enc(String(id))}/release`),

  /** POST /api/alerts/{session_id}/ack */
  ackAlert: (sessionId: string) => request<unknown>("POST", `/api/alerts/${enc(sessionId)}/ack`),

  /** GET /api/sessions/{id} */
  getSession: (id: string, signal?: AbortSignal) =>
    request<Session>("GET", `/api/sessions/${enc(id)}`, undefined, signal),

  /** POST /api/sessions/{id}/utterance */
  sendUtterance: (id: string, text: string, source: UtteranceSource) =>
    request<TurnResult>("POST", `/api/sessions/${enc(id)}/utterance`, { text, source }),

  /** POST /api/stt (multipart). Throws ApiError key_not_set (503) without a Sarvam key. */
  stt: (audio: Blob, language: Language, filename = "speech.webm") => {
    const form = new FormData();
    form.append("file", audio, filename);
    form.append("language", language);
    return request<SttResponse>("POST", "/api/stt", form);
  },

  /** POST /api/tts -> WAV audio. Throws ApiError key_not_set (503) when no server voice exists. */
  tts: async (text: string, language: Language, signal?: AbortSignal): Promise<Blob> => {
    const res = await fetch("/api/tts", {
      method: "POST",
      signal,
      headers: { "Content-Type": "application/json", Accept: "audio/wav" },
      body: JSON.stringify({ text, language }),
    });
    if (!res.ok) throw await parseError(res);
    return res.blob();
  },

  /** GET /api/queue?department= (all departments if omitted) */
  getQueue: (department?: DepartmentId, signal?: AbortSignal) =>
    request<QueueItem[]>("GET", `/api/queue${query({ department })}`, undefined, signal),

  /** POST /api/queue/{token}/call -> status "called"; the server emits token.called */
  callToken: (token: string) => request<QueueItem>("POST", `/api/queue/${enc(token)}/call`),

  /** GET /api/patients/{session_id}/summary */
  getSummary: (sessionId: string, signal?: AbortSignal) =>
    request<DoctorSummary>("GET", `/api/patients/${enc(sessionId)}/summary`, undefined, signal),

  /** POST /api/consult/{session_id}/interpret. Throws ApiError key_not_set (503) without a key. */
  interpret: (sessionId: string, text: string, fromLang: Language, toLang: Language) =>
    request<InterpretResponse>("POST", `/api/consult/${enc(sessionId)}/interpret`, {
      text,
      from_lang: fromLang,
      to_lang: toLang,
    }),

  /** POST /api/consult/{session_id}/plan -> instructions; moves the session to "teachback" */
  submitPlan: (sessionId: string, items: PlanItem[]) =>
    request<PlanResponse>("POST", `/api/consult/${enc(sessionId)}/plan`, { items }),

  /** POST /api/civic/eligibility */
  checkEligibility: (answers: Record<string, unknown>, sessionId?: string | null) =>
    request<EligibilityResult>("POST", "/api/civic/eligibility", {
      session_id: sessionId ?? null,
      answers,
    }),

  /** POST /api/civic/grievance */
  fileGrievance: (text: string, language: Language, sessionId?: string | null) =>
    request<Grievance>("POST", "/api/civic/grievance", {
      session_id: sessionId ?? null,
      text,
      language,
    }),

  /** GET /api/civic/grievances */
  listGrievances: (signal?: AbortSignal) =>
    request<Grievance[]>("GET", "/api/civic/grievances", undefined, signal),

  /** GET /api/trace?session_id= (all sessions if omitted) */
  getTrace: (sessionId?: string | null, signal?: AbortSignal) =>
    request<TraceEvent[]>("GET", `/api/trace${query({ session_id: sessionId })}`, undefined, signal),

  /** GET /api/samples: scripted demo patients */
  getSamples: (signal?: AbortSignal) => request<Sample[]>("GET", "/api/samples", undefined, signal),

  /**
   * POST /api/sessions/{id}/audio (multipart `file` webm/ogg/wav, `turn` int) -> {clip_id}.
   * The patient's own words as evidence: the doctor summary plays these clips.
   */
  uploadAudio: (sessionId: string, audio: Blob, turn: number, filename?: string) => {
    const form = new FormData();
    form.append("file", audio, filename ?? `turn-${turn}.${audioExtension(audio.type)}`);
    form.append("turn", String(turn));
    return request<AudioUploadResponse>("POST", `/api/sessions/${enc(sessionId)}/audio`, form);
  },

  /** URL for GET /api/clips/{clip_id} (audio bytes), usable directly as <audio src>. */
  clipUrl: (clipId: string) => `/api/clips/${enc(clipId)}`,
} as const;

function audioExtension(mimeType: string): string {
  if (mimeType.includes("ogg")) return "ogg";
  if (mimeType.includes("wav")) return "wav";
  return "webm";
}

export type Api = typeof api;
