"""
CRM service abstract interfaces and data structures.

Validates: Requirements 8.7
"""

import abc
from src.models.data_models import QualificationData, Activity


class CRMService(abc.ABC):
    """
    Abstract interface for CRM lead sync and activity tracking.
    
    Validates: Requirements 8.7
    """
    
    @abc.abstractmethod
    async def create_lead(self, qualification_data: QualificationData) -> str:
        """
        Create a new lead in the CRM using complete qualification data.
        
        Args:
            qualification_data: Prospect's collected qualification details
            
        Returns:
            CRM Lead ID
        """
        pass
        
    @abc.abstractmethod
    async def update_lead(self, crm_lead_id: str, updates: dict) -> None:
        """
        Update specific fields on an existing CRM lead.
        
        Args:
            crm_lead_id: Identifier of the CRM lead
            updates: Dictionary of fields to update
        """
        pass
        
    @abc.abstractmethod
    async def add_activity(self, crm_lead_id: str, activity: Activity) -> None:
        """
        Log call notes, outcome, or meeting info as a lead activity.
        
        Args:
            crm_lead_id: Identifier of the CRM lead
            activity: Details of the activity
        """
        pass
        
    @abc.abstractmethod
    async def assign_to_sales_exec(self, crm_lead_id: str, sales_exec_id: str) -> None:
        """
        Assign lead ownership to a sales executive.
        
        Args:
            crm_lead_id: Identifier of the CRM lead
            sales_exec_id: Identifier of the sales executive
        """
        pass
