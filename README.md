<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/dark_logo.png">
    <img src="docs/logo.png" alt="State Announce" height="96">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/tobi136B/ha_state_announce/actions/workflows/validate.yml"><img src="https://github.com/tobi136B/ha_state_announce/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://github.com/tobi136B/ha_state_announce/releases"><img src="https://img.shields.io/github/v/release/tobi136B/ha_state_announce" alt="Release"></a>
  <img src="https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5" alt="Home Assistant 2026.3+">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/tobi136B/ha_state_announce" alt="License"></a>
</p>

# State Announce

[Deutsch](README.de.md) | English

Sometimes you don't want to know *whether* something is on, open or detected. You want to know *which*. State Announce takes a group of entities, picks out the ones in the state you care about and turns them into one natural sentence:

> "2 lights are still on: Hallway and Garage."
> "Person and animal detected."
> "Battery low: Front door and Bathroom sensor."
> "It is currently 19.7 degrees Celsius in the bathroom."

That sentence goes wherever you want it: a phone notification, a TV, a smart speaker, Alexa, or any speaker Home Assistant can talk through. No templates involved.

## What it can check

Anything that has a state, and it can read out the value too. A few ideas:

- lights or switches left on
- open windows, doors or covers
- people, vehicles or animals detected by a camera
- who is at home
- batteries below a certain level
- the current temperature, voltage, power or any other reading
- devices that are running or reporting a problem

You pick the entities one by one, or let it find them by floor, area, device or label. A selection is looked up again every time the action runs, so devices you add later are included automatically.

## Where it can send

