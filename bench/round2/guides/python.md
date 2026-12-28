Write a Python script that uses Pillow. It must define `frames`, a list of RGBA images: one for a still image, several for an animation or a set of variants. Transparent pixels have alpha 0. Only `PIL.Image`, `PIL.ImageDraw`, `PIL.ImageOps`, `PIL.ImageChops`, `math` and `itertools` can be imported. No file access. Example:

```
from PIL import Image, ImageDraw
img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((3, 3, 12, 12), fill="#93a7c6", outline="#1b1630")
frames = [img]
```
