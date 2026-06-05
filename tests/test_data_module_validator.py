"""
Unit tests for DataValidator class in src.data.validator module.

Tests validation and normalization of prospect qualification data.
Validates: Requirements 4.6, 12.2
"""

import pytest

from src.data.validator import DataValidator, ValidationResult
from src.models.enums import BudgetRange, EducationLevel, Timeline


class TestEmailValidation:
    """Test email validation functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = DataValidator()
    
    def test_valid_email_simple(self):
        """Test validation of simple valid email."""
        result = self.validator.validate_email("user@example.com")
        assert result.is_valid is True
        assert result.normalized_value == "user@example.com"
        assert result.error_message is None
    
    def test_valid_email_with_subdomain(self):
        """Test validation of email with subdomain."""
        result = self.validator.validate_email("user@mail.example.com")
        assert result.is_valid is True
        assert result.normalized_value == "user@mail.example.com"
    
    def test_valid_email_with_plus(self):
        """Test validation of email with plus sign."""
        result = self.validator.validate_email("user+tag@example.com")
        assert result.is_valid is True
        assert result.normalized_value == "user+tag@example.com"
    
    def test_valid_email_with_dots(self):
        """Test validation of email with dots in local part."""
        result = self.validator.validate_email("first.last@example.com")
        assert result.is_valid is True
        assert result.normalized_value == "first.last@example.com"
    
    def test_email_normalization_uppercase(self):
        """Test that uppercase emails are normalized to lowercase."""
        result = self.validator.validate_email("USER@EXAMPLE.COM")
        assert result.is_valid is True
        assert result.normalized_value == "user@example.com"
    
    def test_email_normalization_whitespace(self):
        """Test that whitespace is stripped from emails."""
        result = self.validator.validate_email("  user@example.com  ")
        assert result.is_valid is True
        assert result.normalized_value == "user@example.com"
    
    def test_invalid_email_no_at(self):
        """Test rejection of email without @ symbol."""
        result = self.validator.validate_email("userexample.com")
        assert result.is_valid is False
        assert result.error_message == "Invalid email format"
    
    def test_invalid_email_no_domain(self):
        """Test rejection of email without domain."""
        result = self.validator.validate_email("user@")
        assert result.is_valid is False
        assert result.error_message == "Invalid email format"
    
    def test_invalid_email_no_tld(self):
        """Test rejection of email without TLD."""
        result = self.validator.validate_email("user@example")
        assert result.is_valid is False
        assert result.error_message == "Invalid email format"
    
    def test_invalid_email_empty(self):
        """Test rejection of empty email."""
        result = self.validator.validate_email("")
        assert result.is_valid is False
        assert result.error_message == "Email address is required"
    
    def test_invalid_email_spaces_in_local(self):
        """Test rejection of email with spaces in local part."""
        result = self.validator.validate_email("user name@example.com")
        assert result.is_valid is False
        assert result.error_message == "Invalid email format"


class TestPhoneValidation:
    """Test phone number validation functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = DataValidator()
    
    def test_valid_phone_international(self):
        """Test validation of international format phone."""
        result = self.validator.validate_phone("+1234567890")
        assert result.is_valid is True
        assert result.normalized_value == "+1234567890"
    
    def test_valid_phone_with_dashes(self):
        """Test validation of phone with dashes."""
        result = self.validator.validate_phone("+1-234-567-8900")
        assert result.is_valid is True
        assert result.normalized_value == "+12345678900"
    
    def test_valid_phone_with_parentheses(self):
        """Test validation of phone with parentheses."""
        result = self.validator.validate_phone("(123) 456-7890")
        assert result.is_valid is True
        assert result.normalized_value == "1234567890"
    
    def test_valid_phone_with_spaces(self):
        """Test validation of phone with spaces."""
        result = self.validator.validate_phone("+1 234 567 8900")
        assert result.is_valid is True
        assert result.normalized_value == "+12345678900"
    
    def test_valid_phone_digits_only(self):
        """Test validation of phone with digits only."""
        result = self.validator.validate_phone("1234567890")
        assert result.is_valid is True
        assert result.normalized_value == "1234567890"
    
    def test_valid_phone_long_international(self):
        """Test validation of long international phone."""
        result = self.validator.validate_phone("+44 20 1234 5678")
        assert result.is_valid is True
        assert result.normalized_value == "+442012345678"
    
    def test_phone_normalization_whitespace(self):
        """Test that whitespace is stripped from phone."""
        result = self.validator.validate_phone("  +1234567890  ")
        assert result.is_valid is True
        assert result.normalized_value == "+1234567890"
    
    def test_invalid_phone_too_short(self):
        """Test rejection of phone with too few digits."""
        result = self.validator.validate_phone("123456")
        assert result.is_valid is False
        assert result.error_message == "Phone number must have at least 10 digits"
    
    def test_invalid_phone_letters(self):
        """Test rejection of phone with letters."""
        result = self.validator.validate_phone("123-456-ABCD")
        assert result.is_valid is False
        # Letters are stripped, leaving too few digits
        assert result.error_message == "Phone number must have at least 10 digits"
    
    def test_invalid_phone_empty(self):
        """Test rejection of empty phone."""
        result = self.validator.validate_phone("")
        assert result.is_valid is False
        assert result.error_message == "Phone number is required"
    
    def test_invalid_phone_special_chars(self):
        """Test rejection of phone with invalid special characters."""
        result = self.validator.validate_phone("123-456-7890#123")
        assert result.is_valid is False
        assert result.error_message == "Invalid phone number format"


