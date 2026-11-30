// Tiny auth store: patient token and staff token live in localStorage and are exposed to React
// through useSyncExternalStore. api.ts attaches them to requests automatically.

import { useSyncExternalStore } from "react";

export const PATIENT_TOKEN_KEY = "opd.patientToken";
export const STAFF_TOKEN_KEY = "opd.staffToken";
export const PATIENT_NAME_KEY = "opd.patientName";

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
export const setStaffToken = (t: string | null) => write(STAFF_TOKEN_KEY, t);
export const getPatientName = () => read(PATIENT_NAME_KEY);
export const setPatientName = (n: string | null) => write(PATIENT_NAME_KEY, n);

function subscribe(cb: () => void) {
  listeners.add(cb);
  const onStorage = (e: StorageEvent) => {
    if (e.key === PATIENT_TOKEN_KEY || e.key === STAFF_TOKEN_KEY || e.key === PATIENT_NAME_KEY) cb();
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(cb);
    window.removeEventListener("storage", onStorage);
  };
}

export const usePatientToken = () => useSyncExternalStore(subscribe, getPatientToken, () => null);
export const useStaffToken = () => useSyncExternalStore(subscribe, getStaffToken, () => null);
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
