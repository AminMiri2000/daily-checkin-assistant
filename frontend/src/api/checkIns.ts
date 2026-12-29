/** Talks to the backend. The types mirror `backend/app/api/schemas.py`. */

export type Status =
  "in_progress" | "awaiting_confirmation" | "confirmed" | "stopped_emergency";

export interface Message {
  id: string;
  author: "patient" | "assistant";
  kind: string;
  text: string;
}

export interface Question {
  key: string;
  kind: "scale" | "hours" | "text";
  label: string;
  choices: { value: number; label: string }[];
}

export type RecordValue = string | number | null;

export interface Answer {
  question: Question;
  value: RecordValue;
  value_label: string | null;
  quote: string | null;
  /** From the last confirmed check-in, for comparison. */
  previous: RecordValue;
  previous_label: string | null;
}

export interface CheckIn {
  id: string;
  status: Status;
  messages: Message[];
  current_question: Question | null;
  answers: Answer[];
  care_team_questions: string[];
  record: Record<string, RecordValue>;
}

/** `written` text is read by the AI. `direct` answers come from buttons. */
export type ReplyMode = "written" | "direct";

export interface Reply {
  id: string;
  text: string;
  mode: ReplyMode;
  /** Names the answer to change, when the patient changes one at the summary. */
  change_key?: string;
}

export class ApiError extends Error {
  constructor(readonly status: number) {
    super(`The server answered with status ${status}`);
  }
}

export function startCheckIn(patientId: string): Promise<CheckIn> {
  return request("", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ patient_id: patientId }),
  });
}

export function getCheckIn(id: string): Promise<CheckIn> {
  return request(`/${id}`);
}

export function sendReply(checkInId: string, reply: Reply): Promise<CheckIn> {
  return request(`/${checkInId}/replies`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(reply),
  });
}

async function request(path: string, options?: RequestInit): Promise<CheckIn> {
  const response = await fetch(`/api/check-ins${path}`, options);
  if (!response.ok) throw new ApiError(response.status);
  return (await response.json()) as CheckIn;
}
