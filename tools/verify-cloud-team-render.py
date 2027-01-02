"""Verify full bleed screenshot against same 4K image with cover crop."""
from PIL import Image,ImageOps,ImageChops,ImageStat
import pathlib,sys
out,assets=map(pathlib.Path,sys.argv[1:])
actual=Image.open(out/'f1-ferrari-browser.png').convert('RGB')
expected=ImageOps.fit(Image.open(assets/'wallpapers/f1-team-ferrari.webp').convert('RGB'),actual.size,method=Image.Resampling.LANCZOS)
# Tolerate browser interpolation and a few incidental pixels; background must be
# the actual selected picture, not a solid fill or an inset/letterboxed version.
diff=ImageStat.Stat(ImageChops.difference(actual,expected)).mean
print('Mean per-channel screenshot error:',diff)
assert sum(diff)/3<16, diff
