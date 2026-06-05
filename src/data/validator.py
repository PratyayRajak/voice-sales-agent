"""
Data validation and normalization for prospect information.

Validates: Requirements 4.6, 12.2
"""

import re
from dataclasses import dataclass
from typing import Optional, Tuple

from src.models.enums import BudgetRange, EducationLevel, Timeline


@dataclass
class ValidationResult:
    """Result of a validation operation."""
    is_valid: bool
    normalized_value: Optional[str] = None
    error_message: Optional[str] = None


class DataValidator:
    """
    Validates and normalizes prospect qualification data.
    
    Validates: Requirements 4.6, 12.2
    """
    
    # Email regex pattern (RFC 5322 simplified)
    EMAIL_PATTERN = re.compile(
        r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    )
    
    # Phone number pattern - supports international formats
    # Matches: +1234567890, +1-234-567-8900, (123) 456-7890, etc.
    PHONE_PATTERN = re.compile(
        r'^\+?[\d\s\-\(\)]{10,20}$'
    )
    
    # Country name mappings for normalization
    COUNTRY_MAPPINGS = {
        # United States variations
        'usa': 'United States',
        'us': 'United States',
        'united states': 'United States',
        'united states of america': 'United States',
        'america': 'United States',
        'u.s.': 'United States',
        'u.s.a.': 'United States',
        
        # United Kingdom variations
        'uk': 'United Kingdom',
        'united kingdom': 'United Kingdom',
        'great britain': 'United Kingdom',
        'britain': 'United Kingdom',
        'england': 'United Kingdom',
        'u.k.': 'United Kingdom',
        
        # Canada
        'canada': 'Canada',
        'ca': 'Canada',
        
        # Australia
        'australia': 'Australia',
        'aus': 'Australia',
        'au': 'Australia',
        
        # Germany
        'germany': 'Germany',
        'deutschland': 'Germany',
        'de': 'Germany',
        
        # France
        'france': 'France',
        'fr': 'France',
        
        # India
        'india': 'India',
        'in': 'India',
        'bharat': 'India',
        
        # China
        'china': 'China',
        'prc': 'China',
        'peoples republic of china': 'China',
        'cn': 'China',
        
        # Japan
        'japan': 'Japan',
        'jp': 'Japan',
        'nippon': 'Japan',
        
        # South Korea
        'south korea': 'South Korea',
        'korea': 'South Korea',
        'republic of korea': 'South Korea',
        'kr': 'South Korea',
        
        # Singapore
        'singapore': 'Singapore',
        'sg': 'Singapore',
        
        # Netherlands
        'netherlands': 'Netherlands',
        'holland': 'Netherlands',
        'nl': 'Netherlands',
        
        # Switzerland
        'switzerland': 'Switzerland',
        'ch': 'Switzerland',
        
        # Sweden
        'sweden': 'Sweden',
        'se': 'Sweden',
        
        # Spain
        'spain': 'Spain',
        'es': 'Spain',
        'espana': 'Spain',
        
        # Italy
        'italy': 'Italy',
        'it': 'Italy',
        'italia': 'Italy',
    }
    
    # Timeline keyword mappings
    TIMELINE_KEYWORDS = {
        Timeline.IMMEDIATE: [
            'immediate', 'immediately', 'asap', 'as soon as possible',
            'right now', 'now', 'urgent', 'this month', 'next month'
        ],
        Timeline.THREE_MONTHS: [
            'three months', '3 months', 'quarter', 'this quarter',
            'next quarter', '90 days'
        ],
        Timeline.SIX_MONTHS: [
            'six months', '6 months', 'half year', 'half a year',
            'this year', 'by end of year'
        ],
        Timeline.ONE_YEAR: [
            'one year', '1 year', 'a year', 'next year', 'year',
            '12 months', 'twelve months'
        ],
        Timeline.EXPLORING: [
            'exploring', 'just looking', 'not sure', 'maybe',
            'thinking about', 'considering', 'researching',
            'no rush', 'flexible', 'undecided'
        ]
    }
    
    # Budget keyword mappings
    BUDGET_KEYWORDS = {
        BudgetRange.UNDER_1K: [
            'under 1000', 'less than 1000', 'below 1000',
            'under 1k', 'less than 1k', 'under $1000',
            'cheap', 'affordable', 'minimal'
        ],
        BudgetRange.ONE_K_TO_3K: [
            '1000 to 3000', '1k to 3k', '1-3k', '1000-3000',
            'between 1000 and 3000', 'around 2000', '2k',
            'couple thousand', 'few thousand'
        ],
        BudgetRange.THREE_K_TO_5K: [
            '3000 to 5000', '3k to 5k', '3-5k', '3000-5000',
            'between 3000 and 5000', 'around 4000', '4k'
        ],
        BudgetRange.FIVE_K_PLUS: [
            'over 5000', 'more than 5000', 'above 5000',
            'over 5k', '5k plus', '5k+', 'premium',
            'high end', 'no limit', 'whatever it takes'
        ],
        BudgetRange.NOT_SURE: [
            'not sure', 'dont know', "don't know", 'unsure',
            'no idea', 'havent thought', "haven't thought",
            'need to check', 'depends', 'flexible'
        ]
    }
    
    def validate_email(self, email: str) -> ValidationResult:
        """
        Validate and normalize an email address.
        
        Args:
            email: Email address to validate
            
        Returns:
            ValidationResult with validation status and normalized email
            
        Validates: Requirements 4.6, 12.2
        """
        if not email:
            return ValidationResult(
                is_valid=False,
                error_message="Email address is required"
            )
        
        # Normalize: strip whitespace and convert to lowercase
        normalized = email.strip().lower()
        
        # Validate format
        if not self.EMAIL_PATTERN.match(normalized):
            return ValidationResult(
                is_valid=False,
                error_message="Invalid email format"
            )
        
        return ValidationResult(
            is_valid=True,
            normalized_value=normalized
        )
    
    def validate_phone(self, phone: str) -> ValidationResult:
        """
        Validate and normalize a phone number with international format support.
        
        Supports various formats:
        - +1234567890
        - +1-234-567-8900
        - (123) 456-7890
        - 123-456-7890
        - 1234567890
        
        Args:
            phone: Phone number to validate
            
        Returns:
            ValidationResult with validation status and normalized phone
            
        Validates: Requirements 4.6, 12.2
        """
        if not phone:
            return ValidationResult(
                is_valid=False,
                error_message="Phone number is required"
            )
        
        # Normalize: strip whitespace
        normalized = phone.strip()
        
        # Extract digits only for validation
        digits_only = re.sub(r'[^\d+]', '', normalized)
        
        # Ensure we have at least 10 digits (excluding country code +)
        digit_count = len(digits_only.replace('+', ''))
        if digit_count < 10:
            return ValidationResult(
                is_valid=False,
                error_message="Phone number must have at least 10 digits"
            )
        
        # Validate format
        if not self.PHONE_PATTERN.match(normalized):
            return ValidationResult(
                is_valid=False,
                error_message="Invalid phone number format"
            )
        
        return ValidationResult(
            is_valid=True,
            normalized_value=digits_only
        )
    
    def normalize_country(self, country: str) -> str:
        """
        Normalize country names to standardized format.
        
        Converts various country name formats (abbreviations, alternate names)
        to a standardized country name.
        
        Args:
            country: Country name or abbreviation
            
        Returns:
            Standardized country name, or original input if no mapping found
            
        Validates: Requirements 4.6, 12.2
        """
        if not country:
            return country
        
        # Normalize: strip whitespace, convert to lowercase
        normalized_key = country.strip().lower()
        
        # Look up in mappings
        return self.COUNTRY_MAPPINGS.get(normalized_key, country.strip().title())
    
    def normalize_timeline(self, timeline_text: str) -> Optional[Timeline]:
        """
        Convert free-form timeline text to Timeline enum.
        
        Analyzes the text for keywords and phrases to determine the
        appropriate timeline category.
        
        Args:
            timeline_text: Free-form text describing timeline
            
        Returns:
            Timeline enum value, or None if no match found
            
        Validates: Requirements 4.6, 12.2
        """
        if not timeline_text:
            return None
        
        # Normalize: strip whitespace, convert to lowercase
        normalized = timeline_text.strip().lower()
        
        # Check each timeline category for keyword matches
        for timeline_enum, keywords in self.TIMELINE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in normalized:
                    return timeline_enum
        
        # Default to EXPLORING if no clear match
        return Timeline.EXPLORING
    
    def normalize_budget(self, budget_text: str) -> Optional[BudgetRange]:
        """
        Convert budget descriptions to BudgetRange enum.
        
        Analyzes the text for keywords, phrases, and numeric values to
        determine the appropriate budget range category.
        
        Args:
            budget_text: Free-form text describing budget
            
        Returns:
            BudgetRange enum value, or None if no match found
            
        Validates: Requirements 4.6, 12.2
        """
        if not budget_text:
            return None
        
        # Normalize: strip whitespace, convert to lowercase
        normalized = budget_text.strip().lower()
        
        # Check each budget category for keyword matches
        for budget_enum, keywords in self.BUDGET_KEYWORDS.items():
            for keyword in keywords:
                if keyword in normalized:
                    return budget_enum
        
        # Try to extract numeric values
        # Look for patterns like "$1000", "1000", "1k", etc.
        numeric_match = re.search(r'(\d+(?:,\d{3})*(?:\.\d+)?)\s*k?', normalized)
        if numeric_match:
            value_str = numeric_match.group(1).replace(',', '')
            try:
                value = float(value_str)
                
                # Check if 'k' suffix is present
                if 'k' in normalized[numeric_match.end()-1:numeric_match.end()+1]:
                    value *= 1000
                
                # Categorize based on value
                if value < 1000:
                    return BudgetRange.UNDER_1K
                elif value < 3000:
                    return BudgetRange.ONE_K_TO_3K
                elif value < 5000:
                    return BudgetRange.THREE_K_TO_5K
                else:
                    return BudgetRange.FIVE_K_PLUS
            except ValueError:
                pass
        
        # Default to NOT_SURE if no clear match
        return BudgetRange.NOT_SURE
    
    def normalize_education_level(self, education_text: str) -> Optional[EducationLevel]:
        """
        Convert education level description to EducationLevel enum.
        
        Args:
            education_text: Free-form education level description
            
        Returns:
            EducationLevel enum value or None if cannot be determined
            
        Validates: Requirements 12.2
        """
        if not education_text:
            return None
        
        text_lower = education_text.strip().lower()
        
        # High school keywords (check first for specific patterns)
        if any(keyword in text_lower for keyword in [
            "high school", "secondary", "12th", "grade 12", "diploma"
        ]):
            return EducationLevel.HIGH_SCHOOL
        
        # Master's keywords - check for specific degree abbreviations and terms
        if any(keyword in text_lower for keyword in [
            "master", "masters", "mba", "msc"
        ]):
            return EducationLevel.MASTERS
        
        # Check for MS or MA (common master's abbreviations)
        # Need to be careful with "ms" appearing in other words
        words = text_lower.split()
        if any(word in ["ms", "ma"] for word in words):
            return EducationLevel.MASTERS
        
        # Check for graduate/grad with context (not undergraduate/undergrad)
        if "undergrad" not in text_lower:
            if "graduate" in text_lower or text_lower.strip() == "grad":
                return EducationLevel.MASTERS
        
        # Bachelor's keywords
        if any(keyword in text_lower for keyword in [
            "bachelor", "bachelors", "undergraduate", "undergrad", "bs", "ba", "bsc"
        ]):
            return EducationLevel.BACHELORS
        
        # Default to OTHER
        return EducationLevel.OTHER
