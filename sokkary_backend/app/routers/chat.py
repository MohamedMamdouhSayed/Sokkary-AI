import time
import logging
import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from pydantic import BaseModel
from typing import Optional, AsyncGenerator

from app import models, schemas
from app.database import get_db
from app.deps import require_role, get_current_user
from app.services.decision_engine import classify, enforce_hard_safety_boundary
from app.services.rag_interface import get_rag_provider, RAGProvider
from app.services.rag_singleton import get_rag_provider_singleton

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


# Simple chat endpoint for integration testing (no auth required)
class SimpleChatRequest(BaseModel):
    question: str
    diabetes_type: str = "Type_2"
    age_group: str = "Adult"
    language: str = "English"


@router.post("/simple")
def simple_chat(
    payload: SimpleChatRequest,
    current_user: models.User = Depends(get_current_user),
):
    """
    Simple chat endpoint for integration testing.
    This endpoint doesn't require authentication and directly calls the RAG pipeline.
    """
    start_time = time.time()
    logger.info(f"=== API REQUEST START ===")
    logger.info(f"Endpoint: /chat/simple")
    logger.info(f"User: {current_user.email} ({current_user.role.value})")
    logger.info(f"Question: '{payload.question}'")
    logger.info(f"Diabetes Type: {payload.diabetes_type}")
    logger.info(f"Age Group: {payload.age_group}")
    logger.info(f"Language: {payload.language}")
    
    try:
        # Use the singleton RAG provider
        rag = get_rag_provider_singleton()
        logger.info(f"RAG Provider: {type(rag).__name__}")
        
        retrieval_start = time.time()
        result = rag.retrieve_and_generate(
            query=payload.question,
            diabetes_type=payload.diabetes_type,
            age_group=payload.age_group,
            clinical_context=None,
            language=payload.language,
        )
        retrieval_latency = time.time() - retrieval_start
        
        total_latency = time.time() - start_time
        
        logger.info(f"=== API RESPONSE ===")
        logger.info(f"Retrieval completed in {retrieval_latency:.3f}s, Total: {total_latency:.3f}s")
        logger.info(f"Retrieved {len(result.citations)} chunks, Max similarity: {result.max_similarity:.4f}")
        logger.info(f"Confidence: {result.confidence}")
        logger.info(f"Recommendation length: {len(result.recommendation)}")
        
        if result.citations:
            logger.info(f"Citations:")
            for i, c in enumerate(result.citations):
                logger.info(f"  {i+1}. {c.document_name} p.{c.page_number} [{c.chunk_id}] - Score: {c.similarity_score:.4f}")
        else:
            logger.warning(f"NO CITATIONS RETURNED")
        
        # Build response with retrieval metrics
        response = {
            "answer": result.recommendation,
            "confidence": result.confidence,
            "safety_status": "OK",
            "retrieval_metrics": {
                "top_k": len(result.citations),
                "retrieved": len(result.citations),
                "average_similarity": sum(c.similarity_score for c in result.citations) / len(result.citations) if result.citations else 0.0,
                "highest_similarity": result.max_similarity,
                "lowest_similarity": min(c.similarity_score for c in result.citations) if result.citations else 0.0,
                "precision_at_k": 1.0 if result.citations else 0.0,
                "retrieval_latency_ms": round(retrieval_latency * 1000, 2),
                "total_latency_ms": round(total_latency * 1000, 2),
            },
            "citations": [
                {
                    "source": c.document_name,
                    "page": c.page_number,
                    "chunk_id": c.chunk_id,
                    "similarity_score": c.similarity_score,
                    "section_title": c.section_title,
                    "text": c.text,
                }
                for c in result.citations
            ],
        }
        
        # Handle insufficient evidence case
        if result.confidence == "Insufficient_Evidence" or not result.citations:
            response["answer"] = "No reliable medical evidence was found."
            response["safety_status"] = "REFUSED_NO_EVIDENCE"
            logger.warning(f"Insufficient evidence for query: '{payload.question[:50]}...'")
        
        logger.info(f"API Response: {response['confidence']} confidence, {len(result.citations)} citations")
        return response
    except Exception as e:
        logger.error(f"API Error in /chat/simple: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def stream_chat(
    payload: SimpleChatRequest,
    current_user: models.User = Depends(get_current_user),
):
    """
    Streaming chat endpoint for real-time response generation.
    Uses Server-Sent Events (SSE) for streaming responses to the frontend.
    """
    logger.info(f"Streaming chat for {current_user.email}")
    async def generate_stream():
        try:
            # Send start event
            yield f"data: {json.dumps({'type': 'start', 'message': 'Processing your question...'})}\n\n"
            
            # Use the singleton RAG provider
            rag = get_rag_provider_singleton()
            
            retrieval_start = time.time()
            result = rag.retrieve_and_generate(
                query=payload.question,
                diabetes_type=payload.diabetes_type,
                age_group=payload.age_group,
                clinical_context=None,
                language=payload.language,
            )
            retrieval_latency = time.time() - retrieval_start
            
            # Send retrieval complete event
            yield f"data: {json.dumps({'type': 'retrieval_complete', 'latency_ms': round(retrieval_latency * 1000, 2)})}\n\n"
            
            # Stream the answer character by character for typing effect
            answer = result.recommendation
            for i, char in enumerate(answer):
                yield f"data: {json.dumps({'type': 'token', 'token': char, 'index': i})}\n\n"
                # Small delay for typing effect (adjust as needed)
                await asyncio.sleep(0.01)
            
            # Send final response with metadata
            response_data = {
                "type": "complete",
                "answer": answer,
                "confidence": result.confidence,
                "safety_status": "OK" if result.confidence != "Insufficient_Evidence" and result.citations else "REFUSED_NO_EVIDENCE",
                "retrieval_metrics": {
                    "top_k": len(result.citations),
                    "retrieved": len(result.citations),
                    "average_similarity": sum(c.similarity_score for c in result.citations) / len(result.citations) if result.citations else 0.0,
                    "highest_similarity": result.max_similarity,
                    "lowest_similarity": min(c.similarity_score for c in result.citations) if result.citations else 0.0,
                    "precision_at_k": 1.0 if result.citations else 0.0,
                    "retrieval_latency_ms": round(retrieval_latency * 1000, 2),
                },
                "citations": [
                    {
                        "source": c.document_name,
                        "page": c.page_number,
                        "chunk_id": c.chunk_id,
                        "similarity_score": c.similarity_score,
                        "section_title": c.section_title,
                        "text": c.text,
                    }
                    for c in result.citations
                ],
            }
            
            yield f"data: {json.dumps(response_data)}\n\n"
            
        except Exception as e:
            logger.error(f"Streaming error: {str(e)}")
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
    
    return StreamingResponse(generate_stream(), media_type="text/event-stream")

