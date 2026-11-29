"""State Announce: Nachricht mit allen Entitäten, die einen Zustand haben."""

from __future__ import annotations

import copy
import logging
from pathlib import Path
from typing import Any

from homeassistant.components.notify import DOMAIN as NOTIFY_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_SERVICE_REGISTERED, EVENT_SERVICE_REMOVED
from homeassistant.core import (
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.service import async_set_service_schema
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType
from homeassistant.util.yaml import load_yaml_dict
import voluptuous as vol

from .announce import build_message, collect_entities, evaluate, language_texts
from .const import (
    ALEXA_TYPE_TTS,
    ALEXA_TYPES,
    ATTR_ALEXA_TYPE,
    ATTR_COMPARISON,
    ATTR_DEVICE_CLASSES,
    ATTR_DOMAINS,
    ATTR_ENTITIES,
    ATTR_MESSAGE_MANY,
    ATTR_MESSAGE_NONE,
    ATTR_MESSAGE_ONE,
    ATTR_MESSAGE_UNAVAILABLE,
    ATTR_NAME_SOURCE,
    ATTR_REPORT_UNAVAILABLE,
    ATTR_SELECTION,
    ATTR_STATE,
    ATTR_TARGETS,
    ATTR_TITLE,
    ATTR_TTS_ENGINE,
    ATTR_UNIT_MODE,
    ATTR_WAIT,
    ATTR_WAIT_MAX,
    ATTR_WAIT_OFFSET,
    COMPARISON_EQUAL,
    COMPARISONS,
    DATA_BASE_DESCRIPTION,
    DEFAULT_WAIT_MAX,
    DEFAULT_WAIT_OFFSET,
    DOMAIN,
    MEDIA_PLAYER_DOMAIN,
    NAME_SOURCE_ALIAS,
    NAME_SOURCES,
    SERVICE_ANNOUNCE,
    UNIT_MODES,
    UNIT_SYMBOL,
)
from .speech import SpeechWaiter
from .targets import (
    build_target_options,
    resolve_targets,
    resolve_tts_engine,
    send_to_targets,
)
from .values import async_load_translations

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Auswahl wie bei einem Ziel, inklusive "Ziel ausnehmen" (exclude, ab HA 2026.11)
SELECTION_SCHEMA = vol.Schema(
    {
        **cv.TARGET_FIELDS,
        vol.Optional("exclude"): vol.Any(None, vol.Schema(cv.TARGET_FIELDS)),
    }
)

SERVICE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTITIES, default=list): cv.entity_ids,
        vol.Optional(ATTR_SELECTION): vol.Any(None, SELECTION_SCHEMA),
        vol.Optional(ATTR_DEVICE_CLASSES, default=list): vol.All(
            cv.ensure_list, [cv.string]
        ),
        vol.Optional(ATTR_DOMAINS, default=list): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(ATTR_STATE, default="on"): cv.string,
        vol.Optional(ATTR_COMPARISON, default=COMPARISON_EQUAL): vol.In(COMPARISONS),
        vol.Optional(ATTR_NAME_SOURCE, default=NAME_SOURCE_ALIAS): vol.In(NAME_SOURCES),
        vol.Optional(ATTR_MESSAGE_ONE): cv.string,
        vol.Required(ATTR_MESSAGE_MANY): cv.string,
        vol.Optional(ATTR_MESSAGE_NONE): cv.string,
        vol.Optional(ATTR_REPORT_UNAVAILABLE, default=False): cv.boolean,
        vol.Optional(ATTR_MESSAGE_UNAVAILABLE): cv.string,
        vol.Required(ATTR_TARGETS): vol.All(cv.ensure_list, [cv.string]),
        vol.Optional(ATTR_TITLE): cv.string,
        vol.Optional(ATTR_ALEXA_TYPE, default=ALEXA_TYPE_TTS): vol.In(ALEXA_TYPES),
        vol.Optional(ATTR_TTS_ENGINE): cv.entity_id,
        vol.Optional(ATTR_UNIT_MODE, default=UNIT_SYMBOL): vol.In(UNIT_MODES),
        vol.Optional(ATTR_WAIT, default=True): cv.boolean,
        vol.Optional(ATTR_WAIT_OFFSET, default=DEFAULT_WAIT_OFFSET): vol.All(
            vol.Coerce(float), vol.Range(min=-30, max=120)
        ),
        vol.Optional(ATTR_WAIT_MAX, default=DEFAULT_WAIT_MAX): vol.All(
            vol.Coerce(float), vol.Range(min=1, max=600)
        ),
    }
)

