import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import * as hy from './hyparquet.mjs';
import proj4 from './proj4.mjs';
const dir=path.dirname(fileURLToPath(import.meta.url));
const root=path.dirname(dir);
const source=path.join(root,'v2/data/triangle/overture_buildings_accepted.parquet');
const bytes=await fs.readFile(source);
const data=await hy.parquetReadObjects({file:new Uint8Array(bytes).buffer,columns:['geometry']});
proj4.defs('EPSG:32617','+proj=utm +zone=17 +datum=WGS84 +units=m +no_defs');
const utm=proj4('EPSG:4326','EPSG:32617');
function centroidProjected(geom, project) {
 const polys=geom.type==='Polygon'?[geom.coordinates]:geom.coordinates;
 let total=0, sx=0, sy=0;
 for(const rings of polys) for(let ri=0;ri<rings.length;ri++) {
 const pts=rings[ri].map(project); const [ox,oy]=pts[0]; let a=0,x=0,y=0;
 for(let i=0;i<pts.length-1;i++){const ax=pts[i][0]-ox,ay=pts[i][1]-oy,bx=pts[i+1][0]-ox,by=pts[i+1][1]-oy;const w=ax*by-bx*ay;a+=w;x+=(ax+bx)*w;y+=(ay+by)*w;}
 if(!a)continue;const weight=(ri===0?1:-1)*Math.abs(a);total+=weight;sx+=(ox+x/(3*a))*weight;sy+=(oy+y/(3*a))*weight;
 }
 return [sx/total,sy/total];
}
const corners=[[-79.2,35.7],[-79.2,36.15],[-78.5,35.7],[-78.5,36.15]].map(p=>utm.forward(p));
const xmin=Math.floor(Math.min(...corners.map(p=>p[0]))/100)*100;
const ymax=Math.ceil(Math.max(...corners.map(p=>p[1]))/100)*100;
const nx=Math.ceil((Math.max(...corners.map(p=>p[0]))-xmin)/100);
const ny=Math.ceil((ymax-Math.min(...corners.map(p=>p[1])))/100);
const manifestFile=path.join(root,'v2/spikes/g3-render/fixtures/published/manifest.json');
const manifest=JSON.parse(await fs.readFile(manifestFile,'utf8'));
const [w,s,e,n]=manifest.bounds_wgs84,nr=manifest.nrows,nc=manifest.ncols;
const my=lat=>Math.log(Math.tan(Math.PI/4+lat*Math.PI/360));
const tuples=[];let population=0;
for(const {geometry} of data){
 const pt=centroidProjected(geometry,p=>utm.forward(p));
 if(!(pt[0]>=xmin&&pt[0]<xmin+nx*100&&pt[1]>=ymax-ny*100&&pt[1]<ymax))continue;
 population++;const [lon,lat]=utm.inverse(pt);
 const r=Math.floor((n-lat)/(n-s)*nr),c=Math.floor((lon-w)/(e-w)*nc);
 if(c>=0&&c<nc&&r>=0&&r<nr)tuples.push([r,c,Math.min(nr-1,Math.max(0,Math.floor((my(n)-my(lat))/(my(n)-my(s))*nr)))]);
}
const indepOutcome=(v,st,t,h)=>st===0?(v<=t?'PASS':'FAIL'):st===3?'FAIL':st===1&&v>t?'FAIL':st===2&&h>=t*60?'FAIL':'UNKNOWN';
const countExposure=(values,status,t,h,mode)=>{var out={structures:tuples.length,moved:0,contradictions:0,painted_out_included:0,painted_in_excluded:0,minute_differs:0};for(var [r,c,d0] of tuples){var d=mode==='null'?r:mode==='one_row'?Math.min(nr-1,r+1):d0;var a=r*nc+c,b=d*nc+c,card=indepOutcome(values[a],status[a],t,h),paint=indepOutcome(values[b],status[b],t,h);out.moved+=d!==r;out.contradictions+=paint!==card;out.painted_out_included+=paint==='FAIL'&&card==='PASS';out.painted_in_excluded+=paint==='PASS'&&card==='FAIL';out.minute_differs+=values[a]!==values[b];}return out;};
const result={population,inside:tuples.length,layers:{},input_sha256:{}};
const hash=b=>createHash('sha256').update(b).digest('hex');
result.input_sha256['overture_buildings_accepted.parquet']=hash(bytes);
result.input_sha256['manifest.json']=hash(await fs.readFile(manifestFile));
for(const id of ['own_triangle_supermarket_walk','own_triangle_grocery_walk']){
 const layer=manifest.layers.find(l=>l.id===id),rows={};
 const values=await fs.readFile(path.join(path.dirname(manifestFile),layer.value_file));
 const status=await fs.readFile(path.join(path.dirname(manifestFile),layer.status_file));
 result.input_sha256[layer.value_file]=hash(values);result.input_sha256[layer.status_file]=hash(status);
 for(const t of [20,10,15,25,45])rows[t]={real:countExposure(values,status,t,layer.horizon_s,'real'),null:countExposure(values,status,t,layer.horizon_s,'null'),one_row:countExposure(values,status,t,layer.horizon_s,'one_row')};
 result.layers[id]=rows;
}
await fs.writeFile(path.join(dir,'independent-counts.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result,null,2));
