"""Launch with python terra_map.py alongside terra_live.py. No source files modified."""
import json
from math import pi, asinh, tan, radians, cos
from pathlib import Path
import terra_live as live

MAP = r"""
const world=40075016.68558*Math.cos(46.25*Math.PI/180);
const left=world*(180-119)/360, topY=world*(1-Math.asinh(Math.tan(47*Math.PI/180))/Math.PI)/2;
const tiles=new Map();
let station=null, repaint=0, lastError=false;
function redraw(){
 if(!repaint)repaint=requestAnimationFrame(()=>{repaint=0;draw()});
}
function streets(){
 if(!$('roads').checked || W<1 || H<1)return;
 const z=Math.max(0,Math.min(19,Math.round(Math.log2(world*S/256))));
 const size=world*S/2**z, x0=X-left*S,y0=Y-topY*S;
 let ready=0,failed=0;
 for(let i=Math.floor(-x0/size);i<(W-x0)/size;i++)
 for(let j=Math.floor(-y0/size);j<(H-y0)/size;j++){
  if(i<0||j<0||i>=2**z||j>=2**z)continue;
  const k=z+'/'+i+'/'+j;
  let img=tiles.get(k);
  if(!img){
   img=new Image();img.onload=img.onerror=redraw;
   img.src='https://tile.openstreetmap.org/'+k+'.png';
   tiles.set(k,img);
  }
  if(img.naturalWidth){ctx.drawImage(img,x0+i*size,y0+j*size,size+.45,size+.45);ready++}
  else if(img.complete)failed++;
 }
 while(tiles.size>180)tiles.delete(tiles.keys().next().value);
 $('network').textContent=failed?'Some map tiles unavailable':ready?'OpenStreetMap':'Loading streets…';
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
$('roads').onchange=()=>{if(!$('roads').checked)$('network').textContent='Fields only';else tiles.clear();draw()};
$('opacity').oninput=redraw;
weather();setInterval(weather,600000);
"""
BAR = """
<div style="background:#173e32;color:white;padding:14px 18px;display:flex;gap:12px 24px;align-items:center;flex-wrap:wrap;border-radius:16px;margin:0 0 18px;font-size:14px">
<div style="flex:1 1 260px"><a style="color:#d9edaa;font-weight:700" target="_blank" rel="noopener" href="https://www.weather.gov/wrh/timeseries?site=KALW">Walla Walla airport · NWS ↗</a>
<div id="wx" role="status" style="margin-top:4px">Checking latest observation…</div></div>
<label style="color:white;display:flex;gap:6px;align-items:center"><input style="accent-color:#cfe99e" type="checkbox" checked id="roads">Streets</label>
<label style="color:white">Field opacity <input style="vertical-align:middle;accent-color:#cfe99e;width:105px" type="range" min="10" max="100" value="58" id="opacity"></label></div>
<div style="font-size:13px;margin-bottom:13px">WSDA 2025 inventory · Last survey varies by field. Airport weather updates every 10 minutes when available.</div>
"""
CREDIT = """<div style="position:absolute;bottom:0;right:0;background:#fffffff2;padding:3px 6px;font-size:11px;z-index:4"><span id="network"></span> · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener" style="color:#164b39">© OpenStreetMap contributors</a></div>"""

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
        ('ctx.fillStyle = c;',"""ctx.globalAlpha=r===selected?1:c==='#d4dbce'?0.13:+$('opacity').value/100;ctx.fillStyle = c;"""),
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

original=live.render
if __name__=='__main__':
    live.render=enhanced
    with live.serve(8766) as server:
        url='http://'+server.host
        print(url,'| Control-C to stop')
        live.webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
