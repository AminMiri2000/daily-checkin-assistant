/** Turns recordings into text through the backend. */

import { ApiError } from "./checkIns";

let availability: Promise<boolean> | undefined;

/** Asks once whether the backend has a speech service. Any problem counts as "no". */
export function isSpeechAvailable(): Promise<boolean> {
  availability ??= fetch("/api/speech")
    .then((response) => response.json() as Promise<{ available: boolean }>)
    .then(({ available }) => available)
    .catch(() => false);
  return availability;
}

export async function transcribe(recording: Blob): Promise<string> {
  const response = await fetch("/api/speech", {
    method: "POST",
    headers: { "Content-Type": recording.type },
    body: recording,
  });
  if (!response.ok) throw new ApiError(response.status);
  return ((await response.json()) as { text: string }).text;
}
