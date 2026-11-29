"""Tests der Aktion state_announce.announce mit echten Aufrufen."""

from datetime import timedelta

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import area_registry as ar, entity_registry as er
from homeassistant.helpers.service import SERVICE_DESCRIPTION_CACHE
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.state_announce import speech
from custom_components.state_announce.const import DOMAIN


@pytest.fixture(autouse=True)
def fast_speech(monkeypatch: pytest.MonkeyPatch) -> None:
    """Geschätzte Sprechdauer in Tests sehr kurz halten."""
    monkeypatch.setattr(speech, "START_DELAY", 0.0)
    monkeypatch.setattr(speech, "CHARS_PER_SECOND", 1000.0)
    monkeypatch.setattr(speech, "CHIME_DURATION", 0.0)
    monkeypatch.setattr(speech, "PLAYING_DETECT_TIMEOUT", 0.3)


@pytest.fixture
async def setup(hass: HomeAssistant) -> list[ServiceCall]:
    """Integration einrichten und Benachrichtigungsdienste nachbilden."""
    hass.config.language = "de"
    calls: list[ServiceCall] = []

    async def _record(call: ServiceCall) -> None:
        calls.append(call)

    assert await async_setup_component(hass, "notify", {})
    hass.services.async_register("notify", "alexa_media_alexa_kuche", _record)
    hass.services.async_register("notify", "mobile_app_iphone", _record)

    entry = MockConfigEntry(domain=DOMAIN, title="Zustandsansage")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    hass.states.async_set("binary_sensor.a", "on", {"friendly_name": "Eltern rechts"})
    hass.states.async_set("binary_sensor.b", "on", {"friendly_name": "Gäste WC"})
    hass.states.async_set("binary_sensor.c", "off", {"friendly_name": "Tobi"})
    return calls


async def test_announce_alexa_and_phone(
    hass: HomeAssistant, setup: list[ServiceCall]
) -> None:
    """Alexa bekommt die Art, das Handy den Titel."""
    response = await hass.services.async_call(
        DOMAIN,
        "announce",
        {
            "entities": ["binary_sensor.a", "binary_sensor.b", "binary_sensor.c"],
            "state": "on",
            "message_one": "Das Fenster {namen} ist offen.",
            "message_many": "Die Fenster {namen} sind offen.",
            "targets": ["notify.alexa_media_alexa_kuche", "notify.mobile_app_iphone"],
            "title": "Fenster",
            "alexa_type": "announce",
        },
        blocking=True,
        return_response=True,
    )
    assert response["count"] == 2
    assert response["sent"] is True
    message = "Die Fenster Eltern rechts und Gäste WC sind offen."
    by_service = {call.service: call.data for call in setup}
    assert by_service["alexa_media_alexa_kuche"] == {
        "message": message,
        "data": {"type": "announce"},
    }
    assert by_service["mobile_app_iphone"] == {"message": message, "title": "Fenster"}


async def test_nothing_sent_without_sentence(
    hass: HomeAssistant, setup: list[ServiceCall]
) -> None:
    """Keiner offen und kein Satz bei keinem: nichts senden."""
    await hass.services.async_call(
        DOMAIN,
        "announce",
        {
            "entities": ["binary_sensor.c"],
            "message_many": "{namen} offen",
            "targets": ["notify.mobile_app_iphone"],
        },
        blocking=True,
    )
    assert setup == []


async def test_unknown_target(hass: HomeAssistant, setup: list[ServiceCall]) -> None:
    """Unbekanntes Ziel gibt eine verständliche Fehlermeldung."""
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "announce",
            {
                "entities": ["binary_sensor.a"],
                "message_many": "{namen}",
                "targets": ["notify.gibt_es_nicht"],
            },
            blocking=True,
        )


async def test_target_options(hass: HomeAssistant, setup: list[ServiceCall]) -> None:
    """Die Auswahlliste der Ziele enthält die Dienste."""
    description = hass.data[SERVICE_DESCRIPTION_CACHE][(DOMAIN, "announce")]
    options = description["fields"]["targets"]["selector"]["select"]["options"]
    values = [option["value"] for option in options]
    assert "notify.alexa_media_alexa_kuche" in values
    assert "notify.mobile_app_iphone" in values
    assert "notify.send_message" not in values
    # Beispiele in der Sprache von Home Assistant
    assert description["fields"]["message_many"]["example"] == (
        "{anzahl} eingeschaltet: {namen}."
    )


