import { useEffect, useState } from "react";
import type { z } from "zod";
import { read } from "./api";

// Schedule after each response. Slow consumers never accumulate pending requests.
export function usePoll<T>(
  path: string,
  schema: z.ZodType<T>,
  interval: number,
  enabled: boolean,
  stop?: (value: T) => boolean,
) {
  const [value, setValue] = useState<T>();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    let timer: number;
    async function refresh() {
      try {
        const data = await read(path, schema, controller.signal);
        if (!controller.signal.aborted) {
          setValue(data);
          setFailed(false);
          if (stop?.(data)) return;
        }
      } catch {
        if (!controller.signal.aborted) setFailed(true);
      }
      if (!controller.signal.aborted) timer = window.setTimeout(refresh, interval);
    }
    void refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [enabled, interval, path, schema, stop]);
  return { value, failed };
}
