import type { CheckIn, Reply, ReplyMode } from "../api/checkIns";
import type { Problem } from "../hooks/useCheckIn";
import { AnswerInput } from "./AnswerInput";
import { EmergencyPanel } from "./EmergencyPanel";
import { MessageList } from "./MessageList";
import { ReadAloudButton } from "./ReadAloudButton";
import { RecordCard } from "./RecordCard";
import { SummaryCard } from "./SummaryCard";

interface Props {
  checkIn: CheckIn;
  pending: Reply | null;
  problem: Problem | null;
  isBusy: boolean;
  onReply: (text: string, mode: ReplyMode, changeKey?: string) => void;
  onLeave: () => void;
}

export function Chat(props: Props) {
  const { checkIn, pending, problem, isBusy, onReply, onLeave } = props;
  const question = checkIn.current_question;
  const emergency = checkIn.messages.find(({ kind }) => kind === "emergency");
  const isSimple = problem === "ai-unavailable";

  return (
    <>
      {emergency && <EmergencyPanel text={emergency.text} />}
      <ReadAloudButton messages={checkIn.messages} />
      <MessageList
        messages={checkIn.messages}
        pending={pending}
        isBusy={isBusy}
      />

      {question && (
        <div className="answer-area">
          <AnswerInput
            question={question}
            isBusy={isBusy}
            isSimple={isSimple}
            onAnswer={onReply}
          />
        </div>
      )}

      {checkIn.status === "awaiting_confirmation" && (
        // A new key after every reply closes the "change" view.
        <SummaryCard
          key={checkIn.messages.length}
          checkIn={checkIn}
          isBusy={isBusy}
          isSimple={isSimple}
          onReply={onReply}
        />
      )}

      {(checkIn.status === "confirmed" ||
        checkIn.status === "stopped_emergency") && (
        <RecordCard checkIn={checkIn} onLeave={onLeave} />
      )}
    </>
  );
}
