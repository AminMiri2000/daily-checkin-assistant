import { useState } from "react";

import type { CheckIn, ReplyMode } from "../api/checkIns";
import { AnswerInput } from "./AnswerInput";
import { AnswerTable } from "./AnswerTable";
import { CareTeamQuestions } from "./CareTeamQuestions";
import { ReplyForm } from "./ReplyForm";

interface Props {
  checkIn: CheckIn;
  isBusy: boolean;
  isSimple: boolean;
  onReply: (text: string, mode: ReplyMode, changeKey?: string) => void;
}

/** The patient checks the answers, changes any of them, and confirms. */
export function SummaryCard({ checkIn, isBusy, isSimple, onReply }: Props) {
  const [changing, setChanging] = useState<string | null>(null);
  const question = checkIn.answers.find(
    (answer) => answer.question.key === changing,
  )?.question;

  if (question) {
    return (
      <div className="answer-area card">
        <h2>Change {question.label.toLowerCase()}</h2>
        <AnswerInput
          question={question}
          isBusy={isBusy}
          isSimple={isSimple}
          isChange
          onAnswer={(text, mode) => onReply(text, mode, question.key)}
        />
        <button onClick={() => setChanging(null)}>Back to the summary</button>
      </div>
    );
  }

  return (
    <div className="answer-area card">
      <AnswerTable
        title="Your summary"
        answers={checkIn.answers}
        onChange={setChanging}
      />
      <CareTeamQuestions
        title="You also asked"
        questions={checkIn.care_team_questions}
      />
      <button
        className="primary"
        disabled={isBusy}
        onClick={() => onReply("Yes", "direct")}
      >
        Yes, this is right
      </button>
      {!isSimple && (
        <ReplyForm
          label="What should change?"
          placeholder="Or type a change"
          isBusy={isBusy}
          onSend={(text) => onReply(text, "written")}
        />
      )}
    </div>
  );
}
