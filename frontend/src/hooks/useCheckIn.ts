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
import { newId } from "../newId";
import { readPatientId, savePatientId } from "./savedPatient";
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

  /** `isSomeoneElse` starts without the last check-in made on this device. */
  const start = async (isSomeoneElse = false) => {
    const patientId = (!isSomeoneElse && readPatientId()) || newId();
    savePatientId(patientId);
    if (await run(() => startCheckIn(patientId))) setProblem("offline");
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
