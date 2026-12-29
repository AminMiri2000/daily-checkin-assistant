import type { CheckIn } from "../api/checkIns";

interface Props {
  checkIn: CheckIn;
}

/** Shows which topics are done and which one is being asked. */
export function Progress({ checkIn }: Props) {
  const topics = checkIn.answers.map(({ question }) => question);
  const current = topics.findIndex(
    ({ key }) => key === checkIn.current_question?.key,
  );
  if (current === -1) return null;
  return (
    <ol className="progress" aria-label="Progress">
      {topics.map(({ key, label }, index) => (
        <li
          key={key}
          className={index < current ? "done" : undefined}
          aria-current={index === current ? "step" : undefined}
        >
          {
            label.replace(
              / \(.*\)/,
              "",
            ) /* "Sleep (hours)" is long for a phone */
          }
        </li>
      ))}
    </ol>
  );
}
