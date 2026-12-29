interface Props {
  isBusy: boolean;
  /** True if someone has used this device before. */
  isReturning: boolean;
  onStart: (isSomeoneElse: boolean) => void;
}

export function StartScreen({ isBusy, isReturning, onStart }: Props) {
  return (
    <section className="card start">
      <h1>How are you today?</h1>
      <p>
        A few short questions about your mood, pain, sleep and symptoms. You
        check the answers before they are saved as final.
      </p>
      <button
        className="primary"
        onClick={() => onStart(false)}
        disabled={isBusy}
      >
        Start my check-in
      </button>
      {isReturning && (
        <button onClick={() => onStart(true)} disabled={isBusy}>
          I'm someone else
        </button>
      )}
      <p className="emergency-hint">
        In an emergency, call <a href="tel:911">911</a>. Nobody is monitoring
        this chat.
      </p>
    </section>
  );
}
