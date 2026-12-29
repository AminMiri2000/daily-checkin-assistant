"""Plays check-ins through the real API and database. Only the AI is a stand-in."""

import asyncio
from collections.abc import AsyncIterator, Iterator
from typing import Any
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text

from app.application.service import CheckInService, ReplyMode
from app.application.store import ConflictError
from app.config.settings import Settings, get_settings
from app.domain.models import Question
from app.domain.understanding import (
    Finding,
    Outcome,
    ReplyUnderstanding,
    SummaryResponse,
)
from app.infrastructure.database.engine import create_engine
from app.infrastructure.database.store import PostgresCheckInStore
from app.main import create_app
from tests.fakes import ScriptedReader

pytestmark = pytest.mark.integration


def number(key: str, value: float, quote: str, **more: Any) -> ReplyUnderstanding:
    return ReplyUnderstanding((Finding(key, Outcome.ANSWERED, quote, number=value),), **more)


SCRIPT = {
    "A bit low today.": number("mood", 2, "A bit low"),
    "It's bad.": ReplyUnderstanding(),
    "3.": number("pain", 3, "3"),
    "7 hours.": number("sleep_hours", 7, "7 hours"),
    "A rash on my arm. Is it from the new cream?": ReplyUnderstanding(
        (Finding("symptoms", Outcome.ANSWERED, "A rash on my arm"),),
        medical_questions=("Is it from the new cream?",),
    ),
    "No, my pain is 5, not 3.": number(
        "pain", 5, "my pain is 5", summary_response=SummaryResponse.CORRECTS
    ),
    "My chest feels tight": ReplyUnderstanding(possible_emergency=True),
}


