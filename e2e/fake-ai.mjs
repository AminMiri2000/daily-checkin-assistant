/**
 * A stand-in for the AI, so browser tests are free and always give the same result.
 * It speaks the OpenAI-style API and knows only the replies below.
 */
import { createServer } from "node:http";

const finding = (question_key, quote, number = null, more = {}) => ({
  question_key,
  quote,
  outcome: "answered",
  number,
  asleep_at: null,
  awake_at: null,
  minutes_awake: null,
  ...more,
});

const reading = (findings, flags = {}) => ({
  findings,
  possible_emergency: false,
  medical_questions: [],
  summary_response: "unclear",
  ...flags,
});

const READINGS = {
  "Low.": reading([finding("mood", "Low", 2)]),
  "12.": reading([finding("pain", "12", 12)]),
  "Okay, 9.": reading([finding("pain", "9", 9)]),
  "From 11 to 6:30.": reading([
    finding("sleep_hours", "11 to 6:30", null, {
      asleep_at: "23:00",
      awake_at: "06:30",
    }),
  ]),
  "A rash on my arm. Is it from the new cream?": reading(
    [finding("symptoms", "A rash on my arm")],
    { medical_questions: ["Is it from the new cream?"] },
  ),
  "No, my pain is 5.": reading([finding("pain", "my pain is 5", 5)], {
    summary_response: "corrects",
  }),
  "Better, but still itchy": reading([finding("symptoms", "still itchy")]),
  "My chest feels tight": reading([], { possible_emergency: true }),
};

/** Every recording "says" this. */
const SPOKEN_TEXT = "Low.";

createServer((request, response) => {
  if (request.url.endsWith("/audio/transcriptions")) {
    request.resume().on("end", () => {
      response.writeHead(200, { "Content-Type": "application/json" });
      response.end(JSON.stringify({ text: SPOKEN_TEXT }));
    });
    return;
  }
  let body = "";
  request.on("data", (chunk) => (body += chunk));
  request.on("end", () => {
    const { messages } = JSON.parse(body || '{"messages":[]}');
    const { reply } = JSON.parse(messages.at(-1)?.content ?? "{}");
    const known = READINGS[reply];
    response.writeHead(known ? 200 : 503, { "Content-Type": "application/json" });
    const message = { role: "assistant", content: JSON.stringify(known) };
    response.end(
      JSON.stringify({
        id: "fake",
        object: "chat.completion",
        created: 0,
        model: "fake",
        choices: [{ index: 0, finish_reason: "stop", message }],
      }),
    );
  });
}).listen(9000, () => console.log("Fake AI is listening on port 9000"));
