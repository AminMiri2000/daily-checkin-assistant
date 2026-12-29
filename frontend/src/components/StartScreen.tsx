interface Props {
  isBusy: boolean;
  onStart: () => void;
}

export function StartScreen({ isBusy, onStart }: Props) {
  return (
    <section className="card start">
      <h1>How are you today?</h1>
      <p>
        A few short questions about your mood, pain, sleep and symptoms. You
        check the answers before they are saved as final.
      </p>
      <button className="primary" onClick={onStart} disabled={isBusy}>
        Start my check-in
      </button>
      <p className="emergency-hint">
        In an emergency, call <a href="tel:911">911</a>. Nobody is monitoring
        this chat.
      </p>
    </section>
  );
}
