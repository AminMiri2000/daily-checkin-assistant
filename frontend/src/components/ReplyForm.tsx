import { useState, type FormEvent } from "react";

const MAX_LENGTH = 1000; // same limit as the backend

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

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const reply = text.trim();
    if (!reply || isBusy) return;
    onSend(reply);
    setText("");
  };

  return (
    <form className="reply-form" onSubmit={submit}>
      <input
        aria-label={label}
        placeholder={placeholder}
        type={field}
        step="any"
        maxLength={MAX_LENGTH}
        autoComplete="off"
        autoFocus
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      <button className="primary" disabled={isBusy || !text.trim()}>
        Send
      </button>
    </form>
  );
}
