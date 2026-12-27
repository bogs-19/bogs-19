# Terminal profile

All artwork is served from this repository. The hero embeds a JPEG of the cat inside the SVG, so it can load without an external image host. The cat, winged figure and closing illustration are generated adaptations of the supplied references.

The display name uses outlined [Jersey 10](https://fonts.google.com/specimen/Jersey+10) lettering. Body text uses system monospace fonts. The main colors are background `#020504`, border `#42784E`, text `#E4F6E7` and phosphor green `#76FF86`.

The ASCII globe in `hero.svg` starts over Southeast Asia and completes one turn every 30 seconds. Its six longitude sectors use [Natural Earth land polygons](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/) projected onto the visible hemisphere at 10-degree intervals. The SVG interpolates these views and hides the return of each sector on the far side. The satellites, sweep and signal meter are decorative.

The typing animation reveals 27 monospace cells over 486 SVG units. The 11-second cycle includes a pause for reading before the text clears. The angel in `seraph.svg` uses narrow clipped strips of the JPEG for the glitch and fading trails under the wings. Both animations run without JavaScript or external assets.

The README uses `<picture>` to select `hero-still.png`, `seraph.jpg` and `stats-still.svg` when visitors prefer reduced motion. Keep the hero and angel fallbacks in sync when changing the artwork. Only the statistics and repository stars use live GitHub data.

Icons come from [Simple Icons 13.21.0](https://github.com/simple-icons/simple-icons/tree/13.21.0) and [Devicon](https://github.com/devicons/devicon/tree/v2.16.0) for Java. Brand marks belong to their respective owners.

The radar scans clockwise once every four seconds. Its echoes follow the five axis angles. Every twelve seconds the language bars load in sequence and the contribution trace draws from left to right. The loading meter tracks the twelve months, independently of their contribution counts. The animation runs locally in SVG and does not request data from the browser.

## Data

Run `python3 scripts/update_profile.py` from the repository root with an authenticated GitHub CLI. The scheduled job uses the built-in GitHub token. Run tests with `python3 -B -m unittest discover -s scripts`.

Commits are the sum of GitHub's annual commit contributions since account creation. Pull requests and issues are authored totals visible to the token. A streak counts consecutive active days on the GitHub calendar and allows the current UTC day to finish. The chart counts all contribution types for the latest 12 calendar months, including the current month to date.

The two project descriptions and technology labels are curated. The updater replaces only the number in each project's `<text id="stars">` and rebuilds `stats.svg` and `stats-still.svg` from the same snapshot. When changing projects, keep the README, filenames, script's PROJECTS tuple and workflow staging list in sync.

The language panel counts bytes reported by GitHub for public, non-fork repositories owned by the account. Percentages are relative to all languages, including those outside the five shown. Each radar radius is the square root of its byte count divided by the leading language’s byte count, with the ratio taken before the square root.

## Devicon license

The MIT License (MIT)

Copyright (c) 2015 konpa

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
