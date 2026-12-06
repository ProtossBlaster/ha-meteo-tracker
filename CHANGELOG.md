# Changelog

All notable changes to **Meteo Tracker** are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

The version in `custom_components/meteo_tracker/manifest.json` always matches the
latest released git tag (`vX.Y.Z`).

## [Unreleased]

## [0.3.3] - 2026-12-06

Release notes: [v0.3.3](docs/releases/v0.3.3.md).

### Fixed
- **Every place failing** (reported and fixed by @minimicro34 in #12 and #13): when the
  weather request fails for every tracked person, only Home Assistant's own message for
  the failed refresh is logged, not one warning per person on top of it. A partial
  failure still warns for each person concerned.
- **People in the same place**: a failed request is remembered for its rounded
  coordinates during one refresh and not repeated; the next refresh tries again. The
  place counts in the options screen's daily call table.

### Tests
- Complete and partial failures, shared places, retry, rejected key, air pollution
  failures and trackers without coordinates.

## [0.3.2] - 2026-10-30

Release notes: [v0.3.2](docs/releases/v0.3.2.md).

### Fixed
- **One Call 4.0 forecast timelines that keep failing** (reported and fixed by
  @minimicro34 in #10 and #11): the minute-by-minute, hourly and daily forecasts
  log their first failure as a WARNING, later consecutive ones at DEBUG with the
  attempt number, and a recovery at INFO. They used to log a WARNING on every
  failed refresh. The count belongs to a place and a timeline: one person's
  failing forecast is not reset by another person's working one.

### Tests
- Coverage for repeated failures, recovery and two places sharing one client.

## [0.3.1] - 2026-10-04

Release notes: [v0.3.1](docs/releases/v0.3.1.md).

### Fixed
- **One Call 4.0 alert details that answer HTTP 404** (reported in #8, fixed by
  @minimicro34 in #9) are asked for again after 5, 10, 20 and 40 minutes, then
  hourly, instead of on every refresh. Only the first failure is logged as a
  WARNING, later ones at DEBUG, a recovery at INFO; the Refresh button respects
  the wait. Each request is a paid call: five such alerts asked every 10 minutes
  cost 720 calls a day, hourly 120.
- The wait belongs to the alert, not to a place: the detail request carries no
  location, so everyone under the same alert shares it, and an alert missing from
  one response keeps it until nobody has seen it for an hour.
- A request that times out says so: the log read "Error talking to OpenWeather: "
  with nothing after it (#8), and now ends "no answer within 30 s".

### Tests
- Coverage for the retries, the recovery, an alert dropping out of the list, two
  people under one alert and the hourly wait. CI now installs aiohttp, without
  which these tests were skipped.

## [0.3.0] - 2026-09-05

Upgrade instructions, the complete state mapping and rollback notes:
[v0.3.0 release guide](docs/releases/v0.3.0.md).

### Changed
- **Weather alert type states:** the 17 known OpenWeather tags now use stable
  lowercase underscore keys, allowing EN/IT/FR display translations that pass
  Hassfest. French labels contributed by @minimicro34 in #7.
- **Compatibility:** automations/templates comparing the old state must use the
  new key (`Wind` → `wind`, `Extreme high temperature` → `extreme_high_temperature`)
  or compare the new `raw_type` attribute, which retains the OpenWeather tag.
  Existing entity IDs and unique IDs are preserved; no second sensor is added.
- Unknown future tags keep their original value. No active alert still produces
  an unknown state with `raw_type: null`. Full alert text remains untouched.

### Fixed
- Valid state translation keys and synchronized English/source translation files.

## [0.2.4] - 2026-09-04

### Added
- **Weather alert type sensor.** The kind of alert in force is now a state of its own,
  `sensor.weather_alert_type`, instead of existing only inside the weather-alert binary sensor's
  attributes — so it can go straight on a card or trigger an automation without a template
  (asked for by @minimicro34 in #5). It carries the alert's first `tags` value verbatim
  (`Wind`, `Extreme high temperature`, …), reads the first alert that has one, and is unknown
  while no alert is active; overlapping alerts are all still listed in the binary sensor's
  `alerts` attribute.
- `tags` and not `event`, because on **One Call 4.0 `event` arrives empty**: measured on
  2026-09-04 against 14 live alerts from six national services — Italy, Germany, Spain, Portugal,
  the Netherlands and France — every one of them empty, while the same alerts read on 3.0 are
  named. `tags` is present and identically shaped on both versions. The state itself is not
  translated: OpenWeather publishes no closed list of tags, so an enum would go `unknown` the
  first time an unlisted one appeared, and silently. The entity name is translated (EN/IT/FR).

## [0.2.3] - 2026-09-04

### Added
- **French translations**, contributed by @minimicro34 in #4 and asked for in #2. Entity names and
  the whole config/options flow now follow the Home Assistant UI language: previously selecting FR
  translated only the weather descriptions OpenWeather returns, while the entities stayed English.
  All 106 keys, with the `{free}`, `{budget}` and `{version}` placeholders unchanged, and the wind
  rose, moon phases and air-quality labels translated as display names with their state slugs intact.

## [0.2.2] - 2026-09-03

### Fixed
- **Home Assistant 2026.9 logged a deprecation warning on every start.**
  `CONCENTRATION_MICROGRAMS_PER_CUBIC_METER` is deprecated and will be removed in
  Core 2027.8; the air-quality sensors now use `UnitOfDensity.MICROGRAMS_PER_CUBIC_METER`
  instead. `UnitOfDensity` does not exist before Core 2026.7, so the old constant is
  kept as a fallback and the declared minimum (2024.12.0) is unchanged. The unit
  string each installation reports is exactly what its own Core version reported
  before, so no entity history is broken. Reported in #3.

## [0.2.1] - 2026-09-03

Documentation only — no change to the integration's behaviour.

### Fixed
- **The feature list still advertised the old refresh interval.** It read "5-minute
  refresh by default, configurable 1–60 min" — wrong on both numbers since 0.2.0 —
  and never mentioned One Call 4.0, so anyone skimming the first section would not
  learn the integration supports two versions.
- **`info.md` still said the integration refreshes every 5 minutes.**

### Added
- The call-budget grid — refresh interval against the number of Home Assistant
  installations sharing one OpenWeather account — now also appears in `info.md` and
  in `docs/DEVELOPMENT.md`, alongside the README and the two screens inside the
  integration. Every figure in every table was recomputed from `calls_per_refresh()`
  rather than copied: 57 cells checked, all correct.

The 0.1.0 entry below still describes a 5-minute default. That was true when 0.1.0
shipped and is left alone: this file is a record, not a description of today.

## [0.2.0] - 2026-09-03

### Added
- **One Call API 4.0 support.** OpenWeather stopped offering One Call 3.0 to newly
  created accounts, which left new users unable to finish setup at all. The version
  a key can reach is now detected during configuration and stored on the entry;
  existing entries keep 3.0, which is still served and still cheaper. On 4.0 the six
  endpoints are fetched and reassembled into the 3.0 payload shape, so every entity
  behaves exactly as before.

### Added
- **Recovery when OpenWeather stops accepting a key.** The integration had no
  reauthentication step, so a key that stopped working left the entry broken with
  no way back: Home Assistant asks the config flow for `async_step_reauth`, and
  without it the recovery never starts. The only escape was deleting and re-adding
  the integration — and because every entity's unique ID derives from the entry
  id, that lost all of their history. There is now a reauth step that re-probes
  the key, carries the entry to whichever One Call version the key still reaches,
  raises the refresh interval if the new version needs it, and **updates the
  existing entry**, so entities and history survive. This is the path every 3.0
  user would take on the day OpenWeather stops serving 3.0.
- **Move an existing entry between One Call versions.** The version is now a field
  in the integration's options. Detection still picks it when the entry is created,
  but a user who later subscribes to the other product can switch without deleting
  anything — which was impossible before, since detection ran once and always
  preferred 3.0 while 3.0 kept working. The move is checked against OpenWeather
  before it is saved, so an unbought version is refused with its reason rather than
  breaking the entry.

### Changed
- **Default refresh interval is now 10 minutes, was 5.** OpenWeather updates both
  One Call models every 10 minutes and its documentation recommends polling either
  version at that rate, so the old default fetched the same data twice on every
  other cycle. The *minimum* stays at 1 minute on 3.0 for anyone who wants it, and
  existing entries keep the interval they were configured with.
- **The options screen now shows what this installation actually spends.** It reads
  the distinct locations the coordinator last paid for — people standing together
  share one fetch — and lists the daily One Call requests at each interval, marking
  the ones past the free 1,000/day. It also says that the allowance belongs to the
  OpenWeather account, so a second Home Assistant draws from the same pot.
- **Refresh interval has a 10-minute floor on One Call 4.0.** One refresh costs six
  requests there instead of one, and OpenWeather only updates the 4.0 model every ten
  minutes — a shorter interval would pay full price for identical data. 3.0 entries
  are untouched.
- **A refused key now explains itself.** OpenWeather's own reason for a 401 (most
  often a missing "One Call by Call" subscription, or a key created in the last
  couple of hours) is written to the log instead of being replaced with a bare
  "Invalid API key", and the setup form says where to look.
- README, in-app help and the call-budget table now cover both versions, including that the daily allowance belongs to the OpenWeather account and is shared by every key and every installation using it — two Home Assistant instances cannot see each other and can exceed the free tier together.

### Measured against the live One Call 4.0 API on 2026-09-03
- **Full parity with 3.0.** Both versions were fetched for the same point in the
  same minute and pushed through all 40 sensors: **no sensor loses a value on 4.0**.
  The four that differ do so only by model precision (4.0 runs OpenWeather's OWHL
  model), e.g. a maximum of 32.39 °C against 32.92 °C.
- **Alerts arrive better, not worse.** OpenWeather's own migration guide lists
  `tags` as gone from 4.0 — it is not: the live endpoint returns it, identical to
  3.0, and it is passed through. The alert `description` arrives as a per-language
  list, so an Italian install now reads its alerts **in Italian**, where 3.0
  answered in English.
- **Alert `event` can come back empty.** For a live Meteoalarm alert that 3.0
  titled *Yellow High-temperature Warning*, 4.0 returned an empty `event`. Rather
  than draw a nameless alert, the alert's own tag stands in (*Extreme high
  temperature*); with no tag either, the field is omitted rather than emptied.
  Observed on one alert, so it may not be universal.
- When more than 10 alerts are active at one point, only the first 10 are fetched
  (each costs a request on 4.0); the count is logged.

## [0.1.3] - 2026-06-11

### Changed
- **Daily summary is now localised.** OpenWeather's own `summary` text is
  English-only, so the `daily_summary` weather attribute and the *Daily summary*
  sensor are now composed from the (translated) day description + temperature
  range + rain probability, using symbols — e.g. `Nubi sparse · 14–24° · 🌧️ 20%`.
  Reads correctly in any language, with no extra API calls.

## [0.1.2] - 2026-06-11

### Added
- **Refresh button** per tracked person (`button.<person>_refresh`): forces an
  immediate OpenWeather update without waiting for the refresh interval. It is
  always pressable, so it doubles as a manual retry when data is stale.

## [0.1.1] - 2026-06-11

### Added
- The `weather` entity now exposes OpenWeather's precise, **localised description**
  as state attributes — the fine wording HA's 15-state `condition` cannot hold:
  - `detailed_description` (e.g. *"Temporale con pioggia forte"*),
  - `daily_summary` (human-readable day summary),
  - `alert`, `alert_active`, `alert_count` (active government weather alert),
  - `openweather_id` (raw OpenWeather condition code, for templating).

## [0.1.0] - 2026-06-11

Initial release. 🎉

### Added
- **Per-person weather**: pick one or more `device_tracker` entities; each becomes
  its own Home Assistant device with a `weather.<person>` entity that follows that
  person's live location.
- **Multi-user**: follow as many people as you like from a single config entry.
- **OpenWeather One Call API 3.0** backend: current conditions plus **hourly (48 h)**,
  **daily (8 days)** and **twice-daily** forecasts via the modern HA forecast API.
- **40 sensors per person**: temperature / apparent / min / max / dew point,
  pressure, humidity, UV index, cloud coverage, visibility, wind
  (speed / gust / bearing / compass direction), precipitation
  (last hour / next hour / probability / rain today / snow today), condition,
  weather description, daily summary, sunrise / sunset / moonrise / moonset,
  moon phase, and air quality (AQI + PM2.5, PM10, O₃, NO₂, SO₂, CO, NO, NH₃).
- **2 binary sensors per person**: government **weather alert** (with full alert
  details in attributes) and **precipitation expected** within the next hour.
- **5-minute refresh** by default, configurable 1–60 minutes via the options flow.
- **Call-budget friendly**: identical coordinates are de-duplicated (~11 m), so
  people in the same place share a single API call.
- **UI config & options flow** (no YAML); **bilingual EN / IT**.
- **Diagnostics** download with the API key and exact coordinates redacted.
- App **icon** and CI (HACS + hassfest + unit tests).

[Unreleased]: https://github.com/ProtossBlaster/ha-meteo-tracker/compare/v0.3.3...HEAD
[0.1.3]: https://github.com/ProtossBlaster/ha-meteo-tracker/releases/tag/v0.1.3
[0.1.2]: https://github.com/ProtossBlaster/ha-meteo-tracker/releases/tag/v0.1.2
[0.1.1]: https://github.com/ProtossBlaster/ha-meteo-tracker/releases/tag/v0.1.1
[0.1.0]: https://github.com/ProtossBlaster/ha-meteo-tracker/releases/tag/v0.1.0
