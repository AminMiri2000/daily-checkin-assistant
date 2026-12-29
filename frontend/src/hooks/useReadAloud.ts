import { useEffect, useRef, useState } from "react";

import type { Message } from "../api/checkIns";

const LANGUAGE = "en-CA";

/** Reads new chat messages aloud while it is switched on. */
export function useReadAloud(messages: Message[]) {
  const [isOn, setIsOn] = useState(false);
  const lastSpoken = useRef<string | null>(null);
  const isSupported = "speechSynthesis" in window;

  useEffect(() => {
    if (!isOn) return;
    const latest = latestFromChat(messages);
    const newest = latest.at(-1);
    if (!newest || newest.id === lastSpoken.current) return;
    lastSpoken.current = newest.id;
    speechSynthesis.cancel(); // the patient has moved on, so drop older messages
    const speech = new SpeechSynthesisUtterance(
      latest.map((message) => message.text).join(" "),
    );
    speech.lang = LANGUAGE;
    speechSynthesis.speak(speech);
  }, [isOn, messages]);

  useEffect(() => () => stopReading(), []);

  const toggle = () => {
    if (isOn) stopReading();
    lastSpoken.current = null; // switching it on reads the current question
    setIsOn(!isOn);
  };

  return { isSupported, isOn, toggle };
}

/** Also used when the patient starts speaking, so the microphone does not hear the chat. */
export function stopReading(): void {
  if ("speechSynthesis" in window) speechSynthesis.cancel();
}

/** The messages the chat sent since the patient's last reply. */
function latestFromChat(messages: Message[]): Message[] {
  const lastReply = messages.findLastIndex(
    ({ author }) => author === "patient",
  );
  return messages.slice(lastReply + 1);
}
