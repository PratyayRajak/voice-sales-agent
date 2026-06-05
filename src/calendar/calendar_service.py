"""
Calendar service abstract interfaces and data structures.

Validates: Requirements 8.2, 8.3, 8.4, 8.5
"""

import abc
from datetime import datetime, timedelta
from typing import List, Optional
from src.models.data_models import Appointment


class CalendarService(abc.ABC):
    """
    Abstract interface for booking and checking sales call appointments.
    
    Validates: Requirements 8.2, 8.3, 8.4, 8.5
    """
    
    @abc.abstractmethod
    async def get_available_slots(
        self,
        sales_exec_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[datetime]:
        """
        Retrieve available meeting start times for a sales executive.
        
        Args:
            sales_exec_id: Identifier of the sales executive
            start_date: Search start date
            end_date: Search end date
            
        Returns:
            List of available datetime objects
        """
        pass
        
    @abc.abstractmethod
    async def book_appointment(self, appointment: Appointment) -> str:
        """
        Book a meeting slot.
        
        Args:
            appointment: Appointment details
            
        Returns:
            Meeting identifier or meeting link
        """
        pass
        
    @abc.abstractmethod
    async def send_invitation(self, appointment: Appointment) -> None:
        """
        Send meeting invites to prospect and sales executive.
        
        Args:
            appointment: The booked appointment details
        """
        pass
        
    @abc.abstractmethod
    async def cancel_appointment(self, appointment_id: str) -> None:
        """
        Cancel a meeting.
        
        Args:
            appointment_id: Identifier of the meeting
        """
        pass
