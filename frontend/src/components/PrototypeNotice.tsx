/** The wording is required by the project brief, so it must not change. */
const NOTICE =
  "Hackathon prototype. Not a medical device. It gives no medical advice and uses made-up data only.";

/** Always visible, on every screen. */
export function PrototypeNotice() {
  return (
    <p role="note" className="prototype-notice">
      {NOTICE}
    </p>
  );
}
