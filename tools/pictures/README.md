# The picture generator

Everything here exists to make the product pictures on the site from the locked
profile, so that no picture is ever drawn from memory again.

    python3 final.py            # every picture (about 25 minutes on two cores)
    python3 final.py plates     # the four range pictures and their close views
    python3 grade.py hero       # re-grade from the kept renders, no rendering
    python3 svgs.py             # profile-mark.svg and profile-outline.svg

| File | What it is |
|---|---|
| `geom.py` | The cross-sections in millimetres: the locator outline from the profile document, and the Exceed Rubber section from its page on this site |
| `render.html` | The renderer: a WebGL2 shader that ray-marches the exact cross-section |
| `rt.py` | Driver: builds the textures, runs the renderer in headless Chrome, tone-maps |
| `heroimg.py` | The home hero, desktop and phone framings |
| `plates.py` | The four range pictures and the close views for the home page list |
| `heads.py` | The page-opening pictures for Products and Technical |
| `grade.py` | Turns the kept linear renders into the JPEGs in the site folder |
| `phoenix_plus.png` | The "PHOENIX plus" print artwork that goes on the locator |

Colours, sizes and the build are the ones in the profile document. If Chris
changes a rule there, change it here and render again.
