"""
Database persistence for prospect qualification data with encryption at rest.

Validates: Requirements 4.7, 13.3
"""

import base64
import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from src.models.data_models import QualificationData
from src.models.enums import BudgetRange, EducationLevel, Timeline
from src.database.postgres_manager import PostgresManager

logger = logging.getLogger(__name__)


class DataPersistence:
    """
    Handles secure database persistence for qualification data.
    
    Encrypts sensitive fields (name, email, phone) at rest using AES-256.
    
    Validates: Requirements 4.7, 13.3
    """
    
    def __init__(self, postgres_manager: PostgresManager, secret_key: Optional[str] = None):
        """
        Initialize the persistence layer.
        
        Args:
            postgres_manager: PostgreSQL database manager
            secret_key: Secret key for encryption/decryption
        """
        self.db = postgres_manager
        
        # Derive a secure 32-byte key for AES-256 (Fernet)
        secret = secret_key or os.getenv("SECRET_KEY", "ambitio_secure_default_key_change_in_prod")
        salt = b"ambitio_salt_fixed_salt_for_key_derivation"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000
        )
        derived_key = base64.urlsafe_b64encode(kdf.derive(secret.encode()))
        self.cipher = Fernet(derived_key)
    
    def _encrypt(self, val: Optional[str]) -> Optional[str]:
        """Encrypt a string field if it is not None."""
        if val is None:
            return None
        return self.cipher.encrypt(val.encode()).decode()
    
    def _decrypt(self, val: Optional[str]) -> Optional[str]:
        """Decrypt an encrypted string field if it is not None."""
        if val is None:
            return None
        try:
            return self.cipher.decrypt(val.encode()).decode()
        except Exception as e:
            logger.error(f"Failed to decrypt field value: {e}")
            return None

    async def save_qualification_data(self, data: QualificationData) -> str:
        """
        Save qualification data to the database (insert or update).
        
        Args:
            data: QualificationData object to save
            
        Returns:
            session_id
            
        Validates: Requirements 4.7, 13.3
        """
        query = """
            INSERT INTO qualification_data (
                session_id, name, email, phone, education_level, target_degree,
                target_countries, target_universities, timeline, intended_start_date,
                budget_range, primary_concerns, created_at, updated_at
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14
            )
            ON CONFLICT (session_id) DO UPDATE SET
                name = EXCLUDED.name,
                email = EXCLUDED.email,
                phone = EXCLUDED.phone,
                education_level = EXCLUDED.education_level,
                target_degree = EXCLUDED.target_degree,
                target_countries = EXCLUDED.target_countries,
                target_universities = EXCLUDED.target_universities,
                timeline = EXCLUDED.timeline,
                intended_start_date = EXCLUDED.intended_start_date,
                budget_range = EXCLUDED.budget_range,
                primary_concerns = EXCLUDED.primary_concerns,
                updated_at = NOW();
        """
        
        # Encrypt sensitive fields
        enc_name = self._encrypt(data.name)
        enc_email = self._encrypt(data.email)
        enc_phone = self._encrypt(data.phone)
        
        # Enums to strings
        edu_level = data.education_level.value if data.education_level else None
        timeline_str = data.timeline.value if data.timeline else None
        budget_str = data.budget_range.value if data.budget_range else None
        
        await self.db.execute(
            query,
            data.session_id,
            enc_name,
            enc_email,
            enc_phone,
            edu_level,
            data.target_degree,
            data.target_countries,
            data.target_universities,
            timeline_str,
            data.intended_start_date,
            budget_str,
            data.primary_concerns,
            data.created_at,
            datetime.utcnow()
        )
        logger.info(f"Saved/Updated qualification data for session {data.session_id}")
        return data.session_id

    async def update_qualification_data(self, session_id: str, updates: Dict[str, Any]) -> None:
        """
        Update specific fields of qualification data for a session.
        
        Args:
            session_id: Session ID
            updates: Dictionary of fields to update
        """
        if not updates:
            return
            
        set_clauses = []
        params = [session_id]
        param_idx = 2
        
        for k, v in updates.items():
            # Encrypt sensitive fields
            if k in ("name", "email", "phone"):
                val = self._encrypt(v) if v is not None else None
            # Enum conversion
            elif k == "education_level" and isinstance(v, EducationLevel):
                val = v.value
            elif k == "timeline" and isinstance(v, Timeline):
                val = v.value
            elif k == "budget_range" and isinstance(v, BudgetRange):
                val = v.value
            else:
                val = v
                
            set_clauses.append(f"{k} = ${param_idx}")
            params.append(val)
            param_idx += 1
            
        query = f"""
            UPDATE qualification_data 
            SET {", ".join(set_clauses)}, updated_at = NOW()
            WHERE session_id = $1;
        """
        await self.db.execute(query, *params)
        logger.info(f"Updated fields {list(updates.keys())} for session {session_id}")

    async def get_qualification_data(self, session_id: str) -> Optional[QualificationData]:
        """
        Retrieve and decrypt qualification data for a session.
        
        Args:
            session_id: Session ID
            
        Returns:
            QualificationData object or None if not found
            
        Validates: Requirements 4.7, 13.3
        """
        query = """
            SELECT * FROM qualification_data WHERE session_id = $1;
        """
        record = await self.db.fetchrow(query, session_id)
        if not record:
            return None
            
        # Decrypt fields
        dec_name = self._decrypt(record["name"])
        dec_email = self._decrypt(record["email"])
        dec_phone = self._decrypt(record["phone"])
        
        # String to Enums
        edu_level = EducationLevel(record["education_level"]) if record["education_level"] else None
        timeline_enum = Timeline(record["timeline"]) if record["timeline"] else None
        budget_enum = BudgetRange(record["budget_range"]) if record["budget_range"] else None
        
        return QualificationData(
            session_id=record["session_id"],
            name=dec_name,
            email=dec_email,
            phone=dec_phone,
            education_level=edu_level,
            target_degree=record["target_degree"],
            target_countries=record["target_countries"] or [],
            target_universities=record["target_universities"] or [],
            timeline=timeline_enum,
            intended_start_date=record["intended_start_date"],
            budget_range=budget_enum,
            primary_concerns=record["primary_concerns"] or [],
            created_at=record["created_at"],
            updated_at=record["updated_at"]
        )
