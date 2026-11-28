# Sketches

Static mockups of the Route Tools web app, approved before implementation. Open any `.html` file in a browser. They show layout, states and copy; they are not working pages.

| File | Screen |
|---|---|
| `1-gpx-ready.html` | GPX files added, options set, ready to make the wheel |
| `2-making-wheel.html` | Generation running: options collapsed, indeterminate progress |
| `3-result.html` | Result: totals, the wheel in its frame, download, success toast |
| `4-strava-fetching.html` | Strava connected, fetching rides with a counting progress bar |
| `5-strava-choose-rides.html` | Ride list after fetch: tick rides, day swatches, commute and no-GPS rows |
| `6-errors.html` | Inline field error, non-blocking warning and three error banners |

`app.css` holds the mockups' styles and is a good starting point for the app's own stylesheet. The dashed boxes mark where Strava's official "Connect with Strava" button and "Powered by Strava" logo go. The example wheel is `docs/activity_wheel.png`.
