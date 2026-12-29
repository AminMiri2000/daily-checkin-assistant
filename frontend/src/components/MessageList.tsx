import type { Message, Reply } from "../api/checkIns";

interface Props {
  messages: Message[];
  pending: Reply | null;
  isBusy: boolean;
}

export function MessageList({ messages, pending, isBusy }: Props) {
  // The newest question is shown large. Everything before it steps back.
  const newest = pending ? undefined : messages.at(-1);

  return (
    <div className="messages" role="log" aria-label="Conversation">
      {messages
        // The 911 message has its own large panel.
        .filter((message) => message.kind !== "emergency")
        .map((message) => (
          <p
            key={message.id}
            className={`message ${message.author}`}
            data-newest={message === newest || undefined}
          >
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
    </div>
  );
}
