import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { App } from "./App";

test("shows the notice required by the brief, word for word", () => {
  render(<App />);
  expect(screen.getByRole("note")).toHaveTextContent(
    "Hackathon prototype. Not a medical device. It gives no medical advice and uses made-up data only.",
  );
});
