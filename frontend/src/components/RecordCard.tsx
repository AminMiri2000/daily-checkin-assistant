import type { CheckIn } from "../api/checkIns";
import { AnswerTable } from "./AnswerTable";
import { CareTeamQuestions } from "./CareTeamQuestions";

interface Props {
  checkIn: CheckIn;
  onLeave: () => void;
}

/** What the care team would receive. Sending it is outside this prototype. */
export function RecordCard({ checkIn, onLeave }: Props) {
  const isConfirmed = checkIn.status === "confirmed";
  return (
    <section className="card">
      <h2>{isConfirmed ? "Finished record" : "Record, not confirmed"}</h2>
      <AnswerTable title="Checked answers" answers={checkIn.answers} />
      <CareTeamQuestions
        title="You also asked"
        questions={checkIn.care_team_questions}
      />
      <details open={isConfirmed}>
        <summary>Record for the care team</summary>
        <pre>{JSON.stringify(checkIn.record, null, 2)}</pre>
      </details>
      <button onClick={onLeave}>Start a new check-in</button>
    </section>
  );
}
