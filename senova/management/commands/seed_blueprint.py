
from django.core.management.base import BaseCommand
from senova.models import BlueprintQuestion


QUESTIONS = [
    {
        "key": "personality_type",
        "category": "personality",
        "question": "How would you describe your personality?",
        "answer_type": "single",
        "options": [
            "Introverted",
            "Extroverted",
            "Ambivert",
            "Depends on the situation",
        ],
    },
    {
        "key": "free_time",
        "category": "personality",
        "question": "What do you enjoy doing in your free time?",
        "answer_type": "multiple",
        "options": [
            "Reading",
            "Travelling",
            "Watching movies",
            "Listening to music",
            "Sports and fitness",
            "Spending time with friends",
            "Learning new things",
        ],
    },
    {
        "key": "relationship_goal",
        "category": "relationship",
        "question": "What kind of relationship are you looking for?",
        "answer_type": "single",
        "options": [
            "Serious relationship",
            "Marriage",
            "Friendship first",
            "Casual dating",
            "Still figuring it out",
        ],
    },
    {
        "key": "relationship_priority",
        "category": "relationship",
        "question": "What matters most to you in a relationship?",
        "answer_type": "multiple",
        "options": [
            "Trust",
            "Love and affection",
            "Communication",
            "Loyalty",
            "Emotional support",
            "Shared goals",
        ],
    },
    {
        "key": "core_values",
        "category": "values",
        "question": "Which values are most important to you?",
        "answer_type": "multiple",
        "options": [
            "Honesty",
            "Loyalty",
            "Respect",
            "Kindness",
            "Faithfulness",
            "Accountability",
            "Family",
        ],
    },
    {
        "key": "deal_breaker",
        "category": "values",
        "question": "What is your biggest relationship deal-breaker?",
        "answer_type": "single",
        "options": [
            "Dishonesty",
            "Lack of communication",
            "Disrespect",
            "Unfaithfulness",
            "Lack of ambition",
            "Emotional unavailability",
        ],
    },
    {
        "key": "lifestyle",
        "category": "lifestyle",
        "question": "How would you describe your lifestyle?",
        "answer_type": "single",
        "options": [
            "Quiet and relaxed",
            "Social and outgoing",
            "Adventurous",
            "Career-focused",
            "Family-oriented",
        ],
    },
    {
        "key": "weekends",
        "category": "lifestyle",
        "question": "How do you prefer spending weekends?",
        "answer_type": "single",
        "options": [
            "Staying at home",
            "Going out with friends",
            "Exploring new places",
            "Spending time with family",
            "Working on personal goals",
        ],
    },
    {
        "key": "communication_style",
        "category": "communication",
        "question": "How do you prefer communicating with someone you care about?",
        "answer_type": "single",
        "options": [
            "Text messages",
            "Phone calls",
            "Video calls",
            "Face-to-face conversations",
        ],
    },
    {
        "key": "affection_style",
        "category": "communication",
        "question": "How do you prefer receiving affection?",
        "answer_type": "single",
        "options": [
            "Words of affirmation",
            "Quality time",
            "Physical touch",
            "Acts of service",
            "Receiving gifts",
        ],
    },
    {
        "key": "five_year_plan",
        "category": "future",
        "question": "Where would you ideally like to be in five years?",
        "answer_type": "single",
        "options": [
            "Married or in a committed relationship",
            "Building my career",
            "Starting a family",
            "Building a business",
            "Travelling and exploring",
            "Still discovering my path",
        ],
    },
    {
        "key": "children_future",
        "category": "future",
        "question": "Do you want children in the future?",
        "answer_type": "single",
        "options": [
            "Yes",
            "No",
            "Maybe",
            "Prefer not to say",
        ],
    },
]


class Command(BaseCommand):
    help = "Add the 12 Senova Connection Blueprint questions"

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0

        for index, item in enumerate(QUESTIONS, start=1):
            options_list = [
                {"value": option, "label": option}
                for option in item["options"]
            ]

            question, created = BlueprintQuestion.objects.update_or_create(
                key=item["key"],
                defaults={
                    "category": item["category"],
                    "question": item["question"],
                    "answer_type": item["answer_type"],
                    "options": options_list,
                    "is_required": True,
                    "is_active": True,
                    "display_order": index,
                },
            )

            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Blueprint questions processed successfully. "
                f"Created: {created_count}, Updated: {updated_count}"
            )
        )
