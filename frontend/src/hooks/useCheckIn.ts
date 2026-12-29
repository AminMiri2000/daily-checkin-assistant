import { useCallback, useEffect, useRef, useState } from "react";

import {
  ApiError,
  getCheckIn,
  sendReply,
  startCheckIn,
  type CheckIn,
  type Reply,
  type ReplyMode,
} from "../api/checkIns";
import { readSavedId, saveId } from "./savedCheckIn";

/**
 * `offline`: nothing reached the server, so the same reply can be sent again.
 * `ai-unavailable`: no AI could read the text, so the page offers simple fields.
 */
export type Problem = "offline" | "ai-unavailable";

const CONFLICT = 409;
const UNAVAILABLE = 503;

/** Holds the check-in and everything the page can do with it. */
export function useCheckIn() {
  const [checkIn, setCheckIn] = useState<CheckIn | null>(null);
  const [pending, setPending] = useState<Reply | null>(null);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  // Blocks a second click at once. State alone would only update on the next render.
  const busy = useRef(false);

  const run = useCallback(
    async (action: () => Promise<CheckIn>): Promise<unknown> => {
      if (busy.current) return undefined;
      busy.current = true;
      setIsBusy(true);
      setProblem(null);
      try {
        const next = await action();
        setCheckIn(next);
        setPending(null);
        saveId(next.id);
        return undefined;
      } catch (error) {
        return error;
      } finally {
        busy.current = false;
        setIsBusy(false);
      }
    },
    [],
  );

  // Continue an open check-in after a refresh.
  useEffect(() => {
    const id = readSavedId();
    if (id) {
      void run(() => getCheckIn(id)).then((error) => {
        if (error) saveId(null);
      });
    }
  }, [run]);

  const start = async () => {
    if (await run(startCheckIn)) setProblem("offline");
  };

  const deliver = async (id: string, reply: Reply) => {
    setPending(reply);
    const error = await run(() => sendReply(id, reply));
    if (!error) return;
    if (!(error instanceof ApiError)) {
      setProblem("offline"); // keep the reply, so "Try again" can resend it
    } else if (error.status === CONFLICT) {
      setPending(null);
      await run(() => getCheckIn(id)); // show what was saved first
    } else if (error.status === UNAVAILABLE) {
      setPending(null);
      setProblem("ai-unavailable");
    } else {
      setProblem("offline");
    }
  };

  const reply = async (text: string, mode: ReplyMode, changeKey?: string) => {
    if (!checkIn) return;
    await deliver(checkIn.id, {
      id: newId(),
      text,
      mode,
      change_key: changeKey,
    });
  };

  const retry = async () => {
    if (checkIn && pending) await deliver(checkIn.id, pending);
    else await start();
  };

  const leave = () => {
    saveId(null);
    setCheckIn(null);
    setPending(null);
    setProblem(null);
  };

  return { checkIn, pending, problem, isBusy, start, reply, retry, leave };
}

/** A random UUID. `crypto.randomUUID` is missing on plain http pages, except localhost. */
function newId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6]! & 0x0f) | 0x40;
  bytes[8] = (bytes[8]! & 0x3f) | 0x80;
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0"));
  return [
    hex.slice(0, 4),
    hex.slice(4, 6),
    hex.slice(6, 8),
    hex.slice(8, 10),
    hex.slice(10),
  ]
    .map((part) => part.join(""))
    .join("-");
}
