import type { Problem } from "../hooks/useCheckIn";

interface Props {
  problem: Problem;
  isBusy: boolean;
  onRetry: () => void;
}

export function ProblemNotice({ problem, isBusy, onRetry }: Props) {
  if (problem === "ai-unavailable") {
    return (
      <p className="problem" role="status">
        I can't read sentences right now. Please use the buttons or a short
        answer. If this is an emergency, call <a href="tel:911">911</a>.
      </p>
    );
  }
  return (
    <p className="problem" role="status">
      That didn't go through.{" "}
      <button disabled={isBusy} onClick={onRetry}>
        Try again
      </button>
    </p>
  );
}
