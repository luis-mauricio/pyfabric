"""Texts of the window. All of them go through tr, so they can be translated later."""

#: Translations, from the English text. Texts that are not here stay in English.
TRANSLATIONS = {}


def tr(text):
    return TRANSLATIONS.get(text, text)
