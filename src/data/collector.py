"""
Qualification data collection coordination and follow-up question generation.

Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 9.6
"""

import logging
from typing import Any, List, Optional

from src.models.data_models import QualificationData
from src.models.enums import BudgetRange, EducationLevel, Timeline
from src.data.validator import DataValidator, ValidationResult
from src.data.persistence import DataPersistence

logger = logging.getLogger(__name__)


class DataCollector:
    """
    Coordinates progressive qualification data collection from prospects.
    
    Uses DataValidator to check inputs and DataPersistence to store them.
    
    Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 9.6
    """
    
    def __init__(self, validator: DataValidator, persistence: Optional[DataPersistence] = None):
        """
        Initialize the data collector.
        
        Args:
            validator: DataValidator instance
            persistence: Optional DataPersistence instance
        """
        self.validator = validator
        self.persistence = persistence
        
    async def collect_field(
        self,
        data: QualificationData,
        field_name: str,
        value: Any
    ) -> ValidationResult:
        """
        Validate, normalize, and update a qualification field.
        
        Args:
            data: QualificationData object to update
            field_name: Field to update
            value: Raw value provided by the prospect
            
        Returns:
            ValidationResult containing status and error message
            
        Validates: Requirements 4.6
        """
        if not hasattr(data, field_name):
            return ValidationResult(
                is_valid=False,
                error_message=f"Unknown qualification field: {field_name}"
            )
            
        result = ValidationResult(is_valid=True, normalized_value=value)
        
        # Validate/Normalize based on field
        if field_name == "email":
            result = self.validator.validate_email(str(value))
            if result.is_valid:
                data.email = result.normalized_value
        elif field_name == "phone":
            result = self.validator.validate_phone(str(value))
            if result.is_valid:
                data.phone = result.normalized_value
        elif field_name == "education_level":
            if isinstance(value, EducationLevel):
                data.education_level = value
            else:
                edu = self.validator.normalize_education_level(str(value))
                data.education_level = edu
                result = ValidationResult(is_valid=edu is not None, normalized_value=edu)
        elif field_name == "timeline":
            if isinstance(value, Timeline):
                data.timeline = value
            else:
                time_enum = self.validator.normalize_timeline(str(value))
                data.timeline = time_enum
                result = ValidationResult(is_valid=time_enum is not None, normalized_value=time_enum)
        elif field_name == "budget_range":
            if isinstance(value, BudgetRange):
                data.budget_range = value
            else:
                bud = self.validator.normalize_budget(str(value))
                data.budget_range = bud
                result = ValidationResult(is_valid=bud is not None, normalized_value=bud)
        elif field_name == "target_countries":
            countries = [self.validator.normalize_country(c.strip()) for c in str(value).split(",") if c.strip()]
            data.target_countries = countries
            result = ValidationResult(is_valid=len(countries) > 0, normalized_value=countries)
        elif field_name == "target_universities":
            unis = [u.strip() for u in str(value).split(",") if u.strip()]
            data.target_universities = unis
            result = ValidationResult(is_valid=len(unis) > 0, normalized_value=unis)
        elif field_name == "primary_concerns":
            concerns = [c.strip() for c in str(value).split(",") if c.strip()]
            data.primary_concerns = concerns
            result = ValidationResult(is_valid=len(concerns) > 0, normalized_value=concerns)
        else:
            # For strings (name, target_degree, intended_start_date)
            setattr(data, field_name, str(value).strip() if value else None)
            
        # Persist if valid and persistence is available
        if result.is_valid and self.persistence:
            try:
                await self.persistence.save_qualification_data(data)
            except Exception as e:
                logger.error(f"Failed to persist updated field: {e}", exc_info=True)
                
        return result

    def get_missing_fields(self, data: QualificationData) -> List[str]:
        """
        Get the list of required fields that are still missing.
        
        Required fields: name, email, education_level, target_degree, timeline
        
        Args:
            data: QualificationData object
            
        Returns:
            List of missing required field names
            
        Validates: Requirements 4.1, 4.2, 4.3, 9.6
        """
        missing = []
        if not data.name:
            missing.append("name")
        if not data.email:
            missing.append("email")
        if not data.education_level:
            missing.append("education_level")
        if not data.target_degree:
            missing.append("target_degree")
        if not data.timeline:
            missing.append("timeline")
        return missing

    def is_qualification_complete(self, data: QualificationData) -> bool:
        """
        Check if all required qualification fields are complete.
        
        Args:
            data: QualificationData object
            
        Returns:
            True if all required fields are complete
            
        Validates: Requirements 9.6
        """
        return data.is_complete()

    def generate_follow_up_question(self, field: str) -> str:
        """
        Generate a natural conversational follow-up question for a missing field.
        
        Args:
            field: Missing field name
            
        Returns:
            A natural question string
            
        Validates: Requirements 4.6
        """
        questions = {
            "name": "First, who do I have the pleasure of speaking with today? Could you please share your name?",
            "email": "Thank you! What is a good email address to send your personalized study abroad resources to?",
            "education_level": "Great. What is your current education level? Are you in high school, or currently pursuing a bachelor's or master's degree?",
            "target_degree": "And what degree program or major are you planning to pursue abroad?",
            "timeline": "When are you planning to start your studies? Are you looking to apply immediately, or are you just exploring your options?",
            "phone": "Could you share your phone number so we can easily reach out regarding your applications?",
            "target_countries": "Which countries are you planning to target for your education abroad?",
            "target_universities": "Are there any specific universities you already have in mind?",
            "intended_start_date": "Do you have a specific start date or intake season in mind?",
            "budget_range": "What is your estimated budget for consulting and application services?",
            "primary_concerns": "What would you say is your primary concern or challenge about studying abroad?"
        }
        return questions.get(field, "Could you tell me more about your study abroad plans?")
