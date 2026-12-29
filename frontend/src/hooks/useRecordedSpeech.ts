import { useCallback, useEffect, useRef, useState } from "react";

import { isSpeechAvailable, transcribe } from "../api/speech";
import { watchForSilence } from "./silence";
import type { Speech, SpeechProblem } from "./speech";

const MAX_SECONDS = 30;

/**
 * Records the patient and lets the backend turn it into text. It is more accurate
 * than the browser's own recognition, and pauses do not cut the patient off.
 */
export function useRecordedSpeech(onText: (text: string) => void): Speech {
  const [isAvailable, setIsAvailable] = useState(false);
  const [state, setState] = useState<Speech["state"]>("idle");
  const [problem, setProblem] = useState<SpeechProblem | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  // Goes up with every start and cancel, so late results of an old recording are ignored.
  const session = useRef(0);

  useEffect(() => {
    void isSpeechAvailable().then(setIsAvailable);
  }, []);

  const cancel = useCallback(() => {
    session.current += 1;
    if (recorder.current?.state === "recording") recorder.current.stop();
    recorder.current = null;
    setState("idle");
  }, []);

  // Leaving the question must turn the microphone off.
  useEffect(() => cancel, [cancel]);

  const start = useCallback(async () => {
    const current = ++session.current;
    const isCurrent = () => session.current === current;
    const finish = (found: SpeechProblem | null) => {
      if (!isCurrent()) return;
      setProblem(found);
      setState("idle");
    };

    setProblem(null);
    setState("listening");
    let microphone: MediaStream;
    try {
      microphone = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      finish("blocked");
      return;
    }
    const turnOff = () =>
      microphone.getTracks().forEach((track) => track.stop());
    if (!isCurrent()) {
      turnOff();
      return;
    }

    const recording = new MediaRecorder(microphone);
    const parts: Blob[] = [];
    const finishRecording = () => {
      if (recording.state === "recording") recording.stop();
    };
    const limit = setTimeout(finishRecording, MAX_SECONDS * 1000);
    const stopWatching = watchForSilence(microphone, finishRecording);
    recording.ondataavailable = ({ data }) => parts.push(data);
    recording.onstop = async () => {
      clearTimeout(limit);
      stopWatching();
      turnOff();
      if (!isCurrent()) return;
      setState("working");
      try {
        const text = await transcribe(
          new Blob(parts, { type: recording.mimeType }),
        );
        if (!isCurrent()) return;
        if (text) onText(text);
        finish(text ? null : "failed");
      } catch {
        // Use the browser's own recognition from now on, if it has one.
        if (isCurrent()) setIsAvailable(false);
        finish("failed");
      }
    };
    recorder.current = recording;
    recording.start();
  }, [onText]);

  const stop = useCallback(() => {
    if (recorder.current?.state === "recording") recorder.current.stop();
    else cancel(); // stopped before the microphone was ready
  }, [cancel]);

  return {
    isSupported: isAvailable && "MediaRecorder" in window,
    state,
    problem,
    start: () => void start(),
    stop,
    cancel,
  };
}
