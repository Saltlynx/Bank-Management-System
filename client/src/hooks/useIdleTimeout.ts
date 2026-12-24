import { useCallback, useEffect, useRef, useState } from "react";

const ACTIVITY_EVENTS = [
  "mousemove",
  "mousedown",
  "keydown",
  "scroll",
  "touchstart",
] as const;

interface Options {
  idleMs: number; // Time without activity before sign-out.
  warnMs: number; // How long before sign-out to show the warning.
  onIdle: () => void;
}

export function useIdleTimeout({ idleMs, warnMs, onIdle }: Options) {
  const lastActivity = useRef<number>(0);
  const warningRef = useRef(false);
  const onIdleRef = useRef(onIdle);

  const [remainingSeconds, setRemainingSeconds] = useState<number | null>(null);

  // Initialize the activity timestamp after mounting.
  useEffect(() => {
    lastActivity.current = Date.now();
  }, []);

  useEffect(() => {
    onIdleRef.current = onIdle;
  }, [onIdle]);

  useEffect(() => {
    // While the warning is showing, only the button can keep the session alive.
    function markActive() {
      if (!warningRef.current) {
        lastActivity.current = Date.now();
      }
    }

    for (const name of ACTIVITY_EVENTS) {
      window.addEventListener(name, markActive, { passive: true });
    }

    // Comparing timestamps (not counting ticks) stays correct after a laptop sleeps.
    const timer = window.setInterval(() => {
      const idle = Date.now() - lastActivity.current;

      if (idle >= idleMs) {
        window.clearInterval(timer);
        onIdleRef.current();
        return;
      }

      const left =
        idle >= idleMs - warnMs
          ? Math.ceil((idleMs - idle) / 1000)
          : null;

      warningRef.current = left !== null;
      setRemainingSeconds(left);
    }, 1000);

    return () => {
      window.clearInterval(timer);

      for (const name of ACTIVITY_EVENTS) {
        window.removeEventListener(name, markActive);
      }
    };
  }, [idleMs, warnMs]);

  const stayActive = useCallback(() => {
    lastActivity.current = Date.now();
    warningRef.current = false;
    setRemainingSeconds(null);
  }, []);

  return {
    warning: remainingSeconds !== null,
    remainingSeconds: remainingSeconds ?? 0,
    stayActive,
  };
}
