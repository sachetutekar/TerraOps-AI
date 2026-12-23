"""Launch with python terra_map_v2.py alongside terra_live.py. No source files modified."""
import json
import re
from functools import lru_cache
from threading import BoundedSemaphore
from urllib.request import Request, urlopen
from math import pi, asinh, tan, radians, cos
from pathlib import Path
import terra_live as live

MAP = r"""
const world=40075016.68558*Math.cos(46.25*Math.PI/180);
const left=world*(180-119)/360, topY=world*(1-Math.asinh(Math.tan(47*Math.PI/180))/Math.PI)/2;
const tiles=new Map();
let station=null, repaint=0, active=0, failures=0, tileEpoch=0;
function redraw(){
 if(!repaint)repaint=requestAnimationFrame(()=>{repaint=0;draw()});
}
function streets(){
 const mode=$('basemap').value;
 if(mode==='fields'||W<1||H<1){$('network').textContent='Fields only';return;}
 const z=Math.max(0,Math.min(16,Math.round(Math.log2(world*S/256))));
 const size=world*S/2**z, x0=X-left*S,y0=Y-topY*S;
 let ready=0,failed=0,needed=0;
 for(let i=Math.floor(-x0/size);i<(W-x0)/size;i++)
 for(let j=Math.floor(-y0/size);j<(H-y0)/size;j++){
  if(i<0||j<0||i>=2**z||j>=2**z)continue;
  needed++;
  const k=mode+'/'+z+'/'+j+'/'+i;
  let img=tiles.get(k);
  if(!img && active<4 && failures<4){
   const epoch=tileEpoch;
   img=new Image();active++;
   img.onload=()=>{active--;redraw()};
   img.onerror=()=>{active--;if(epoch===tileEpoch)failures++;redraw()};
   img.src='/basemap/'+k;
   tiles.set(k,img);
  }
  if(img?.naturalWidth){ctx.drawImage(img,x0+i*size,y0+j*size,size+.45,size+.45);ready++}
  else if(img?.complete)failed++;
 }
 for (const [k,v] of tiles)if(tiles.size>180&&v.complete)tiles.delete(k);
 if(failures>=4){
  $('basemap').value='fields';
  $('network').textContent='Basemap unavailable';
  $('tile-status').textContent='USGS unavailable. Fields remain interactive. Choose a basemap again to retry.';
  redraw();
 }else{
  $('network').textContent=ready===needed&&ready?'USGS '+(mode==='topo'?'Topo':'Imagery'):failed?'Some tiles unavailable':'Loading basemap…';
  $('tile-status').textContent=mode==='imagery'?'USGS aerial imagery · Acquisition dates vary; imagery is historical.':'USGS Topo · Roads, terrain and waterways.';
 }
}
function marker(){
 if(!station)return;
 const [lon,lat]=station;
 let x=X+(world*(lon+180)/360-left)*S,y=Y+(world*(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2-topY)*S;
 ctx.save();ctx.setTransform(ratio,0,0,ratio,0,0);
 ctx.fillStyle='#153e35';ctx.strokeStyle='white';ctx.lineWidth=2;
 ctx.beginPath();ctx.arc(x,y,6,0,7);ctx.fill();ctx.stroke();
 ctx.fillRect(x+9,y-11,48,22);ctx.fillStyle='white';ctx.font='bold 12px DM';ctx.fillText('KALW',x+14,y+4);ctx.restore();
}
async function weather(){
 if(document.hidden)return;
 try{
 const r=await fetch('https://api.weather.gov/stations/KALW/observations/latest',{signal:AbortSignal.timeout(12000)});
 if(!r.ok)throw Error();
 const data=await r.json(),p=data.properties,d=new Date(p.timestamp),c=p.temperature.value;
 if(!Number.isFinite(c)||!Number.isFinite(+d)||!p.temperature.unitCode.endsWith('degC'))throw Error();
 station=data.geometry.coordinates;
 $('wx').textContent=(Date.now()-d>7200000?'Older reading · ':'')+Math.round(c*1.8+32)+'°F · '+(p.textDescription||'Observed')+' · '+d.toLocaleString('en-US',{timeZone:'America/Los_Angeles',month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZoneName:'short'});
 redraw();
 }catch(e){station=null;$('wx').textContent='Observation unavailable · retry in 10 min';redraw()}
}
$('basemap').onchange=()=>{tileEpoch++;failures=0;for(const [k,img] of tiles)if(img.complete&&!img.naturalWidth)tiles.delete(k);$('tile-status').textContent=$('basemap').value==='fields'?'WSDA field survey map.':'';draw()};
$('opacity').oninput=redraw;
weather();setInterval(weather,600000);
"""
BAR = """
<div style="background:#173e32;color:white;padding:14px 18px;display:flex;gap:12px 24px;align-items:center;flex-wrap:wrap;border-radius:16px;margin:0 0 18px;font-size:14px">
<div style="flex:1 1 260px"><a style="color:#d9edaa;font-weight:700" target="_blank" rel="noopener" href="https://www.weather.gov/wrh/timeseries?site=KALW">Walla Walla airport · NWS ↗</a>
<div id="wx" role="status" style="margin-top:4px">Checking latest observation…</div></div>
<label style="color:white;display:flex;gap:8px;align-items:center">Basemap <select id="basemap" style="padding:8px 10px;border-radius:8px;color:#173e32;background:white;border:0"><option value="topo">USGS Topo</option><option value="imagery">Aerial imagery</option><option value="fields">Fields only</option></select></label>
<label style="color:white">Field opacity <input style="vertical-align:middle;accent-color:#cfe99e;width:105px" type="range" min="10" max="100" value="58" id="opacity"></label></div>
<div style="font-size:13px;margin-bottom:13px">WSDA 2025 inventory · Last survey varies by field. Airport weather updates every 10 minutes when available. <span id="tile-status" role="status"></span></div>
"""
CREDIT = """<div style="position:absolute;bottom:0;right:0;background:#fffffff2;padding:3px 6px;font-size:11px;z-index:4"><span id="network"></span> · <a href="https://www.usgs.gov/programs/national-geospatial-program/national-map" target="_blank" rel="noopener" style="color:#164b39">Map services: USGS National Geospatial Program</a></div>"""

