"""
Amigo Bot — Structured Curriculum
Contains predefined course topics for different language proficiency levels (A1, A2, B1)
to ensure non-random AI learning sequences.
"""

CURRICULUM = {
    "A1": [
        "Alphabet, Pronunciation, and Greetings",
        "Personal Pronouns and the Verb 'To Be'",
        "Numbers, Days of the Week, Months",
        "Family and Relationships",
        "Daily Routine (Present Simple Affirmative and Negative)",
        "Food and Drinks (Countable & Uncountable Nouns)",
        "Places in a City (There is / There are)",
        "Clothes and Colors",
        "Telling Time and Prepositions of Time (in, on, at)",
        "Present Continuous (What are you doing now?)"
    ],
    "A2": [
        "Past Simple (Regular & Irregular Verbs, 'To Be' in Past)",
        "Future Plans (Be Going To & Will)",
        "Comparative and Superlative Adjectives",
        "Directions and Prepositions of Place",
        "Health and Body Parts (Should / Have to)",
        "Weather and Seasons",
        "Jobs and Workplaces",
        "Adverbs of Frequency (always, usually, never)",
        "Quantifiers (some, any, much, many, a lot of)",
        "Past Continuous (Interrupted Actions)"
    ],
    "B1": [
        "Present Perfect (Experiences: Have you ever?)",
        "Present Perfect vs Past Simple",
        "Modal Verbs of Deduction (Must be, might be, can't be)",
        "First and Second Conditionals (If clauses)",
        "Passive Voice (Present and Past)",
        "Reported Speech (He said that...)",
        "Used to (Habits in the past)",
        "Relative Clauses (who, which, that)",
        "Gerunds and Infinitives",
        "Vocabulary: Technology, Environment, and Society"
    ]
}

def get_topic_from_curriculum(level: str, index: int) -> str:
    """Returns the curriculum topic, looping back or defaulting if index is out of bounds."""
    if level not in CURRICULUM:
        level = "A1"
        
    topics = CURRICULUM[level]
    if index >= len(topics):
        return f"Advanced level topic {index + 1} for level {level}"
        
    return topics[index]