async def test_unload(hass: HomeAssistant, setup: list[ServiceCall]) -> None:
    """Nach dem Entladen meldet die Aktion einen Fehler."""
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_unload(entry.entry_id)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "announce",
            {
                "entities": ["binary_sensor.a"],
                "message_many": "{namen}",
                "targets": ["notify.mobile_app_iphone"],
            },
            blocking=True,
        )


async def test_target_options_follow_new_services(
    hass: HomeAssistant, setup: list[ServiceCall]
) -> None:
    """Später registrierte Dienste erscheinen in der Auswahlliste."""

    async def _noop(call: ServiceCall) -> None:
        return

    hass.services.async_register("notify", "alexa_media_spaeter", _noop)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=5))
    await hass.async_block_till_done()

    description = hass.data[SERVICE_DESCRIPTION_CACHE][(DOMAIN, "announce")]
    options = description["fields"]["targets"]["selector"]["select"]["options"]
    assert "notify.alexa_media_spaeter" in [option["value"] for option in options]


async def test_no_entities(hass: HomeAssistant, setup: list[ServiceCall]) -> None:
    """Ohne Entitäten und ohne Auswahl gibt es eine klare Fehlermeldung."""
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "announce",
            {"message_many": "{namen}", "targets": ["notify.mobile_app_iphone"]},
            blocking=True,
        )


async def test_announce_by_selection(
    hass: HomeAssistant, setup: list[ServiceCall]
) -> None:
    """Auswahl über einen Bereich mit Geräteklasse."""
    area = ar.async_get(hass).async_create("Flur")
    registry = er.async_get(hass)
    entry = registry.async_get_or_create("binary_sensor", "test", "flur_fenster")
    registry.async_update_entity(entry.entity_id, area_id=area.id)
    hass.states.async_set(
        entry.entity_id, "on", {"friendly_name": "Flur", "device_class": "window"}
    )
    response = await hass.services.async_call(
        DOMAIN,
        "announce",
        {
            "selection": {"area_id": area.id},
            "device_classes": ["window"],
            "message_many": "{anzahl} offen: {namen}",
            "targets": ["notify.mobile_app_iphone"],
        },
        blocking=True,
        return_response=True,
    )
    assert response["names"] == ["Flur"]
    assert setup[0].data["message"] == "1 offen: Flur"


async def test_announce_to_speaker(
    hass: HomeAssistant, setup: list[ServiceCall]
) -> None:
    """Lautsprecher bekommen die Nachricht als Sprache über tts.speak."""
    spoken: list[ServiceCall] = []

    async def _speak(call: ServiceCall) -> None:
        spoken.append(call)

    hass.services.async_register("tts", "speak", _speak)
    hass.states.async_set("tts.engine", "unknown")
    hass.states.async_set("media_player.kitchen", "idle")

    await hass.services.async_call(
        DOMAIN,
        "announce",
        {
            "entities": ["binary_sensor.a"],
            "message_one": "{namen} erkannt",
            "message_many": "{namen} erkannt",
            "targets": ["media_player.kitchen"],
        },
        blocking=True,
    )
    assert spoken[0].data == {
        "entity_id": "tts.engine",
        "media_player_entity_id": "media_player.kitchen",
        "message": "Eltern rechts erkannt",
    }


async def test_speaker_without_engine(
    hass: HomeAssistant, setup: list[ServiceCall]
) -> None:
    """Ohne TTS Engine gibt es eine verständliche Fehlermeldung."""
    hass.states.async_set("media_player.kitchen", "idle")
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "announce",
            {
                "entities": ["binary_sensor.a"],
                "message_many": "{namen}",
                "targets": ["media_player.kitchen"],
            },
            blocking=True,
        )