def paths():
    geo=Path(__file__).parent/'WallaWalla/wsda_walla_walla/fields.geojson'
    world=40075016.68558*cos(radians(46.25))
    origin=asinh(tan(radians(47)))
    def point(lon,lat,*_):
        return f'{round(world*(lon+119)/360)},{round(world*(origin-asinh(tan(radians(lat))))/(2*pi))}'
    for f in json.loads(geo.read_text())['features']:
        g=f['geometry']
        polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
        yield f['properties']['wsda_id'], ''.join('M'+' '.join(point(*v) for v in ring)+'Z' for poly in polys for ring in poly)

def enhanced():
    html=original()
    pre,rest=html.split('const mapDocument=',1)
    atlas,end=json.JSONDecoder().raw_decode(rest)
    head,body=atlas.split('const records = ',1)
    rows,offset=json.JSONDecoder().raw_decode(body)
    shapes=dict(paths())
    for r in rows:r[8]=shapes[r[0]]
    atlas=head+'const records = '+json.dumps(rows,separators=(',',':')).replace('<',r'\u003c')+body[offset:]
    for key,value in [
        ('<div class="filters">',BAR+'<div class="filters">'),
        ('<div id="scale">',CREDIT+'<div id="scale">'),
        ('ctx.clearRect(0, 0, W, H);','ctx.clearRect(0, 0, W, H); streets();'),
        ('ctx.fillStyle = c;',"""ctx.globalAlpha=r===selected?1:c==='#d4dbce'?0.13:($('basemap').value==='fields'?1:+$('opacity').value/100);ctx.fillStyle = c;"""),
        ('ctx.strokeStyle = edge;', 'ctx.globalAlpha=1;ctx.strokeStyle = edge;'),
        ('ctx.resetTransform();','marker();ctx.resetTransform();'),
        ('new ResizeObserver(resize)',MAP+'new ResizeObserver(resize)')]:
        if key not in atlas:raise ValueError(key)
        atlas=atlas.replace(key,value,1)
    html=pre+'const mapDocument='+json.dumps(atlas).replace('<',r'\u003c')+rest[end:]
    return (html.replace('let page = 0,','let page = 4,')
            .replace('onMap?"WSDA · 2025 release":"Demo data"','onMap?"Public · WSDA 2025":page===1?"Check sources":"Simulated portfolio"')
            .replace('["Overview", "Ask Terra"','["Portfolio", "Ask Terra"')
            .replace('onclick="go(0)" aria-label="TerraOps AI home"','onclick="go(4)" aria-label="TerraOps AI home"'))

# Use fixed public USGS endpoints. No arbitrary URLs or API credentials.
SERVICES={'topo':'USGSTopo','imagery':'USGSImageryOnly'}
MAX_TILE_BYTES=2_000_000
SLOTS=BoundedSemaphore(4)

@lru_cache(maxsize=128)
def fetch_tile(mode,z,y,x):
    url=f'https://basemap.nationalmap.gov/arcgis/rest/services/{SERVICES[mode]}/MapServer/tile/{z}/{y}/{x}'
    request=Request(url,headers={'User-Agent':'TerraOps-AI prototype (USGS public basemap)',
                                 'Accept':'image/png,image/jpeg'})
    with urlopen(request,timeout=8) as response:
        content_type=response.headers.get_content_type()
        data=response.read(MAX_TILE_BYTES+1)
        if len(data)>MAX_TILE_BYTES or not data or response.status!=200:
            raise ValueError('Invalid tile response')
        if not ((content_type=='image/png' and data.startswith(b'\x89PNG\r\n\x1a\n'))
                or (content_type=='image/jpeg' and data.startswith(b'\xff\xd8'))):
            raise ValueError('Invalid tile type')
        return content_type,data

class MapHandler(live.Handler):
    def do_GET(self):
        if not self.path.startswith('/basemap/'):
            return super().do_GET()
        if self.headers.get('Host')!=self.server.host:
            return self.send_error(403)
        match=re.fullmatch(r'/basemap/(topo|imagery)/(\d{1,2})/(\d{1,6})/(\d{1,6})',self.path)
        if not match:
            return self.send_error(404)
        mode,z,y,x=match.groups()
        z,y,x=map(int,(z,y,x))
        if not (0<=z<=16 and 0<=y<2**z and 0<=x<2**z):
            return self.send_error(400)
        if not SLOTS.acquire(False):
            return self.send_error(503)
        try:
            mime,data=fetch_tile(mode,z,y,x)
        except (OSError,ValueError):
            return self.send_error(502,'USGS basemap unavailable')
        finally:
            SLOTS.release()
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','private, max-age=3600')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(data)

original=live.render
def serve(port=8766):
    live.render=enhanced
    live.Handler=MapHandler
    return live.serve(port)

if __name__=='__main__':
    with serve() as server:
        url='http://'+server.host
        print(url,'| Control-C to stop')
        live.webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
