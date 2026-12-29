import { useCallback, useEffect, useRef, useState } from "react";

/** The parts of the browser's speech recognition we use. TypeScript has no types for it. */
interface Recognition {
  lang: string;
  interimResults: boolean;
  onresult: ((event: RecognitionResult) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}
interface RecognitionResult {
  results: ArrayLike<ArrayLike<{ transcript: string }>>;
}
type RecognitionClass = new () => Recognition;

export type DictationProblem = "blocked" | "failed";

const LANGUAGE = "en-CA";

/** Chrome, Edge and Safari have it, some under an older name. Firefox does not. */
function findRecognition(): RecognitionClass | undefined {
  const browser = window as unknown as Record<
    string,
    RecognitionClass | undefined
  >;
  return browser.SpeechRecognition ?? browser.webkitSpeechRecognition;
}

/**
 * Turns speech into text. `onText` gets everything heard so far, again and again
 * while the patient speaks.
 */
export function useDictation(onText: (text: string) => void) {
  const [isListening, setIsListening] = useState(false);
  const [problem, setProblem] = useState<DictationProblem | null>(null);
  const active = useRef<Recognition | null>(null);
  const isSupported = findRecognition() !== undefined;

  // Leaving the page must turn the microphone off.
  useEffect(() => () => active.current?.abort(), []);

  const start = useCallback(() => {
    const RecognitionType = findRecognition();
    if (!RecognitionType || active.current) return;
    const recognition = new RecognitionType();
    recognition.lang = LANGUAGE;
    recognition.interimResults = true;
    recognition.onresult = ({ results }) => {
      onText(
        Array.from(results, (result) => result[0]?.transcript ?? "").join(""),
      );
    };
    recognition.onerror = ({ error }) => {
      if (error === "not-allowed" || error === "audio-capture") {
        setProblem("blocked");
      } else if (error !== "aborted" && error !== "no-speech") {
        setProblem("failed");
      }
    };
    recognition.onend = () => {
      active.current = null;
      setIsListening(false);
    };
    active.current = recognition;
    setProblem(null);
    setIsListening(true);
    recognition.start();
  }, [onText]);

  const stop = useCallback(() => active.current?.stop(), []);
  /** Stops at once and ignores anything still being recognised. */
  const cancel = useCallback(() => active.current?.abort(), []);

  return { isSupported, isListening, problem, start, stop, cancel };
}