class TestCountryNormalization:
    """Test country name normalization functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = DataValidator()
    
    def test_normalize_usa_variations(self):
        """Test normalization of USA variations."""
        assert self.validator.normalize_country("USA") == "United States"
        assert self.validator.normalize_country("US") == "United States"
        assert self.validator.normalize_country("United States") == "United States"
        assert self.validator.normalize_country("America") == "United States"
        assert self.validator.normalize_country("U.S.A.") == "United States"
    
    def test_normalize_uk_variations(self):
        """Test normalization of UK variations."""
        assert self.validator.normalize_country("UK") == "United Kingdom"
        assert self.validator.normalize_country("United Kingdom") == "United Kingdom"
        assert self.validator.normalize_country("Great Britain") == "United Kingdom"
        assert self.validator.normalize_country("England") == "United Kingdom"
    
    def test_normalize_canada(self):
        """Test normalization of Canada."""
        assert self.validator.normalize_country("Canada") == "Canada"
        assert self.validator.normalize_country("CA") == "Canada"
    
    def test_normalize_australia(self):
        """Test normalization of Australia."""
        assert self.validator.normalize_country("Australia") == "Australia"
        assert self.validator.normalize_country("AUS") == "Australia"
        assert self.validator.normalize_country("AU") == "Australia"
    
    def test_normalize_germany(self):
        """Test normalization of Germany."""
        assert self.validator.normalize_country("Germany") == "Germany"
        assert self.validator.normalize_country("Deutschland") == "Germany"
        assert self.validator.normalize_country("DE") == "Germany"
    
    def test_normalize_india(self):
        """Test normalization of India."""
        assert self.validator.normalize_country("India") == "India"
        assert self.validator.normalize_country("IN") == "India"
        assert self.validator.normalize_country("Bharat") == "India"
    
    def test_normalize_china(self):
        """Test normalization of China."""
        assert self.validator.normalize_country("China") == "China"
        assert self.validator.normalize_country("PRC") == "China"
        assert self.validator.normalize_country("CN") == "China"
    
    def test_normalize_case_insensitive(self):
        """Test that normalization is case-insensitive."""
        assert self.validator.normalize_country("usa") == "United States"
        assert self.validator.normalize_country("UsA") == "United States"
        assert self.validator.normalize_country("CANADA") == "Canada"
    
    def test_normalize_whitespace(self):
        """Test that whitespace is handled correctly."""
        assert self.validator.normalize_country("  USA  ") == "United States"
        assert self.validator.normalize_country("  Canada  ") == "Canada"
    
    def test_normalize_unknown_country(self):
        """Test that unknown countries are title-cased."""
        assert self.validator.normalize_country("New Zealand") == "New Zealand"
        assert self.validator.normalize_country("brazil") == "Brazil"
    
    def test_normalize_empty_country(self):
        """Test that empty country returns empty."""
        assert self.validator.normalize_country("") == ""
        assert self.validator.normalize_country(None) is None


class TestTimelineNormalization:
    """Test timeline normalization functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = DataValidator()
    
    def test_normalize_immediate(self):
        """Test normalization of immediate timeline."""
        assert self.validator.normalize_timeline("immediate") == Timeline.IMMEDIATE
        assert self.validator.normalize_timeline("ASAP") == Timeline.IMMEDIATE
        assert self.validator.normalize_timeline("as soon as possible") == Timeline.IMMEDIATE
        assert self.validator.normalize_timeline("right now") == Timeline.IMMEDIATE
        assert self.validator.normalize_timeline("I need it now") == Timeline.IMMEDIATE
    
    def test_normalize_three_months(self):
        """Test normalization of three months timeline."""
        assert self.validator.normalize_timeline("three months") == Timeline.THREE_MONTHS
        assert self.validator.normalize_timeline("3 months") == Timeline.THREE_MONTHS
        assert self.validator.normalize_timeline("this quarter") == Timeline.THREE_MONTHS
        assert self.validator.normalize_timeline("in 90 days") == Timeline.THREE_MONTHS
    
    def test_normalize_six_months(self):
        """Test normalization of six months timeline."""
        assert self.validator.normalize_timeline("six months") == Timeline.SIX_MONTHS
        assert self.validator.normalize_timeline("6 months") == Timeline.SIX_MONTHS
        assert self.validator.normalize_timeline("half a year") == Timeline.SIX_MONTHS
        assert self.validator.normalize_timeline("by end of year") == Timeline.SIX_MONTHS
    
    def test_normalize_one_year(self):
        """Test normalization of one year timeline."""
        assert self.validator.normalize_timeline("one year") == Timeline.ONE_YEAR
        assert self.validator.normalize_timeline("1 year") == Timeline.ONE_YEAR
        assert self.validator.normalize_timeline("next year") == Timeline.ONE_YEAR
        assert self.validator.normalize_timeline("12 months") == Timeline.ONE_YEAR
    
    def test_normalize_exploring(self):
        """Test normalization of exploring timeline."""
        assert self.validator.normalize_timeline("exploring") == Timeline.EXPLORING
        assert self.validator.normalize_timeline("just looking") == Timeline.EXPLORING
        assert self.validator.normalize_timeline("not sure") == Timeline.EXPLORING
        assert self.validator.normalize_timeline("thinking about it") == Timeline.EXPLORING
        assert self.validator.normalize_timeline("no rush") == Timeline.EXPLORING
    
    def test_normalize_case_insensitive(self):
        """Test that normalization is case-insensitive."""
        assert self.validator.normalize_timeline("IMMEDIATE") == Timeline.IMMEDIATE
        assert self.validator.normalize_timeline("Three Months") == Timeline.THREE_MONTHS
    
    def test_normalize_with_context(self):
        """Test normalization with contextual phrases."""
        assert self.validator.normalize_timeline("I'm looking to start immediately") == Timeline.IMMEDIATE
        assert self.validator.normalize_timeline("Maybe in about six months") == Timeline.SIX_MONTHS
        assert self.validator.normalize_timeline("I'm just exploring my options") == Timeline.EXPLORING
    
    def test_normalize_empty_timeline(self):
        """Test that empty timeline returns None."""
        assert self.validator.normalize_timeline("") is None
        assert self.validator.normalize_timeline(None) is None
    
    def test_normalize_ambiguous_defaults_to_exploring(self):
        """Test that ambiguous timeline defaults to EXPLORING."""
        assert self.validator.normalize_timeline("sometime") == Timeline.EXPLORING
        assert self.validator.normalize_timeline("eventually") == Timeline.EXPLORING


