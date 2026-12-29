import type { CSSProperties } from "react";

import type { Question } from "../api/checkIns";

interface Props {
  question: Question;
  isBusy: boolean;
  skipLabel: string;
  onAnswer: (text: string) => void;
}

/** Large buttons, for people who would rather tap than type. */
export function QuickAnswers({ question, isBusy, skipLabel, onAnswer }: Props) {
  return (
    <div
      className="quick-answers"
      role="group"
      aria-label={`Quick answers for ${question.label}`}
    >
      {question.choices.map(({ value, label }, index) => (
        <button
          key={value}
          className="level"
          // How full the button looks, from the lowest to the highest value.
          style={cssLevel(index / (question.choices.length - 1))}
          disabled={isBusy}
          onClick={() => onAnswer(String(value))}
        >
          {label}
        </button>
      ))}
      {question.kind === "text" && (
        <button disabled={isBusy} onClick={() => onAnswer("None")}>
          None
        </button>
      )}
      <button
        className="quiet"
        disabled={isBusy}
        onClick={() => onAnswer("Skip")}
      >
        {skipLabel}
      </button>
    </div>
  );
}

function cssLevel(level: number): CSSProperties {
  return { "--level": level } as CSSProperties;
}
