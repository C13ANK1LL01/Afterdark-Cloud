"""Extract exact embedded local HTML and native-injected JS from tested PE."""
import json, pathlib, re,sys
b=pathlib.Path(sys.argv[1]).read_bytes();out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
start=b.index(b'<!DOCTYPE html>') if b'<!DOCTYPE html>' in b else b.index(b'<!doctype html>')
end=b.index(b'</html>',start)+len(b'</html>')
html=b[start:end].decode('utf-8')
(out/'app.html').write_text(html,encoding='utf-8')
themes=json.loads(re.search(r'const themePresets=(\[.*?\]);',html).group(1))
assert len(themes) in (500,1421) and len({t['id'] for t in themes})==len(themes)
if len(themes)==1421:assert sum(t.get('driverPhoto')==1 for t in themes)==921
(out/'themes.json').write_text(json.dumps(themes),encoding='utf-8')
needle='const topOrigin='.encode('utf-16le')
assert b.count(needle)==1
at=b.index(needle);end=at
while b[end:end+2]!=b'\0\0':end+=2
js=b[at:end].decode('utf-16le')
assert 'fb998071b9f11943893835feed53967fe0019f54' in js
(out/'theme.js').write_text(js,encoding='utf-8')
