import { useCallback, useState, type FormEvent } from "react";

import { useDictation } from "../hooks/useDictation";
import { stopReading } from "../hooks/useReadAloud";
import { Icon } from "./Icon";

const MAX_LENGTH = 1000; // same limit as the backend

const SPEECH_PROBLEMS = {
  blocked:
    "The microphone is blocked. You can allow it in your browser, or type.",
  failed: "I couldn't hear that. Please try again, or type.",
};

const SPEECH_HINTS = {
  idle: undefined,
  listening: "Listening…",
  working: "Writing it down…",
};

interface Props {
  label: string;
  placeholder: string;
  isBusy: boolean;
  /** `number` shows a number field, for when no AI can read a sentence. */
  field?: "text" | "number";
  /** Puts the cursor in the field. On phones, this also opens the keyboard. */
  autoFocus?: boolean;
  onSend: (text: string) => void;
}

export function ReplyForm({
  label,
  placeholder,
  isBusy,
  field = "text",
  autoFocus = false,
  onSend,
}: Props) {
  const [text, setText] = useState("");
  const showSpeech = useCallback(
    (speech: string) => setText(speech.trim().slice(0, MAX_LENGTH)),
    [],
  );
  const { state, problem, isSupported, start, stop, cancel } =
    useDictation(showSpeech);
  const isListening = state === "listening";

  const toggleSpeech = () => {
    if (isListening) {
      stop();
      return;
    }
    stopReading();
    setText(""); // a new recording replaces the old text
    start();
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const reply = text.trim();
    if (!reply || isBusy) return;
    cancel();
    onSend(reply);
    setText("");
  };

  return (
    <form className="reply-form" onSubmit={submit}>
      <input
        aria-label={label}
        placeholder={SPEECH_HINTS[state] ?? placeholder}
        type={field}
        step="any"
        maxLength={MAX_LENGTH}
        autoComplete="off"
        autoFocus={autoFocus}
        // Words typed while a reply is on its way would vanish with the next question.
        readOnly={isBusy}
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      {/* Speech gives words, which a number field cannot hold. */}
      {isSupported && field === "text" && (
        <button
          type="button"
          className={isListening ? "microphone on" : "microphone"}
          aria-pressed={isListening}
          disabled={isBusy || state === "working"}
          onClick={toggleSpeech}
        >
          <Icon name={isListening ? "stop" : "microphone"} />
          {isListening ? "Stop" : "Speak"}
        </button>
      )}
      <button className="primary" disabled={isBusy || !text.trim()}>
        Send
      </button>
      {problem && (
        <p className="dictation-problem" role="status">
          {SPEECH_PROBLEMS[problem]}
        </p>
      )}
    </form>
  );
}
