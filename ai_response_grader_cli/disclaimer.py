"""Education-only disclaimer shown with every grade."""

DISCLAIMER = (
    "EDUCATION ONLY -- This grade was produced by an AI model and is for "
    "general educational purposes. It is not an evaluation of a person, and "
    "it is not medical, legal, financial, or professional advice. Use human "
    "judgment for decisions that affect health, finances, or legal matters."
)

DISCLAIMER_BORDER = "=" * 72


def format_disclaimer() -> str:
    return f"\n{DISCLAIMER_BORDER}\n{DISCLAIMER}\n{DISCLAIMER_BORDER}\n"
