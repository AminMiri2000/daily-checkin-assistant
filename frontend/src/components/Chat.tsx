import type { CheckIn, Reply, ReplyMode } from "../api/checkIns";
import type { Problem } from "../hooks/useCheckIn";
import { AnswerTable } from "./AnswerTable";
import { EmergencyPanel } from "./EmergencyPanel";
import { MessageList } from "./MessageList";
import { QuickAnswers } from "./QuickAnswers";
import { RecordCard } from "./RecordCard";
import { ReplyForm } from "./ReplyForm";

interface Props {
  checkIn: CheckIn;
  pending: Reply | null;
  problem: Problem | null;
  isBusy: boolean;
  onReply: (text: string, mode: ReplyMode) => void;
  onLeave: () => void;
}

export function Chat(props: Props) {
  const { checkIn, pending, problem, isBusy, onReply, onLeave } = props;
  const question = checkIn.current_question;
  const emergency = checkIn.messages.find(({ kind }) => kind === "emergency");
  const sendDirect = (text: string) => onReply(text, "direct");
  // Without AI, a plain field takes the answer as it is.
  const isSimple = problem === "ai-unavailable";

  return (
    <>
      {emergency && <EmergencyPanel text={emergency.text} />}
      <MessageList
        messages={checkIn.messages}
        pending={pending}
        isBusy={isBusy}
      />

      {question && (
        <div className="answer-area">
          <QuickAnswers
            question={question}
            isBusy={isBusy}
            onAnswer={sendDirect}
          />
          <ReplyForm
            key={`${question.key}-${isSimple}`}
            label="Your answer"
            placeholder={
              isSimple ? "A short answer" : "Or say it in your words"
            }
            field={isSimple && question.kind !== "text" ? "number" : "text"}
            isBusy={isBusy}
            onSend={(text) => onReply(text, isSimple ? "direct" : "written")}
          />
        </div>
      )}

      {checkIn.status === "awaiting_confirmation" && (
        <div className="answer-area card">
          <AnswerTable title="Your summary" answers={checkIn.answers} />
          <button
            className="primary"
            disabled={isBusy}
            onClick={() => sendDirect("Yes")}
          >
            Yes, this is right
          </button>
          <ReplyForm
            label="What should change?"
            placeholder="Or tell me what to change"
            isBusy={isBusy}
            onSend={(text) => onReply(text, "written")}
          />
        </div>
      )}

      {(checkIn.status === "confirmed" ||
        checkIn.status === "stopped_emergency") && (
        <RecordCard checkIn={checkIn} onLeave={onLeave} />
      )}
    </>
  );
}
