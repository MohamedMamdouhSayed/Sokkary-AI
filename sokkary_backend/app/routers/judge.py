from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import get_current_user, validate_message_access

router = APIRouter(prefix="/judge", tags=["judge"])


@router.get("/trace/{message_id}", response_model=schemas.TraceOut)
def get_trace(
    message_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Judge Mode: Query -> Classification -> Patient Filter -> Retrieval ->
    Evidence -> Generation -> Citation -> Safety, rendered as one visible
    chain. Protected against IDOR: only the owning patient, assigned doctor,
    or administrators can inspect the execution trace.
    """
    message = validate_message_access(message_id, current_user, db)
    if not message.trace:
        raise HTTPException(status_code=404, detail="Trace not available for this message")

    steps = [
        schemas.TraceStep(stage=s["stage"], detail=str(s["detail"]))
        for s in message.trace
    ]
    return schemas.TraceOut(message_id=message_id, steps=steps)
