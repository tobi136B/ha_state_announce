"""Werte von Entitäten so aufbereiten, dass man sie vorlesen oder anzeigen kann.

Zahlen werden mit der Genauigkeit gerundet, die in Home Assistant für die
Entität eingestellt ist, und mit dem Dezimaltrenner der Sprache geschrieben.
Andere Zustände werden übersetzt, so wie sie auch im Dashboard stehen
(z. B. "on" eines Fensterkontakts wird zu "Geöffnet").
"""

from __future__ import annotations

from homeassistant.const import ATTR_DEVICE_CLASS, ATTR_UNIT_OF_MEASUREMENT
from homeassistant.core import HomeAssistant, State, split_entity_id
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations

from .const import UNIT_ALL_WORDS, UNIT_NONE, UNIT_WORDS

# Sprachen, die ein Komma als Dezimaltrenner nutzen
COMMA_LANGUAGES = {
    "de",
    "fr",
    "es",
    "it",
    "nl",
    "pt",
    "pl",
    "cs",
    "da",
    "fi",
    "nb",
    "sv",
    "tr",
    "ru",
    "uk",
    "hu",
    "ro",
    "sk",
    "sl",
    "hr",
}


def _language(hass: HomeAssistant) -> str:
    return (hass.config.language or "en").split("-")[0].lower()


async def async_load_translations(
    hass: HomeAssistant, entity_ids: list[str]
) -> dict[str, str]:
    """Übersetzungen der Zustände für die Sprache von Home Assistant laden."""
    language = hass.config.language
    registry = er.async_get(hass)
    domains = {split_entity_id(entity_id)[0] for entity_id in entity_ids}
    platforms = {
        entry.platform
        for entity_id in entity_ids
        if (entry := registry.async_get(entity_id)) is not None
    }
    translations = dict(
        await async_get_translations(hass, language, "entity_component", domains)
    )
    if platforms:
        translations.update(
            await async_get_translations(hass, language, "entity", platforms)
        )
    return translations


def translate_state(
    state: State, entry: er.RegistryEntry | None, translations: dict[str, str]
) -> str:
    """Zustand so übersetzen, wie er im Dashboard steht."""
    domain, value = state.domain, state.state
    keys = []
    if entry is not None and entry.translation_key:
        keys.append(
            f"component.{entry.platform}.entity.{domain}"
            f".{entry.translation_key}.state.{value}"
        )
    if device_class := state.attributes.get(ATTR_DEVICE_CLASS):
        keys.append(f"component.{domain}.entity_component.{device_class}.state.{value}")
    keys.append(f"component.{domain}.entity_component._.state.{value}")
    for key in keys:
        if key in translations:
            return translations[key]
    return value


def _precision(entry: er.RegistryEntry | None) -> int | None:
    """Eingestellte Nachkommastellen der Entität."""
    if entry is None:
        return None
    options = entry.options.get("sensor", {})
    for key in ("display_precision", "suggested_display_precision"):
        if isinstance(options.get(key), int):
            return options[key]
    return None


def format_number(value: float, precision: int | None, decimal_comma: bool) -> str:
    """Zahl lesbar schreiben: gerundet, ohne überflüssige Nullen."""
    if precision is not None:
        text = f"{value:.{max(precision, 0)}f}"
    else:
        text = f"{value:f}".rstrip("0").rstrip(".") if value % 1 else f"{value:.0f}"
    if text in ("-0", "-0.0"):
        text = text[1:]
    return text.replace(".", ",") if decimal_comma else text


def _unit_text(unit: str, unit_mode: str, language: str) -> str:
    if unit_mode == UNIT_NONE or not unit:
        return ""
    if unit_mode == UNIT_ALL_WORDS:
        words = UNIT_WORDS.get(language, UNIT_WORDS["en"])
        return words.get(unit, unit)
    return unit


def format_value(
    hass: HomeAssistant,
    state: State,
    unit_mode: str,
    translations: dict[str, str] | None = None,
) -> str:
    """Wert einer Entität als Text, z. B. "19,7 °C" oder "Offen"."""
    language = _language(hass)
    entry = er.async_get(hass).async_get(state.entity_id)

    try:
        number = float(state.state)
    except ValueError:
        number = None

    if number is not None:
        text = format_number(number, _precision(entry), language in COMMA_LANGUAGES)
        unit = _unit_text(
            state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) or "", unit_mode, language
        )
        if not unit:
            return text
        # Prozent und Grad werden ohne Leerzeichen geschrieben
        return f"{text}{unit}" if unit in ("%", "°") else f"{text} {unit}"

    return translate_state(state, entry, translations or {})
