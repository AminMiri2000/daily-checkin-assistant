import type { Message } from "../api/checkIns";
import { useTheme } from "../hooks/useTheme";
import { Icon } from "./Icon";
import { ReadAloudButton } from "./ReadAloudButton";

interface Props {
  /** The open conversation, or none on the start page. */
  messages: Message[] | null;
}

export function Header({ messages }: Props) {
  const { theme, toggle } = useTheme();
  const other = theme === "dark" ? "Light" : "Dark";
  return (
    <header className="header">
      <span className="title">Daily check-in</span>
      {messages && <ReadAloudButton messages={messages} />}
      <button
        className="tool"
        aria-label={`Switch to ${other.toLowerCase()} mode`}
        onClick={toggle}
      >
        <Icon name={theme === "dark" ? "sun" : "moon"} />
        {other}
      </button>
    </header>
  );
}
