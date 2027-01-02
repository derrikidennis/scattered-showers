# Changelog

Scattered Showers, newest first. Version numbers: the first number changes for a rebuild, the middle one when something new is added, the last one for fixes.

## 1.6.1 (2027-01-02)

- On a phone, the overview's 7-day table is now three town buttons over the daily list. Wide screens keep the table.

## 1.6.0 (2027-01-02)

- The forecast on a station or place page is now a list, one row a day, with a temperature color bar. Tap or click a day for the details.
- Rain chances of 30% or more show in blue.
- "Forecast" is now "Daily", and "Daily summary" is now "Past days".

## 1.5.4 (2027-01-02)

- The forecast shows 7 days instead of 5.

## 1.5.3 (2027-01-02)

- The custom place view no longer shows the "Updated" time, which belonged to the home stations.

## 1.5.2 (2027-01-02)

- For a searched place, very heavy radar right over the spot can raise the banner rain two steps instead of one.

## 1.5.1 (2027-01-02)

- The custom place view no longer shows an old "Alerts last checked" warning that belongs to the home stations.
- Leaving the custom view for a station page checks for newer data right away.

## 1.5.0 (2027-01-01)

- New radar from NOAA: a picture every 2 minutes (every 4 on phones and tablets), showing the strongest echo at any height.
- Rain runs green, yellow, orange, red. Snow has soft edges. Sleet and freezing rain share one violet color.
- If NOAA does not answer, the page uses the earlier radar source.

## 1.4.3 (2027-01-01)

- The overview checks for newer readings every time you return to it, and tries again if a check fails.
- A station banner opens on the last airport weather report instead of the forecast's guess.
- The app keeps a saved copy of itself, so an iPad or phone that cannot load a fresh page after sleeping opens that copy instead of a blank screen. Not yet confirmed on the iPad that showed the problem.

## 1.4.2 (2027-01-01)

- Sleet and freezing rain no longer drop off the radar when the newest forecast model run has not been posted yet. The page uses the run before it.

## 1.4.1 (2027-01-01)

- Radar works again. Its picture source moved to a new web address, which left missing squares and a slow start.
- A radar square that fails to load is asked for again.
- Rain shows on the radar without waiting for the snow and ice colors.
- Radar pictures fade into each other, and playback waits for a picture that is still loading.
- For a searched place, if the closest stations report no sky words, the banner uses a fresh report from within 20 miles and says so.

## 1.4.0 (2026-12-29)

- Station pages now show lightning when a nearby airport reports thunder.
- Lightning flashes are softer.
- October hills in rolling country have clumps of fall color, and they draw faster than the first try.
- Grain elevators only show up in farm country now, not in the mountains or by the sea.
- A few new things to spot in the sky banner.

## 1.3.2 (2026-12-29)

- Small towns in the sky banner are less blocky, day and night.
- City skylines fit the size of the city better.
- Some skyline details were redrawn.

## 1.3.1 (2026-12-29)

- Banner clouds no longer jump back to where they started when the banner redraws or the page reloads with new data.
- The station name and sky words are easier to read by day when snow is on the ground or in a blizzard.
- White tops on far-off mountains now show only from December through March, or when snow is on the ground.
- Rain takes a little less work to draw.

## 1.3.0 (2026-12-27)

New look for the sky banner.

- **Rain and snow are easier to see and look more like weather.** Softer daytime rain, reshaped snow shower clouds and flakes, blizzard, hail, wintry mix, freezing rain, fog, haze, smoke and drizzle were all redone. Night thunderstorm rain is now slanted and fading instead of straight bars.
- **Skies and ground follow the season.** New sun, moon, clouds and night constellations. Trees and grass change through winter, spring and fall, and snow on the ground looks white by day.
- **City and water scenery got more detail.**
- Rain and snow over the banner no longer turn blue in the light theme.

## 1.2.4 (2026-12-15)

