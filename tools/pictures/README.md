# The picture generator

Everything here exists to make the product pictures on the site from the locked
profile, so that no picture is ever drawn from memory again.

    python3 final.py            # every picture (about 25 minutes on two cores)
    python3 final.py plates     # the four range pictures
    python3 final.py save       # write the JPEGs again from the kept renders, no rendering
    python3 svgs.py             # profile-mark.svg and profile-outline.svg

| File | What it is |
|---|---|
| `geom.py` | The cross-sections in millimetres: the locator outline from the profile document, and the Exceed Rubber section from its page on this site |
| `render.html` | The renderer: a WebGL2 shader that ray-marches the exact cross-section |
| `rt.py` | Driver: draws the print for the locator, builds the textures, runs the renderer in headless Chrome |
| `studio.py` | The white studio: the four range pictures, the close views for the home page list, and the card on the link-preview image |
| `dark.py` | The dark studio: the home hero (computer and phone framings) and the page openings for Products and Technical |

Two things in the lighting are there on purpose and should survive any change:

- **The slope has to show.** The PVC is a flat plateau beside the channel and then
  a slope down to almost nothing at the edge. Lit flat, it reads as a flat sheet.
  `studio.py` places one long light exactly where the slope mirrors it
  (`slope_catch`), and the cut face of the PVC is drawn a shade paler, so the
  taper can be seen at the end. Chris asked for this on 6 December 2026.
- **The print has to be sharp.** The name on the locator is drawn at full size
  from type, not scaled up from a small picture, and the camera is focused on it.

Colours, sizes and the build are the ones in the profile document. If Chris
changes a rule there, change it here and render again.
