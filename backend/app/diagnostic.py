"""Session service: start sessions, score answers, persist engine state.

Purpose:
    Glue between the pure engine (``app.engine.adaptive``) and the database.
    The HTTP routes and the demo seed both use these functions, so simulated
    demo sessions go through exactly the same code as real ones.

Errors:
    :class:`app.errors.ApiError` with a stable ``code`` for every rejected
    request (wrong item, unknown option, finished session, ...).
"""

import hashlib
import json
import random
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, delete, select

from app.config import settings
from app.content.loader import Content
from app.content.models import ItemDef
from app.content.numbers import parse_number
from app.engine.adaptive import (
    DiagnosticRun,
    SkillAssessment,
    replay,
    resolve_item,
    rules_for,
)
from app.errors import ApiError
from app.models import Answer, SkillState, Student, TestSession, new_id, utc_now


@dataclass
class SubmitOutcome:
    """State after an answer: the session, the next item (or None) and the run."""

    session: TestSession
    next_item: ItemDef | None
    run: DiagnosticRun


def option_order(session_id: str, item: ItemDef) -> list[str]:
    """Return the option IDs in the order shown to this session.

    The shuffle is seeded from the session and item, so a reload shows the same
    order, and only option IDs (never positions) are sent to the client.
    """
    digest = hashlib.sha256(f"{session_id}:{item.id}".encode()).hexdigest()
    ids = [option.id for option in item.options]
    random.Random(int(digest[:12], 16)).shuffle(ids)
    return ids


def load_answers(db: Session, session_id: str) -> list[Answer]:
    """Return the session's answers in ``seq`` order."""
    statement = (
        select(Answer).where(Answer.session_id == session_id).order_by(Answer.seq)
    )
    return list(db.exec(statement).all())


def load_run(
    db: Session,
    content: Content,
    session: TestSession,
    student: Student,
    max_questions: int,
) -> DiagnosticRun:
    """Rebuild the engine state of ``session`` from its stored answers.

    Raises:
        ApiError: 409 ``content_changed`` if a stored item no longer exists.
    """
    rows = [
        (answer.item_id, answer.is_correct, answer.misconception_id)
        for answer in load_answers(db, session.id)
    ]
    try:
        return replay(
            content,
            age_band=student.age_band,
            session_key=session.id,
            max_questions=max_questions,
            answers=rows,
            rules=rules_for(session.engine_version),
        )
    except ValueError as error:
        raise ApiError(409, "content_changed", str(error)) from error


def current_item(content: Content, session: TestSession) -> ItemDef | None:
    """Return the item the learner is currently looking at, if any."""
    if session.current_item_id is None:
        return None
    return resolve_item(content, session.current_item_id)


