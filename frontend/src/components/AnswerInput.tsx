import type { Question, ReplyMode } from "../api/checkIns";
import { QuickAnswers } from "./QuickAnswers";
import { ReplyForm } from "./ReplyForm";

interface Props {
  question: Question;
  isBusy: boolean;
  /** True when no AI can read sentences, so a plain field takes the answer as it is. */
  isSimple: boolean;
  /** True when changing an earlier answer at the summary. */
  isChange?: boolean;
  onAnswer: (text: string, mode: ReplyMode) => void;
}

/** Everything needed to answer one question: buttons to tap and a field to type in. */
export function AnswerInput(props: Props) {
  const { question, isBusy, isSimple, isChange = false, onAnswer } = props;
  return (
    <>
      <QuickAnswers
        question={question}
        isBusy={isBusy}
        skipLabel={isChange ? "Leave empty" : "Skip"}
        onAnswer={(text) => onAnswer(text, "direct")}
      />
      <ReplyForm
        key={`${question.key}-${isSimple}`}
        label={isChange ? `New answer for ${question.label}` : "Your answer"}
        placeholder={isSimple ? "A short answer" : "Or in your own words"}
        field={isSimple && question.kind !== "text" ? "number" : "text"}
        isBusy={isBusy}
        autoFocus
        onSend={(text) => onAnswer(text, isSimple ? "direct" : "written")}
      />
    </>
  );
}