type StateAnnounceConfigEntry = ConfigEntry[None]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Aktion registrieren (laut HA Richtlinie in async_setup)."""

    async def _async_handle_announce(call: ServiceCall) -> ServiceResponse:
        """Aktion Zustand ansagen ausführen."""
        if not hass.config_entries.async_loaded_entries(DOMAIN):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="not_loaded"
            )

        # Ziele zuerst prüfen, damit Tippfehler sofort auffallen
        targets = resolve_targets(hass, call.data[ATTR_TARGETS])
        tts_engine = resolve_tts_engine(hass, targets, call.data.get(ATTR_TTS_ENGINE))

        if not call.data[ATTR_ENTITIES] and not call.data.get(ATTR_SELECTION):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_entities"
            )

        entity_ids = collect_entities(
            hass,
            call.data[ATTR_ENTITIES],
            call.data.get(ATTR_SELECTION),
            call.data[ATTR_DEVICE_CLASSES],
            call.data[ATTR_DOMAINS],
            call.data[ATTR_NAME_SOURCE],
        )
        translations = await async_load_translations(hass, entity_ids)
        result = evaluate(
            hass,
            entity_ids,
            call.data[ATTR_STATE],
            call.data[ATTR_NAME_SOURCE],
            call.data[ATTR_COMPARISON],
            call.data[ATTR_UNIT_MODE],
            translations,
        )
        result.message = build_message(
            hass,
            result,
            message_one=call.data.get(ATTR_MESSAGE_ONE),
            message_many=call.data[ATTR_MESSAGE_MANY],
            message_none=call.data.get(ATTR_MESSAGE_NONE),
            report_unavailable=call.data[ATTR_REPORT_UNAVAILABLE],
            message_unavailable=call.data.get(ATTR_MESSAGE_UNAVAILABLE),
        )

        sent = False
        waited = 0.0
        wait_method = None
        if result.message and targets:
            waiter = SpeechWaiter(
                hass,
                targets,
                result.message,
                call.data[ATTR_ALEXA_TYPE],
                call.data[ATTR_WAIT_OFFSET],
                call.data[ATTR_WAIT_MAX],
            )
            wait = call.data[ATTR_WAIT] and waiter.needed
            if wait:
                # Beobachtung vor dem Senden starten, damit nichts verloren geht
                waiter.start()
            try:
                await send_to_targets(
                    hass,
                    targets,
                    result.message,
                    call.data.get(ATTR_TITLE),
                    call.data[ATTR_ALEXA_TYPE],
                    tts_engine,
                )
            except Exception:
                waiter.stop()
                raise
            sent = True
            if wait:
                # Erst weitermachen, wenn fertig gesprochen ist
                waited = await waiter.wait()
                wait_method = waiter.method

        if not call.return_response:
            return None
        return {
            "names": result.names,
            "values": result.values,
            "count": result.count,
            "unavailable": result.unavailable,
            "message": result.message,
            "sent": sent,
            "waited": waited,
            "wait_method": wait_method,
        }

    hass.services.async_register(
        DOMAIN,
        SERVICE_ANNOUNCE,
        _async_handle_announce,
        schema=SERVICE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    return True


async def _async_base_description(hass: HomeAssistant) -> dict[str, Any]:
    """Beschreibung der Aktion aus services.yaml einmalig laden."""
    if DATA_BASE_DESCRIPTION not in hass.data:
        path = Path(__file__).parent / "services.yaml"
        services = await hass.async_add_executor_job(load_yaml_dict, str(path))
        hass.data[DATA_BASE_DESCRIPTION] = services[SERVICE_ANNOUNCE]
    return hass.data[DATA_BASE_DESCRIPTION]


async def _async_update_target_options(hass: HomeAssistant) -> None:
    """Auswahlliste der Ziele in der Aktion aktualisieren."""
    description = copy.deepcopy(await _async_base_description(hass))
    fields = description["fields"]
    fields[ATTR_TARGETS]["selector"]["select"]["options"] = build_target_options(hass)

    # Beispiele passend zur Sprache von Home Assistant
    texts = language_texts(hass)
    advanced = fields["advanced_options"]["fields"]
    fields[ATTR_MESSAGE_ONE]["example"] = texts["example_one"]
    fields[ATTR_MESSAGE_MANY]["example"] = texts["example_many"]
    fields[ATTR_MESSAGE_NONE]["example"] = texts["example_none"]
    advanced[ATTR_MESSAGE_UNAVAILABLE]["example"] = texts["example_unavailable"]
    advanced[ATTR_TITLE]["example"] = texts["example_title"]
    async_set_service_schema(hass, DOMAIN, SERVICE_ANNOUNCE, description)


async def async_setup_entry(
    hass: HomeAssistant, entry: StateAnnounceConfigEntry
) -> bool:
    """Eintrag laden: Zielliste füllen und bei Änderungen nachführen."""

    async def _async_refresh() -> None:
        # Muss eine async Funktion sein, sonst führt der Debouncer sie
        # im Executor aus und die Liste wird nie aktualisiert
        await _async_update_target_options(hass)

    debouncer: Debouncer[None] = Debouncer(
        hass,
        _LOGGER,
        cooldown=2.0,
        immediate=False,
        function=_async_refresh,
    )

    @callback
    def _service_changed(event: Event) -> None:
        if event.data.get("domain") == NOTIFY_DOMAIN:
            debouncer.async_schedule_call()

    @callback
    def _registry_changed(event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        entity_id = event.data.get("entity_id", "")
        if entity_id.startswith((f"{NOTIFY_DOMAIN}.", f"{MEDIA_PLAYER_DOMAIN}.")):
            debouncer.async_schedule_call()

    @callback
    def _started(_hass: HomeAssistant) -> None:
        # Nach dem Start sind alle Geräte da, Liste einmal komplett neu bauen
        debouncer.async_schedule_call()

    entry.async_on_unload(
        hass.bus.async_listen(EVENT_SERVICE_REGISTERED, _service_changed)
    )
    entry.async_on_unload(
        hass.bus.async_listen(EVENT_SERVICE_REMOVED, _service_changed)
    )
    entry.async_on_unload(
        hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _registry_changed)
    )
    entry.async_on_unload(async_at_started(hass, _started))
    entry.async_on_unload(debouncer.async_shutdown)

    await _async_update_target_options(hass)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: StateAnnounceConfigEntry
) -> bool:
    """Eintrag entladen: Zielliste auf den Grundzustand zurücksetzen."""
    description = await _async_base_description(hass)
    async_set_service_schema(hass, DOMAIN, SERVICE_ANNOUNCE, copy.deepcopy(description))
    return True
