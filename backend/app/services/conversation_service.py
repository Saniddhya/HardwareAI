"""Conversation persistence service backed by SQLite."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.database.models import ConversationRecord, MessageRecord
from app.schemas.api import (
    ConversationDetail,
    ConversationSummary,
    MessageItem,
    ToolExecutionRecord,
    VerifiedFact,
)


from app.utils.time import as_utc as _as_utc


class ConversationService:
    """Manage multi-turn conversations and messages in SQLite."""

    @staticmethod
    def get_or_create_conversation(
        session: Session,
        conversation_id: Optional[str],
        first_message: str,
    ) -> ConversationRecord:
        if conversation_id:
            existing = session.get(ConversationRecord, conversation_id)
            if existing is None:
                raise KeyError(f"Conversation not found: {conversation_id}")
            return existing

        title = first_message.strip()[:72]
        if len(first_message.strip()) > 72:
            title = f"{title}..."
        conv = ConversationRecord(
            id=str(uuid.uuid4()),
            title=title or "New Hardware Session",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        session.add(conv)
        session.flush()
        return conv

    @staticmethod
    def add_message(
        session: Session,
        conversation: ConversationRecord,
        *,
        role: str,
        content: str,
        tool_executions: Optional[list[ToolExecutionRecord]] = None,
        verified_facts: Optional[list[VerifiedFact]] = None,
        limitations: Optional[list[str]] = None,
    ) -> MessageRecord:
        msg = MessageRecord(
            id=str(uuid.uuid4()),
            conversation_id=conversation.id,
            role=role,
            content=content,
            tool_executions_json=json.dumps(
                [t.model_dump(mode="json") for t in (tool_executions or [])]
            ),
            verified_facts_json=json.dumps(
                [f.model_dump(mode="json") for f in (verified_facts or [])]
            ),
            limitations_json=json.dumps(limitations or []),
            created_at=datetime.now(timezone.utc),
        )
        conversation.updated_at = datetime.now(timezone.utc)
        session.add(msg)
        session.flush()
        return msg

    @staticmethod
    def get_history_for_llm(session: Session, conversation_id: str) -> list[dict[str, str]]:
        rows = (
            session.query(MessageRecord)
            .filter(MessageRecord.conversation_id == conversation_id)
            .order_by(MessageRecord.created_at.asc())
            .all()
        )
        return [{"role": r.role, "content": r.content} for r in rows]

    @staticmethod
    def list_conversations(session: Session) -> list[ConversationSummary]:
        convs = (
            session.query(ConversationRecord)
            .order_by(ConversationRecord.updated_at.desc())
            .all()
        )
        result: list[ConversationSummary] = []
        for c in convs:
            count = (
                session.query(MessageRecord)
                .filter(MessageRecord.conversation_id == c.id)
                .count()
            )
            result.append(
                ConversationSummary(
                    id=c.id,
                    title=c.title,
                    message_count=count,
                    created_at=_as_utc(c.created_at),
                    updated_at=_as_utc(c.updated_at),
                )
            )
        return result

    @staticmethod
    def get_conversation_detail(
        session: Session,
        conversation_id: str,
    ) -> Optional[ConversationDetail]:
        conv = session.get(ConversationRecord, conversation_id)
        if conv is None:
            return None
        messages = [
            MessageItem(
                id=m.id,
                role=m.role,  # type: ignore[arg-type]
                content=m.content,
                tool_executions=[
                    ToolExecutionRecord.model_validate(item)
                    for item in json.loads(m.tool_executions_json or "[]")
                ],
                verified_facts=[
                    VerifiedFact.model_validate(item)
                    for item in json.loads(m.verified_facts_json or "[]")
                ],
                limitations=json.loads(m.limitations_json or "[]"),
                created_at=_as_utc(m.created_at),
            )
            for m in conv.messages
        ]
        return ConversationDetail(
            id=conv.id,
            title=conv.title,
            messages=messages,
            created_at=_as_utc(conv.created_at),
            updated_at=_as_utc(conv.updated_at),
        )

    @staticmethod
    def delete_conversation(session: Session, conversation_id: str) -> bool:
        conv = session.get(ConversationRecord, conversation_id)
        if conv is None:
            return False
        session.delete(conv)
        session.flush()
        return True
