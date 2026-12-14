from app.core.security import decrypt_secret, encrypt_secret
from app.schemas.workflow import WorkflowStep


def test_provider_secret_round_trips_encrypted():
    secret = "test-api-key-that-must-not-be-stored-plain"
    encrypted = encrypt_secret(secret)

    assert encrypted != secret
    assert secret not in encrypted
    assert decrypt_secret(encrypted) == secret


def test_create_task_workflow_step_requires_title():
    try:
        WorkflowStep(action="create_task")
    except ValueError as exc:
        assert "require a title" in str(exc)
    else:
        raise AssertionError("Workflow step without a title should be rejected")


def test_update_task_status_step_requires_task_and_status():
    try:
        WorkflowStep(action="update_task_status")
    except ValueError as exc:
        assert "require task_id and status" in str(exc)
    else:
        raise AssertionError("Incomplete status update should be rejected")
