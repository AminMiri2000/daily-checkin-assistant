import type { Message } from "../api/checkIns";
import { useReadAloud } from "../hooks/useReadAloud";
import { Icon } from "./Icon";

interface Props {
  messages: Message[];
}

export function ReadAloudButton({ messages }: Props) {
  const { isSupported, isOn, toggle } = useReadAloud(messages);
  if (!isSupported) return null;
  return (
    <button className="tool" aria-pressed={isOn} onClick={toggle}>
      <Icon name={isOn ? "stop" : "speaker"} />
      {isOn ? "Stop reading" : "Read aloud"}
    </button>
  );
}
