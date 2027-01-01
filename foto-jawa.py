# Isi src/foto: foto satelit Jawa 10 m yang ikut disimpan di game. Jalankan sekali: python foto-jawa.py (butuh numpy, pillow, rasterio)
# Sumber: ESA WorldCover 2021, komposit Sentinel-2 (CC BY 4.0). Mengunduh sekitar 9 GB.
import io,math,os,re,struct,urllib.request
from concurrent.futures import ProcessPoolExecutor
import numpy as np,rasterio
from PIL import Image
from rasterio.transform import from_origin
from rasterio.warp import reproject,Resampling
from rasterio.windows import from_bounds
URL='https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/'
JAWA=(810,528,838,537) # kotak ubin tingkat 10, sama dengan game.html
WARNA=[(1.0412, 0.0009, 0.6456), (0.9596, 124.5782, 0.6744), (1.5222, 192.0009, 0.6005)] # a,b,c: a*(nilai-b)^c, dicocokkan dengan rata-rata warna Esri di 41 tempat
LAUT=(9,38,50)
H=20037508.342789244
def lonlat(x,y):return x/1024*360-180,math.degrees(math.atan(math.sinh(math.pi*(1-2*y/1024))))
def daftar():
    s=set()
    for la in range(6,10):
        for lo in range(105,115):
            x=urllib.request.urlopen(f'{URL}?list-type=2&prefix=rgbnir/2021/S{la:02d}/ESA_WorldCover_10m_2021_v200_S{la:02d}E{lo}').read().decode()
            s|=set(re.findall(r'v200_(S\d\dE\d{3})_S2RGBNIR',x))
    return s
def ambil(x,y,ada): # satu ubin tingkat 10 = 4096x4096 piksel tingkat 14
    w,n=lonlat(x,y);e,s=lonlat(x+1,y+1);S=2*H/1024;T=from_origin(-H+x*S,H-y*S,S/4096,S/4096);o=np.zeros((3,4096,4096),'uint16')
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY=5,GDAL_HTTP_RETRY_DELAY=2):
        for la in range(math.ceil(-n),math.floor(-s)+2):
            for lo in range(math.floor(w),math.floor(e)+1):
                k=f'S{la:02d}E{lo:03d}'
                if k not in ada:continue
                with rasterio.open(f'/vsicurl/{URL}rgbnir/2021/S{la:02d}/ESA_WorldCover_10m_2021_v200_{k}_S2RGBNIR.tif') as d:
                    b=d.bounds;W,E,So,N=max(w-2e-4,b.left),min(e+2e-4,b.right),max(s-2e-4,b.bottom),min(n+2e-4,b.top)
                    if W>=E or So>=N:continue
                    win=from_bounds(W,So,E,N,d.transform).round_offsets().round_lengths();t=np.zeros_like(o)
                    reproject(d.read([1,2,3],window=win),t,src_transform=d.window_transform(win),src_crs='EPSG:4326',dst_transform=T,dst_crs='EPSG:3857',src_nodata=0,dst_nodata=0,resampling=Resampling.bilinear)
                    o=np.where(o==0,t,o)
    return o
def kerja(a):
    x,y,ada=a;o=ambil(x,y,ada)
    if not o.any():return 0
    kosong=(o==0).any(0)
    rgb=np.stack([np.where(kosong,l,np.clip(a*np.clip(v.astype('f4')-b,0,None)**c,0,255)) for v,l,(a,b,c) in zip(o,LAUT,WARNA)],-1).round().astype('uint8')
    im=Image.fromarray(rgb);km=Image.fromarray((~kosong).astype('uint8')*255);isi=[]
    for s in range(5):
        n=2**s;g=im if s==4 else im.resize((256*n,256*n),Image.BOX);m=np.asarray(km if s==4 else km.resize((256*n,256*n),Image.BOX))
        for j in range(n):
            for i in range(n):
                k=(i*256,j*256,i*256+256,j*256+256)
                if not m[k[1]:k[3],k[0]:k[2]].any():isi.append(b'');continue # laut lepas: pakai Esri
                b=io.BytesIO();g.crop(k).save(b,'WEBP',quality=75,method=4);isi.append(b.getvalue())
    d=struct.pack('<341I',*map(len,isi))+b''.join(isi)
    with open(f'src/foto/{x}_{y}.bin','wb') as f:f.write(d)
    return len(d)
if __name__=='__main__':
    os.makedirs('src/foto',exist_ok=True);ada=daftar()
    with ProcessPoolExecutor(4) as p:u=list(p.map(kerja,[(x,y,ada) for x in range(JAWA[0],JAWA[2]+1) for y in range(JAWA[1],JAWA[3]+1)]))
    print(sum(v>0 for v in u),'berkas,',round(sum(u)/1e6),'MB')
