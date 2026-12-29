import { useEffect, useRef } from "react";

import type { CheckIn, Reply, ReplyMode } from "../api/checkIns";
import type { Problem } from "../hooks/useCheckIn";
import { AnswerInput } from "./AnswerInput";
import { EmergencyPanel } from "./EmergencyPanel";
import { MessageList } from "./MessageList";
import { Progress } from "./Progress";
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
  const important = useScrollToImportant(checkIn, pending);
  const isSimple = problem === "ai-unavailable";

  return (
    <>
      {emergency && (
        <div ref={important}>
          <EmergencyPanel text={emergency.text} />
        </div>
      )}
      <Progress checkIn={checkIn} />
      <MessageList
        messages={checkIn.messages}
        pending={pending}
        isBusy={isBusy}
      />

      {question && (
        <div className="answer-area" ref={important}>
          <AnswerInput
            question={question}
            isBusy={isBusy}
            isSimple={isSimple}
            onAnswer={onReply}
          />
        </div>
      )}

      {checkIn.status === "awaiting_confirmation" && (
        <div className="below-question" ref={important}>
          <SummaryCard
            // A new key after every reply closes the "change" view.
            key={checkIn.messages.length}
            checkIn={checkIn}
            isBusy={isBusy}
            isSimple={isSimple}
            onReply={onReply}
          />
        </div>
      )}

      {(checkIn.status === "confirmed" ||
        checkIn.status === "stopped_emergency") && (
        // After an emergency, the 911 message matters more than the record.
        <div className="below-question" ref={emergency ? undefined : important}>
          <RecordCard checkIn={checkIn} onLeave={onLeave} />
        </div>
      )}
    </>
  );
}

/**
 * Keeps the part that matters now on the screen: the answer buttons, the summary, the
 * finished record or the 911 message. Attach the returned ref to that part.
 */
function useScrollToImportant(checkIn: CheckIn, pending: Reply | null) {
  const important = useRef<HTMLDivElement>(null);
  const isAsking = checkIn.status === "in_progress";
  useEffect(() => {
    important.current?.scrollIntoView({
      block: isAsking ? "nearest" : "start",
    });
  }, [checkIn.messages.length, pending, isAsking]);
  return important;
}
