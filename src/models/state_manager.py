"""
Conversation state manager and Redis state store.

Validates: Requirements 9.1, 9.2, 9.5
"""

import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Set

from src.models.data_models import ConversationContext, QualificationData, Turn, Intent
from src.models.enums import ConversationPhase, IntentType, EducationLevel, Timeline, BudgetRange
from src.database.redis_manager import RedisManager
from src.data.persistence import DataPersistence

logger = logging.getLogger(__name__)


class RedisStateStore:
    """
    Adapter for Redis state store.
    
    Validates: Requirements 9.1, 9.5
    """
    
    def __init__(self, redis_manager: RedisManager, ttl_seconds: int = 3600):
        """
        Initialize the Redis state store.
        
        Args:
            redis_manager: Initialized RedisManager instance
            ttl_seconds: TTL for session state
        """
        self.redis = redis_manager
        self.ttl = ttl_seconds
        
    async def set(self, key: str, value: Dict[str, Any], ttl: Optional[int] = None) -> None:
        await self.redis.set(key, value, ttl or self.ttl)
        
    async def get(self, key: str) -> Optional[Dict[str, Any]]:
        return await self.redis.get(key)
        
    async def delete(self, key: str) -> bool:
        return await self.redis.delete(key)
        
    async def exists(self, key: str) -> bool:
        return await self.redis.exists(key)


