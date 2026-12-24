
from langdetect import detect, detect_langs, LangDetectException


LANGUAGE_NAMES = {
    "en": "English",
    "bn": "Bengali",
    "hi": "Hindi",
    "ta": "Tamil",
    "te": "Telugu",
    "mr": "Marathi",
    "gu": "Gujarati",
    "pa": "Punjabi",
    "ur": "Urdu",
    "or": "Odia",
    "as": "Assamese",
    "kn": "Kannada",
    "ml": "Malayalam"
}


def detect_language(text):
    """
    Detect the language of extracted video text or transcript.
    """

    if not text or len(text.strip()) < 10:
        return {
            "language": "unknown",
            "language_name": "Unknown",
            "confidence": 0.0
        }

    try:
        predictions = detect_langs(text)
        best = predictions[0]

        code = best.lang

        return {
            "language": code,
            "language_name": LANGUAGE_NAMES.get(code, "Other"),
            "confidence": round(best.prob, 3)
        }

    except LangDetectException:
        return {
            "language": "unknown",
            "language_name": "Unknown",
            "confidence": 0.0
        }


if __name__ == "__main__":

    sample = input("Enter text: ")

    result = detect_language(sample)

    print("\nLanguage Detection Result:")
    print(result)
