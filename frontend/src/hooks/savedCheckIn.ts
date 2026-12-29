/**
 * Remembers which check-in is open, so refreshing the page continues it.
 * Only the ID is kept, and only until the tab closes. Storage can be blocked,
 * and then a refresh simply starts again.
 */
const KEY = "check-in-id";

export function readSavedId(): string | null {
  try {
    return sessionStorage.getItem(KEY);
  } catch {
    return null;
  }
}

export function saveId(id: string | null): void {
  try {
    if (id) sessionStorage.setItem(KEY, id);
    else sessionStorage.removeItem(KEY);
  } catch {
    // Nothing to do: the chat works without it.
  }
}