class TestBudgetNormalization:
    """Test budget normalization functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = DataValidator()
    
    def test_normalize_under_1k_keywords(self):
        """Test normalization of under 1k budget with keywords."""
        assert self.validator.normalize_budget("under 1000") == BudgetRange.UNDER_1K
        assert self.validator.normalize_budget("less than 1k") == BudgetRange.UNDER_1K
        assert self.validator.normalize_budget("cheap") == BudgetRange.UNDER_1K
        assert self.validator.normalize_budget("affordable") == BudgetRange.UNDER_1K
    
    def test_normalize_1k_to_3k_keywords(self):
        """Test normalization of 1k-3k budget with keywords."""
        assert self.validator.normalize_budget("1k to 3k") == BudgetRange.ONE_K_TO_3K
        assert self.validator.normalize_budget("between 1000 and 3000") == BudgetRange.ONE_K_TO_3K
        assert self.validator.normalize_budget("around 2000") == BudgetRange.ONE_K_TO_3K
        assert self.validator.normalize_budget("couple thousand") == BudgetRange.ONE_K_TO_3K
    
    def test_normalize_3k_to_5k_keywords(self):
        """Test normalization of 3k-5k budget with keywords."""
        assert self.validator.normalize_budget("3k to 5k") == BudgetRange.THREE_K_TO_5K
        assert self.validator.normalize_budget("between 3000 and 5000") == BudgetRange.THREE_K_TO_5K
        assert self.validator.normalize_budget("around 4000") == BudgetRange.THREE_K_TO_5K
    
    def test_normalize_5k_plus_keywords(self):
        """Test normalization of 5k+ budget with keywords."""
        assert self.validator.normalize_budget("over 5000") == BudgetRange.FIVE_K_PLUS
        assert self.validator.normalize_budget("more than 5k") == BudgetRange.FIVE_K_PLUS
        assert self.validator.normalize_budget("premium") == BudgetRange.FIVE_K_PLUS
        assert self.validator.normalize_budget("whatever it takes") == BudgetRange.FIVE_K_PLUS
    
    def test_normalize_not_sure_keywords(self):
        """Test normalization of not sure budget with keywords."""
        assert self.validator.normalize_budget("not sure") == BudgetRange.NOT_SURE
        assert self.validator.normalize_budget("don't know") == BudgetRange.NOT_SURE
        assert self.validator.normalize_budget("haven't thought") == BudgetRange.NOT_SURE
        assert self.validator.normalize_budget("depends") == BudgetRange.NOT_SURE
    
    def test_normalize_numeric_values(self):
        """Test normalization with numeric values."""
        assert self.validator.normalize_budget("500") == BudgetRange.UNDER_1K
        assert self.validator.normalize_budget("1500") == BudgetRange.ONE_K_TO_3K
        assert self.validator.normalize_budget("4000") == BudgetRange.THREE_K_TO_5K
        assert self.validator.normalize_budget("6000") == BudgetRange.FIVE_K_PLUS
    
    def test_normalize_numeric_with_k_suffix(self):
        """Test normalization with k suffix."""
        assert self.validator.normalize_budget("2k") == BudgetRange.ONE_K_TO_3K
        assert self.validator.normalize_budget("4k") == BudgetRange.THREE_K_TO_5K
        assert self.validator.normalize_budget("10k") == BudgetRange.FIVE_K_PLUS
    
    def test_normalize_numeric_with_dollar_sign(self):
        """Test normalization with dollar sign."""
        assert self.validator.normalize_budget("$800") == BudgetRange.UNDER_1K
        assert self.validator.normalize_budget("$2,500") == BudgetRange.ONE_K_TO_3K
        assert self.validator.normalize_budget("$4,000") == BudgetRange.THREE_K_TO_5K
    
    def test_normalize_case_insensitive(self):
        """Test that normalization is case-insensitive."""
        assert self.validator.normalize_budget("UNDER 1K") == BudgetRange.UNDER_1K
        assert self.validator.normalize_budget("Premium") == BudgetRange.FIVE_K_PLUS
    
    def test_normalize_with_context(self):
        """Test normalization with contextual phrases."""
        assert self.validator.normalize_budget("I have around 2000 dollars") == BudgetRange.ONE_K_TO_3K
        assert self.validator.normalize_budget("My budget is flexible") == BudgetRange.NOT_SURE
    
    def test_normalize_empty_budget(self):
        """Test that empty budget returns None."""
        assert self.validator.normalize_budget("") is None
        assert self.validator.normalize_budget(None) is None
    
    def test_normalize_ambiguous_defaults_to_not_sure(self):
        """Test that ambiguous budget defaults to NOT_SURE."""
        assert self.validator.normalize_budget("reasonable") == BudgetRange.NOT_SURE
        assert self.validator.normalize_budget("fair price") == BudgetRange.NOT_SURE


class TestEducationLevelNormalization:
    """Test education level normalization functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = DataValidator()
    
    def test_normalize_high_school(self):
        """Test normalization of high school education level."""
        assert self.validator.normalize_education_level("high school") == EducationLevel.HIGH_SCHOOL
        assert self.validator.normalize_education_level("secondary") == EducationLevel.HIGH_SCHOOL
        assert self.validator.normalize_education_level("12th grade") == EducationLevel.HIGH_SCHOOL
        assert self.validator.normalize_education_level("diploma") == EducationLevel.HIGH_SCHOOL
    
    def test_normalize_bachelors(self):
        """Test normalization of bachelor's education level."""
        assert self.validator.normalize_education_level("bachelor") == EducationLevel.BACHELORS
        assert self.validator.normalize_education_level("bachelors") == EducationLevel.BACHELORS
        assert self.validator.normalize_education_level("undergraduate") == EducationLevel.BACHELORS
        assert self.validator.normalize_education_level("undergrad") == EducationLevel.BACHELORS
        assert self.validator.normalize_education_level("BS") == EducationLevel.BACHELORS
        assert self.validator.normalize_education_level("BA") == EducationLevel.BACHELORS
    
    def test_normalize_masters(self):
        """Test normalization of master's education level."""
        assert self.validator.normalize_education_level("master") == EducationLevel.MASTERS
        assert self.validator.normalize_education_level("masters") == EducationLevel.MASTERS
        assert self.validator.normalize_education_level("graduate") == EducationLevel.MASTERS
        assert self.validator.normalize_education_level("grad") == EducationLevel.MASTERS
        assert self.validator.normalize_education_level("MS") == EducationLevel.MASTERS
        assert self.validator.normalize_education_level("MBA") == EducationLevel.MASTERS
    
    def test_normalize_case_insensitive(self):
        """Test that normalization is case-insensitive."""
        assert self.validator.normalize_education_level("HIGH SCHOOL") == EducationLevel.HIGH_SCHOOL
        assert self.validator.normalize_education_level("Bachelor") == EducationLevel.BACHELORS
        assert self.validator.normalize_education_level("MASTERS") == EducationLevel.MASTERS
    
    def test_normalize_with_context(self):
        """Test normalization with contextual phrases."""
        assert self.validator.normalize_education_level("I'm in high school") == EducationLevel.HIGH_SCHOOL
        assert self.validator.normalize_education_level("I have a bachelor's degree") == EducationLevel.BACHELORS
        assert self.validator.normalize_education_level("Currently pursuing masters") == EducationLevel.MASTERS
    
    def test_normalize_empty_education(self):
        """Test that empty education level returns None."""
        assert self.validator.normalize_education_level("") is None
        assert self.validator.normalize_education_level(None) is None
    
    def test_normalize_unknown_defaults_to_other(self):
        """Test that unknown education level defaults to OTHER."""
        assert self.validator.normalize_education_level("PhD") == EducationLevel.OTHER
        assert self.validator.normalize_education_level("associate degree") == EducationLevel.OTHER
        assert self.validator.normalize_education_level("vocational") == EducationLevel.OTHER


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
