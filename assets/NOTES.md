# Profile artwork

The README uses local SVG files. The project links live in the README so that the entire cards are clickable on GitHub.

The palette matches the reference visually. Ink `#070B14`, paper `#F6EFDF`, white `#FFFCF4`, yellow `#FFDC19`, blue `#378BFF`, green `#12D982`, red `#FF4545`.

The outlined lettering uses Anton, Archivo Black and Space Grotesk from Google Fonts. Icons come from [Simple Icons 13.21.0](https://github.com/simple-icons/simple-icons/tree/13.21.0) and [Devicon](https://github.com/devicons/devicon/tree/v2.16.0) for Java. Brand marks belong to their respective owners.

## Data

Run `python3 scripts/update_profile.py` from the repository root with an authenticated GitHub CLI. The scheduled job uses the built-in GitHub token. Run tests with `python3 -B -m unittest discover -s scripts`.

Commits are the sum of GitHub's annual commit contributions since account creation. Pull requests and issues are authored totals visible to the token. A streak counts consecutive active days on the GitHub calendar and allows the current UTC day to finish. The chart counts all contribution types for the latest 12 calendar months, including the current month to date.

The three project descriptions and technology labels are curated. The updater replaces only the number in each project's `<text id="stars">` and rebuilds `stats.svg`. When changing projects, keep the README, filenames, script's PROJECTS tuple and workflow staging list in sync.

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
