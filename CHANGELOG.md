# Changelog

## 0.4.0

- New placeholders `{values}` and `{list}` to read out the current value of each entity
- Numbers use the display precision of the entity and the decimal separator of the language
- Other states are translated as shown in the dashboard
- New option Unit: symbol, spelled out or none
- New comparison any, to read out values without a condition
- Wait until finished speaking (on by default): media players are tracked by their state, Alexa is estimated from the text length
- New options Additional wait time and Maximum wait time

## 0.3.0

- Media players as targets, spoken via a text to speech engine
- New field Comparison: is equal to, is not equal to, is above, is below
- New icon and logo, not tied to a single use case
- README rewritten with examples for different use cases

## 0.2.1

- Selection supports excluded targets (Exclude, Home Assistant 2026.11)

## 0.2.0

- New field Selection: floors, areas, devices or labels, evaluated on every run
- New filters Device class and Entity type for the selection
- Entities is now optional, at least one of Entities or Selection is required

## 0.1.1

- Fix: target list was not updated after notify services or entities were added later (e.g. after a restart)

## 0.1.0

- Action `state_announce.announce`
- Messages for one, multiple and no match with placeholders for names and count
- Name source: alias, name, name without area
- Targets: notify entities and notify services, Alexa Media Player output type
- Optional reporting of unavailable entities
- Response data
