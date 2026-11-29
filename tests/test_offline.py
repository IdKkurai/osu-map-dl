"""Offline self-check with a fake mirror: python tests/test_offline.py"""
import sys, io, zipfile, json, tempfile, urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'windows')); import osu_map_dl as m
ROOT=Path(__file__).resolve().parents[1]
for n in ('osu_map_dl.py','config.json'):
    assert (ROOT/'windows'/n).read_bytes()==(ROOT/'linux'/n).read_bytes(), n+' differs between windows/ and linux/'
m.DELAY=0
b=io.BytesIO(); zipfile.ZipFile(b,'w').writestr('a.osu','x'); osz=b.getvalue()
class R(io.BytesIO):
    def __init__(s,d,h={}): super().__init__(d); s.headers=h
def fake(url):
    if url.endswith('/api/collections/44'): return R(json.dumps({"name":"t","beatmapsets":[{"id":39804},{"id":5}]}).encode())
    if '/api/v2/b/129891' in url: return R(json.dumps({"beatmapset_id":39804}).encode())
    if url.endswith('/osu/75'): return R(b'[Metadata]\r\nBeatmapSetID:1\r\n')
    if 'catboy.best/d/' in url: return R(b'<html>error</html>')
    if 'nerinyan' in url and not url.endswith('/999'): return R(osz,{"Content-Disposition":'attachment; filename="39804 a/b: c.osz"',"Content-Length":str(len(osz))})
    raise urllib.error.URLError('404')
m.fetch=fake
for t,e in [('129891',('map',129891)),('s39804',('set',39804)),('https://osu.ppy.sh/beatmapsets/39804#osu/129891',('set',39804)),('https://osu.ppy.sh/b/75',('map',75)),('https://osu.ppy.sh/beatmaps/75',('map',75)),('https://osu.ppy.sh/s/1',('set',1)),('abc',None)]:
    assert m.parse_id(t)==e,t
d=Path(tempfile.mkdtemp())
f=m.run(['129891','s39804','75','s999','abc'],d)
assert sorted(f)==['abc','s999'],f
names=sorted(p.name for p in d.iterdir()); print(names)
assert len(names)==2 and all(n.endswith('.osz') for n in names)
assert m.run(['129891'],d)==[]
assert m.parse_id('c44')==('collection',44)
assert m.parse_id('https://osucollector.com/collections/44/speed-practice')==('collection',44)
e=Path(tempfile.mkdtemp()); assert m.run(['c44'],e)==[] and len(list(e.glob('*.osz')))==2
assert m.run(['c1'],e)==['c1']
print("ALL OK")
import time
def slow(sid, folder): time.sleep(0.5); return folder
m.download=slow; t=time.time()
assert m.run([f's{i}' for i in range(1,11)], Path(tempfile.mkdtemp()), 5)==[]
el=time.time()-t; print(el); assert el<2
print("PARALLEL OK")
if sys.platform.startswith('linux'):
    import os, subprocess
    home=tempfile.mkdtemp(); env={**os.environ,'HOME':home}
    app=Path(home,'.local/share/osu-map-dl')
    def sh(*a): return subprocess.run(a,env=env,capture_output=True,text=True)
    assert sh('sh',str(ROOT/'linux/install.sh')).returncode==0
    assert json.loads((app/'config.json').read_text())['directory']==home+'/osu-maps'
    (app/'config.json').write_text('{"directory": "", "concurrency": 2}')
    assert sh('sh',str(ROOT/'linux/install.sh')).returncode==0
    assert '"concurrency": 2' in (app/'config.json').read_text()
    r=sh(home+'/.local/bin/osu-map-dl','abc'); assert r.returncode==1 and 'Not an ID' in r.stdout, r
    print("INSTALL OK")
