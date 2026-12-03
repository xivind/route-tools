# Route Tools

Route Tools turns a set of rides, from GPX files or straight from Strava, into an activity wheel: the rides' elevation profiles around the rim, their routes on a map in the centre. The UI has a calm, tool-like look: one strong blue accent, Inter, large confident numbers, light theme only, English UI, no emoji. The wheel is the only colourful thing on the page; everything around it stays quiet.

## Colour

- `accent` is the only accent: primary button ("Make wheel", "Fetch rides"), links, focus ring, checked checkboxes and switches, progress fill. Text on it is `on-accent`.
- The page is `surface-raised` with `surface` cards on it; the top section is `surface`. Text is `ink`, secondary text `ink-muted`.
- `line` is for dividers only. Control borders use `ink-muted`; focus rings use `accent`.
- Green, amber and red are one feedback scale and mean the same wherever they appear in the UI: `success-text` on `success-tint` for done or connected, `warning-text` on `warning-tint` for a warning that doesn't block, `error-text` on `error-tint` for errors. They are used for nothing else.
- Neutral badges (Commute, No GPS track, a ride's sport type) are `ink-muted` on `surface-raised`. A badge marks an exception: a ride shows Commute only when it is one.
- Every text pair is at least 4.5:1.

## Wheel colours

The wheel and its two HTML pages are drawn by the generator and keep their own colours. They are recorded here as `wheel-*` tokens so the UI can match them, never to style the UI.

- Days cycle through `wheel-day-1` … `wheel-day-7` (red, orange, yellow, green, blue, indigo, violet) by date; rides on the same date share a colour; day eight starts again at `wheel-day-1`.
- The day view colours the elevation profile by gradient, `wheel-gradient-1` (below -6 %) to `wheel-gradient-7` (above 12 %).
- Backgrounds: dark (default) is `wheel-dark-ground` with `wheel-dark-text`; white is `wheel-white-ground` with `wheel-light-text`; transparent keeps no ground and uses the light or dark text set the user picks.
- The UI's green/amber/red rule does not apply inside the wheel.
- The one place a wheel colour appears in the UI is the day swatch in the ride list: a 12px disc in the day's colour, with a 1px `ink-muted` ring so yellow and violet stay visible on `surface`, always beside the date it stands for.
- The result sits in a `radius-lg` frame filled with the wheel's own ground, with `space-6` of that ground around the image (the generator crops tightly). A white wheel's frame gets a 1px `line` border so its edge shows on the white card. A transparent PNG is shown on a checkerboard of `surface` and `surface-raised`, so the transparency is visible.

## Type

Inter (SIL Open Font License), one family. Numbers use tabular figures (`font-variant-numeric: tabular-nums`) so columns line up. Totals above the result (distance, elevation gain, rides, elapsed time, and train or ferry when there is any) are `display`, the same figures as the wheel's summary sector; the page title is `title`; card headings `heading`; ride names and form values `body`; ride meta, help and progress text `small`; uppercase option labels `label`.

## Shape

Corners: `radius-sm` inputs, checkboxes and the file drop zone; `radius-md` buttons; `radius-lg` cards, banners and the result frame; `radius-pill` badges, progress bars, switches and day swatches. Anything tapped is at least `touch-target` (44 px); text fields are 44 px tall. With a mouse, everything clickable shows the hand cursor and a hover state: secondary buttons turn `surface-raised`, the primary button a shade darker, unselected tabs, options and ride rows `accent-tint`, text-only controls `accent` or underlined. Disabled controls keep the normal cursor and no hover. Touch screens get no hover state. The Strava artwork has none. Cards have 16 px padding (`space-4`); ride rows 12 px (`space-3`); sections and cards are `space-6` apart.

## Icons

Lucide (ISC licence), Tabler (MIT) only where Lucide lacks a glyph. Icons ship with the app. Every icon sits left of its label; icon-only buttons carry an accessible label.

| Meaning | Lucide icon |
|---|---|
| Activity wheel, Make wheel | `chart-pie` |
| GPX upload, drop zone | `upload` |
| GPX file | `file` |
| Strava source, ride | `route` |
| Fetch rides | `refresh-cw` |
| Dates | `calendar` |
| Commute | `briefcase` |
| No GPS track | `map-pin-off` |
| Map, map scale | `map` |
| Elevation | `mountain` |
| Train or ferry options | `train-front` |
| Options | `sliders-horizontal` |
| Download | `download` |
| Connected, done | `circle-check` |
| Not connected | `unplug` |
| Rate limit, try again at | `clock` |
| Warning that doesn't block | `triangle-alert` |
| Error | `octagon-alert` |
| Close toast or banner | `x` |
| Stop fetching | `circle-stop` |
| Clear rides | `trash-2` |

## Strava

Strava requires its own artwork: the official "Connect with Strava" button for authorization and the "Powered by Strava" logo where Strava data is shown, both unchanged from Strava's brand guidelines (developers.strava.com/guidelines). They are not part of this profile and are never redrawn. Strava's orange appears only in that artwork.

## Progress and feedback

- A job that runs longer than a moment shows a progress card in place of its result: a `label` naming the job, a `space-2` tall `radius-pill` bar (`surface-raised` track, `accent` fill) and a `small` line under it.
- Fetching from Strava counts: "Fetching ride 23 of 87". Making the wheel cannot count, so the bar moves as a sliding segment and the line names the stage: "Preparing rides", "Making wheel and downloading map tiles". With reduced motion the segment stands still and the text carries the state.
- Buttons that would start another job are disabled while one runs.
- A Strava fetch can be stopped: a `danger` button (danger text and border on `surface`), "Stop fetching", sits under the progress bar; while the current request finishes it is replaced by "Stopping". Rides fetched earlier are kept, and a toast says "Fetch stopped". Making the wheel cannot be stopped.
- After a fetch, a `danger` button "Clear rides" under "Fetch again" (or under "Change rides") forgets the fetched rides, their choice, the dates and the wheel. The Strava connection, the wheel options and GPX files are kept.
- Toast for success: `ink` background, `surface` text, bottom of the screen on a phone, bottom right on desktop. It has a close button and a thin countdown bar; it disappears after 6 seconds and pauses while hovered or focused. Examples: "Fetched 87 rides", "Wheel ready".
- Inline message on the field for rejected input, in `error-text` with the `octagon-alert` icon, shown before anything runs: "From date is after to date", "Choose at least one ride".
- Banner for errors: a `surface` card on the grey page (a grey panel would vanish there) with a `danger` alert icon, what went wrong, what it means and a way to try again: "Strava's limit is reached. The other apps that share your Strava app also need requests. Try again at 14:15."
- Warning that doesn't block: `warning-text` with the `triangle-alert` icon.

## Writing

- Sentence case everywhere: "Make wheel", "Fetch rides", "Include commutes", "Connect to Strava".
- Buttons say what they do, with a verb and its object when it isn't obvious.
- Labels drop the article: "Map scale", "Train or ferry gap". Running text and hints keep normal grammar.
- Dates always show the year: "15 Jun 2026"; rides add the weekday: "Sun 15 Jun 2026". Distances in km with one decimal ("52.3 km"), elevation in whole metres ("1,140 m"), thousands separated by a comma.
- Option help says what changes in the wheel, in the CLI's own words: "Larger means bigger place names and less map detail."

## Layout direction

Direction "Quiet": a white top section with the page title and the Strava connection state; the grey page below holds the source card, the options card and the result. The accent appears only on what you act on. The result is the largest thing on the page.

## Files

- `tokens.json`: every token with its value and usage note.
- `tokens.css`: the same tokens as CSS custom properties, for the web app.
- `sketches/`: static mockups of the web app, one HTML file per screen. Open them in a browser.
