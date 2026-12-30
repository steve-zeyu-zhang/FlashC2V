"""PLATEAU city models around Shinjuku: single CityGML tiles and the full ward archives with their textures (several GB)."""
import json,urllib.request,os,concurrent.futures as c
A=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"scenes/shinjuku"); D,Z=A+"/plateau",A+"/zip"; os.makedirs(D,exist_ok=True); os.makedirs(Z,exist_ok=True); H={"User-Agent":"flashc2v/1.0"}; J={}
def get(u,p):
    if os.path.exists(p): return p,"have"
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=120) as r, open(p+".part","wb") as f:
                while b:=r.read(1<<20): f.write(b)
            os.rename(p+".part",p); return p,os.path.getsize(p)
        except Exception as e: x=e
    return p,"FAILED "+str(x)
for m in ("14","15","16","24","25","26","34","35","36"):
    q=json.load(urllib.request.urlopen(urllib.request.Request("https://api.plateauview.mlit.go.jp/datacatalog/citygml/m:533945"+m,headers=H),timeout=90))
    for x in q["cities"]:
        J.setdefault(x["url"],x["cityName"])
        for k,v in x["files"].items():
            for f in v:
                if k in("bldg","brid","tran","rwy","veg","frn","dem","unf") and k!="unf": J.setdefault(f["url"],None); print(m,x["cityName"],k,f["code"],"lod",f["maxLod"],f["features"],round(f["fileSize"]/1e6,1),"MB",flush=True)
gml=[u for u in J if not u.endswith(".zip")]; z=[u for u in J if u.endswith(".zip")]
for u in z:
    r=urllib.request.urlopen(urllib.request.Request(u,headers=H,method="HEAD"),timeout=60); print("ZIP",J[u],round(int(r.headers.get("Content-Length") or 0)/1e9,2),"GB",u,flush=True)
for u in z: print(*get(u,Z+"/"+os.path.basename(u)),flush=True)
with c.ThreadPoolExecutor(4) as e:
    for p,s in e.map(lambda u:get(u,f"{D}/{u.split('/udx/')[0].rsplit('/',1)[1][:5]}_{u.rsplit('/',1)[1]}"),gml): print(s,os.path.basename(p),flush=True)
print("done")
