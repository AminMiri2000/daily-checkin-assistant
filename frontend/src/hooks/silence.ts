/** Notices when a patient has finished speaking, so they do not have to press Stop. */

/** Long enough to think between two sentences. */
const PAUSE_MS = 2000;
const CHECK_EVERY_MS = 100;
/** Sound quieter than this is never speech, even in a silent room. */
const MINIMUM_LEVEL = 0.01;
/** Speech must be this many times louder than the quietest moment so far. */
const ABOVE_BACKGROUND = 3;

/** Decides from sound levels alone, so it can be tested without a microphone. */
export class SilenceDetector {
  private background = Infinity;
  private lastSpeechAt: number | null = null;

  /** Returns true once the patient has spoken and then stayed quiet. */
  hasFinished(level: number, now: number): boolean {
    this.background = Math.min(this.background, level);
    const threshold = Math.max(
      MINIMUM_LEVEL,
      this.background * ABOVE_BACKGROUND,
    );
    if (level > threshold) this.lastSpeechAt = now;
    return this.lastSpeechAt !== null && now - this.lastSpeechAt >= PAUSE_MS;
  }
}

/**
 * Calls `onSilence` once after the patient stops speaking. Returns a function that
 * stops watching. In a browser without sound analysis, the Stop button still works.
 */
export function watchForSilence(
  microphone: MediaStream,
  onSilence: () => void,
): () => void {
  if (!("AudioContext" in window)) return () => undefined;

  const context = new AudioContext();
  const analyser = context.createAnalyser();
  context.createMediaStreamSource(microphone).connect(analyser);
  const samples = new Float32Array(analyser.fftSize);
  const detector = new SilenceDetector();

  const stopWatching = () => {
    clearInterval(timer);
    if (context.state !== "closed") void context.close();
  };
  const timer = setInterval(() => {
    analyser.getFloatTimeDomainData(samples);
    if (detector.hasFinished(loudness(samples), performance.now())) {
      stopWatching();
      onSilence();
    }
  }, CHECK_EVERY_MS);
  return stopWatching;
}

/** The average strength of the sound (root mean square), from 0 to 1. */
function loudness(samples: Float32Array): number {
  const sum = samples.reduce((total, sample) => total + sample * sample, 0);
  return Math.sqrt(sum / samples.length);
}
