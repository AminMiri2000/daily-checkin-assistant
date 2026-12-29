import type { Speech } from "./speech";
import { useBrowserSpeech } from "./useBrowserSpeech";
import { useRecordedSpeech } from "./useRecordedSpeech";

/** Uses the backend's speech service if there is one, otherwise the browser's own. */
export function useDictation(onText: (text: string) => void): Speech {
  const recorded = useRecordedSpeech(onText);
  const browser = useBrowserSpeech(onText);
  if (recorded.isSupported) return recorded;
  // Keep showing why the last recording failed until the patient tries again.
  return { ...browser, problem: browser.problem ?? recorded.problem };
}
