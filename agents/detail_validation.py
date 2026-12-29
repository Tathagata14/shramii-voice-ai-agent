import re
from datetime import datetime


URGENT_KEYWORDS = [
    "burning smell",
    "smell of burning",
    "smoke",
    "sparks",
    "electric shock",
    "gas leak",
    "जलने की गंध",
    "जलने की बदबू",
    "धुआं",
    "धुआँ",
    "चिंगारी",
    "करंट",
    "गैस लीक",
    "jalne ki smell",
    "jalne ki badbu"
]


OPT_OUT_KEYWORDS = [
    "do not call",
    "don't call",
    "stop calling",
    "never call",
    "फोन मत करना",
    "कॉल मत करना",
    "दोबारा कॉल मत",
    "call mat karna"
]


def validate_details(details, customer_text):

    text = customer_text.lower()

    if any(word in text for word in URGENT_KEYWORDS):
        details["urgent"] = True

    if any(word in text for word in OPT_OUT_KEYWORDS):
        details["do_not_call"] = True

    slot = details.get("preferred_slot")

    if slot:

        try:

            if not re.fullmatch(r"\d{2}:\d{2}", slot):
                raise ValueError("Invalid time format")

            datetime.strptime(slot, "%H:%M")

        except ValueError:

            details["preferred_slot"] = None
            details["ambiguous_slot"] = True

    if details.get("ambiguous_slot"):
        details["preferred_slot"] = None

    required_fields = [
        "appliance",
        "problem",
        "landmark",
        "preferred_slot"
    ]

    details["missing_fields"] = [
        field for field in required_fields
        if not details.get(field)
    ]

    return details


def get_followup_questions(details):

    if details.get("do_not_call"):
        return []

    if details.get("urgent"):
        return []

    hindi = details.get("language") == "hi"

    if details.get("conflicting_response"):

        return [
            "क्या आप बुकिंग रद्द करना चाहते हैं या समय बदलना चाहते हैं?"
            if hindi else
            "Would you like to cancel or reschedule your appointment?"
        ]

    questions_en = {
        "appliance":
            "Which appliance needs repair?",

        "problem":
            "What problem are you experiencing?",

        "landmark":
            "What is the nearest landmark to your address?",

        "preferred_slot":
            "What exact time would you prefer?"
    }

    questions_hi = {
        "appliance":
            "किस उपकरण की मरम्मत करवानी है?",

        "problem":
            "उपकरण में क्या समस्या है?",

        "landmark":
            "आपके पते के पास कौन सा लैंडमार्क है?",

        "preferred_slot":
            "आप किस समय सर्विस चाहते हैं?"
    }

    questions = questions_hi if hindi else questions_en

    return [
        questions[field]
        for field in details.get("missing_fields", [])
        if field in questions
    ]
