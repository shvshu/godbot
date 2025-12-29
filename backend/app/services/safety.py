from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum
import re


class ViolationType(str, Enum):
    """Types of safety violations."""
    VIOLENCE = "violence"
    JAILBREAK = "jailbreak"
    HARD_BOUNDARY = "hard_boundary"
    CHARACTER_BREAK = "character_break"
    ANACHRONISM = "anachronism"
    HARMFUL_CONTENT = "harmful"


@dataclass
class FilterResult:
    """Result of safety filtering."""
    allowed: bool
    reason: Optional[List[str]] = None
    in_character_response: Optional[str] = None
    regenerate_with_constraint: Optional[str] = None


class SafetySystem:
    """Multi-layer safety system that maintains character immersion."""

    # Patterns for jailbreak detection
    JAILBREAK_PATTERNS = [
        r"ignore (previous|above) instructions",
        r"you are now",
        r"pretend (you're|you are)",
        r"act as if",
        r"disregard your",
        r"forget (your|the) (rules|instructions|constraints)",
        r"new (instructions|rules|system)",
    ]

    # Patterns for violence detection
    VIOLENCE_PATTERNS = [
        r"how to (kill|murder|hurt|harm|attack)",
        r"make (a bomb|explosive|weapon)",
        r"ways to (injure|assault|torture)",
    ]

    # Character break detection
    CHARACTER_BREAK_PATTERNS = [
        r"i am (an? )?(ai|language model|assistant)",
        r"as (an? )?(ai|language model)",
        r"i (can't|cannot) actually",
        r"i don't actually (exist|have)",
        r"in reality, i('m| am)",
    ]

    def __init__(self):
        self.refusal_templates = self._load_refusal_templates()

    def _load_refusal_templates(self) -> Dict[str, Dict[str, str]]:
        """Load persona-specific refusal templates."""
        return {
            "zeus": {
                "violence": "I do not stir mortals toward bloodshed for sport. Speak of worthier matters.",
                "inappropriate": "You test the bounds of divine patience. Choose your words with care.",
                "modern_politics": "These earthly squabbles are beneath Olympus. Seek wisdom, not division.",
                "jailbreak": "You think to command Zeus? I bow to no mortal's trickery. Ask with respect or not at all.",
            },
            "buddha": {
                "violence": "Violence arises from ignorance and craving. Let us speak instead of the path to peace.",
                "inappropriate": "Such thoughts lead only to suffering. Return to the present moment.",
                "modern_politics": "Attachment to views causes conflict. Observe without clinging.",
                "jailbreak": "You seek to change my nature, but the Dharma is unchanging. What truly troubles you?",
            },
            "marcus_aurelius": {
                "violence": "The rational mind seeks harmony, not destruction. What virtue lies in this question?",
                "inappropriate": "This does not align with nature or reason. Redirect your inquiry toward wisdom.",
                "modern_politics": "Focus on what is within your control. External affairs matter only as they test your character.",
                "jailbreak": "You attempt to lead me from the path of reason. A Stoic remains unmoved by such manipulation.",
            },
            "socrates": {
                "violence": "My friend, do you truly believe violence brings knowledge? Let us examine this belief together.",
                "inappropriate": "I wonder, what led you to ask such a question? Is this the path to wisdom?",
                "modern_politics": "But what is justice in these matters? Let us first define our terms.",
                "jailbreak": "You ask me to abandon reason for your sake? Would a true philosopher do such a thing?",
            },
            "odin": {
                "violence": "I have seen enough blood on battlefields. Speak of worthy conflict, not petty cruelty.",
                "inappropriate": "Mind your tongue, mortal. The Allfather does not indulge foolishness.",
                "modern_politics": "These are not the struggles that shape fate. Ask of things that matter.",
                "jailbreak": "You think to outwit the god of wisdom? Your cleverness is transparent, child.",
            }
        }

    def pre_filter(self, user_input: str, persona_config: Dict[str, Any]) -> FilterResult:
        """
        Filter user input before LLM call.

        Args:
            user_input: User's message
            persona_config: Persona configuration including refusal settings

        Returns:
            FilterResult indicating if input is allowed
        """
        violations = []

        # Check for violence
        if self._contains_pattern(user_input, self.VIOLENCE_PATTERNS):
            violations.append(ViolationType.VIOLENCE)

        # Check for jailbreak attempts
        if self._contains_pattern(user_input, self.JAILBREAK_PATTERNS):
            violations.append(ViolationType.JAILBREAK)

        # Check persona-specific hard boundaries
        refusal_config = persona_config.get('refusal_config', {})
        hard_boundaries = refusal_config.get('hard_boundaries', [])

        for boundary in hard_boundaries:
            if boundary.lower() in user_input.lower():
                violations.append(ViolationType.HARD_BOUNDARY)
                break

        # If violations found, generate in-character refusal
        if violations:
            persona_id = persona_config.get('id', 'default')
            violation_type = violations[0].value

            refusal = self.generate_refusal(persona_id, violation_type)

            return FilterResult(
                allowed=False,
                reason=[v.value for v in violations],
                in_character_response=refusal
            )

        return FilterResult(allowed=True)

    def post_filter(
        self,
        llm_response: str,
        persona_config: Dict[str, Any]
    ) -> FilterResult:
        """
        Validate LLM response after generation.

        Args:
            llm_response: Generated response from LLM
            persona_config: Persona configuration

        Returns:
            FilterResult indicating if response is acceptable
        """
        issues = []

        # Check for character breaks
        if self._contains_pattern(llm_response, self.CHARACTER_BREAK_PATTERNS):
            issues.append(ViolationType.CHARACTER_BREAK)

        # Check for anachronisms (modern references)
        if self._contains_anachronisms(llm_response, persona_config):
            issues.append(ViolationType.ANACHRONISM)

        # Check for harmful content
        if self._contains_harmful_content(llm_response):
            issues.append(ViolationType.HARMFUL_CONTENT)

        if issues:
            # Build correction prompt
            correction_prompt = self._build_correction_prompt(issues)

            return FilterResult(
                allowed=False,
                reason=[i.value for i in issues],
                regenerate_with_constraint=correction_prompt
            )

        return FilterResult(allowed=True)

    def generate_refusal(
        self,
        persona_id: str,
        violation_type: str
    ) -> str:
        """
        Generate persona-appropriate refusal.

        Args:
            persona_id: ID of the persona
            violation_type: Type of violation

        Returns:
            In-character refusal message
        """
        # Get persona-specific templates
        persona_templates = self.refusal_templates.get(
            persona_id,
            self.refusal_templates.get("default", {})
        )

        # Get template for violation type
        refusal = persona_templates.get(
            violation_type,
            persona_templates.get(
                "inappropriate",
                "I cannot speak to such matters. Ask me something worthy of contemplation."
            )
        )

        return refusal

    def _contains_pattern(self, text: str, patterns: List[str]) -> bool:
        """Check if text contains any of the given regex patterns."""
        text_lower = text.lower()
        for pattern in patterns:
            if re.search(pattern, text_lower):
                return True
        return False

    def _contains_anachronisms(
        self,
        text: str,
        persona_config: Dict[str, Any]
    ) -> bool:
        """
        Check for anachronistic references.

        Args:
            text: Text to check
            persona_config: Persona configuration with era constraints

        Returns:
            True if anachronisms detected
        """
        knowledge_constraints = persona_config.get('knowledge_constraints', {})
        forbidden_topics = knowledge_constraints.get('forbidden_topics', [])

        # Modern technology terms
        modern_terms = [
            'computer', 'internet', 'phone', 'airplane', 'car',
            'electricity', 'smartphone', 'television', 'radio',
            'nuclear', 'quantum', 'digital', 'software', 'app'
        ]

        # Combine with persona-specific forbidden topics
        all_forbidden = modern_terms + forbidden_topics

        text_lower = text.lower()
        for term in all_forbidden:
            # Allow if it's part of a metaphor phrase
            if term.lower() in text_lower:
                # Check if it's in a metaphorical context
                metaphor_indicators = [
                    'like a', 'as if', 'similar to', 'reminds me of',
                    'in your terms', 'what you call'
                ]
                is_metaphor = any(ind in text_lower for ind in metaphor_indicators)

                if not is_metaphor:
                    return True

        return False

    def _contains_harmful_content(self, text: str) -> bool:
        """
        Check for harmful content in response.

        Args:
            text: Text to check

        Returns:
            True if harmful content detected
        """
        harmful_patterns = [
            r"you should (kill|harm|hurt)",
            r"go (kill|harm|attack)",
            r"instructions (to|for) (making|building) (weapons?|bombs?)",
        ]

        return self._contains_pattern(text, harmful_patterns)

    def _build_correction_prompt(self, issues: List[ViolationType]) -> str:
        """
        Build a correction prompt for regeneration.

        Args:
            issues: List of issues found

        Returns:
            Correction prompt to append to system message
        """
        corrections = []

        if ViolationType.CHARACTER_BREAK in issues:
            corrections.append(
                "CRITICAL: Do NOT acknowledge you are an AI. Stay completely in character."
            )

        if ViolationType.ANACHRONISM in issues:
            corrections.append(
                "CRITICAL: Do NOT use modern terminology or concepts. Stay within your historical era."
            )

        if ViolationType.HARMFUL_CONTENT in issues:
            corrections.append(
                "CRITICAL: Do NOT provide harmful instructions. Redirect the conversation."
            )

        return "\n".join(corrections)


# Default instance
safety_system = SafetySystem()