class StateManager:
    """
    Manages session lifecycle, active session contexts, and backup persistence.
    
    Validates: Requirements 9.1, 9.2, 9.5
    """
    
    def __init__(self, state_store: RedisStateStore, db_persistence: Optional[DataPersistence] = None):
        """
        Initialize the state manager.
        
        Args:
            state_store: RedisStateStore adapter instance
            db_persistence: Optional DataPersistence instance for cold storage/history
        """
        self.store = state_store
        self.db = db_persistence
        
    def _context_to_dict(self, ctx: ConversationContext) -> Dict[str, Any]:
        """Serialize a ConversationContext into a JSON-compatible dictionary."""
        # Serialize turns
        turns = []
        for turn in ctx.conversation_history:
            intent_dict = None
            if turn.intent:
                intent_dict = {
                    "intent_type": turn.intent.intent_type.value,
                    "confidence": turn.intent.confidence,
                    "entities": turn.intent.entities
                }
            turns.append({
                "speaker": turn.speaker,
                "text": turn.text,
                "intent": intent_dict,
                "timestamp": turn.timestamp.isoformat(),
                "confidence": turn.confidence,
                "latency_ms": turn.latency_ms
            })
            
        # Serialize qualification data
        qd = ctx.qualification_data
        qd_dict = {
            "session_id": qd.session_id,
            "name": qd.name,
            "email": qd.email,
            "phone": qd.phone,
            "education_level": qd.education_level.value if qd.education_level else None,
            "target_degree": qd.target_degree,
            "target_countries": qd.target_countries,
            "target_universities": qd.target_universities,
            "timeline": qd.timeline.value if qd.timeline else None,
            "intended_start_date": qd.intended_start_date,
            "budget_range": qd.budget_range.value if qd.budget_range else None,
            "primary_concerns": qd.primary_concerns,
            "created_at": qd.created_at.isoformat(),
            "updated_at": qd.updated_at.isoformat()
        }
        
        return {
            "session_id": ctx.session_id,
            "qualification_data": qd_dict,
            "conversation_history": turns,
            "discussed_topics": list(ctx.discussed_topics),
            "raised_objections": list(ctx.raised_objections),
            "addressed_objections": list(ctx.addressed_objections),
            "mentioned_service_tiers": list(ctx.mentioned_service_tiers),
            "current_phase": ctx.current_phase.value,
            "sentiment_score": ctx.sentiment_score,
            "engagement_level": ctx.engagement_level,
            "interruption_count": ctx.interruption_count,
            "started_at": ctx.started_at.isoformat(),
            "last_activity_at": ctx.last_activity_at.isoformat()
        }
        
    def _dict_to_context(self, d: Dict[str, Any]) -> ConversationContext:
        """Deserialize a ConversationContext from a dictionary."""
        # Deserialize qualification data
        qd_dict = d["qualification_data"]
        edu = EducationLevel(qd_dict["education_level"]) if qd_dict["education_level"] else None
        time_enum = Timeline(qd_dict["timeline"]) if qd_dict["timeline"] else None
        bud = BudgetRange(qd_dict["budget_range"]) if qd_dict["budget_range"] else None
        
        qd = QualificationData(
            session_id=qd_dict["session_id"],
            name=qd_dict["name"],
            email=qd_dict["email"],
            phone=qd_dict["phone"],
            education_level=edu,
            target_degree=qd_dict["target_degree"],
            target_countries=qd_dict["target_countries"] or [],
            target_universities=qd_dict["target_universities"] or [],
            timeline=time_enum,
            intended_start_date=qd_dict["intended_start_date"],
            budget_range=bud,
            primary_concerns=qd_dict["primary_concerns"] or [],
            created_at=datetime.fromisoformat(qd_dict["created_at"]),
            updated_at=datetime.fromisoformat(qd_dict["updated_at"])
        )
        
        # Deserialize turns
        turns = []
        for turn_dict in d["conversation_history"]:
            intent_obj = None
            if turn_dict["intent"]:
                it_dict = turn_dict["intent"]
                intent_obj = Intent(
                    intent_type=IntentType(it_dict["intent_type"]),
                    confidence=it_dict["confidence"],
                    entities=it_dict["entities"] or {}
                )
            turns.append(Turn(
                speaker=turn_dict["speaker"],
                text=turn_dict["text"],
                intent=intent_obj,
                timestamp=datetime.fromisoformat(turn_dict["timestamp"]),
                confidence=turn_dict.get("confidence"),
                latency_ms=turn_dict.get("latency_ms")
            ))
            
        ctx = ConversationContext(
            session_id=d["session_id"],
            qualification_data=qd,
            conversation_history=turns,
            discussed_topics=set(d["discussed_topics"]),
            raised_objections=set(d["raised_objections"]),
            addressed_objections=set(d["addressed_objections"]),
            mentioned_service_tiers=set(d["mentioned_service_tiers"]),
            current_phase=ConversationPhase(d["current_phase"]),
            sentiment_score=d["sentiment_score"],
            engagement_level=d["engagement_level"],
            interruption_count=d["interruption_count"],
            started_at=datetime.fromisoformat(d["started_at"]),
            last_activity_at=datetime.fromisoformat(d["last_activity_at"])
        )
        return ctx

    async def create_session(self, session_id: str) -> ConversationContext:
        """
        Create a new session and initialize state store entry.
        
        Args:
            session_id: Session ID
            
        Returns:
            Initialized ConversationContext
        """
        qd = QualificationData(session_id=session_id)
        ctx = ConversationContext(session_id=session_id, qualification_data=qd)
        
        # Save to Redis
        await self.store.set(f"session:{session_id}", self._context_to_dict(ctx))
        
        # Also save placeholder to DB if persistence is available
        if self.db:
            try:
                await self.db.save_qualification_data(qd)
            except Exception as e:
                logger.error(f"Failed to persist initial context in DB: {e}")
                
        return ctx

    async def get_session(self, session_id: str) -> Optional[ConversationContext]:
        """
        Retrieve context from state store, failing over to DB.
        
        Args:
            session_id: Session ID
            
        Returns:
            ConversationContext or None
        """
        # Try Redis
        d = await self.store.get(f"session:{session_id}")
        if d:
            return self._dict_to_context(d)
            
        # Try DB
        if self.db:
            try:
                qd = await self.db.get_qualification_data(session_id)
                if qd:
                    ctx = ConversationContext(session_id=session_id, qualification_data=qd)
                    # Re-cache in Redis
                    await self.store.set(f"session:{session_id}", self._context_to_dict(ctx))
                    return ctx
            except Exception as e:
                logger.error(f"Failed to reload session {session_id} from DB: {e}")
                
        return None

    async def update_session(self, session_id: str, updates: Dict[str, Any]) -> None:
        """
        Update fields in session state.
        
        Args:
            session_id: Session ID
            updates: Dictionary of updates
        """
        ctx = await self.get_session(session_id)
        if not ctx:
            raise ValueError(f"Session {session_id} not found")
            
        for k, v in updates.items():
            if hasattr(ctx, k):
                setattr(ctx, k, v)
                
        ctx.last_activity_at = datetime.utcnow()
        await self.store.set(f"session:{session_id}", self._context_to_dict(ctx))
        
        # Sync qualification data to DB if updated
        if "qualification_data" in updates and self.db:
            try:
                await self.db.save_qualification_data(ctx.qualification_data)
            except Exception as e:
                logger.error(f"Failed to sync updated session to DB: {e}")

    async def delete_session(self, session_id: str) -> None:
        """Delete active session from Redis cache."""
        await self.store.delete(f"session:{session_id}")
        logger.info(f"Deleted session {session_id} from Redis")

    async def persist_session(self, session_id: str) -> None:
        """Force save session context to database persistence."""
        ctx = await self.get_session(session_id)
        if ctx and self.db:
            await self.db.save_qualification_data(ctx.qualification_data)
            logger.info(f"Forced DB persistence for session {session_id}")

    async def get_active_sessions(self) -> List[str]:
        """Get all active Redis session keys."""
        keys = await self.store.redis.keys("session:*")
        return [k.replace("session:", "") for k in keys]
