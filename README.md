# Scattered Showers

A homemade weather dashboard for three backyard weather stations, and for any place in the US you pick. One HTML page, updated every 5 minutes by a robot, no server, no monthly bill.

**Live page: https://derrikidennis.github.io/scattered-showers/**

Version 1.5.1 (2027-01-02). What changed: [CHANGELOG.md](CHANGELOG.md).

![The Scattered Showers dashboard in dark mode, showing the Fort Wayne station: a sky banner, current conditions and the 48-hour temperature line](docx/img/Scattered_Showers_Screenshot.png)

The stations are Acurite personal weather stations in Fort Wayne (Indiana), Elgin (Texas) and Kingsburg (California). The page works as a normal website and also installs to a phone or tablet home screen.

## What's on the page

- A card per station with current temperature, wind, humidity, pressure and rain, and a gauge view when you pick one station
- History charts, each with a Chart/Table switch if you'd rather read numbers
- A 5-day forecast for each station, plus a 48-hour forecast drawn as a temperature line with a weather icon for each hour, colored like the Temperature gauge, with moving streaks on windy hours, both from the National Weather Service
- Time ranges from Today up to everything saved, or pick your own dates
- A station reporting health table that counts outages
- Active National Weather Service alerts for each location, colored the way the NWS colors them
- A sky banner at the top of each station's page: the town drawn to match the place, with sky, rain, wind, fog, smoke and snow that follow what is really happening, a sun, moon and night constellations, and trees and grass that change with the seasons. Rain and wind come from the station itself, sky from the nearest airport reports, and the page says so when something comes from an airport or from radar
- Current location and Custom location: type an address, city, zip code or airport code (or let the browser find you) and get the same banner, conditions, forecast and radar for that spot
- A radar map that fits each station, with a snowfall estimate for the last 72 hours
- Record highs and lows for every calendar day, from the long NOAA climate record
- Light, dark or automatic theme, plus optional rain and wind animations (the Effects button)
- A written How To Guide: [docx/Scattered_Showers_Guide.html](docx/Scattered_Showers_Guide.html)

Station history starts on 2026-10-15, when the collector first ran. Stations drop readings now and then. The page keeps track of the gaps instead of hiding them.

## How it works

```mermaid
flowchart LR
  P["Cloudflare Worker<br/>every 5 minutes"] --> R["GitHub Actions robot"]
  WU["Weather Underground<br/>station readings"] --> R
  NWS["National Weather Service<br/>forecast and alerts"] --> R
  OM["Open-Meteo<br/>snowfall estimate"] --> R
  NOAA["NOAA climate record<br/>daily records"] --> R
  R --> D[("data branch<br/>CSV and JSON")]
  R --> S["GitHub Pages<br/>one HTML page"]
```

One robot run does five things: fetch the readings, build the page, check the page and data for anything private, save the data, publish the page. The live reading is taken on every run. Station history comes in about every 15 minutes, forecasts and snowfall about hourly, the record highs and lows about monthly.

A few choices that look odd until you know why:

- **A Cloudflare Worker presses the button.** GitHub's own scheduler fired once in about 11 hours for this repo, so it was removed. The Worker (code in `scr/pinger_worker.js`) starts the robot every 5 minutes instead.
- **The data lives on its own `data` branch.** Every run saves a commit there, so that branch has well over a thousand commits. Keeping it away from `main` keeps the code history readable.
- **The page is one self-contained HTML file** with the data baked in. A page you leave open checks a tiny file and reloads itself when a newer build exists.
- **`main` gets automatic empty commits.** The robot adds one when the live page falls behind, and at least once a day regardless. See "Rough edges" below.

## Privacy by design

The repo is public and the stations are at people's homes, so the robot refuses to publish anything it shouldn't. Station coordinates are rounded to 3 decimals (about 100 meters). No street addresses appear anywhere. API keys live in GitHub secrets and never in a file. Before every publish, `scr/publish.py --check` scans the page and the data and stops the whole run if it finds coordinates with more than 3 decimals, street-address-looking text, an email address, or the shape of a key.

**Custom and Current location.** What you type, or the spot your browser reports, goes straight from your browser to the services in the table below. It doesn't pass through any server of mine. The page remembers terrain and town-size lookups in your browser's own storage so it doesn't ask twice.

## Where the data comes from

