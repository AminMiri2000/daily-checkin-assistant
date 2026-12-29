import type { Answer } from "../api/checkIns";

interface Props {
  title: string;
  answers: Answer[];
}

/** Each value next to the patient's own words, so a wrong reading is easy to spot. */
export function AnswerTable({ title, answers }: Props) {
  return (
    <table className="answers">
      <caption>{title}</caption>
      <thead>
        <tr>
          <th scope="col">Topic</th>
          <th scope="col">Noted</th>
          <th scope="col">You said</th>
        </tr>
      </thead>
      <tbody>
        {answers.map((answer) => (
          <tr key={answer.key}>
            <th scope="row">{answer.label}</th>
            <td>{describeValue(answer)}</td>
            <td className="quote">
              {answer.quote ? `“${answer.quote}”` : "–"}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function describeValue({ value, value_label }: Answer): string {
  if (value === null) return "Empty";
  return value_label
    ? `${value} (${value_label.toLowerCase()})`
    : String(value);
}
