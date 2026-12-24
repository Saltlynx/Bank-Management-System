import { useEffect, useRef } from "react";

import { openEventStream } from "../lib/sse";

export function useEventStream(path: string, onMessage: (data: string) => void): void {
  const handler = useRef(onMessage);

  useEffect(() => {
    handler.current = onMessage;
  }, [onMessage]);

  useEffect(() => openEventStream(path, (data) => handler.current(data)), [path]);
}
