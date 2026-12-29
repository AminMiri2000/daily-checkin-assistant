import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { CheckIn, Question } from "./api/checkIns";
import { App } from "./App";

const MOOD: Question = {
  key: "mood",
  kind: "scale",
  label: "Mood",
  choices: [
    { value: 1, label: "Very low" },
    { value: 2, label: "Low" },
  ],
};
const PAIN: Question = {
  key: "pain",
  kind: "scale",
  label: "Pain",
  choices: [{ value: 5, label: "5" }],
};

const ASKING: CheckIn = {
  id: "check-in-1",
  status: "in_progress",
  messages: [
    {
      id: "m1",
      author: "assistant",
      kind: "ask",
      text: "How is your mood today?",
    },
  ],
  current_question: MOOD,
  answers: [],
  care_team_questions: [],
  record: {},
};

const SUMMARY: CheckIn = {
  ...ASKING,
  status: "awaiting_confirmation",
  current_question: null,
  answers: [
    {
      question: MOOD,
      value: 2,
      value_label: "Low",
      quote: "A bit low",
      previous: 1,
      previous_label: "Very low",
    },
    {
      question: PAIN,
      value: null,
      value_label: null,
      quote: null,
      previous: null,
      previous_label: null,
    },
  ],
};

const WITH_QUESTION: CheckIn = {
  ...SUMMARY,
  care_team_questions: ["Is it from the new cream?"],
};

const STOPPED: CheckIn = {
  ...ASKING,
  status: "stopped_emergency",
  current_question: null,
  messages: [
    { id: "m2", author: "assistant", kind: "emergency", text: "Fixed text" },
  ],
};

// The speech check is its own request, and has its own tests in voice.test.tsx.
vi.mock("./api/speech", () => ({
  isSpeechAvailable: () => Promise.resolve(false),
  transcribe: vi.fn(),
}));

const fetchMock = vi.fn<typeof fetch>();

function answerWith(body: CheckIn, status = 200) {
  fetchMock.mockResolvedValueOnce(
    new Response(JSON.stringify(body), { status }),
  );
}

function sentReply(call: number) {
  return JSON.parse(String(fetchMock.mock.calls[call]?.[1]?.body)) as {
    id: string;
    text: string;
    mode: string;
  };
}

async function startChat(first: CheckIn = ASKING) {
  answerWith(first, 201);
  render(<App />);
  fireEvent.click(screen.getByRole("button", { name: "Start my check-in" }));
  await screen.findByRole("log");
}

function write(text: string) {
  const field = screen.getByLabelText("Your answer");
  fireEvent.change(field, { target: { value: text } });
  fireEvent.click(screen.getByRole("button", { name: "Send" }));
}

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
  Element.prototype.scrollIntoView = vi.fn(); // jsdom does not have it
});

afterEach(() => {
  cleanup();
  fetchMock.mockReset();
  sessionStorage.clear();
  localStorage.clear();
});

test("shows the notice required by the brief, word for word", () => {
  render(<App />);
  expect(screen.getByRole("note")).toHaveTextContent(
    "Hackathon prototype. Not a medical device. It gives no medical advice and uses made-up data only.",
  );
});

test("sends written text to the AI and tapped answers directly", async () => {
  await startChat();
  answerWith(ASKING);
  write("  Not great  ");
  await screen.findByRole("button", { name: "Low" });
  await vi.waitFor(() =>
    expect(screen.getByRole("button", { name: "Low" })).toBeEnabled(),
  );
  answerWith(ASKING);
  fireEvent.click(screen.getByRole("button", { name: "Low" }));

  expect(sentReply(1)).toMatchObject({ text: "Not great", mode: "written" });
  expect(sentReply(2)).toMatchObject({ text: "2", mode: "direct" });
});

test("does not take new words while a reply is being sent", async () => {
  await startChat();
  fetchMock.mockReturnValueOnce(new Promise(() => undefined)); // never answers
  write("Good");
  expect(screen.getByLabelText("Your answer")).toHaveAttribute("readonly");
});

test("keeps an unsent reply and sends the same one again", async () => {
  await startChat();
  fetchMock.mockRejectedValueOnce(new TypeError("offline"));
  write("Good");
  const retry = await screen.findByRole("button", { name: "Try again" });
  expect(screen.getByText("Good")).toBeVisible();

  answerWith(SUMMARY);
  fireEvent.click(retry);
  await screen.findByText("Your summary");
  expect(sentReply(2).id).toBe(sentReply(1).id);
});

