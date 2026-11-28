// Hospital WebSocket hook for WS /ws/hospital (docs/ARCHITECTURE.md section 5).
//
//   const { connected } = useHospitalSocket((event) => {
//     if (event.type === "token.called") announce(event.data); // event.data is a QueueItem
//   });
//
// Reconnects automatically with exponential back-off (1 s doubling to 15 s) and always calls
// the latest `onEvent`, so callers can pass an inline function without re-connecting.

import { useEffect, useRef, useState } from "react";
import type { HospitalEvent } from "./api";

const MIN_DELAY_MS = 1_000;
const MAX_DELAY_MS = 15_000;
const PING_EVERY_MS = 25_000;

/** ws(s)://<current host>/ws/hospital (proxied to :8000 by Vite in dev). */
export function hospitalSocketUrl(): string {
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  return `${scheme}://${window.location.host}/ws/hospital`;
}

export function useHospitalSocket(onEvent: (event: HospitalEvent) => void): { connected: boolean } {
  const [connected, setConnected] = useState(false);
  const handler = useRef(onEvent);

  useEffect(() => {
    handler.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    let socket: WebSocket | null = null;
    let retryTimer: number | undefined;
    let pingTimer: number | undefined;
    let delay = MIN_DELAY_MS;
    let stopped = false;

    const connect = () => {
      if (stopped) return;
      socket = new WebSocket(hospitalSocketUrl());

      socket.onopen = () => {
        delay = MIN_DELAY_MS;
        setConnected(true);
        pingTimer = window.setInterval(() => {
          if (socket?.readyState === WebSocket.OPEN) socket.send("ping");
        }, PING_EVERY_MS);
      };

      socket.onmessage = (message: MessageEvent<string>) => {
        try {
          const event = JSON.parse(message.data) as HospitalEvent;
          if (event && typeof event.type === "string") handler.current(event);
        } catch {
          // Ignore malformed frames.
        }
      };

      socket.onclose = () => {
        setConnected(false);
        window.clearInterval(pingTimer);
        if (stopped) return;
        retryTimer = window.setTimeout(connect, delay);
        delay = Math.min(delay * 2, MAX_DELAY_MS);
      };

      socket.onerror = () => {
        socket?.close();
      };
    };

    connect();

    return () => {
      stopped = true;
      window.clearTimeout(retryTimer);
      window.clearInterval(pingTimer);
      socket?.close();
    };
  }, []);

  return { connected };
}
