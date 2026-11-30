// Tiny auth store: patient token and staff token live in localStorage and are exposed to React
// through useSyncExternalStore. api.ts attaches them to requests automatically.

import { useSyncExternalStore } from "react";

export const PATIENT_TOKEN_KEY = "opd.patientToken";
export const STAFF_TOKEN_KEY = "opd.staffToken";
export const PATIENT_NAME_KEY = "opd.patientName";
export const STAFF_ROLE_KEY = "opd.staffRole";
export const STAFF_DOCTOR_KEY = "opd.staffDoctor";

export type StaffRole = "doctor" | "desk";
export interface StaffDoctor {
  id: string;
  name: string;
  department: string;
  department_name: string;
  room: string;
}
export interface StaffIdentity {
  role: StaffRole | null;
  doctor: StaffDoctor | null;
}

const listeners = new Set<() => void>();
const emit = () => listeners.forEach((l) => l());

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
function write(key: string, value: string | null) {
  try {
    if (value) localStorage.setItem(key, value);
    else localStorage.removeItem(key);
  } catch {
    /* storage blocked: stay logged out */
  }
  emit();
}

export const getPatientToken = () => read(PATIENT_TOKEN_KEY);
export const getStaffToken = () => read(STAFF_TOKEN_KEY);
export const setPatientToken = (t: string | null) => write(PATIENT_TOKEN_KEY, t);
/** Clearing the token also forgets the role and doctor. */
export const setStaffToken = (t: string | null) => {
  if (!t) {
    try {
      localStorage.removeItem(STAFF_ROLE_KEY);
      localStorage.removeItem(STAFF_DOCTOR_KEY);
    } catch {
      /* ignore */
    }
  }
  write(STAFF_TOKEN_KEY, t);
};

/** Store token, role and doctor together (login, or a /api/staff/me refresh). */
export function setStaffSession(token: string | null, role?: StaffRole | null, doctor?: StaffDoctor | null) {
  if (!token) return setStaffToken(null);
  try {
    if (role) localStorage.setItem(STAFF_ROLE_KEY, role);
    else localStorage.removeItem(STAFF_ROLE_KEY);
    if (doctor) localStorage.setItem(STAFF_DOCTOR_KEY, JSON.stringify(doctor));
    else localStorage.removeItem(STAFF_DOCTOR_KEY);
  } catch {
    /* ignore */
  }
  write(STAFF_TOKEN_KEY, token);
}

let identityCache: { key: string; value: StaffIdentity } | null = null;
export function getStaffIdentity(): StaffIdentity {
  const role = read(STAFF_ROLE_KEY);
  const doc = read(STAFF_DOCTOR_KEY);
  const key = `${role}|${doc}`;
  if (identityCache?.key === key) return identityCache.value;
  let doctor: StaffDoctor | null = null;
  try {
    doctor = doc ? (JSON.parse(doc) as StaffDoctor) : null;
  } catch {
    doctor = null;
  }
  const value: StaffIdentity = { role: role === "doctor" || role === "desk" ? role : null, doctor };
  identityCache = { key, value };
  return value;
}

/** "Dr. Ravi Kumar" whether or not the backend already includes the title. */
export const doctorTitle = (name: string) => (/^dr\.?\s/i.test(name.trim()) ? name.trim() : `Dr. ${name.trim()}`);
export const getPatientName = () => read(PATIENT_NAME_KEY);
export const setPatientName = (n: string | null) => write(PATIENT_NAME_KEY, n);

function subscribe(cb: () => void) {
  listeners.add(cb);
  const onStorage = (e: StorageEvent) => {
    if (e.key === PATIENT_TOKEN_KEY || e.key === STAFF_TOKEN_KEY || e.key === PATIENT_NAME_KEY || e.key === STAFF_ROLE_KEY || e.key === STAFF_DOCTOR_KEY) cb();
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(cb);
    window.removeEventListener("storage", onStorage);
  };
}

export const usePatientToken = () => useSyncExternalStore(subscribe, getPatientToken, () => null);
export const useStaffToken = () => useSyncExternalStore(subscribe, getStaffToken, () => null);
const SERVER_IDENTITY: StaffIdentity = { role: null, doctor: null };
export const useStaffIdentity = () => useSyncExternalStore(subscribe, getStaffIdentity, () => SERVER_IDENTITY);
export const usePatientName = () => useSyncExternalStore(subscribe, getPatientName, () => null);

/** sessionStorage key for the kiosk's current session, so a reload resumes the right stage. */
export const KIOSK_SESSION_KEY = "opd.kioskSession";
export function getKioskSessionId(): string | null {
  try {
    return sessionStorage.getItem(KIOSK_SESSION_KEY);
  } catch {
    return null;
  }
}
export function setKioskSessionId(id: string | null) {
  try {
    if (id) sessionStorage.setItem(KIOSK_SESSION_KEY, id);
    else sessionStorage.removeItem(KIOSK_SESSION_KEY);
  } catch {
    /* ignore */
  }
}
