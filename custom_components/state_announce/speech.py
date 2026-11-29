"""Warten, bis eine Sprachausgabe fertig ist.

Lautsprecher in Home Assistant zeigen über ihren Zustand, ob sie gerade
spielen. Das wird bevorzugt genutzt. Wo das nicht geht (z. B. bei Alexa,
deren Player bei Sprachausgaben oft gar nicht oder verspätet umschaltet),
wird die Sprechdauer aus der Länge des Textes geschätzt.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import logging

from homeassistant.const import STATE_PLAYING
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event

from .const import ALEXA_SERVICE_PREFIX, ALEXA_TYPE_ANNOUNCE, MEDIA_PLAYER_DOMAIN
from .targets import KIND_SERVICE, KIND_SPEAKER, Target

_LOGGER = logging.getLogger(__name__)

# Gesprochene Zeichen pro Sekunde, gemittelt über übliche Sprachausgaben
CHARS_PER_SECOND = 14.0
# Verzögerung bis die Ausgabe startet (Cloud, Netzwerk, Puffer)
START_DELAY = 2.0
# Dauer des Gongs vor einer Alexa Ansage
CHIME_DURATION = 2.0
# So lange wird gewartet, ob ein Player auf "spielt" umschaltet
PLAYING_DETECT_TIMEOUT = 5.0
# Obergrenze beim Warten auf den Player: geschätzte Dauer mal Faktor plus Zuschlag
PLAYER_LIMIT_FACTOR = 2.0
PLAYER_LIMIT_EXTRA = 5.0


def estimate_duration(message: str, chime: bool = False) -> float:
    """Sprechdauer eines Textes in Sekunden schätzen."""
    duration = START_DELAY + len(message) / CHARS_PER_SECOND
    if chime:
        duration += CHIME_DURATION
    return round(duration, 1)


def player_for_target(hass: HomeAssistant, target: Target) -> str | None:
    """Zugehörigen Media Player eines Ziels finden, falls vorhanden."""
    if target.kind == KIND_SPEAKER:
        return target.value
    if target.is_alexa:
        # notify.alexa_media_kueche gehört zu media_player.kueche
        object_id = target.object_id.removeprefix(f"{ALEXA_SERVICE_PREFIX}_")
        entity_id = f"{MEDIA_PLAYER_DOMAIN}.{object_id}"
        if hass.states.get(entity_id) is not None:
            return entity_id
    return None


def is_spoken(target: Target) -> bool:
    """Ziel gibt die Nachricht als Sprache aus."""
    return target.kind == KIND_SPEAKER or (
        target.kind == KIND_SERVICE and target.is_alexa
    )


@dataclass
class _Watcher:
    """Beobachtet einen Player: fängt er an zu spielen, und wann hört er auf."""

    entity_id: str | None
    started: asyncio.Event = field(default_factory=asyncio.Event)
    finished: asyncio.Event = field(default_factory=asyncio.Event)
    was_playing: bool = False


class SpeechWaiter:
    """Wartet auf das Ende der Sprachausgabe aller sprechenden Ziele.

    Ablauf: vor dem Senden mit start() die Beobachtung beginnen, danach
    mit wait() warten. So geht kein kurzer Zustandswechsel verloren.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        targets: list[Target],
        message: str,
        alexa_type: str,
        offset: float,
        max_wait: float,
    ) -> None:
        self._hass = hass
        self._message = message
        self._chime = alexa_type == ALEXA_TYPE_ANNOUNCE
        self._offset = offset
        self._max_wait = max_wait
        self._spoken = [target for target in targets if is_spoken(target)]
        self._watchers: list[_Watcher] = []
        self._unsub = None
        self._start_time = 0.0
        self.method: str | None = None

    @property
    def needed(self) -> bool:
        """Gibt es überhaupt ein Ziel, auf das gewartet werden muss."""
        return bool(self._spoken)

    @callback
    def start(self) -> None:
        """Beobachtung der Player starten. Vor dem Senden aufrufen."""
        self._start_time = self._hass.loop.time()
        players: list[str] = []
        for target in self._spoken:
            entity_id = player_for_target(self._hass, target)
            watcher = _Watcher(entity_id)
            if entity_id is not None:
                state = self._hass.states.get(entity_id)
                # Spielt der Player schon (z. B. Musik), ist das Ende nicht erkennbar
                watcher.was_playing = state is not None and state.state == STATE_PLAYING
                players.append(entity_id)
            self._watchers.append(watcher)

        if not players:
            return

        @callback
        def _state_changed(event: Event[EventStateChangedData]) -> None:
            new_state = event.data["new_state"]
            for watcher in self._watchers:
                if watcher.entity_id != event.data["entity_id"]:
                    continue
                if new_state is not None and new_state.state == STATE_PLAYING:
                    watcher.started.set()
                elif watcher.started.is_set():
                    watcher.finished.set()

        self._unsub = async_track_state_change_event(
            self._hass, players, _state_changed
        )

    def _remaining(self, seconds: float) -> float:
        """Restzeit ab dem Start der Beobachtung."""
        return max(seconds - (self._hass.loop.time() - self._start_time), 0.0)

    async def _wait_one(self, watcher: _Watcher) -> str:
        estimate = estimate_duration(self._message, self._chime)
        if watcher.entity_id is not None and not watcher.was_playing:
            try:
                async with asyncio.timeout(PLAYING_DETECT_TIMEOUT):
                    await watcher.started.wait()
            except TimeoutError:
                pass
            if watcher.started.is_set():
                # Obergrenze, falls der Player danach z. B. Musik fortsetzt
                # und deshalb gar nicht mehr aus "spielt" herauskommt
                limit = self._remaining(
                    estimate * PLAYER_LIMIT_FACTOR + PLAYER_LIMIT_EXTRA
                )
                try:
                    async with asyncio.timeout(limit):
                        await watcher.finished.wait()
                except TimeoutError:
                    pass
                if self._offset > 0:
                    await asyncio.sleep(self._offset)
                return "player"
        await asyncio.sleep(self._remaining(estimate + self._offset))
        return "estimate"

    async def wait(self) -> float:
        """Warten, bis alle sprechenden Ziele fertig sind.

        Gibt die gewartete Zeit in Sekunden zurück.
        """
        try:
            if self._watchers:
                async with asyncio.timeout(self._max_wait):
                    methods = await asyncio.gather(
                        *(self._wait_one(watcher) for watcher in self._watchers)
                    )
                self.method = "player" if "estimate" not in methods else "estimate"
        except TimeoutError:
            self.method = "max_wait"
            _LOGGER.debug("Maximale Wartezeit von %s s erreicht", self._max_wait)
        finally:
            self.stop()
        return round(self._hass.loop.time() - self._start_time, 1)

    @callback
    def stop(self) -> None:
        """Beobachtung beenden."""
        if self._unsub is not None:
            self._unsub()
            self._unsub = None
