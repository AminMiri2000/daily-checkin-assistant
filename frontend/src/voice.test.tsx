import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Message } from "./api/checkIns";
import { isSpeechAvailable, transcribe } from "./api/speech";
import { ReadAloudButton } from "./components/ReadAloudButton";
import { ReplyForm } from "./components/ReplyForm";

vi.mock("./api/speech", () => ({
  isSpeechAvailable: vi.fn(),
  transcribe: vi.fn(),
}));

/** Stands in for the browser's speech recognition. */
class FakeRecognition {
  static current: FakeRecognition | null = null;
  onresult: ((event: unknown) => void) | null = null;
  onerror: ((event: { error: string }) => void) | null = null;
  onend: (() => void) | null = null;

  start() {
    FakeRecognition.current = this;
  }
  stop() {
    this.onend?.();
  }
  abort() {
    this.onend?.();
  }
  hear(...parts: string[]) {
    const results = parts.map((transcript) => [{ transcript }]);
    act(() => this.onresult?.({ results }));
  }
  fail(error: string) {
    act(() => {
      this.onerror?.({ error });
      this.onend?.();
    });
  }
}

const speechSynthesis = { speak: vi.fn(), cancel: vi.fn() };

function lastSpoken(): string {
  return (speechSynthesis.speak.mock.lastCall?.[0] as { text: string }).text;
}

function message(id: string, author: Message["author"], text: string): Message {
  return { id, author, kind: "ask", text };
}

/** Stands in for the browser's recorder. */
class FakeRecorder {
  state = "inactive";
  mimeType = "audio/webm";
  ondataavailable: ((event: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;

  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["sound"]) });
    this.onstop?.();
  }
}

const turnOffMicrophone = vi.fn();
const getUserMedia = vi.fn();

beforeEach(() => {
  vi.mocked(isSpeechAvailable).mockResolvedValue(false);
  getUserMedia.mockResolvedValue({
    getTracks: () => [{ stop: turnOffMicrophone }],
  });
  vi.stubGlobal("MediaRecorder", FakeRecorder);
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: { getUserMedia },
  });
  vi.stubGlobal("webkitSpeechRecognition", FakeRecognition);
  vi.stubGlobal("speechSynthesis", speechSynthesis);
  vi.stubGlobal(
    "SpeechSynthesisUtterance",
    class {
      constructor(readonly text: string) {}
    },
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

function renderForm(field?: "number") {
  const onSend = vi.fn();
  render(
    <ReplyForm
      label="Your answer"
      placeholder=""
      isBusy={false}
      field={field}
      onSend={onSend}
    />,
  );
  return onSend;
}

test("speech replaces the old text, and nothing is sent until the patient does it", () => {
  const onSend = renderForm();
  const field = screen.getByLabelText("Your answer");
  fireEvent.change(field, { target: { value: "Old text" } });
  fireEvent.click(screen.getByRole("button", { name: "Speak" }));
  expect(field).toHaveValue("");
  FakeRecognition.current!.hear("my knee");
  FakeRecognition.current!.hear("my knee", " is sore");

  expect(field).toHaveValue("my knee is sore");
  expect(onSend).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: "Send" }));
  expect(onSend).toHaveBeenCalledWith("my knee is sore");
  expect(screen.getByRole("button", { name: "Speak" })).toBeVisible();
});

test("explains a blocked microphone", () => {
  renderForm();
  fireEvent.click(screen.getByRole("button", { name: "Speak" }));
  FakeRecognition.current!.fail("not-allowed");
  expect(screen.getByRole("status")).toHaveTextContent("microphone is blocked");
});

test("silence is not an error", () => {
  renderForm();
  fireEvent.click(screen.getByRole("button", { name: "Speak" }));
  FakeRecognition.current!.fail("no-speech");
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Speak" })).toBeVisible();
});

test("hides the button where speech cannot work", () => {
  renderForm("number");
  expect(screen.queryByRole("button", { name: "Speak" })).toBeNull();
  cleanup();
  vi.stubGlobal("webkitSpeechRecognition", undefined);
  renderForm();
  expect(screen.queryByRole("button", { name: "Speak" })).toBeNull();
});

async function pressSpeak() {
  // The page prefers recording once it knows that the backend can handle it.
  await act(() => Promise.resolve());
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Speak" }));
  });
}

async function pressStop() {
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Stop" }));
  });
}

test("records and shows the text from the backend", async () => {
  vi.mocked(isSpeechAvailable).mockResolvedValue(true);
  vi.mocked(transcribe).mockResolvedValue("My knee is sore.");
  renderForm();
  await pressSpeak();
  expect(turnOffMicrophone).not.toHaveBeenCalled();
  await pressStop();

  expect(screen.getByLabelText("Your answer")).toHaveValue("My knee is sore.");
  expect(turnOffMicrophone).toHaveBeenCalled();
  expect(vi.mocked(transcribe).mock.lastCall?.[0].type).toBe("audio/webm");
});

test("uses the browser's recognition after the backend fails", async () => {
  vi.mocked(isSpeechAvailable).mockResolvedValue(true);
  vi.mocked(transcribe).mockRejectedValue(new Error("down"));
  renderForm();
  await pressSpeak();
  await pressStop();
  expect(screen.getByRole("status")).toHaveTextContent("couldn't hear that");

  fireEvent.click(screen.getByRole("button", { name: "Speak" }));
  FakeRecognition.current!.hear("my knee");
  expect(screen.getByLabelText("Your answer")).toHaveValue("my knee");
});

test("explains a blocked microphone when recording", async () => {
  vi.mocked(isSpeechAvailable).mockResolvedValue(true);
  getUserMedia.mockRejectedValue(new Error("denied"));
  renderForm();
  await pressSpeak();
  expect(screen.getByRole("status")).toHaveTextContent("microphone is blocked");
});

test("ignores a recording if the patient sends typed text first", async () => {
  vi.mocked(isSpeechAvailable).mockResolvedValue(true);
  const onSend = renderForm();
  await pressSpeak();
  fireEvent.change(screen.getByLabelText("Your answer"), {
    target: { value: "Typed" },
  });
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
  });
  expect(onSend).toHaveBeenCalledWith("Typed");
  expect(turnOffMicrophone).toHaveBeenCalled();
  expect(transcribe).not.toHaveBeenCalled();
});

test("reads only new messages from the chat, once", () => {
  const first = [
    message("1", "assistant", "Hi!"),
    message("2", "assistant", "Mood?"),
  ];
  const { rerender } = render(<ReadAloudButton messages={first} />);
  expect(speechSynthesis.speak).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: "Read aloud" }));
  expect(lastSpoken()).toBe("Hi! Mood?");

  const next = [
    ...first,
    message("3", "patient", "Good"),
    message("4", "assistant", "Pain?"),
  ];
  rerender(<ReadAloudButton messages={next} />);
  rerender(<ReadAloudButton messages={next} />);
  expect(lastSpoken()).toBe("Pain?");
  expect(speechSynthesis.speak).toHaveBeenCalledTimes(2);
});

test("stops reading when switched off or when the patient speaks", () => {
  render(<ReadAloudButton messages={[message("1", "assistant", "Hi!")]} />);
  fireEvent.click(screen.getByRole("button", { name: "Read aloud" }));
  speechSynthesis.cancel.mockClear();
  fireEvent.click(screen.getByRole("button", { name: "Stop reading aloud" }));
  expect(speechSynthesis.cancel).toHaveBeenCalledTimes(1);

  renderForm();
  fireEvent.click(screen.getByRole("button", { name: "Speak" }));
  expect(speechSynthesis.cancel).toHaveBeenCalledTimes(2);
});
