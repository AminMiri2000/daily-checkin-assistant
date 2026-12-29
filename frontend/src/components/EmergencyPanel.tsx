interface Props {
  text: string;
}

export function EmergencyPanel({ text }: Props) {
  return (
    <section className="emergency" role="alert">
      <h2>Call 911 now</h2>
      <p>{text}</p>
      <a className="call" href="tel:911">
        Call 911
      </a>
    </section>
  );
}