test("offers simple fields when no AI can read the text", async () => {
  await startChat();
  answerWith(ASKING, 503);
  write("Good");
  await screen.findByText(/can't read sentences right now/);
  expect(screen.getByLabelText("Your answer")).toHaveAttribute(
    "type",
    "number",
  );

  answerWith(ASKING);
  write("2");
  expect(sentReply(2)).toMatchObject({ text: "2", mode: "direct" });
});

test("shows what was saved when another reply came first", async () => {
  await startChat();
  answerWith(ASKING, 409);
  answerWith(SUMMARY);
  write("Good");
  await screen.findByText("Your summary");
});

test("shows each value next to the patient's words", async () => {
  await startChat(SUMMARY);
  expect(screen.getByRole("row", { name: /Mood/ })).toHaveTextContent(
    "2 (low)You said A bit lowLast time: 1 (very low)",
  );
  expect(screen.getByRole("row", { name: /Pain/ })).toHaveTextContent("Empty");
});

test("changes one answer by tapping", async () => {
  await startChat(SUMMARY);
  fireEvent.click(screen.getByRole("button", { name: "Change Pain" }));
  answerWith({
    ...SUMMARY,
    messages: [...SUMMARY.messages, ...STOPPED.messages],
  });
  fireEvent.click(screen.getByRole("button", { name: "5" }));

  await screen.findByText("Your summary");
  expect(sentReply(1)).toMatchObject({
    text: "5",
    mode: "direct",
    change_key: "pain",
  });
});

test("goes back to the summary without changing anything", async () => {
  await startChat(SUMMARY);
  fireEvent.click(screen.getByRole("button", { name: "Change Pain" }));
  fireEvent.click(screen.getByRole("button", { name: "Back to the summary" }));
  expect(screen.getByText("Your summary")).toBeVisible();
  expect(fetchMock).toHaveBeenCalledTimes(1);
});

test("shows medical questions in the summary and beside the record", async () => {
  await startChat(WITH_QUESTION);
  expect(
    screen.getByRole("region", { name: "You also asked" }),
  ).toHaveTextContent("Is it from the new cream?");

  answerWith({ ...WITH_QUESTION, status: "confirmed" });
  fireEvent.click(screen.getByRole("button", { name: "Yes, this is right" }));
  await screen.findByRole("heading", { name: "Finished record" });
  expect(
    screen.getByRole("region", { name: "You also asked" }),
  ).toHaveTextContent("Is it from the new cream?");
});

test("an emergency replaces the answer field with the 911 message", async () => {
  await startChat(STOPPED);
  expect(screen.getByRole("alert")).toHaveTextContent("Fixed text");
  expect(screen.getByRole("link", { name: "Call 911" })).toHaveAttribute(
    "href",
    "tel:911",
  );
  expect(screen.queryByLabelText("Your answer")).not.toBeInTheDocument();
});

test("follows the device's colours until the patient chooses", () => {
  render(<App />);
  expect(document.documentElement.dataset.theme).toBe("light");
  fireEvent.click(screen.getByRole("button", { name: "Switch to dark mode" }));
  expect(document.documentElement.dataset.theme).toBe("dark");

  cleanup();
  render(<App />);
  expect(document.documentElement.dataset.theme).toBe("dark");
});

test("continues the same check-in after a refresh", async () => {
  await startChat();
  cleanup();
  answerWith(ASKING);
  render(<App />);
  await screen.findByRole("log");
  expect(fetchMock.mock.calls[1]?.[0]).toBe("/api/check-ins/check-in-1");
});

function sentPatientId(call: number): string {
  const body = String(fetchMock.mock.calls[call]?.[1]?.body);
  return (JSON.parse(body) as { patient_id: string }).patient_id;
}

test("keeps the same patient ID, unless someone else starts", async () => {
  await startChat();
  cleanup();
  sessionStorage.clear();
  await startChat();
  expect(sentPatientId(1)).toBe(sentPatientId(0));

  cleanup();
  sessionStorage.clear();
  answerWith(ASKING, 201);
  render(<App />);
  fireEvent.click(screen.getByRole("button", { name: "I'm someone else" }));
  await screen.findByRole("log");
  expect(sentPatientId(2)).not.toBe(sentPatientId(0));
});

test("starts fresh if the saved check-in is gone", async () => {
  sessionStorage.setItem("check-in-id", "old");
  answerWith(ASKING, 404);
  render(<App />);
  await vi.waitFor(() =>
    expect(sessionStorage.getItem("check-in-id")).toBeNull(),
  );
  expect(
    screen.getByRole("button", { name: "Start my check-in" }),
  ).toBeVisible();
});