@pytest.fixture
def migrated(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> Iterator[Settings]:
    monkeypatch.setenv("DATABASE_URL", settings.database_url)
    get_settings.cache_clear()
    command.upgrade(Config("alembic.ini"), "head")
    yield settings
    get_settings.cache_clear()


@pytest.fixture
def reader() -> ScriptedReader:
    return ScriptedReader(SCRIPT)


@pytest.fixture
def client(migrated: Settings, reader: ScriptedReader) -> Iterator[TestClient]:
    with TestClient(create_app(migrated, reader)) as client:
        yield client


def start(client: TestClient, patient: UUID | None = None) -> str:
    response = client.post("/api/check-ins", json={"patient_id": str(patient) if patient else None})
    assert response.status_code == 201
    return str(response.json()["id"])


def send(
    client: TestClient, check_in: str, text: str, mode: str = "written", **more: str
) -> Response:
    body = {"id": str(uuid4()), "text": text, "mode": mode, **more}
    return client.post(f"/api/check-ins/{check_in}/replies", json=body)


def test_a_full_check_in_with_a_correction(client: TestClient) -> None:
    """Sample patient T10, plus an unclear answer."""
    check_in = start(client)
    send(client, check_in, "A bit low today.")
    asked_again = send(client, check_in, "It's bad.").json()
    assert asked_again["messages"][-1]["kind"] == "ask_again"
    send(client, check_in, "3.")
    send(client, check_in, "7 hours.")
    summary = send(client, check_in, "A rash on my arm. Is it from the new cream?").json()

    assert summary["status"] == "awaiting_confirmation"
    assert [m["kind"] for m in summary["messages"][-2:]] == ["medical_advice", "summary"]
    mood = summary["answers"][0]
    assert (mood["value"], mood["value_label"], mood["quote"]) == (2, "Low", "A bit low")
    assert summary["record"]["confirmed"] is None
    assert summary["care_team_questions"] == ["Is it from the new cream?"]

    corrected = send(client, check_in, "No, my pain is 5, not 3.").json()
    assert corrected["status"] == "awaiting_confirmation"

    send(client, check_in, "Yes", "direct")
    finished = client.get(f"/api/check-ins/{check_in}").json()
    assert finished["status"] == "confirmed"
    assert finished["record"] == {
        "mood": 2,
        "pain": 5,
        "sleep_hours": 7,
        "symptoms": "A rash on my arm",
        "confirmed": "Yes",
    }
    assert send(client, check_in, "One more thing").status_code == 409


def test_buttons_finish_a_check_in_without_any_ai(
    client: TestClient, reader: ScriptedReader
) -> None:
    check_in = start(client)
    first = client.get(f"/api/check-ins/{check_in}").json()["current_question"]
    assert [choice["label"] for choice in first["choices"]] == [
        "Very low",
        "Low",
        "Okay",
        "Good",
        "Very good",
    ]
    for tapped in ("4", "Skip", "7.5", "None", "Yes"):
        response = send(client, check_in, tapped, "direct")
    assert response.json()["record"] == {
        "mood": 4,
        "pain": None,
        "sleep_hours": 7.5,
        "symptoms": None,
        "confirmed": "Yes",
    }
    assert reader.replies == []


def at_summary(client: TestClient) -> str:
    check_in = start(client)
    for tapped in ("4", "3", "7", "None"):
        send(client, check_in, tapped, "direct")
    return check_in


def test_one_answer_can_be_changed_by_tapping(client: TestClient, reader: ScriptedReader) -> None:
    check_in = at_summary(client)
    changed = send(client, check_in, "6", "direct", change_key="pain").json()
    assert changed["record"]["pain"] == 6
    assert changed["status"] == "awaiting_confirmation"
    assert [m["text"] for m in changed["messages"][-2:-1]] == ["Pain: 6"]
    assert changed["messages"][-1]["kind"] == "summary"

    emptied = send(client, check_in, "Skip", "direct", change_key="pain").json()
    assert emptied["record"]["pain"] is None
    assert reader.replies == []


def test_changing_to_the_same_value_shows_the_summary_again(client: TestClient) -> None:
    same = send(client, at_summary(client), "3", "direct", change_key="pain").json()
    assert same["messages"][-1]["kind"] == "summary"
    assert same["status"] == "awaiting_confirmation"


def test_a_changed_answer_is_still_checked(client: TestClient) -> None:
    check_in = at_summary(client)
    refused = send(client, check_in, "30", "direct", change_key="sleep_hours").json()
    assert refused["record"]["sleep_hours"] == 7
    stopped = send(client, check_in, "chest pain", "direct", change_key="symptoms").json()
    assert stopped["status"] == "stopped_emergency"


def test_answers_can_only_be_changed_at_the_summary(client: TestClient) -> None:
    check_in = start(client)
    assert send(client, check_in, "4", "direct", change_key="mood").status_code == 409
    unknown = send(client, at_summary(client), "4", "direct", change_key="nonsense")
    assert unknown.status_code == 409


@pytest.mark.parametrize("reply", ["I cant breathe", "My chest feels tight"])
def test_an_emergency_stops_the_check_in(client: TestClient, reply: str) -> None:
    check_in = start(client)
    stopped = send(client, check_in, reply).json()
    assert stopped["status"] == "stopped_emergency"
    assert "Call 911" in stopped["messages"][-1]["text"]
    assert stopped["current_question"] is None
    assert send(client, check_in, "I am fine").status_code == 409


@pytest.mark.parametrize("symptom", ["chest pain", "chest feels tight", "I passed out"])
def test_the_emergency_checks_also_cover_simple_fields(client: TestClient, symptom: str) -> None:
    check_in = start(client)
    for tapped in ("4", "2", "7"):
        send(client, check_in, tapped, "direct")
    stopped = send(client, check_in, symptom, "direct").json()
    assert stopped["status"] == "stopped_emergency"


def test_when_the_ai_is_down_nothing_changes(client: TestClient) -> None:
    check_in = start(client)
    before = client.get(f"/api/check-ins/{check_in}").json()
    assert send(client, check_in, "Not in the script").status_code == 503
    assert client.get(f"/api/check-ins/{check_in}").json() == before


def test_sending_the_same_reply_twice_counts_once(
    client: TestClient, reader: ScriptedReader
) -> None:
    check_in, message = start(client), str(uuid4())
    first = send(client, check_in, "A bit low today.", id=message).json()
    second = send(client, check_in, "A bit low today.", id=message).json()
    assert first == second
    assert reader.replies == ["A bit low today."]


@pytest.mark.parametrize("text", ["", "   ", "x" * 1001])
def test_empty_and_very_long_replies_are_refused(client: TestClient, text: str) -> None:
    assert send(client, start(client), text).status_code == 422


def test_an_unknown_check_in_is_not_found(client: TestClient) -> None:
    assert client.get(f"/api/check-ins/{uuid4()}").status_code == 404


class TestRememberingLastTime:
    """The next check-in follows up on the last confirmed one."""

    def answer(self, client: TestClient, check_in: str, *replies: str) -> dict[str, Any]:
        for reply in replies:
            response = send(client, check_in, reply, "direct")
        body: dict[str, Any] = response.json()
        return body

    def test_asks_about_the_last_symptoms(self, client: TestClient) -> None:
        patient = uuid4()
        self.answer(client, start(client, patient), "4", "3", "7", "My knee is stiff", "Yes")

        second = self.answer(client, start(client, patient), "2", "5", "6")
        assert "Last time you mentioned: “My knee is stiff”" in second["messages"][-1]["text"]
        mood = second["answers"][0]
        assert (mood["value"], mood["previous"], mood["previous_label"]) == (2, 4, "Good")

        # Last time is shown for comparison, and never becomes today's answer.
        finished = self.answer(client, second["id"], "None", "Yes")
        assert finished["record"]["symptoms"] is None
        third = self.answer(client, start(client, patient), "2", "5", "6")
        assert third["messages"][-1]["text"] == "Do you have any symptoms today?"

    def test_forgets_unconfirmed_and_stopped_check_ins(self, client: TestClient) -> None:
        patient = uuid4()
        self.answer(client, start(client, patient), "4", "3", "7", "My knee is stiff")
        self.answer(client, start(client, patient), "4", "3", "7", "chest pain")
        latest = self.answer(client, start(client, patient), "4", "3", "7")
        assert latest["messages"][-1]["text"] == "Do you have any symptoms today?"

    def test_keeps_patients_apart(self, client: TestClient) -> None:
        self.answer(client, start(client, uuid4()), "4", "3", "7", "My knee is stiff", "Yes")
        for other in (uuid4(), None):
            asked = self.answer(client, start(client, other), "4", "3", "7")
            assert asked["messages"][-1]["text"] == "Do you have any symptoms today?"

    async def test_forgets_after_a_week(
        self, migrated: Settings, questions: tuple[Question, ...], reader: ScriptedReader
    ) -> None:
        engine = create_engine(migrated)
        store, patient = PostgresCheckInStore(engine), uuid4()
        service = CheckInService(store, reader, questions)
        check_in = (await service.start(patient)).check_in
        for tapped in ("4", "3", "7", "My knee is stiff", "Yes"):
            await service.reply(check_in.id, uuid4(), tapped, ReplyMode.DIRECT)

        assert (await service.start(patient)).check_in.previous
        async with engine.begin() as connection:
            await connection.execute(
                text("UPDATE check_ins SET created_at = created_at - interval '8 days'")
            )
        assert not (await service.start(patient)).check_in.previous
        await engine.dispose()


class TestTwoServersAtOnce:
    """Two services share only the database, like two API copies."""

    @pytest.fixture
    async def servers(
        self, migrated: Settings, questions: tuple[Question, ...], reader: ScriptedReader
    ) -> AsyncIterator[tuple[CheckInService, CheckInService]]:
        engines = [create_engine(migrated), create_engine(migrated)]
        first, second = (
            CheckInService(PostgresCheckInStore(engine), reader, questions) for engine in engines
        )
        yield first, second
        for engine in engines:
            await engine.dispose()

    async def test_the_next_reply_can_go_to_another_server(
        self, servers: tuple[CheckInService, CheckInService]
    ) -> None:
        first, second = servers
        check_in = (await first.start()).check_in
        await first.reply(check_in.id, uuid4(), "4", ReplyMode.DIRECT)
        stored = await second.reply(check_in.id, uuid4(), "6", ReplyMode.DIRECT)
        assert {key: answer.value for key, answer in stored.check_in.answers.items()} == {
            "mood": 4,
            "pain": 6,
        }

    async def test_a_double_send_is_saved_once(
        self, servers: tuple[CheckInService, CheckInService]
    ) -> None:
        first, second = servers
        check_in, message = (await first.start()).check_in, uuid4()
        results = await asyncio.gather(
            first.reply(check_in.id, message, "4", ReplyMode.DIRECT),
            second.reply(check_in.id, message, "4", ReplyMode.DIRECT),
        )
        assert results[0].messages == results[1].messages

    async def test_an_outdated_save_is_refused(
        self, migrated: Settings, servers: tuple[CheckInService, CheckInService]
    ) -> None:
        stored = await servers[0].start()
        await servers[0].reply(stored.check_in.id, uuid4(), "4", ReplyMode.DIRECT)
        engine = create_engine(migrated)
        with pytest.raises(ConflictError):
            await PostgresCheckInStore(engine).save(stored, stored.check_in, [])
        await engine.dispose()