async def test_translated_state_value(
    hass: HomeAssistant, setup: list[ServiceCall]
) -> None:
    """Zustände ohne Zahl werden übersetzt vorgelesen."""
    hass.states.async_set(
        "binary_sensor.fenster",
        "on",
        {"friendly_name": "Bad", "device_class": "window"},
    )
    response = await hass.services.async_call(
        DOMAIN,
        "announce",
        {
            "entities": ["binary_sensor.fenster"],
            "comparison": "any",
            "message_many": "{liste}",
            "targets": ["notify.mobile_app_iphone"],
        },
        blocking=True,
        return_response=True,
    )
    assert response["values"] == ["Geöffnet"]
    assert response["message"] == "Bad Geöffnet"


async def test_wait_for_speaker(hass: HomeAssistant, setup: list[ServiceCall]) -> None:
    """Bei Lautsprechern wird bis zum Ende der Wiedergabe gewartet."""
    hass.states.async_set("tts.engine", "unknown")
    hass.states.async_set("media_player.kitchen", "idle")

    async def _speak(call: ServiceCall) -> None:
        hass.states.async_set("media_player.kitchen", "playing")
        hass.loop.call_later(0.3, hass.states.async_set, "media_player.kitchen", "idle")

    hass.services.async_register("tts", "speak", _speak)
    response = await hass.services.async_call(
        DOMAIN,
        "announce",
        {
            "entities": ["binary_sensor.a"],
            "message_many": "{namen}",
            "targets": ["media_player.kitchen"],
        },
        blocking=True,
        return_response=True,
    )
    assert response["wait_method"] == "player"
    assert response["waited"] >= 0.3


async def test_wait_alexa_estimate(
    hass: HomeAssistant, setup: list[ServiceCall]
) -> None:
    """Ohne erkennbaren Player wird geschätzt, plus zusätzliche Wartezeit."""
    response = await hass.services.async_call(
        DOMAIN,
        "announce",
        {
            "entities": ["binary_sensor.a"],
            "message_many": "{namen}",
            "targets": ["notify.alexa_media_alexa_kuche"],
            "wait_offset": 0.5,
        },
        blocking=True,
        return_response=True,
    )
    assert response["wait_method"] == "estimate"
    assert response["waited"] >= 0.5


async def test_wait_max_and_disabled(
    hass: HomeAssistant, setup: list[ServiceCall]
) -> None:
    """Maximale Wartezeit greift, ohne Warten geht es sofort weiter."""
    data = {
        "entities": ["binary_sensor.a"],
        "message_many": "{namen}",
        "targets": ["notify.alexa_media_alexa_kuche"],
        "wait_offset": 30,
        "wait_max": 1,
    }
    response = await hass.services.async_call(
        DOMAIN, "announce", data, blocking=True, return_response=True
    )
    assert response["wait_method"] == "max_wait"
    assert response["waited"] < 2

    response = await hass.services.async_call(
        DOMAIN,
        "announce",
        {**data, "wait": False},
        blocking=True,
        return_response=True,
    )
    assert response["waited"] == 0
    assert response["wait_method"] is None


async def test_no_wait_for_phone(hass: HomeAssistant, setup: list[ServiceCall]) -> None:
    """Benachrichtigungen aufs Handy brauchen kein Warten."""
    response = await hass.services.async_call(
        DOMAIN,
        "announce",
        {
            "entities": ["binary_sensor.a"],
            "message_many": "{namen}",
            "targets": ["notify.mobile_app_iphone"],
        },
        blocking=True,
        return_response=True,
    )
    assert response["wait_method"] is None


async def test_player_keeps_playing(
    hass: HomeAssistant, setup: list[ServiceCall], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Spielt der Player danach weiter (z. B. Musik), hängt die Aktion nicht."""
    monkeypatch.setattr(speech, "PLAYER_LIMIT_EXTRA", 0.5)
    hass.states.async_set("tts.engine", "unknown")
    hass.states.async_set("media_player.kitchen", "paused")

    async def _speak(call: ServiceCall) -> None:
        hass.states.async_set("media_player.kitchen", "playing")

    hass.services.async_register("tts", "speak", _speak)
    response = await hass.services.async_call(
        DOMAIN,
        "announce",
        {
            "entities": ["binary_sensor.a"],
            "message_many": "{namen}",
            "targets": ["media_player.kitchen"],
        },
        blocking=True,
        return_response=True,
    )
    assert response["wait_method"] == "player"
    assert response["waited"] < 2