- Fog and mist can now be reported during a thaw. The check used to switch off whenever the rain gauge read any water, which melting snow keeps doing for hours.
- The Precipitation tile says "may include melt" during a thaw even when only a dusting of snow fell, and drops the made-up rain rate.
- The daily Precipitation chart draws the rain bar as the gauge water beyond the snow water, so melted snow is not drawn as rain and as snow. The tooltip total no longer double counts.

## 1.2.3 (2026-12-15)

- The water tube on the Precipitation tile now draws gauge water in the snow color during a thaw, when nothing is confirmed falling, so melting snow no longer looks like rain.

## 1.2.2 (2026-12-15)

- **Snow is no longer counted twice in the precipitation totals.** The rain gauge catches snow when it melts, so its water already includes some of the snow. The Precipitation tile, the daily summary and the chart tooltip now count that water once, using whichever is larger: the gauge or the snow estimate turned into water. During a thaw the tile says the rain figure may include melt. Places you look up still add rain and snow, since they have no gauge.

## 1.2.1 (2026-12-15)

- **Melting snow no longer shows up as rain.** After a freeze, snow can sit in the rain gauge and melt later, and the gauge reads that as rain. For a day after a freeze, the banner now only shows gauge rain when radar or the nearest airport agrees that something is falling. If it does not, the note under the banner says it is probably melting snow.

## 1.2.0 (2026-11-23)

New
- **Some places now have a local touch.** A few big cities, a few small towns, one famous strip. They only show when you pick the place with Current location or Custom location, and I am not saying which ones. Go look.
- **Desert places look like desert.** Tan ground, their own mountains and desert plants, for the dry Southwest.

## 1.1.1 (2026-11-22)

- The line under the page title now says "or any place you pick" (on its own line on a phone), so visitors can tell the page is not limited to the three stations. The README intro and the installed app's description match.

## 1.1.0 (2026-11-22)

New
- **Current location and Custom location.** Type an address, city, zip code or airport code, or let the browser find you, and get conditions, forecast, radar and a banner for that spot anywhere in the US. Nothing you type passes through a server of mine.
- **Sky banner** at the top of each station page and each custom place: a drawn town that matches the place (terrain, water, size of town, time of day, season) with the real sky, rain, wind, fog, snow and thunder. Rain and wind come from the station's own gauge and sensors; the sky comes from the nearest airport reports, and the page says so when something comes from an airport or from radar.
- **Hourly forecast redrawn** as a temperature line with a weather icon per hour. The line and the temperature and rain-chance numbers use the same colors as the Temperature gauge. Streaks beside an icon mean wind of 15 mph or more that hour.
- **Temperature colors** now run in eight bands (violet below 10, indigo, blue, blue-green, green, yellow, orange, red above 90) instead of four. This changes the gauge, the hourly line and the big numbers on the overview page. The brown that used to show up in the 60s on the light theme is gone.
- **Credits** at the bottom of the page for every data source and code library, and a fuller README.
- Version number in the page footer, and this changelog.


Fixes
- Phone layout for long station names: "House of / Shih Tzus / Elgin, TX" instead of "House of Shih / Tzus".
- Custom places now take their sky words from the newest airport report, not the newest full one, which had been up to an hour behind (Fort Wayne showed "Mostly Cloudy" while the station said "Partly Cloudy").
- Airport data up to 75 minutes old is trusted on custom places (it was 60), so rain, snow and fog no longer blank out for a stretch of every hour.

Known rough edges
- The NOAA radar layer that tells rain from snow can call snow "rain" right at the freezing line, so the radar map may paint light snow in rain colors near 33°F. Decided to leave it.
- Hourly wind streaks use sustained wind only. The forecast feed has no gusts.

## 1.0.0 (2026-10-29, first public release)

- Three stations (Fort Wayne, Elgin, Kingsburg) with current conditions, gauges and history charts with a Chart/Table switch.
- 5-day and hourly forecasts and active alerts from the National Weather Service.
- Radar map with a snowfall estimate, record highs and lows, a station health table, light and dark themes, a How To Guide, and an installable home-screen app.
