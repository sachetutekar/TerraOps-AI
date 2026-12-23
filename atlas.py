"""Enhance the existing WSDA atlas with public USGS basemaps and NWS observations."""
import json
from pathlib import Path
from math import pi, asinh, tan, radians, cos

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
   img.src='https://basemap.nationalmap.gov/arcgis/rest/services/'+(mode==='topo'?'USGSTopo':'USGSImageryOnly')+'/MapServer/tile/'+z+'/'+j+'/'+i;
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
let weatherReading=null, lastWeatherCheck=null, lastWeatherAttempt=0, weatherBusy=false, weatherFailed=false;
function weatherTime(d){
 return d.toLocaleString('en-US',{timeZone:'America/Los_Angeles',month:'short',day:'numeric',hour:'numeric',minute:'2-digit',timeZoneName:'short'});
}
function renderWeather(){
 if(!weatherReading){
  $('wx').textContent=weatherBusy?'Checking latest observation…':'Observation unavailable';
  $('wx-observed').textContent='';
 }else{
  const age=Math.max(0,Math.floor((Date.now()-weatherReading.date.getTime())/60000));
  const ageText=age<1?'Less than 1 min old':age<60?age+' min old':Math.floor(age/60)+'h '+(age%60)+'m old';
  $('wx').textContent=weatherReading.temperature+'°F · '+weatherReading.description;
  $('wx-observed').textContent='Observed '+weatherTime(weatherReading.date)+' · '+ageText+(age>=120?' · Older observation':'');
 }
 $('wx-checked').textContent=lastWeatherCheck?'Last successful check: '+weatherTime(lastWeatherCheck):'No successful check yet';
 $('wx-state').textContent=weatherBusy?'Checking NWS…':weatherFailed?(weatherReading?'Refresh failed · showing last observation':'Fetch failed · retry available'):'';
 $('wx-refresh').disabled=weatherBusy;
 $('wx-refresh').textContent=weatherBusy?'Checking…':'Refresh ↻';
}
async function weather(){
 if(document.hidden||weatherBusy)return;
 weatherBusy=true;lastWeatherAttempt=Date.now();renderWeather();
 try{
  const r=await fetch('https://api.weather.gov/stations/KALW/observations/latest',{cache:'no-store',signal:AbortSignal.timeout(12000)});
  if(!r.ok)throw Error('NWS unavailable');
  const data=await r.json(),p=data.properties,d=new Date(p.timestamp),c=p.temperature?.value;
  if(!Number.isFinite(c)||!p.timestamp||!Number.isFinite(+d)||!p.temperature?.unitCode?.endsWith('degC'))throw Error('Missing observation');
  // A successful fetch can return the same observation. Do not reset its timestamp.
  if(!weatherReading||d>=weatherReading.date){
   weatherReading={date:d,temperature:Math.round(c*1.8+32),description:p.textDescription||'Observed'};
   const coords=data.geometry?.coordinates;
   if(Array.isArray(coords)&&coords.length>=2&&coords.slice(0,2).every(Number.isFinite))station=coords;
  }
  lastWeatherCheck=new Date();weatherFailed=false;redraw();
 }catch(e){weatherFailed=true;}
 finally{weatherBusy=false;renderWeather();}
}
$('basemap').onchange=()=>{tileEpoch++;failures=0;for(const [k,img] of tiles)if(img.complete&&!img.naturalWidth)tiles.delete(k);$('tile-status').textContent=$('basemap').value==='fields'?'WSDA field survey map.':'';draw()};
$('opacity').oninput=redraw;
$('wx-refresh').onclick=weather;
weather();setInterval(weather,600000);setInterval(renderWeather,15000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-lastWeatherAttempt>=600000)weather();});
"""
BAR = """
<div style="background:#173e32;color:white;padding:14px 18px;display:flex;gap:12px 24px;align-items:center;flex-wrap:wrap;border-radius:16px;margin:0 0 18px;font-size:14px">
<div style="flex:1 1 360px;min-width:0">
<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><a style="color:#d9edaa;font-weight:700" target="_blank" rel="noopener" href="https://www.weather.gov/wrh/timeseries?site=KALW">Walla Walla airport · NWS ↗</a>
<button id="wx-refresh" type="button" style="color:#173e32;background:#d9edaa;border:1px solid #d9edaa;border-radius:7px;padding:5px 10px;font-size:12px;font-weight:700;cursor:pointer">Refresh ↻</button></div>
<div id="wx" style="font-size:17px;font-weight:700;margin-top:7px">Checking latest observation…</div>
<div id="wx-observed" style="font-size:12px;margin-top:3px;color:#e0ebdf"></div>
<div id="wx-checked" style="font-size:12px;margin-top:3px;color:#e0ebdf"></div>
<div id="wx-state" role="status" style="font-size:12px;color:#f5dfa7"></div></div>
<label style="color:white;display:flex;gap:8px;align-items:center">Basemap <select id="basemap" style="padding:8px 10px;border-radius:8px;color:#173e32;background:white;border:0"><option value="topo">USGS Topo</option><option value="imagery">Aerial imagery</option><option value="fields">Fields only</option></select></label>
<label style="color:white">Field opacity <input style="vertical-align:middle;accent-color:#cfe99e;width:105px" type="range" min="10" max="100" value="58" id="opacity"></label></div>
<div style="font-size:13px;margin-bottom:13px">WSDA 2025 inventory · Last survey varies by field. Checks NWS every 10 minutes. Observation times depend on station reporting. <span id="tile-status" role="status"></span></div>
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

def enhanced(atlas):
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
    return atlas
