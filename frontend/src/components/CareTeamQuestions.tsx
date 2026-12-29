interface Props {
  title: string;
  questions: string[];
}

/** Medical questions the chat did not answer, in the patient's own words. */
export function CareTeamQuestions({ title, questions }: Props) {
  if (questions.length === 0) return null;
  return (
    <section className="care-team-questions" aria-label={title}>
      <h3>{title}</h3>
      <ul>
        {questions.map((question) => (
          <li key={question}>
            <q className="own-words">{question}</q>
          </li>
        ))}
      </ul>
    </section>
  );
}
