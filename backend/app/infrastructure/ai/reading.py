"""The form every AI fills in, and its translation into our own terms.

Every field is required and may be null, because strict JSON modes ask for that.
"""

from pydantic import BaseModel, ConfigDict

from app.domain.understanding import (
    Finding,
    Outcome,
    ReplyUnderstanding,
    SleepWindow,
    SummaryResponse,
)


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AiFinding(_StrictModel):
    question_key: str
    quote: str
    outcome: Outcome
    number: float | None
    asleep_at: str | None
    awake_at: str | None
    minutes_awake: int | None

    def to_domain(self) -> Finding:
        window = None
        if self.asleep_at and self.awake_at:
            window = SleepWindow(self.asleep_at, self.awake_at, self.minutes_awake or 0)
        return Finding(self.question_key, self.outcome, self.quote, self.number, window)


class AiReading(_StrictModel):
    findings: list[AiFinding]
    possible_emergency: bool
    medical_questions: list[str]
    summary_response: SummaryResponse

    def to_domain(self) -> ReplyUnderstanding:
        return ReplyUnderstanding(
            findings=tuple(finding.to_domain() for finding in self.findings),
            possible_emergency=self.possible_emergency,
            medical_questions=tuple(self.medical_questions),
            summary_response=self.summary_response,
        )
