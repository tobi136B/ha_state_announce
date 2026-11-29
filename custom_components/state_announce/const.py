"""Konstanten der Integration Zustandsansage."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "state_announce"
TITLE: Final = "State Announce"

# Name der Aktion (state_announce.announce)
SERVICE_ANNOUNCE: Final = "announce"

# Felder der Aktion
ATTR_ENTITIES: Final = "entities"
ATTR_SELECTION: Final = "selection"
ATTR_DEVICE_CLASSES: Final = "device_classes"
ATTR_DOMAINS: Final = "domains"
ATTR_STATE: Final = "state"
ATTR_COMPARISON: Final = "comparison"
ATTR_UNIT_MODE: Final = "unit_mode"
ATTR_WAIT: Final = "wait"
ATTR_WAIT_OFFSET: Final = "wait_offset"
ATTR_WAIT_MAX: Final = "wait_max"

# Standardwerte fürs Warten auf das Ende der Sprachausgabe (Sekunden)
DEFAULT_WAIT_OFFSET: Final = 0.0
DEFAULT_WAIT_MAX: Final = 60.0
ATTR_NAME_SOURCE: Final = "name_source"
ATTR_MESSAGE_ONE: Final = "message_one"
ATTR_MESSAGE_MANY: Final = "message_many"
ATTR_MESSAGE_NONE: Final = "message_none"
ATTR_REPORT_UNAVAILABLE: Final = "report_unavailable"
ATTR_MESSAGE_UNAVAILABLE: Final = "message_unavailable"
ATTR_TARGETS: Final = "targets"
ATTR_TITLE: Final = "title"
ATTR_ALEXA_TYPE: Final = "alexa_type"
ATTR_TTS_ENGINE: Final = "tts_engine"

# Auswahl für den Filter Geräteklasse (eigene Werte sind zusätzlich erlaubt)
DEVICE_CLASS_OPTIONS: Final = [
    "window",
    "door",
    "garage_door",
    "opening",
    "lock",
    "motion",
    "occupancy",
    "presence",
    "moisture",
    "smoke",
    "gas",
    "carbon_monoxide",
    "problem",
    "running",
    "plug",
    "power",
    "connectivity",
    "battery",
]

# Auswahl für den Filter Entitätstyp (eigene Werte sind zusätzlich erlaubt)
DOMAIN_OPTIONS: Final = [
    "binary_sensor",
    "light",
    "switch",
    "cover",
    "lock",
    "fan",
    "climate",
    "media_player",
    "person",
    "device_tracker",
    "input_boolean",
    "sensor",
]

# Vergleich des Zustands
COMPARISON_ANY: Final = "any"
COMPARISON_EQUAL: Final = "equal"
COMPARISON_NOT_EQUAL: Final = "not_equal"
COMPARISON_ABOVE: Final = "above"
COMPARISON_BELOW: Final = "below"
COMPARISONS: Final = [
    COMPARISON_EQUAL,
    COMPARISON_ANY,
    COMPARISON_NOT_EQUAL,
    COMPARISON_ABOVE,
    COMPARISON_BELOW,
]

# Namensquellen
NAME_SOURCE_ALIAS: Final = "alias"
NAME_SOURCE_NAME: Final = "name"
NAME_SOURCE_NAME_WITHOUT_AREA: Final = "name_without_area"
NAME_SOURCES: Final = [
    NAME_SOURCE_ALIAS,
    NAME_SOURCE_NAME,
    NAME_SOURCE_NAME_WITHOUT_AREA,
]

# Ausgabearten für Alexa Media Player
ALEXA_TYPE_TTS: Final = "tts"
ALEXA_TYPE_ANNOUNCE: Final = "announce"
ALEXA_TYPES: Final = [ALEXA_TYPE_TTS, ALEXA_TYPE_ANNOUNCE]

# Platzhalter im Satz (deutsch und englisch erlaubt)
PLACEHOLDERS_NAMES: Final = ("{namen}", "{names}")
PLACEHOLDERS_COUNT: Final = ("{anzahl}", "{count}")
PLACEHOLDERS_VALUES: Final = ("{werte}", "{values}")
PLACEHOLDERS_LIST: Final = ("{liste}", "{list}")

# Darstellung der Einheit
UNIT_SYMBOL: Final = "symbol"
UNIT_ALL_WORDS: Final = "words"
UNIT_NONE: Final = "none"
UNIT_MODES: Final = [UNIT_SYMBOL, UNIT_ALL_WORDS, UNIT_NONE]

# Ausgeschriebene Einheiten für die Sprachausgabe
UNIT_WORDS: Final[dict[str, dict[str, str]]] = {
    "de": {
        "°C": "Grad Celsius",
        "°F": "Grad Fahrenheit",
        "K": "Kelvin",
        "%": "Prozent",
        "V": "Volt",
        "mV": "Millivolt",
        "A": "Ampere",
        "mA": "Milliampere",
        "W": "Watt",
        "kW": "Kilowatt",
        "Wh": "Wattstunden",
        "kWh": "Kilowattstunden",
        "VA": "Voltampere",
        "Hz": "Hertz",
        "lx": "Lux",
        "ppm": "ppm",
        "µg/m³": "Mikrogramm pro Kubikmeter",
        "hPa": "Hektopascal",
        "mbar": "Millibar",
        "bar": "bar",
        "km/h": "Kilometer pro Stunde",
        "m/s": "Meter pro Sekunde",
        "mm": "Millimeter",
        "cm": "Zentimeter",
        "m": "Meter",
        "km": "Kilometer",
        "L": "Liter",
        "m³": "Kubikmeter",
        "g": "Gramm",
        "kg": "Kilogramm",
        "s": "Sekunden",
        "min": "Minuten",
        "h": "Stunden",
        "d": "Tage",
        "dB": "Dezibel",
        "dBm": "dBm",
        "€": "Euro",
        "EUR": "Euro",
    },
    "en": {
        "°C": "degrees Celsius",
        "°F": "degrees Fahrenheit",
        "K": "kelvin",
        "%": "percent",
        "V": "volts",
        "mV": "millivolts",
        "A": "amps",
        "mA": "milliamps",
        "W": "watts",
        "kW": "kilowatts",
        "Wh": "watt hours",
        "kWh": "kilowatt hours",
        "VA": "volt amperes",
        "Hz": "hertz",
        "lx": "lux",
        "ppm": "ppm",
        "µg/m³": "micrograms per cubic meter",
        "hPa": "hectopascals",
        "mbar": "millibars",
        "bar": "bar",
        "km/h": "kilometers per hour",
        "m/s": "meters per second",
        "mph": "miles per hour",
        "mm": "millimeters",
        "cm": "centimeters",
        "m": "meters",
        "km": "kilometers",
        "L": "liters",
        "m³": "cubic meters",
        "g": "grams",
        "kg": "kilograms",
        "s": "seconds",
        "min": "minutes",
        "h": "hours",
        "d": "days",
        "dB": "decibels",
        "dBm": "dBm",
        "€": "euros",
        "EUR": "euros",
        "$": "dollars",
        "USD": "dollars",
        "£": "pounds",
        "GBP": "pounds",
    },
}

# Dienste der Domain notify, die nicht als Ziel angeboten werden.
# send_message wird intern für Benachrichtigungs Entitäten genutzt,
# alexa_media ohne Gerät braucht zwingend ein extra Ziel.
EXCLUDED_NOTIFY_SERVICES: Final = {"send_message", "alexa_media"}

# Alexa Media Player: Präfix der Dienste und Name der Plattform
ALEXA_SERVICE_PREFIX: Final = "alexa_media"
ALEXA_PLATFORM: Final = "alexa_media"

# Domains für Lautsprecher Ziele
MEDIA_PLAYER_DOMAIN: Final = "media_player"
TTS_DOMAIN: Final = "tts"

# Speicherort in hass.data
DATA_BASE_DESCRIPTION: Final = f"{DOMAIN}_base_description"

# Sprachabhängige Texte, die nicht über die Übersetzungsdateien laufen
LANGUAGE_TEXTS: Final[dict[str, dict[str, str]]] = {
    "de": {
        "and": "und",
        "unavailable": "Nicht erreichbar: {namen}.",
        "kind_notify": "Benachrichtigung",
        "kind_service": "Benachrichtigungsdienst",
        "kind_speaker": "Lautsprecher",
        "title": "Zustandsansage",
        "example_one": "{namen} ist eingeschaltet.",
        "example_many": "{anzahl} eingeschaltet: {namen}.",
        "example_none": "Nichts eingeschaltet.",
        "example_unavailable": "Nicht erreichbar: {namen}.",
        "example_title": "Status",
    },
    "en": {
        "and": "and",
        "unavailable": "Not reachable: {names}.",
        "kind_notify": "notification",
        "kind_service": "notification service",
        "kind_speaker": "speaker",
        "title": "State Announce",
        "example_one": "{names} is on.",
        "example_many": "{count} on: {names}.",
        "example_none": "Nothing is on.",
        "example_unavailable": "Not reachable: {names}.",
        "example_title": "Status",
    },
}
DEFAULT_LANGUAGE: Final = "en"