| Target | How the message arrives |
|---|---|
| Notify entities (mobile app, TV, wall display, …) | as a notification |
| Notify services (older integrations) | as a notification |
| Media players (Google, Sonos, HA Voice, …) | spoken via a text to speech engine |
| Alexa via [Alexa Media Player](https://github.com/alandtse/alexa_media_player) | spoken, plain or as an announcement with chime |

All available targets show up in a dropdown. You can pick several at once.

## Installation

Home Assistant 2026.11 or newer:

1. Open **Settings > Marketplace** and select **Add from link**.
2. Enter `tobi136B/ha_state_announce` and choose the type **Integration**.
3. Install **State Announce**.
4. Go to **Settings > Devices & services > Add integration** and add **State Announce**.

On older versions, add the repository to HACS as a custom repository of type **Integration**.

## Usage

Add the action **Announce states** to an automation or script.

### What to check

| Field | Description |
|---|---|
| Entities | Individual entities, checked in the given order. |
| Selection | Floors, areas, devices or labels, with optional exclusions. |
| Device class | Filter for the selection, e.g. window, motion or battery. |
| Entity type | Filter for the selection, e.g. light or switch. |
| State | The state or number to look for. Default `on`. |
| Comparison | is equal to, any, is not equal to, is above, is below. |

The entity count shown under Selection is the total of the floor or area. The filters are applied when the action runs. Disabled, hidden, diagnostic and configuration entities are always skipped.

### What to say

| Field | Sent when |
|---|---|
| Message for one match | exactly one entity matches (falls back to the next field if empty) |
| Message for multiple matches | two or more match |
| Message for no match | nothing matches (nothing is sent if empty) |

Use these placeholders in any message:

| Placeholder | Replaced with |
|---|---|
| `{names}` | the names, joined as `A`, `A and B` or `A, B and C` |
| `{values}` | the current values, e.g. `19.7 °C` or `19.7 °C and 21 °C` |
| `{list}` | name and value together, e.g. `Bath 19.7 °C and Kitchen 21 °C` |
| `{count}` | how many matched |

The German placeholders `{namen}`, `{werte}`, `{liste}` and `{anzahl}` work too. The joining word follows the language of your Home Assistant.

Having separate messages for one and for several matches means the grammar is always right, and you can decide whether the count should be spoken:

| Message | Result with 2 matches |
|---|---|
| `{count} lights are still on: {names}.` | 2 lights are still on: Hallway and Garage. |
| `Still on: {names}.` | Still on: Hallway and Garage. |
| `{names} detected.` | Person and animal detected. |

Voice output reads the number as a word.

### Reading out values

`{values}` and `{list}` contain the current state of each matching entity:

- Numbers are rounded to the display precision set for the entity in Home Assistant and use the decimal separator of your language.
- Other states are translated the way the dashboard shows them, e.g. a window contact becomes "Open".
- The **Unit** option decides how units are written: as a symbol (`19.7 °C`), spelled out (`19.7 degrees Celsius`) or left out. Spelled out sounds more natural on a speaker.

To simply read out a value, set **Comparison** to **any**. Every entity that is available then counts as a match, whatever its state. Your automation decides when the announcement happens, for example when the temperature drops below 20 °C.

### Names

The **Name source** option decides what is said for each entity: its alias, its name, or its name without the area. Aliases are the easiest way to get short, natural names such as "Hallway" or "animal". You set them per entity under **Settings > Devices & services > Entities > (entity) > Settings > Voice assistants > Aliases**.

### Advanced options

| Option | Description |
|---|---|
| Name source | Alias (otherwise name), name, or name without area |
| Unit | Symbol, spelled out or none, for `{values}` and `{list}` |
| Text to speech engine | Used for media player targets. Empty: the first available engine |
| Wait until finished speaking | On by default, see above |
| Additional wait time | Seconds added to the detected or estimated duration, can be negative |
| Maximum wait time | Upper limit, default 60 seconds |
| Title | Notification title for targets that support one |
| Alexa output | Plain speech or announcement with chime, Alexa Media Player only |
| Report unavailable | Also mention entities that are unavailable |
| Message for unavailable | Default `Not reachable: {names}.` |

If one target fails, the others still get the message. The action reports the failed target afterwards.

### Waiting until speech is finished

By default the action only returns once the announcement has been spoken, so the next step of your automation doesn't talk over it or cut it off. No delays to guess.

- **Media players** in Home Assistant report when they are playing. The action waits until playback has ended.
- **Alexa** doesn't report when it has finished speaking. The action first checks whether the matching Alexa player switches to playing. If it doesn't, the duration is estimated from the length of the message, plus the chime for announcements.
- **Notifications** (phone, TV, …) don't need any waiting.

If the next step still starts too early, increase **Additional wait time** by a second or two. If it waits too long, use a negative value. **Maximum wait time** makes sure nothing ever hangs. How long the action actually waited is shown in the automation trace.

## Examples

### Camera detections

```yaml
action: state_announce.announce
data:
  entities:
    - binary_sensor.front_door_person
    - binary_sensor.front_door_vehicle
    - binary_sensor.front_door_animal
  message_one: "{names} detected."
  message_many: "{names} detected."
  targets:
    - media_player.living_room_speaker
```

With aliases "Person", "Vehicle" and "Animal", two detections at once are announced as "Person and animal detected."

### Read out a temperature

```yaml
action: state_announce.announce
data:
  entities:
    - sensor.bathroom_temperature
  comparison: any
  message_many: "It is currently {values} in the {names}."
  unit_mode: words
  targets:
    - media_player.bathroom_speaker
```

With the alias "bathroom" this says "It is currently 19.7 degrees Celsius in the bathroom." The same works for any other reading, e.g. `The {names} is drawing {values}.` for a plug.

### Several readings at once

```yaml
action: state_announce.announce
data:
  selection:
    device_id: 0123456789abcdef
  domains:
    - sensor
  comparison: any
  message_many: "Current readings: {list}."
  unit_mode: words
  targets:
    - notify.mobile_app_phone
```

Result: "Current readings: Voltage 233 volts, Current 5 amps and Power 1150 watts."

### Lights left on

```yaml
action: state_announce.announce
data:
  selection:
    floor_id: ground_floor
  domains:
    - light
  message_one: "{names} is still on."
  message_many: "{count} lights are still on: {names}."
  targets:
    - notify.mobile_app_phone
  title: Lights
```

### Low batteries

```yaml
action: state_announce.announce
data:
  selection:
    label_id: battery_powered
  device_classes:
    - battery
  domains:
    - sensor
  state: "20"
  comparison: below
  message_one: "Battery low: {names}."
  message_many: "{count} batteries are low: {names}."
  targets:
    - notify.mobile_app_phone
```

### Open windows on a floor

```yaml
action: state_announce.announce
data:
  selection:
    floor_id: upstairs
  device_classes:
    - window
  message_one: "{names} is open."
  message_many: "{count} windows are open: {names}."
  message_none: "All windows are closed."
  targets:
    - notify.alexa_media_kitchen
```

### Who is home

```yaml
action: state_announce.announce
data:
  entities:
    - person.anna
    - person.ben
  state: home
  message_one: "{names} is home."
  message_many: "{names} are home."
  message_none: "Nobody is home."
  targets:
    - notify.mobile_app_phone
```

## Response data

The action can hand its result to a response variable, for example to use the sentence somewhere else:

```yaml
names: ["Hallway", "Garage"]
values: ["On", "On"]
count: 2
unavailable: []
message: "2 lights are still on: Hallway and Garage."
sent: true
waited: 0
wait_method: null  # player, estimate or max_wait
```

## Development

```bash
pip install -r requirements_test.txt
pytest
ruff check custom_components tests
```

## License

[MIT](LICENSE)
