import type { Message } from "../api/checkIns";
import { useReadAloud } from "../hooks/useReadAloud";

interface Props {
  messages: Message[];
}

export function ReadAloudButton({ messages }: Props) {
  const { isSupported, isOn, toggle } = useReadAloud(messages);
  if (!isSupported) return null;
  return (
    <button className="read-aloud" aria-pressed={isOn} onClick={toggle}>
      {isOn ? "Stop reading aloud" : "Read aloud"}
    </button>
  );
}