| Source | Used for | Key needed |
|---|---|---|
| [Weather Underground](https://www.wunderground.com/) personal weather station API | Station readings | Yes |
| [National Weather Service](https://www.weather.gov/documentation/services-web-api) | Forecasts and alerts | No, but it asks callers to identify themselves |
| [NOAA ACIS](https://www.rcc-acis.org/) | Record highs and lows | No |
| [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/) | NEXRAD radar tiles | No |
| [NOAA MRMS and HRRR](https://www.nssl.noaa.gov/projects/mrms/) (NOAA map services) | Rain and snow type on the radar, and precipitation type at a spot | No |
| [National Weather Service observations](https://www.weather.gov/documentation/services-web-api) | Airport sky reports for the banner, and Custom location conditions | No |
| [Open-Meteo](https://open-meteo.com/) | Custom location: city search, elevation, modeled conditions and forecast; snowfall estimate. Credit required (CC BY 4.0), free use is non-commercial | No |
| [OpenStreetMap Nominatim](https://nominatim.openstreetmap.org/) | Custom location: landmark search, one search per press of Look up, never while typing (their rule) | No |
| [U.S. Census Geocoder](https://geocoding.geo.census.gov/) and [Zippopotam.us](https://zippopotam.us/) | Custom location: address and zip code search | No |
| [U.S. Census Bureau population estimates](https://www.census.gov/programs-surveys/popest.html) | Town sizes, baked into the page so the banner picks the right kind of town | No |
| [OurAirports](https://ourairports.com/data/) (public domain) | Airport codes for Custom location | No |
| [RainViewer](https://www.rainviewer.com/) | Backup radar | No |
| [CARTO](https://carto.com/) and [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors | Map background | Yes |

Bundled in `scr/vendor/` with their licenses: [Leaflet](https://leafletjs.com/) (BSD 2-Clause) for the map, [Lucide](https://lucide.dev/) (ISC) for the icons and [polygon-clipping](https://github.com/mfogel/polygon-clipping) (MIT, Mike Fogel, forked from martinez by Alexander Milevski) for joining alert zones into one outline.

## What's in this repo

| Path | What it is |
|---|---|
| `scr/` | The Python scripts, the page template, the station list, fonts and the bundled libraries |
| `scr/robot.py` | One robot run, start to finish |
| `scr/stations.json` | Which stations to track |
| `docx/` | The How To Guide and its pictures |
| `pwa/` | Home screen icons and the install manifest |
| `.github/workflows/robot.yml` | The robot's instructions |

Outside this branch: the `data` branch holds the station history and the saved forecasts, and the built page is published to GitHub Pages.

The only outside Python libraries are `tzdata` and `shapely` (see `requirements.txt`). The robot runs on Python 3.13.

## Running your own copy

I haven't tried this as a fresh fork, so treat it as a map, not a tested recipe.

1. Fork the repo and put your own stations in `scr/stations.json`. Keep coordinates to 3 decimals.
2. Add three repository secrets: `WU_API_KEY`, `NWS_CONTACT` (an email or URL the NWS can reach you at) and `CARTO_KEY`.
3. In Settings, then Pages, set the source to GitHub Actions.
4. Run the "Scattered Showers robot" workflow by hand with Dry run unticked. On a brand new repo with no history, also tick "Allow empty data".
5. For the 5-minute rhythm, set up something that runs the workflow on a timer. This repo uses the Cloudflare Worker in `scr/pinger_worker.js`.

## Rough edges

**The page froze twice, and the robot said everything was fine.** On 2026-11-05 the live page stopped updating for about 17 hours, and on 2026-11-06 it froze again for about 30 minutes. Both times every robot run, data save and Pages deploy reported success. The first freeze came after the 463rd deploy of the same commit, so I blamed that. The second came after only about 86, so that theory doesn't hold up and I don't know the cause. What I do know: a new commit on `main` got the page moving both times, and the deploy step's "success" is a status lookup by commit ID, so it can be an old success and proves nothing. I also measured GitHub Pages serving an older copy of the page to some visitors for a few minutes (a phone showed 1:46 PM data when 1:51 PM was due).

The workaround: every run, the robot compares the live page's build time with its newest saved data. If the page is 12 or more minutes behind, it adds an empty commit to `main` (as long as `main`'s newest commit is at least 45 minutes old). It also adds one if `main` has gone 24 hours without a commit. That's why the commit list on `main` has a bot in it (`bump_main` in `scr/robot.py`). Every run also logs how far behind the page is to `assets/lag/page_lag.csv` on the `data` branch, so the next freeze leaves evidence. If the page freezes again, look at the newest run's summary on the Actions tab: "Live page check" and "Main branch bump".

**These are personal weather stations.** Readings can be off, offline or in the shade of a tree. Alerts come straight from the National Weather Service, but if the sky looks bad, go to [weather.gov](https://www.weather.gov/) and not to this page.

**No license.** This is a family project, so all rights are reserved by default. If you want to reuse something, ask.

## Who made it

Built by Derrik, who doesn't have a programming background, working with Claude (Anthropic's AI assistant). Derrik decides what it should do and tests it on real devices, Claude writes most of the code, and both of them have put bugs in it.