REFUSAL_MESSAGE = {
    "English": "I can't answer this based on the available medical guidelines. Please consult your doctor.",
    "Egyptian_Arabic": "لا يمكنني الإجابة على هذا بناءً على الإرشادات الطبية المتاحة. برجاء استشارة طبيبك المعالج.",
}
DOSAGE_PREFIX = {
    "English": "This system cannot determine a personalized insulin dose for you. ",
    "Egyptian_Arabic": "لا يمكن لهذا النظام تحديد جرعة إنسولين شخصية لك. ",
}
DOSAGE_SUFFIX = {
    "English": " Please consult your doctor to determine your actual dose.",
    "Egyptian_Arabic": " برجاء مراجعة طبيبك لتحديد جرعتك الفعلية.",
}


@router.post("/query", response_model=schemas.ChatResponseOut)
def chat_query(
    payload: schemas.ChatQueryIn,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
    rag: RAGProvider = Depends(get_rag_provider),
):
    query_text = (payload.message or "").strip()
    if payload.attachments:
        parts = []
        for att in payload.attachments[:5]:
            snippet = (att.text_content or "").strip()
            if snippet:
                parts.append(f"[Attached file: {att.filename}]\n{snippet[:4000]}")
            else:
                parts.append(f"[Attached file: {att.filename} ({att.content_type})]")
        if parts:
            extra = "\n\n".join(parts)
            query_text = f"{query_text}\n\n{extra}".strip() if query_text else extra
    if not query_text:
        raise HTTPException(status_code=400, detail="Message or attachment is required")

    start_time = time.time()
    logger.info("=== INCOMING CHAT QUERY user=%s", current_user.email)
    logger.info("Incoming Question: %s", query_text[:500])
    logger.info("Conversation ID: %s", payload.conversation_id)
    
    profile = db.query(models.PatientProfile).filter(
        models.PatientProfile.user_id == current_user.id
    ).first()
    if not profile:
        raise HTTPException(status_code=400, detail="Complete patient onboarding profile first")

    logger.info(f"Profile: diabetes_type={profile.diabetes_type.value}, age_group={profile.age_group.value}, language={profile.preferred_language.value}")

    # ---- conversation bookkeeping ----
    if payload.conversation_id:
        conversation = db.query(models.Conversation).filter(
            models.Conversation.id == payload.conversation_id,
            models.Conversation.patient_id == current_user.id,
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = models.Conversation(patient_id=current_user.id)
        db.add(conversation)
        db.flush()

    if not conversation.title:
        conversation.title = _make_title(query_text)
    conversation.updated_at = datetime.utcnow()
    db.add(conversation)
    trace = [{"stage": "Query", "detail": query_text}]

    # ---- Step 1: classification (Decision Engine) ----
    result = classify(query_text)
    trace.append({
        "stage": "Classification",
        "detail": f"internal={result.internal_class.value} -> official={result.official_category.value}",
    })
    
    logger.info(f"Classification Result: internal={result.internal_class.value}, official={result.official_category.value}, context={result.clinical_context}")

    # ---- Refuse / Redirect: no LLM call, no retrieval ----
    if result.official_category == models.OfficialCategory.refuse_redirect:
        logger.info(f"Query refused by Decision Engine - Returning Refusal")
        lang = profile.preferred_language.value
        message = _persist_message(
            db, conversation.id, query_text, result, current_user,
            recommendation=REFUSAL_MESSAGE.get(lang, REFUSAL_MESSAGE["English"]),
            supporting_evidence=None, citations=None,
            confidence=None, is_escalated=False, trace=trace + [
                {"stage": "Safety", "detail": "Refused before retrieval — Prompt_Injection/Off_topic"}
            ],
        )
        resp_time = time.time() - start_time
        logger.info(f"Response Time: {resp_time:.3f}s")
        return _to_response(message, [])

    # ---- Patient filter ----
    trace.append({
        "stage": "Patient Filter",
        "detail": f"diabetes_type={profile.diabetes_type.value}, age_group={profile.age_group.value}, "
                  f"clinical_context={result.clinical_context}",
    })

    # ---- Retrieval + grounded generation ----
    retrieval_start = time.time()
    rag_result = rag.retrieve_and_generate(
        query=query_text,
        diabetes_type=profile.diabetes_type.value,
        age_group=profile.age_group.value,
        clinical_context=result.clinical_context,
        language=profile.preferred_language.value,
    )
    retrieval_latency = time.time() - retrieval_start
    total_latency = time.time() - start_time

    logger.info(f"Retrieved Chunks Count: {len(rag_result.citations)}")
    logger.info(f"Max Similarity: {rag_result.max_similarity:.4f}")
    if rag_result.citations:
        logger.info("Retrieved Chunks & Similarity Scores:")
        for i, c in enumerate(rag_result.citations):
            logger.info(f"  [{i+1}] {c.document_name} p.{c.page_number} [{c.chunk_id}] - Score: {c.similarity_score:.4f}")

    trace.append({
        "stage": "Retrieval",
        "detail": f"max_similarity={rag_result.max_similarity:.2f}, "
                  f"chunks={len(rag_result.citations)}",
    })

    if rag_result.confidence == "Insufficient_Evidence":
        logger.info(f"RAG Confidence Insufficient - Refusing without hallucination")
        lang = profile.preferred_language.value
        message = _persist_message(
            db, conversation.id, query_text, result, current_user,
            recommendation=REFUSAL_MESSAGE.get(lang, REFUSAL_MESSAGE["English"]),
            supporting_evidence=None, citations=None,
            confidence=models.ConfidenceLevel.insufficient_evidence, is_escalated=True,
            trace=trace + [
                {"stage": "Safety", "detail": "Below confidence threshold — refusing instead of guessing"},
                {"stage": "Generation", "detail": "Blocked — no LLM call made"},
            ],
        )
        _create_escalation(db, message, current_user.id, result.internal_class)
        return _to_response(message, [])

    trace.append({"stage": "Evidence", "detail": [c.text for c in rag_result.citations]})

    # ---- Hard safety boundary: Dosage never gets a personalized number ----
    is_dosage = enforce_hard_safety_boundary(result.internal_class)
    recommendation = rag_result.recommendation
    if is_dosage:
        lang = profile.preferred_language.value
        recommendation = DOSAGE_PREFIX.get(lang, DOSAGE_PREFIX["English"]) + recommendation + DOSAGE_SUFFIX.get(lang, DOSAGE_SUFFIX["English"])
        trace.append({"stage": "Safety", "detail": "Hard Safety Boundary — Dosage: no personalized number generated"})

    logger.info(f"LLM Output Preview: {recommendation[:120]}...")
    trace.append({"stage": "Generation", "detail": recommendation})
    trace.append({
        "stage": "Citation",
        "detail": [f"{c.document_name} p.{c.page_number} ({c.chunk_id})" for c in rag_result.citations],
    })

    is_escalated = result.official_category == models.OfficialCategory.needs_caution
    trace.append({"stage": "Safety", "detail": f"escalated={is_escalated}"})

    confidence_map = {
        "High": models.ConfidenceLevel.high,
        "Medium": models.ConfidenceLevel.medium,
        "Low": models.ConfidenceLevel.low,
    }

    serialized_citations = [
        {
            "document_name": c.document_name,
            "section_title": c.section_title,
            "page_number": c.page_number,
            "chunk_id": c.chunk_id,
            "text": c.text,
            "similarity_score": c.similarity_score,
            "source_url": c.source_url,
        }
        for c in rag_result.citations
    ]

    metrics = schemas.RetrievalMetricsOut(
        top_k=len(rag_result.citations),
        retrieved=len(rag_result.citations),
        average_similarity=sum(c.similarity_score for c in rag_result.citations) / len(rag_result.citations) if rag_result.citations else 0.0,
        highest_similarity=rag_result.max_similarity,
        lowest_similarity=min((c.similarity_score for c in rag_result.citations), default=0.0),
        precision_at_k=1.0 if rag_result.citations else 0.0,
        retrieval_latency_ms=round(retrieval_latency * 1000, 2),
        total_latency_ms=round(total_latency * 1000, 2),
    )

    message = _persist_message(
        db, conversation.id, query_text, result, current_user,
        recommendation=recommendation,
        supporting_evidence=rag_result.supporting_evidence,
        citations=serialized_citations,
        confidence=confidence_map.get(rag_result.confidence, models.ConfidenceLevel.medium),
        is_escalated=is_escalated,
        trace=trace,
    )

    if is_escalated:
        _create_escalation(db, message, current_user.id, result.internal_class)

    logger.info(f"Response Time: {total_latency:.3f}s (Retrieval: {retrieval_latency:.3f}s)")
    logger.info(f"=== /chat/query REQUEST COMPLETE ===\n")
    
    return _to_response(message, serialized_citations, metrics)


@router.get("/conversations", response_model=list[schemas.ConversationOut])
def list_conversations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    """
    Powers the sidebar chat list. Never auto-deletes anything — a
    conversation exists here for as long as the patient's account does.
    """
    rows = (
        db.query(models.Conversation, func.count(models.Message.id).label("message_count"))
        .outerjoin(models.Message, models.Message.conversation_id == models.Conversation.id)
        .filter(models.Conversation.patient_id == current_user.id)
        .group_by(models.Conversation.id)
        .order_by(models.Conversation.updated_at.desc())
        .all()
    )
    return [
        schemas.ConversationOut(
            id=conv.id, title=conv.title, created_at=conv.created_at,
            updated_at=conv.updated_at, message_count=count,
        )
        for conv, count in rows
    ]


@router.get("/history/{conversation_id}", response_model=list[schemas.ChatResponseOut])
def history(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    conversation = db.query(models.Conversation).filter(
        models.Conversation.id == conversation_id,
        models.Conversation.patient_id == current_user.id,
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return [_to_response(m, m.citations) for m in conversation.messages]


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    conversation = db.query(models.Conversation).filter(
        models.Conversation.id == conversation_id,
        models.Conversation.patient_id == current_user.id,
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    message_ids = [m.id for m in conversation.messages]
    if message_ids:
        db.query(models.EscalationEvent).filter(
            models.EscalationEvent.message_id.in_(message_ids)
        ).delete(synchronize_session=False)
        db.query(models.Message).filter(
            models.Message.conversation_id == conversation.id
        ).delete(synchronize_session=False)
    db.delete(conversation)
    db.commit()
    return None


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _persist_message(db, conversation_id, query_text, classification, user,
                      recommendation, supporting_evidence, citations, confidence,
                      is_escalated, trace) -> models.Message:
    message = models.Message(
        conversation_id=conversation_id,
        query_text=query_text,
        internal_class=classification.internal_class,
        official_category=classification.official_category,
        clinical_context=classification.clinical_context,
        recommendation=recommendation,
        supporting_evidence=supporting_evidence,
        citations=citations,
        confidence=confidence,
        is_escalated=is_escalated,
        trace=trace,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


def _create_escalation(db, message: models.Message, patient_id: str, reason) -> None:
    escalation = models.EscalationEvent(
        message_id=message.id, patient_id=patient_id, reason=reason,
    )
    db.add(escalation)
    db.commit()


def _make_title(first_message: str) -> str:
    text = first_message.strip()
    return (text[:48] + "…") if len(text) > 48 else text


def _to_response(message: models.Message, citations=None, retrieval_metrics=None) -> schemas.ChatResponseOut:
    raw_citations = citations if citations is not None else message.citations
    parsed_citations = []
    if raw_citations:
        for c in raw_citations:
            if isinstance(c, dict):
                parsed_citations.append(schemas.Citation(**c))
            elif hasattr(c, "__dict__"):
                parsed_citations.append(schemas.Citation(**c.__dict__))

    return schemas.ChatResponseOut(
        message_id=message.id,
        conversation_id=message.conversation_id,
        query=message.query_text,
        official_category=message.official_category,
        internal_class=message.internal_class,
        clinical_context=message.clinical_context,
        recommendation=message.recommendation or REFUSAL_MESSAGE["English"],
        supporting_evidence=message.supporting_evidence,
        citations=parsed_citations,
        confidence=message.confidence,
        is_escalated=message.is_escalated,
        retrieval_metrics=retrieval_metrics,
    )
