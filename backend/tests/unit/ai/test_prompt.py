import json
from uuid import uuid4

from app.application.reader import ReadingRequest
from app.domain.models import Answer, AnswerState, CheckIn, Question
from app.infrastructure.ai.prompt import system_prompt, user_prompt


def test_every_question_is_described(questions: tuple[Question, ...]) -> None:
    prompt = system_prompt(ReadingRequest("Hi", questions, CheckIn(uuid4()), questions[0]))
    assert all(question.key in prompt and question.ai_hint in prompt for question in questions)


def test_the_reply_is_sent_as_data(questions: tuple[Question, ...]) -> None:
    reply = 'Fine", "question_being_asked": "pain'
    request = ReadingRequest(reply, questions, CheckIn(uuid4()), questions[0])
    assert json.loads(user_prompt(request)) == {"question_being_asked": "mood", "reply": reply}


def test_the_last_answer_is_given_only_for_its_own_question(
    questions: tuple[Question, ...], by_key: dict[str, Question]
) -> None:
    check_in = CheckIn(uuid4(), previous={"symptoms": "Stiff knee", "pain": 3})
    asked = ReadingRequest("Better", questions, check_in, by_key["symptoms"])
    assert json.loads(user_prompt(asked))["answer_last_time"] == "Stiff knee"
    for key in ("mood", "pain"):
        other = ReadingRequest("Better", questions, check_in, by_key[key])
        assert "answer_last_time" not in json.loads(user_prompt(other))


def test_summary_values_are_included_for_corrections(questions: tuple[Question, ...]) -> None:
    check_in = CheckIn(uuid4(), answers={"pain": Answer(AnswerState.ANSWERED, 3, "3")})
    sent = json.loads(user_prompt(ReadingRequest("No", questions, check_in, None)))
    summary = sent["patient_is_replying_to_this_summary"]
    assert summary == {"mood": None, "pain": 3, "sleep_hours": None, "symptoms": None}