def start_session(
    db: Session,
    content: Content,
    student: Student,
    *,
    ui_lang: str,
    max_questions: int,
) -> SubmitOutcome:
    """Create a session and choose its first item.

    Args:
        db: Database session; committed on success.
        content: Validated content.
        student: The learner.
        ui_lang: Language the session is served in.
        max_questions: Question budget.

    Returns:
        SubmitOutcome: The new session and its first item.

    Raises:
        ApiError: 409 ``no_items`` if no skill in scope has an item.
    """
    session_id = new_id()
    rules = rules_for(settings.engine_rules)
    run = DiagnosticRun(content, student.age_band, session_id, max_questions, rules)
    item = run.next_item()
    if item is None:
        raise ApiError(409, "no_items", "No active skill in scope has an item")
    session = TestSession(
        id=session_id,
        student_id=student.id,
        start_band=run.start_band,
        ui_lang=ui_lang,
        content_version=content.version,
        engine_version=rules.version,
        current_item_id=item.id,
        option_order_json=json.dumps(option_order(session_id, item)),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return SubmitOutcome(session, item, run)


def score(
    item: ItemDef, chosen_option_id: str | None, numeric_answer: str | None
) -> tuple[bool, str | None, str | None, str | None]:
    """Score one answer.

    Returns:
        tuple: ``(is_correct, misconception_id, chosen_option_id,
        normalized_numeric_answer)``. A typed number that matches a distractor
        records that distractor's misconception.

    Raises:
        ApiError: 422 for a missing, ambiguous, unknown or unparseable answer.
    """
    if (chosen_option_id is None) == (numeric_answer is None):
        raise ApiError(
            422,
            "invalid_answer",
            "Send exactly one of chosen_option_id or numeric_answer",
        )
    if item.type == "mc":
        if chosen_option_id is None:
            raise ApiError(
                422, "invalid_answer", "This question needs chosen_option_id"
            )
        option = item.option(chosen_option_id)
        if option is None:
            raise ApiError(
                422, "unknown_option", f"{chosen_option_id} is not an option"
            )
        correct = option.id == item.correct_option_id
        return correct, option.misconception, option.id, None
    if numeric_answer is None:
        raise ApiError(422, "invalid_answer", "This question needs numeric_answer")
    value = parse_number(numeric_answer)
    if value is None:
        raise ApiError(422, "unparseable_number", f"{numeric_answer!r} is not a number")
    match = next(
        (opt for opt in item.options if parse_number(opt.text_i18n["en"]) == value),
        None,
    )
    correct = match is not None and match.id == item.correct_option_id
    misconception = match.misconception if match is not None else None
    normalized = str(value.numerator) if value.denominator == 1 else str(value)
    return correct, misconception, match.id if match else None, normalized


def _write_states(
    db: Session, session_id: str, states: dict[str, SkillAssessment]
) -> None:
    """Replace the session's materialized skill states."""
    db.exec(delete(SkillState).where(SkillState.session_id == session_id))
    for state in states.values():
        if state.status.value == "unknown" and not state.n_items:
            continue
        db.add(
            SkillState(
                session_id=session_id,
                skill_id=state.skill_id,
                status=state.status.value,
                confidence=state.confidence,
                n_items=state.n_items,
                n_correct=state.n_correct,
                source=state.source,
            )
        )


def submit_answer(
    db: Session,
    content: Content,
    session: TestSession,
    student: Student,
    *,
    item_id: str,
    chosen_option_id: str | None = None,
    numeric_answer: str | None = None,
    response_ms: int | None = None,
    max_questions: int,
    is_simulated: bool = False,
) -> SubmitOutcome:
    """Score and store one answer, then advance the engine.

    A repeated submission for an item that was already answered is idempotent:
    nothing is stored and the current state is returned.

    Raises:
        ApiError: 409 ``session_not_active`` or ``item_mismatch``; 422 for
            invalid answers.
    """
    already = db.exec(
        select(Answer).where(Answer.session_id == session.id, Answer.item_id == item_id)
    ).first()
    if already is not None:
        return _current_outcome(db, content, session, student, max_questions)
    if session.status != "in_progress":
        raise ApiError(409, "session_not_active", f"Session is {session.status}")
    if item_id != session.current_item_id:
        raise ApiError(
            409, "item_mismatch", "item_id is not the question this session is showing"
        )
    item = current_item(content, session)
    if item is None:
        raise ApiError(409, "content_changed", f"Item {item_id} is no longer available")
    correct, misconception, chosen, numeric = score(
        item, chosen_option_id, numeric_answer
    )

    run = load_run(db, content, session, student, max_questions)
    seq = run.questions_asked + 1
    db.add(
        Answer(
            session_id=session.id,
            seq=seq,
            item_id=item.id,
            item_seed=item.seed,
            skill_id=item.skill,
            chosen_option_id=chosen,
            numeric_answer=numeric,
            is_correct=correct,
            misconception_id=misconception,
            response_ms=response_ms,
        )
    )
    run.record(item, correct, misconception)
    next_item = run.next_item()
    _write_states(db, session.id, run.assessments(final=next_item is None))
    session.question_count = seq
    if next_item is None:
        session.status = "finished"
        session.finished_at = utc_now()
        session.current_item_id = None
        session.option_order_json = None
        session.result_json = json.dumps(run.result(is_simulated=is_simulated))
    else:
        session.current_item_id = next_item.id
        session.option_order_json = json.dumps(option_order(session.id, next_item))
    db.add(session)
    try:
        db.commit()
    except IntegrityError:  # a concurrent duplicate submission won the race
        db.rollback()
        db.refresh(session)
        return _current_outcome(db, content, session, student, max_questions)
    db.refresh(session)
    return SubmitOutcome(session, next_item, run)


def _current_outcome(
    db: Session,
    content: Content,
    session: TestSession,
    student: Student,
    max_questions: int,
) -> SubmitOutcome:
    """Return the session's present state without changing anything."""
    run = load_run(db, content, session, student, max_questions)
    return SubmitOutcome(session, current_item(content, session), run)
