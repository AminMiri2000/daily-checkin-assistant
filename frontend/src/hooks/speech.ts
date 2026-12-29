/** What every way of turning speech into text offers to the page. */
export interface Speech {
  isSupported: boolean;
  /** `working` means the recording is being turned into text. */
  state: "idle" | "listening" | "working";
  problem: SpeechProblem | null;
  start: () => void;
  stop: () => void;
  /** Stops at once and ignores anything heard so far. */
  cancel: () => void;
}

export type SpeechProblem = "blocked" | "failed";
