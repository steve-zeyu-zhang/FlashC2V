"""Berkeley campus: OpenStreetMap, the 2024 NAIP aerial photo and the USGS 2021 lidar."""
import json,math,io,os,urllib.request,urllib.parse,numpy as np,concurrent.futures as cf,time,sys
import laspy
from PIL import Image
D=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"scenes/berkeley/data"); os.makedirs(D,exist_ok=True); H={"User-Agent":"flashc2v/1.0"}
def get(u,data=None,t=90):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u,data=data,headers=H),timeout=t).read()
        except Exception as e: err=e; time.sleep(3+6*k)
    raise err
S,W,N,E=37.8672,-122.2660,37.8778,-122.2500; LAT0,LON0=37.8720,-122.2578; R=20037508.342789244
mx=lambda lo:lo*R/180; my=lambda la:math.log(math.tan((90+la)*math.pi/360))/math.pi*R
if not os.path.exists(D+"/osm.json"):
    q=f'[out:json][timeout:80];(way({S},{W},{N},{E});relation["building"]({S},{W},{N},{E});node["natural"="tree"]({S},{W},{N},{E});node["highway"="street_lamp"]({S},{W},{N},{E}););out body geom;'
    open(D+"/osm.json","wb").write(get("https://overpass-api.de/api/interpreter",urllib.parse.urlencode({"data":q}).encode(),120))
e=json.load(open(D+"/osm.json"))["elements"]; print("osm",len(e),"trees",sum(x["type"]=="node" for x in e),flush=True)
box=[mx(W),my(S),mx(E),my(N)]
if not os.path.exists(D+"/ortho_src.jpg"):   # aerial photo from the Planetary Computer; it covers exactly the box in degrees
    P="https://planetarycomputer.microsoft.com/api/"; im=None
    q=json.dumps({"collections":["naip"],"bbox":[W,S,E,N],"datetime":"2024-01-01/2024-12-31"}).encode(); H["Content-Type"]="application/json"
    ids=[f["id"] for f in json.loads(get(P+"stac/v1/search",q))["features"]]; del H["Content-Type"]
    for i in ids:
        a=Image.open(io.BytesIO(get(f"{P}data/v1/item/bbox/{W},{S},{E},{N}/2816x2364.png?collection=naip&item={i}&assets=image&asset_bidx=image%7C1%2C2%2C3"))).convert("RGBA"); im=a if im is None else Image.alpha_composite(a,im)
    im.convert("RGB").save(D+"/ortho_src.jpg",quality=94); print("aerial photo",im.size,"from",len(ids),"tiles",flush=True)
c=math.cos(math.radians(LAT0)); X0,Y0=mx(LON0),my(LAT0)
for ds in ("CA_AlamedaCo_3_2021",):
    B="https://usgs-lidar-public.s3.us-west-2.amazonaws.com/"+ds+"/"; I=json.loads(get(B+"ept.json")); b=I["bounds"]; L=b[3]-b[0]; print(ds,"span",I["span"],"spacing at depth 0",L/I["span"],flush=True)
    todo,nodes=["0-0-0-0"],{}
    def hit(k):
        d,x,y,z=map(int,k.split("-")); s=L/2**d; return b[0]+x*s<box[2] and b[0]+(x+1)*s>box[0] and b[1]+y*s<box[3] and b[1]+(y+1)*s>box[1]
    while todo:
        h=json.loads(get(B+"ept-hierarchy/"+todo.pop()+".json"))
        for k,v in h.items():
            if hit(k):
                if v==-1: todo.append(k)
                elif v>0 and int(k.split('-')[0])<=10: nodes[k]=v
    dm=max((int(k.split("-")[0]) for k in nodes),default=0); print("nodes",len(nodes),"points",sum(nodes.values()),"depth",dm,flush=True)
    if len(nodes)<30: continue
    def one(k):
        p=laspy.read(io.BytesIO(get(B+"ept-data/"+k+".laz"))); x,y=np.asarray(p.x),np.asarray(p.y); m=(x>box[0])&(x<box[2])&(y>box[1])&(y<box[3])
        return np.c_[(x[m]-X0)*c,(y[m]-Y0)*c,np.asarray(p.z)[m]].astype("f4"),np.asarray(p.classification)[m].astype("u1")
    with cf.ThreadPoolExecutor(24) as ex: out=list(ex.map(one,nodes))
    P=np.concatenate([o[0] for o in out]); C=np.concatenate([o[1] for o in out]); print(ds,P.shape,P.min(0),P.max(0),dict(zip(*np.unique(C,return_counts=True))),flush=True)
    n=np.hypot(P[:,0],P[:,1])<12; print("near the Campanile: highest",P[n,2].max() if n.any() else None,"ground",np.percentile(P[n&(C==2),2],50) if (n&(C==2)).any() else None)
    np.savez(f"{D}/lidar_{ds}.npz",xyz=P,cls=C)
json.dump({"lat0":LAT0,"lon0":LON0,"box_deg":[S,W,N,E],"box_m":[(box[0]-X0)*c,(box[1]-Y0)*c,(box[2]-X0)*c,(box[3]-Y0)*c]},open(D+"/frame.json","w")); print("done")
