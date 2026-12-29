import { useEffect, useRef } from "react";

import type { Message, Reply } from "../api/checkIns";

interface Props {
  messages: Message[];
  pending: Reply | null;
  isBusy: boolean;
}

export function MessageList({ messages, pending, isBusy }: Props) {
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [messages.length, pending]);

  return (
    <div className="messages" role="log" aria-label="Conversation">
      {messages
        // The 911 message has its own large panel.
        .filter((message) => message.kind !== "emergency")
        .map((message) => (
          <p key={message.id} className={`message ${message.author}`}>
            <span className="visually-hidden">
              {message.author === "patient" ? "You: " : "Check-in: "}
            </span>
            {message.text}
          </p>
        ))}
      {pending && <p className="message patient waiting">{pending.text}</p>}
      {isBusy && pending && (
        <p className="message assistant typing">Reading your answer…</p>
      )}
      <div ref={end} />
    </div>
  );
}
