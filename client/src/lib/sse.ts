import { refreshSession } from "./api-client";
import { tokens } from "./tokens";

const MAX_DELAY_MS = 30_000;

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Reads a Server-Sent Events stream with fetch, so the access token travels in
 * the Authorization header and never in the URL. Reconnects by itself.
 * Returns a function that closes the stream.
 */
export function openEventStream(path: string, onData: (data: string) => void): () => void {
  const controller = new AbortController();
  let delay = 1000;

  async function readOnce(): Promise<"unauthorized" | "ended"> {
    const response = await fetch(path, {
      headers: {
        Authorization: `Bearer ${tokens.getAccess() ?? ""}`,
        Accept: "text/event-stream",
      },
      signal: controller.signal,
    });
    if (response.status === 401) {
      return "unauthorized";
    }
    if (!response.ok || !response.body) {
      throw new Error(`Stream failed with status ${response.status}`);
    }

    delay = 1000; // connected, so the next failure starts from a short wait
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    for (;;) {
      const { done, value } = await reader.read();
      if (done) {
        return "ended";
      }
      buffer += decoder.decode(value, { stream: true });

      let end = buffer.indexOf("\n\n");
      while (end !== -1) {
        const block = buffer.slice(0, end);
        buffer = buffer.slice(end + 2);
        const data = block
          .split("\n")
          .filter((line) => line.startsWith("data:"))
          .map((line) => line.slice(5).trimStart())
          .join("\n");
        if (data) {
          onData(data);
        }
        end = buffer.indexOf("\n\n");
      }
    }
  }

  async function run(): Promise<void> {
    while (!controller.signal.aborted) {
      try {
        if ((await readOnce()) === "unauthorized") {
          try {
            await refreshSession();
          } catch {
            return; // the session is over; normal requests will sign the user out
          }
        }
      } catch {
        if (controller.signal.aborted) {
          return;
        }
      }
      await sleep(delay);
      delay = Math.min(delay * 2, MAX_DELAY_MS);
    }
  }

  void run();
  return () => controller.abort();
}
