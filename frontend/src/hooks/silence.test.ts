import { expect, test } from "vitest";

import { SilenceDetector } from "./silence";

const QUIET = 0.002;
const SPEECH = 0.1;

/** Feeds one level every 100 ms and returns when the detector says "finished". */
function finishedAt(levels: number[]): number | null {
  const detector = new SilenceDetector();
  const index = levels.findIndex((level, step) =>
    detector.hasFinished(level, step * 100),
  );
  return index === -1 ? null : index * 100;
}

const seconds = (level: number, count: number) =>
  Array<number>(count * 10).fill(level);

test("finishes two seconds after the patient stops speaking", () => {
  const levels = [
    ...seconds(QUIET, 1),
    ...seconds(SPEECH, 2),
    ...seconds(QUIET, 3),
  ];
  expect(finishedAt(levels)).toBe(4900);
});

test("waits for a patient who has not started yet", () => {
  expect(finishedAt(seconds(QUIET, 20))).toBeNull();
});

test("a short pause does not cut the patient off", () => {
  const levels = [
    ...seconds(SPEECH, 1),
    ...seconds(QUIET, 1),
    ...seconds(SPEECH, 1),
    ...seconds(QUIET, 1),
  ];
  expect(finishedAt(levels)).toBeNull();
});

test("steady background noise does not count as speech", () => {
  const noise = 0.03;
  expect(finishedAt(seconds(noise, 10))).toBeNull();
  const levels = [
    ...seconds(noise, 1),
    ...seconds(0.2, 1),
    ...seconds(noise, 3),
  ];
  expect(finishedAt(levels)).toBe(3900);
});
