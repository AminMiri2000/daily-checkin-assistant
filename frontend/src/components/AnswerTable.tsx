import type { Answer, RecordValue } from "../api/checkIns";

interface Props {
  title: string;
  answers: Answer[];
  /** If given, every line gets a "Change" button. */
  onChange?: (questionKey: string) => void;
}

/** Each value next to the patient's own words, so a wrong reading is easy to spot. */
export function AnswerTable({ title, answers, onChange }: Props) {
  return (
    <table className="answers">
      <caption>{title}</caption>
      <tbody>
        {answers.map((answer) => (
          <tr key={answer.question.key}>
            <th scope="row">{answer.question.label}</th>
            <td>
              <span className="value">
                {describeValue(answer.value, answer.value_label)}
              </span>
              {answer.quote && (
                <span className="quote">
                  You said <q className="own-words">{answer.quote}</q>
                </span>
              )}
              {answer.previous !== null && (
                <span className="last-time">
                  Last time:{" "}
                  {describeValue(answer.previous, answer.previous_label)}
                </span>
              )}
            </td>
            {onChange && (
              <td className="change">
                <button
                  aria-label={`Change ${answer.question.label}`}
                  onClick={() => onChange(answer.question.key)}
                >
                  Change
                </button>
              </td>
            )}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function describeValue(value: RecordValue, label: string | null): string {
  if (value === null) return "Empty";
  return label ? `${value} (${label.toLowerCase()})` : String(value);
}
