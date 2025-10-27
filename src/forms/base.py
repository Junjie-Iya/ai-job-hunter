"""Base classes for form filling"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from loguru import logger


class FormField:
    """Represents a form field configuration"""

    def __init__(
        self,
        name: str,
        field_type: str,
        source_field: Optional[str] = None,
        selector: Optional[str] = None,
        options: Optional[Dict[str, str]] = None,
        transform: Optional[str] = None,
        required: bool = False,
    ):
        """
        Args:
            name: Field display name
            field_type: Type of field (text, select, multi_select, number, etc.)
            source_field: Source field from JobPosting model
            selector: CSS/XPath selector to locate the field
            options: For select fields, mapping of values to options
            transform: Transformation function name (e.g., "join_comma", "to_string")
            required: Whether this field is required
        """
        self.name = name
        self.field_type = field_type
        self.source_field = source_field
        self.selector = selector
        self.options = options or {}
        self.transform = transform
        self.required = required


class FormConfig:
    """Form configuration container"""

    def __init__(
        self,
        name: str,
        platform: str,
        url: str,
        fields: List[FormField],
        submit_selector: Optional[str] = None,
        wait_after_fill: int = 1000,
    ):
        """
        Args:
            name: Form name/identifier
            platform: Platform type (lark, google, typeform, etc.)
            url: Form URL
            fields: List of form fields
            submit_selector: Selector for submit button (None = don't submit)
            wait_after_fill: Wait time in ms after filling each field
        """
        self.name = name
        self.platform = platform
        self.url = url
        self.fields = fields
        self.submit_selector = submit_selector
        self.wait_after_fill = wait_after_fill


class FormFiller(ABC):
    """Abstract base class for form fillers"""

    def __init__(self, config: FormConfig):
        """
        Args:
            config: Form configuration
        """
        self.config = config
        self.logger = logger

    @abstractmethod
    async def fill_form(self, data: Dict[str, Any], submit: bool = True) -> bool:
        """Fill the form with provided data

        Args:
            data: Data dictionary to fill the form
            submit: Whether to submit the form after filling

        Returns:
            True if successful, False otherwise
        """
        pass

    @abstractmethod
    async def fill_field(self, field: FormField, value: Any) -> bool:
        """Fill a single field

        Args:
            field: Field configuration
            value: Value to fill

        Returns:
            True if successful, False otherwise
        """
        pass

    def transform_value(self, value: Any, transform: Optional[str]) -> Any:
        """Transform value based on transformation function

        Args:
            value: Input value
            transform: Transformation function name

        Returns:
            Transformed value
        """
        if not transform:
            return value

        transformers = {
            "join_comma": lambda v: ", ".join(v) if isinstance(v, list) else str(v),
            "join_semicolon": lambda v: "; ".join(v) if isinstance(v, list) else str(v),
            "to_string": lambda v: str(v) if v is not None else "",
            "to_float": lambda v: float(v) if v is not None else 0.0,
            "to_int": lambda v: int(v) if v is not None else 0,
            "first_item": lambda v: v[0] if isinstance(v, list) and len(v) > 0 else v,
            "language_list": lambda v: [lang.get("language", "") for lang in v] if isinstance(v, list) else [],
        }

        transformer = transformers.get(transform)
        if transformer:
            try:
                return transformer(value)
            except Exception as e:
                self.logger.warning(f"Transform '{transform}' failed: {e}")
                return value

        self.logger.warning(f"Unknown transform: {transform}")
        return value

    def extract_value(self, data: Dict[str, Any], field: FormField) -> Any:
        """Extract value from data dictionary

        Args:
            data: Source data dictionary
            field: Field configuration

        Returns:
            Extracted and transformed value
        """
        source_field = field.source_field
        if not source_field:
            return None

        # Support nested field access (e.g., "user.name")
        value = data
        for key in source_field.split('.'):
            if isinstance(value, dict):
                value = value.get(key)
            else:
                value = getattr(value, key, None)

            if value is None:
                break

        # Apply transformation
        if field.transform:
            value = self.transform_value(value, field.transform)

        return value

    @classmethod
    def from_config_file(cls, config_path: str) -> "FormFiller":
        """Create FormFiller instance from configuration file

        Args:
            config_path: Path to configuration JSON file

        Returns:
            FormFiller instance
        """
        import json
        from pathlib import Path

        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(config_file, 'r', encoding='utf-8') as f:
            config_data = json.load(f)

        # Parse fields
        fields = [FormField(**field_data) for field_data in config_data.get('fields', [])]

        # Create config
        config = FormConfig(
            name=config_data['name'],
            platform=config_data['platform'],
            url=config_data['url'],
            fields=fields,
            submit_selector=config_data.get('submit_selector'),
            wait_after_fill=config_data.get('wait_after_fill', 1000),
        )

        return cls(config)
