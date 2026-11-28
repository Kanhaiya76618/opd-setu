// Shared `GET /api/status` hook: fetched once per page load and reused by every caller.

import { useEffect, useState } from "react";
import { api, type StatusResponse } from "./api";

let cached: Promise<StatusResponse> | null = null;

export function loadStatus(): Promise<StatusResponse> {
  if (!cached) {
    cached = api.getStatus().catch((err: unknown) => {
      cached = null; // allow a retry on the next call
      throw err;
    });
  }
  return cached;
}

export type StatusState =
  | { state: "loading" }
  | { state: "ready"; status: StatusResponse }
  | { state: "error"; error: unknown };

export function useStatus(): StatusState {
  const [result, setResult] = useState<StatusState>({ state: "loading" });

  useEffect(() => {
    let active = true;
    loadStatus().then(
      (status) => active && setResult({ state: "ready", status }),
      (error: unknown) => active && setResult({ state: "error", error }),
    );
    return () => {
      active = false;
    };
  }, []);

  return result;
}
