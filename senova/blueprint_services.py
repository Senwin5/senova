from .models import (
    BlueprintQuestion,
    ConnectionBlueprint,
    BlueprintCompatibility,
    Interest,
    UserInterest,
)


# Initial product-design weights.
# These are configurable, not scientifically validated.

CATEGORY_WEIGHTS = {
    "relationship": 25,
    "values": 20,
    "lifestyle": 15,
    "communication": 15,
    "personality": 10,
    "future": 5,
    "interests": 10,
}


CATEGORY_LABELS = {
    "relationship": "Relationship Goals",
    "values": "Values and Expectations",
    "lifestyle": "Lifestyle",
    "communication": "Communication",
    "personality": "Personality",
    "future": "Future Expectations",
    "interests": "Shared Interests",
}


def normalize_answer(value):
    """
    Normalize answers for comparison.
    """

    if isinstance(value, str):
        return value.strip().casefold()

    if isinstance(value, list):
        return sorted(
            str(item).strip().casefold()
            for item in value
        )

    return value


def compare_answers(answer_one, answer_two, answer_type):
    """
    Return a similarity score between 0 and 100.

    Single choice:
        Exact match = 100
        Different answers = 0

    Multiple choice:
        Uses the Jaccard similarity of selected options.

    Text:
        Not automatically scored because exact wording
        is not a reliable measure of compatibility.
    """

    first = answer_one.answer
    second = answer_two.answer

    if answer_type == BlueprintQuestion.AnswerType.TEXT:
        return None

    if answer_type == BlueprintQuestion.AnswerType.SINGLE:

        first = normalize_answer(first)
        second = normalize_answer(second)

        return 100 if first == second else 0

    if answer_type == BlueprintQuestion.AnswerType.MULTIPLE:

        first_set = set(normalize_answer(first))
        second_set = set(normalize_answer(second))

        if not first_set and not second_set:
            return None

        union = first_set | second_set

        if not union:
            return None

        intersection = first_set & second_set

        return round(
            len(intersection) / len(union) * 100
        )

    return None


def calculate_category_scores(profile_one, profile_two):
    """
    Compare Blueprint answers category by category.
    """

    blueprint_one = ConnectionBlueprint.objects.filter(
        profile=profile_one,
        is_completed=True
    ).first()

    blueprint_two = ConnectionBlueprint.objects.filter(
        profile=profile_two,
        is_completed=True
    ).first()

    if not blueprint_one or not blueprint_two:
        return None

    answers_one = {
        answer.question_id: answer
        for answer in blueprint_one.answers.select_related(
            "question"
        ).all()
    }

    answers_two = {
        answer.question_id: answer
        for answer in blueprint_two.answers.select_related(
            "question"
        ).all()
    }

    category_results = {}

    questions = BlueprintQuestion.objects.filter(
        is_active=True,
        answer_type__in=[
            BlueprintQuestion.AnswerType.SINGLE,
            BlueprintQuestion.AnswerType.MULTIPLE,
        ]
    )

    for question in questions:

        answer_one = answers_one.get(question.id)
        answer_two = answers_two.get(question.id)

        if not answer_one or not answer_two:
            continue

        score = compare_answers(
            answer_one,
            answer_two,
            question.answer_type
        )

        if score is None:
            continue

        category_results.setdefault(
            question.category,
            []
        ).append(score)

    results = {}

    for category, scores in category_results.items():

        if not scores:
            continue

        results[category] = round(
            sum(scores) / len(scores)
        )

    return results


def calculate_interest_similarity(profile_one, profile_two):
    """
    Compare existing UserInterest records.
    """

    interests_one = set(
        UserInterest.objects.filter(
            profile=profile_one
        ).values_list(
            "interest_id",
            flat=True
        )
    )

    interests_two = set(
        UserInterest.objects.filter(
            profile=profile_two
        ).values_list(
            "interest_id",
            flat=True
        )
    )

    if not interests_one and not interests_two:
        return None

    union = interests_one | interests_two

    if not union:
        return None

    shared = interests_one & interests_two

    return round(
        len(shared) / len(union) * 100
    )


def build_compatibility_explanation(category_scores):
    """
    Produce a simple explanation from category scores.
    """

    explanations = {}

    for category, score in category_scores.items():

        label = CATEGORY_LABELS.get(
            category,
            category.replace("_", " ").title()
        )

        if score >= 80:
            description = "Strong alignment"

        elif score >= 60:
            description = "Good alignment"

        elif score >= 40:
            description = "Some common ground"

        else:
            description = "An area to understand better"

        explanations[category] = {
            "label": label,
            "score": score,
            "description": description,
        }

    return explanations


def calculate_compatibility(profile_one, profile_two):
    """
    Calculate and save the latest compatibility result.

    The two profiles must already have completed
    their Connection Blueprints.
    """

    category_scores = calculate_category_scores(
        profile_one,
        profile_two
    )

    if category_scores is None:
        return None

    interest_score = calculate_interest_similarity(
        profile_one,
        profile_two
    )

    if interest_score is not None:
        category_scores["interests"] = interest_score

    # Only use categories for which both users supplied
    # comparable answers.
    available_weight = sum(
        CATEGORY_WEIGHTS.get(category, 0)
        for category in category_scores
    )

    if available_weight == 0:
        return None

    weighted_total = sum(
        score * CATEGORY_WEIGHTS.get(category, 0)
        for category, score in category_scores.items()
    )

    final_score = round(
        weighted_total / available_weight
    )

    breakdown = build_compatibility_explanation(
        category_scores
    )

    # Store profiles in the required order.
    first, second = sorted(
        [profile_one, profile_two],
        key=lambda profile: str(profile.pk)
    )

    compatibility, created = BlueprintCompatibility.objects.update_or_create(
        profile_one=first,
        profile_two=second,
        defaults={
            "score": final_score,
            "breakdown": {
                "categories": breakdown,
                "method": "weighted_answer_similarity",
                "is_estimate": True,
            },
        }
    )

    return compatibility