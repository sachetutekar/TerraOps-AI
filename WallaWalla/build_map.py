"""Build the portable field explorer from the notebook output."""
from pathlib import Path
import json, base64
import geopandas as gpd

root=Path(__file__).resolve().parent
fields=gpd.read_parquet(root/'wsda_walla_walla/fields.geoparquet')
assert fields.crs.to_epsg()==2856 and fields.is_valid.all()
shapes=fields.geometry.simplify(8,preserve_topology=True)
records=[]
for f,geom in zip(fields.itertuples(),shapes):
    pieces=[geom] if geom.geom_type=='Polygon' else geom.geoms
    rings=[]
    for poly in pieces:
        for ring in [poly.exterior, *poly.interiors]:
            rings.append('M'+' '.join(f'{round(x)-614000},{144000-round(y)}' for x,y,*_ in ring.coords)+'Z')
    records.append([f.wsda_id,f.CropType,f.Irrigation,str(f.LastSurveyDate.date()),
                    f.ExactAcres,f.CropGroup,f.DataSource,bool(f.geometry_repaired),''.join(rings)])
html=(root/'map_template.html').read_text()
for font in (root/'fonts').glob('*.ttf'):
    html=html.replace(font.stem+'-data','data:font/ttf;base64,'+base64.b64encode(font.read_bytes()).decode())
licenses='\n'.join(p.read_text() for p in (root/'fonts').glob('*.txt'))
html=html.replace('RECORDS_PLACEHOLDER',json.dumps(records,separators=(',',':')).replace('<',r'\u003c'))
html=html.replace('</head>','<!--'+licenses.replace('--','—')+'--></head>')
(root/'WallaWalla.html').write_text(html)
