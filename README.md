# cyno

The code behind the picture on [milovate.com](https://milovate.com): pebbles that breathe, lean towards your cursor and melt into each other.

[How it works, with one to play with](https://milovate.com/blog/homepage-picture/)

## Run it

```sh
npm install
npm run dev
```

Then open the address it prints. `npm run check` checks the types and `npm run build` makes the site in `dist/`.

## What is where

| | |
| --- | --- |
| `src/home/pebbles.js` | the moving picture: springs, the melt and the WebGL2 shader |
| `src/home/main.ts` | the homepage: arrows, loading, zoom |
| `src/home/pieces/` | the nine pictures |
| `src/blog/` | the post, and the buttons that change how the pebbles move |
| `art/` | the Python scripts that draw the pictures |
| `worker/` | the Cloudflare Worker that serves the site |
| `skills/living-pebbles/SKILL.md` | a skill file: give it to a coding agent to make a new picture, or follow it yourself |

## Draw the pictures

```sh
cd art
pip install -r requirements.txt
H=1040 python3 export_pebbles.py blow out      # blow, trout, water, green
H=1040 python3 export_story.py mouse out       # mouse, knives, ornithopter, waterrings
cd sandworm && python3 sandworm.py out.png     # the still one
```

Each takes up to a few minutes. To use a new picture on the page, copy its files into `src/home/pieces/`. It also needs a still image, called `<name>-still.webp`.

## Put it online

`npm run deploy` sends it to your own Cloudflare account. Change the name in `wrangler.jsonc` first, and please change the text about me too.

Some links go to pages on milovate.com that are not in this repo.

## Credits and license

Every source is listed in [SOURCES.md](SOURCES.md). The code is under the [MIT license](LICENSE). The finished pictures, the text about me and the blog post are not; please ask first.
