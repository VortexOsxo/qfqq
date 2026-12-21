from datetime import datetime, timezone
from pathlib import Path

import pytest

from flaskr.database import DecisionDataHandler
from flaskr.database.postgres import get_db_access
from flaskr.models import Decision


def test_get_all_decisions(app):
    decisions = DecisionDataHandler.get_decisions()

    assert len(decisions) == 4  
    assert all(isinstance(d, Decision) for d in decisions)


def test_get_decision_by_id(app):
    decision = DecisionDataHandler.get_decision(1)

    assert isinstance(decision, Decision)
    assert decision.id == 1
    assert decision.description == "Define MVP features"
    assert decision.status == "inProgress"

    assert decision.assistantsIds is not None
    assert 2 in decision.assistantsIds


def test_get_decision_complete(app):
    decision = DecisionDataHandler.get_decision(2)

    assert decision.description == "Fix login bug"
    assert decision.status == "completed"

    assert decision.initialDate.date().isoformat() == '2025-12-06'
    assert decision.dueDate.date().isoformat() == '2025-12-10'
    assert decision.completedDate.date().isoformat() == '2025-12-09'
    
    assert decision.responsibleId == 4
    assert decision.meetingId == 3


def test_get_decisions_by_responsible(app):
    decisions = DecisionDataHandler.get_decision_by_responsible(1)

    assert len(decisions) == 1
    assert decisions[0].description == "Define MVP features"
    assert decisions[0].responsibleId == 1
    assert decisions[0].status == "inProgress"


def test_get_decisions_by_notfound_responsible(app):
    decisions = DecisionDataHandler.get_decision_by_responsible(2)

    assert len(decisions) == 0


def test_get_decisions_by_project(app):
    decisions = DecisionDataHandler.get_decisions_by_project(1)

    assert len(decisions) == 3
    decisions.sort(key=lambda x: x.description)
    assert decisions[0].description == "Create accessibility checklist"
    assert decisions[1].description == "Define MVP features"
    assert decisions[2].description == "Review accessibility checklist"

def test_get_decisions_and_responsible_by_project(app):
    lines = DecisionDataHandler.get_decisions_report_lines_by_project(1)

    assert len(lines) == 3
    lines.sort(key=lambda x: x.description)
    assert lines[0].description == "Create accessibility checklist"
    assert lines[1].description == "Define MVP features"
    assert lines[2].description == "Review accessibility checklist"

    assert lines[0].responsibleName == "Carol Davis"
    assert lines[1].responsibleName == "Alice Smith"

def test_get_decisions_and_responsible_by_responsible(app):
    lines = DecisionDataHandler.get_decision_report_lines_by_responsible(3)

    assert len(lines) == 2
    assert lines[0].description == "Review accessibility checklist"
    assert lines[1].description == "Create accessibility checklist"
    assert lines[1].responsibleId == 3

    assert all(line.responsibleName == "Carol Davis" for line in lines)

def test_get_decisions_and_responsible_by_responsible_with_invalid_id(app):
    lines = DecisionDataHandler.get_decision_report_lines_by_responsible(5)
    assert len(lines) == 0

def test_create_decision(app):
    dueDate = datetime(2026, 7, 15, 4, tzinfo=timezone.utc)
    initialDate = datetime(2026, 7, 1, 4, tzinfo=timezone.utc)

    decision = DecisionDataHandler.create_decision(
        description="Update documentation",
        status="inProgress",
        dueDate=dueDate,
        responsibleId=1,
        initialDate=initialDate,
        assistantsIds=[2],
        meetingId=1,
    )

    assert decision.description == "Update documentation"
    assert decision.status == "inProgress"
    assert decision.dueDate == dueDate
    assert decision.responsibleId == 1
    assert decision.initialDate == initialDate
    assert decision.assistantsIds == [2]
    assert decision.meetingId == 1

def test_get_not_found_decision(app):
    decision = DecisionDataHandler.get_decision(25)
    assert decision is None

def test_get_not_found_decision_by_responsible(app):
    decisions = DecisionDataHandler.get_decision_by_responsible(25)
    assert len(decisions) == 0

def test_get_decisions_and_responsible_by_meeting(app):
    lines = DecisionDataHandler.get_decision_report_lines_by_meeting(1)

    assert len(lines) == 1
    assert lines[0].description == "Define MVP features"

    assert lines[0].responsibleName == "Alice Smith"

def test_set_status_as_completed(app, monkeypatch):
    import datetime
    import flaskr.database.handlers.decision_data_handler as decision_handler
    now = datetime.datetime.now(datetime.timezone.utc)

    class FakeDateTime:
        @classmethod
        def now(cls, tz):
            return now

    monkeypatch.setattr(decision_handler, "datetime", FakeDateTime)

    DecisionDataHandler.complete_decision(1)

    decision = DecisionDataHandler.get_decision(1)
    assert decision.status == 'completed'
    assert decision.completedDate == now

def test_set_status_as_completed_not_found(app):
    result = DecisionDataHandler.complete_decision(999)
    assert not result


def test_set_completion_message(app):
    result = DecisionDataHandler.set_completion_message(1, "Delivered during the sprint review")
    assert result

    decision = DecisionDataHandler.get_decision(1)
    assert decision.completionMessage == "Delivered during the sprint review"


def test_set_status_as_pending(app):
    result = DecisionDataHandler.pending_decision(1)
    assert result

    decision = DecisionDataHandler.get_decision(1)
    assert decision.status == 'pending'


def test_set_status_as_in_progress(app):
    result = DecisionDataHandler.in_progress_decision(2)
    assert result

    decision = DecisionDataHandler.get_decision(2)
    assert decision.status == 'inProgress'


def test_set_status_as_in_progress_not_found(app):
    result = DecisionDataHandler.in_progress_decision(999)
    assert not result


def test_set_status_as_cancelled(app):
    result = DecisionDataHandler.cancel_decision(1)
    assert result

    decision = DecisionDataHandler.get_decision(1)
    assert decision.status == 'cancelled'

def test_set_status_as_cancelled_not_found(app):
    result = DecisionDataHandler.cancel_decision(999)
    assert not result

def test_delete_decision_succes(app):
    DecisionDataHandler.delete_decision(1)
    assert DecisionDataHandler.get_decision(1) is None

def test_delete_not_found(app):
    DecisionDataHandler.delete_decision(99)
    assert True