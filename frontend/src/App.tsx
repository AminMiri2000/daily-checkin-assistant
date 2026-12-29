import { Chat } from "./components/Chat";
import { Header } from "./components/Header";
import { ProblemNotice } from "./components/ProblemNotice";
import { PrototypeNotice } from "./components/PrototypeNotice";
import { StartScreen } from "./components/StartScreen";
import { readPatientId } from "./hooks/savedPatient";
import { useCheckIn } from "./hooks/useCheckIn";

export function App() {
  const { checkIn, pending, problem, isBusy, start, reply, retry, leave } =
    useCheckIn();

  return (
    <>
      <PrototypeNotice />
      <Header messages={checkIn?.messages ?? null} />
      <main>
        {checkIn ? (
          <Chat
            checkIn={checkIn}
            pending={pending}
            problem={problem}
            isBusy={isBusy}
            onReply={reply}
            onLeave={leave}
          />
        ) : (
          <StartScreen
            isBusy={isBusy}
            isReturning={readPatientId() !== null}
            onStart={start}
          />
        )}
        {problem && (
          <ProblemNotice problem={problem} isBusy={isBusy} onRetry={retry} />
        )}
      </main>
    </>
  );
}
