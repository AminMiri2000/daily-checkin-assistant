import { useCallback, useRef, useState, type FormEvent } from "react";

import { useDictation } from "../hooks/useDictation";
import { stopReading } from "../hooks/useReadAloud";

const MAX_LENGTH = 1000; // same limit as the backend

const DICTATION_PROBLEMS = {
  blocked:
    "The microphone is blocked. You can allow it in your browser, or type.",
  failed: "I couldn't hear that. Please try again, or type.",
};

interface Props {
  label: string;
  placeholder: string;
  isBusy: boolean;
  /** `number` shows a number field, for when no AI can read a sentence. */
  field?: "text" | "number";
  onSend: (text: string) => void;
}

export function ReplyForm({
  label,
  placeholder,
  isBusy,
  field = "text",
  onSend,
}: Props) {
  const [text, setText] = useState("");
  // Speech is added after anything already typed.
  const typedBefore = useRef("");
  const showSpeech = useCallback((speech: string) => {
    const words = [typedBefore.current, speech.trim()].filter(Boolean);
    setText(words.join(" ").slice(0, MAX_LENGTH));
  }, []);
  const dictation = useDictation(showSpeech);

  const toggleDictation = () => {
    if (dictation.isListening) {
      dictation.stop();
      return;
    }
    stopReading();
    typedBefore.current = text.trim();
    dictation.start();
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const reply = text.trim();
    if (!reply || isBusy) return;
    dictation.cancel();
    onSend(reply);
    setText("");
  };

  return (
    <form className="reply-form" onSubmit={submit}>
      <input
        aria-label={label}
        placeholder={dictation.isListening ? "Listening…" : placeholder}
        type={field}
        step="any"
        maxLength={MAX_LENGTH}
        autoComplete="off"
        autoFocus
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      {/* Speech gives words, which a number field cannot hold. */}
      {dictation.isSupported && field === "text" && (
        <button
          type="button"
          className={dictation.isListening ? "microphone on" : "microphone"}
          aria-pressed={dictation.isListening}
          disabled={isBusy}
          onClick={toggleDictation}
        >
          {dictation.isListening ? "Stop" : "Speak"}
        </button>
      )}
      <button className="primary" disabled={isBusy || !text.trim()}>
        Send
      </button>
      {dictation.problem && (
        <p className="dictation-problem" role="status">
          {DICTATION_PROBLEMS[dictation.problem]}
        </p>
      )}
    </form>
  );
}
