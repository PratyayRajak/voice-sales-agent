"""
CRM adapter implementation with automated retry and fallback capability.

Validates: Requirements 8.7
"""

import os
import asyncio
import logging
from typing import Dict, Any, Optional

import aiohttp

from src.models.data_models import QualificationData, Activity
from .crm_service import CRMService

logger = logging.getLogger(__name__)


class CRMAdapter(CRMService):
    """
    Implements REST API interactions with the CRM.
    
    Includes automated 3x retry policy with exponential backoff (1s, 2s, 4s).
    
    Validates: Requirements 8.7
    """
    
    def __init__(self, api_url: Optional[str] = None, api_key: Optional[str] = None, use_simulator: bool = True):
        """
        Initialize the CRM adapter.
        
        Args:
            api_url: API Endpoint
            api_key: Secret API Key
            use_simulator: Enable simulated response behavior
        """
        self.api_url = api_url or os.getenv("CRM_API_URL", "https://api.ambitiocrm.com/v1")
        self.api_key = api_key or os.getenv("CRM_API_KEY")
        self.is_simulator = use_simulator or not self.api_key
        
        if self.is_simulator:
            logger.info("CRM Adapter initialized in SIMULATION mode.")
        else:
            logger.info("CRM Adapter initialized in API mode.")
            
    async def _execute_with_retry(self, operation_name: str, func, *args, **kwargs):
        """Execute a call with 3 retries and exponential backoff (1s, 2s, 4s)."""
        retries = 3
        delay = 1.0
        
        for attempt in range(1, retries + 1):
            try:
                # In simulation mode, we simulate a successful async call
                if self.is_simulator:
                    await asyncio.sleep(0.05)  # Quick mock latency
                    return await func(*args, **kwargs)
                else:
                    return await func(*args, **kwargs)
            except Exception as e:
                logger.warning(
                    f"CRM operation '{operation_name}' failed on attempt {attempt}/{retries}. "
                    f"Error: {e}. Retrying in {delay}s..."
                )
                if attempt == retries:
                    logger.error(f"CRM operation '{operation_name}' failed permanently after {retries} retries.")
                    raise
                await asyncio.sleep(delay)
                delay *= 2.0

    async def create_lead(self, qualification_data: QualificationData) -> str:
        """
        Create lead in CRM.
        
        Validates: Requirements 8.7
        """
        async def _create():
            if not self.is_simulator:
                payload = self._qualification_to_payload(qualification_data)
                response = await self._request("POST", "/leads", json=payload)
                lead_id = (
                    response.get("id")
                    or response.get("lead_id")
                    or response.get("crm_lead_id")
                )
                if not lead_id:
                    raise RuntimeError(f"CRM create lead response did not include an id: {response}")
                logger.info(f"Successfully synced lead to CRM: {lead_id}")
                return str(lead_id)

            lead_id = f"lead_{qualification_data.session_id[:8]}"
            logger.info(f"Successfully synced lead to CRM: {lead_id}")
            return lead_id
            
        return await self._execute_with_retry("create_lead", _create)

    async def update_lead(self, crm_lead_id: str, updates: dict) -> None:
        """
        Update lead fields in CRM.
        
        Validates: Requirements 8.7
        """
        async def _update():
            if not self.is_simulator:
                await self._request("PATCH", f"/leads/{crm_lead_id}", json=updates)
            logger.info(f"Updated CRM lead {crm_lead_id} with updates: {updates}")
            
        await self._execute_with_retry("update_lead", _update)

    async def add_activity(self, crm_lead_id: str, activity: Activity) -> None:
        """
        Log call notes or scheduled appointment to CRM.
        
        Validates: Requirements 8.7
        """
        async def _add():
            if not self.is_simulator:
                await self._request(
                    "POST",
                    f"/leads/{crm_lead_id}/activities",
                    json={
                        "activity_type": activity.activity_type,
                        "timestamp": activity.timestamp.isoformat(),
                        "notes": activity.notes,
                        "conversation_transcript": activity.conversation_transcript,
                        "sentiment_score": activity.sentiment_score,
                    },
                )
            logger.info(
                f"Added activity '{activity.activity_type}' to CRM lead {crm_lead_id}. "
                f"Notes: {activity.notes}"
            )
            
        await self._execute_with_retry("add_activity", _add)

    async def assign_to_sales_exec(self, crm_lead_id: str, sales_exec_id: str) -> None:
        """
        Assign lead to executive.
        
        Validates: Requirements 8.7
        """
        async def _assign():
            if not self.is_simulator:
                await self._request(
                    "POST",
                    f"/leads/{crm_lead_id}/assignment",
                    json={"sales_exec_id": sales_exec_id},
                )
            logger.info(f"Assigned CRM lead {crm_lead_id} to sales executive {sales_exec_id}")
            
        await self._execute_with_retry("assign_to_sales_exec", _assign)

    async def _request(self, method: str, path: str, json: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Call the configured CRM REST API."""
        if not self.api_key:
            raise RuntimeError("CRM_API_KEY is required when simulator mode is disabled")

        url = f"{self.api_url.rstrip('/')}/{path.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
            async with session.request(method, url, headers=headers, json=json) as response:
                text = await response.text()
                if response.status >= 400:
                    raise RuntimeError(
                        f"CRM API {method} {path} failed with status {response.status}: {text[:300]}"
                    )
                if not text:
                    return {}
                try:
                    return await response.json()
                except Exception:
                    return {"raw": text}

    def _qualification_to_payload(self, data: QualificationData) -> Dict[str, Any]:
        """Convert QualificationData into a generic CRM lead payload."""
        return {
            "external_id": data.session_id,
            "name": data.name,
            "email": data.email,
            "phone": data.phone,
            "education_level": data.education_level.value if data.education_level else None,
            "target_degree": data.target_degree,
            "target_countries": data.target_countries,
            "target_universities": data.target_universities,
            "timeline": data.timeline.value if data.timeline else None,
            "intended_start_date": data.intended_start_date,
            "budget_range": data.budget_range.value if data.budget_range else None,
            "primary_concerns": data.primary_concerns,
        }
