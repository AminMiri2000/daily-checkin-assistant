/**
 * Remembers a random patient ID in this browser, so the next check-in can follow up
 * on the last one. It holds no name or other personal details.
 */
const KEY = "patient-id";

export function readPatientId(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

export function savePatientId(id: string): void {
  try {
    localStorage.setItem(KEY, id);
  } catch {
    // Nothing to do: the chat then starts without the last check-in.
  }
}
