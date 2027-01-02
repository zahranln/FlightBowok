# Resep semua bahan (material). Hasilnya di Content/Bahan, tidak ikut di repo.
# Tanpa membuka editor: UE4Editor-Cmd.exe Arcade.uproject -run=pythonscript -script="<jalur lengkap>/Content/Python/bahan.py"
# Satuan di dalam HLSL: cm, sumbu Unreal (x timur, y selatan, z atas).
import hashlib
import os.path

import unreal

MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
JALUR = '/Game/Bahan'
PUTIH = '/Engine/EngineResources/WhiteSquareTexture'
POLA = '/Engine/EngineSky/VolumetricClouds/T_VolumeNoiseShape64'  # cuma pengisi, diganti Dunia.cpp dengan pola di Awan.h

# Bising halus 0..1 dan jumlah beberapa lapisnya. Ditaruh di struct karena node Custom tidak boleh berisi fungsi lepas
BISING = '''
struct FB {
  float acak(float2 p){ p=frac(p*float2(.1031,.1030)); p+=dot(p,p.yx+33.33); return frac((p.x+p.y)*p.x); }
  float satu(float2 p){ float2 i=floor(p),f=frac(p); f=f*f*(3-2*f); return lerp(lerp(acak(i),acak(i+float2(1,0)),f.x),lerp(acak(i+float2(0,1)),acak(i+float2(1,1)),f.x),f.y); }
  float banyak(float2 p){ float s=0,w=.5; for(int i=0;i<4;i++){ s+=satu(p)*w; w*=.5; p=float2(p.x*1.6+p.y*1.2,p.y*1.6-p.x*1.2)+17.3; } return s/.9375; }
} B;
'''

# ---------- air laut
# Arah permukaan: 16 ombak dari 120 m sampai 60 cm, yang panjang landai supaya lautnya tidak seperti plastik. Ombak yang lebih kecil dari beberapa piksel dihilangkan supaya tidak berkedip
LAUT_ARAH = BISING + '''
float2 p=WP.xy/100; float jauh=length(WP-KP)/100, piksel=max(length(fwidth(p)),.0001);
float2 g=0; float angin=.55+.9*B.banyak(p/2300), l=120;
p+=(float2(B.banyak(p/1100),B.banyak(p/1100+31))-.5)*260; // dibelokkan supaya ombaknya tidak berbaris rapi dari atas
[loop] for(int i=0;i<16;i++){
  if(l<=2*piksel) break; // sisanya lebih kecil lagi dan bobotnya nol
  float a=.6+sin(i*2.399)*1.55, k=6.2832/l; float2 d=float2(cos(a),sin(a));
  g+=d*cos(k*dot(p,d)+sqrt(9.81*k)*T+i*1.7+B.satu(p/(l*2.2)+i*9.1)*5)*lerp(.014,.055,saturate(i/8.))*saturate(l/(5*piksel)-.4)*(.4+1.2*B.satu(p/(l*3)+i*5.3));
  l*=.70;
}
g*=angin*lerp(1,.45,saturate(jauh/9000));
return normalize(float3(-g,1));
'''
# Dalam: 1 = darat, 0,86 = garis pantai, 0 = laut dalam (Dunia.cpp)
LAUT_WARNA = BISING + '''
float2 p=WP.xy/100; float d=saturate(Dalam/.86), jauh=length(WP-KP)/100;
float3 c=lerp(float3(.0025,.014,.032),float3(.008,.075,.095),smoothstep(.15,.75,d));
c=lerp(c,float3(.045,.24,.23),smoothstep(.7,.95,d));
c=lerp(c,float3(.30,.34,.26),smoothstep(.94,1.,d)*.6);
c*=.85+.3*B.banyak(p/700);
float ombak=sin((d*55)+T*.7+B.satu(p/60)*5), pinggir=smoothstep(.9,.985,d);
float buih=0, topi=0; // hanya dihitung di tempat yang hasilnya tidak nol
[branch] if(pinggir>0) buih=pinggir*smoothstep(.35,.95,ombak*.5+.5)*B.banyak(p/5+T*.15)*1.5;
[branch] if(jauh<900) topi=smoothstep(.74,.80,B.banyak(p/float2(9,5)+T*.25))*smoothstep(.5,.75,B.banyak(p/900))*saturate(1-jauh/900)*.4;
return lerp(c,float3(.75,.8,.8),saturate(buih+topi));
'''
# ombak yang terlalu kecil untuk digambar jadi kilau yang melebar
LAUT_KASAR = 'return lerp(.09,.30,saturate(length(WP-KP)/100/7000));'

# ---------- tanah pulau: pasir, hutan, rumput, batu, dan landasan pangkalan
PULAU_WARNA = BISING + '''
float2 p=WP.xy/100; float z=WP.z/100, px=max(length(fwidth(p)),.0001), jauh=length(WP-KP)/100;
float b1=B.banyak(p/420), b2=B.banyak(p/45), b3=B.satu(p/6), curam=1-N.z;
float3 rumput=lerp(float3(.075,.115,.028),float3(.15,.15,.05),b1)*(.75+.5*b2);
float3 hutan=lerp(float3(.014,.038,.010),float3(.035,.065,.016),b3)*(.6+.8*b2);
float h=smoothstep(.42,.54,b1*.65+b2*.35+saturate(z/900)*.12-saturate((z-1000)/700));
float3 c=lerp(rumput,hutan,h);
float3 batu=lerp(float3(.10,.088,.075),float3(.20,.18,.155),b2)*(.7+.6*B.satu(float2(p.x+p.y,z*3)/14));
c=lerp(c,batu,smoothstep(.16,.30,curam+(b2-.5)*.12));
c=lerp(c,batu*float3(.8,.7,.65),smoothstep(1150,1600,z+(b2-.5)*300));
float3 pasir=lerp(float3(.42,.35,.23),float3(.55,.48,.34),b2);
c=lerp(pasir*lerp(.45,1,saturate(z/1.5)),c,smoothstep(3,7.5,z+(b2-.5)*4));
[branch] if(abs(z-14)>3) return c;
// pangkalan: landasan 3200 x 60 m di y=0, jalur taksi, apron
float2 a=abs(p); float e=px*.75;
#define KOTAK(cx,cy,sx,sy) (smoothstep(e,-e,abs(p.x-(cx))-(sx))*smoothstep(e,-e,abs(p.y-(cy))-(sy)))
float aspal=max(KOTAK(0,0,1600,30),max(KOTAK(0,-150,1600,12),max(KOTAK(-250,-215,780,55),max(KOTAK(-1560,-75,14,75),max(KOTAK(1560,-75,14,75),KOTAK(0,-75,14,75))))));
float3 ca=lerp(.045,.07,b2)*(.85+.3*B.satu(p/float2(40,3)));
ca*=1-.45*smoothstep(9,0,a.y)*smoothstep(700,300,abs(a.x-1150)); // bekas roda
float putih=smoothstep(e,-e,a.y-.45)*smoothstep(e,-e,abs(frac(p.x/60)-.5)*60-18)*step(a.x,1480);
putih=max(putih,smoothstep(e,-e,abs(a.y-28.5)-.45)*step(a.x,1600));
putih=max(putih,smoothstep(e,-e,abs(a.x-1560)-15)*smoothstep(e,-e,abs(frac(a.y/3.6)-.5)*3.6-.9)*step(a.y,27)*step(1.8,a.y));
putih=max(putih,smoothstep(e,-e,abs(a.x-1300)-22)*smoothstep(e,-e,abs(a.y-10)-3.5));
ca=lerp(ca,.62,putih*.9);
float kuning=max(smoothstep(e,-e,abs(p.y+150)-.25)*step(a.x,1560),0);
ca=lerp(ca,float3(.55,.38,.03),kuning*.8);
#undef KOTAK
return lerp(c,ca,aspal);
'''
# Saringan cahaya matahari: bayangan gunung di pulau, laut, bangunan, dan jet. Teduh: di bawah ketinggian ini (m) mataharinya tertutup (Dunia.cpp, Peta::Bayangan)
BAYANGAN = 'return saturate((WP.z/100-Teduh)/18+1).xxx;'

PULAU_ARAH = BISING + '''
float2 p=WP.xy/100; float px=max(length(fwidth(p)),.0001), datar=step(abs(WP.z/100-14),.05);
float2 g=0; float l=90, t=9;
[loop] for(int i=0;i<5;i++){
  if(l<=2*px||datar>0) break; // bobotnya nol
  float k=saturate(l/(4*px)-.5); float2 q=p/l+i*7.7; float o=B.satu(q);
  g+=float2(B.satu(q+float2(.1,0))-o,B.satu(q+float2(0,.1))-o)/.1*t/l*k;
  l*=.37; t*=.34;
}
return normalize(N+float3(-g,0)*(.6+2*(1-N.z)));
'''

BANGUNAN_WARNA = BISING + '''
float atap=smoothstep(.6,.8,N.z); float3 w=lerp(float3(.55,.52,.46),float3(.30,.31,.33),frac(R*7.3));
w=lerp(w,float3(.42,.30,.22),step(.75,frac(R*3.1)));
float2 q=float2(dot(WP.xy,abs(N.x)>abs(N.y)?float2(0,1):float2(1,0)),WP.z)/float2(340,320);
float jendela=step(.25,frac(q.x))*step(frac(q.x),.75)*step(.3,frac(q.y))*step(frac(q.y),.8)*(1-atap);
jendela*=saturate(2-length(fwidth(q))*3);
w=lerp(w,float3(.03,.045,.06),jendela);
float3 a=lerp(float3(.28,.09,.05),float3(.36,.35,.33),step(.5,frac(R*5.7)));
return lerp(w,a,atap)*(.85+.3*B.satu(WP.xy/260));
'''

# ---------- api afterburner: biru di pangkal, jingga di ujung, dengan belah ketupat terang (shock diamond) di tengah dan gejolak yang mengalir ke belakang
# r: 0 di sumbu api, 1 di tepinya, dilihat dari kamera
API = BISING + '''
float3 v=V-Sumbu*dot(V,Sumbu); float m=saturate(abs(dot(normalize(N),normalize(v+.0001)))), r=sqrt(1-m*m), t=UV.y;
float alir=smoothstep(.2,.8,B.banyak(float2(abs(UV.x-.5)*9,t*7-T*17))), u=saturate(t*(1.15-.35*alir));
float x=pow(t,.88)*6.5+.05*sin(T*53), d=sqrt(pow(frac(x)*2-1,2)+.03)+r*1.1;
float kotak=exp(-d*d*3.8)*exp(-t*3.2)*smoothstep(.03,.09,t);
float badan=m*sqrt(m)*pow(1-u,1.8)*(.45+.95*alir)*smoothstep(0,.07,t);
float3 c=lerp(float3(.16,.32,1),float3(1,.30,.07),smoothstep(0,.45,t+.25*(alir-.5)));
return (c*badan*.11+float3(1,.66,.38)*kotak*.95)*(.93+.07*sin(T*61))*Kuat*22;
'''

# ---------- awan: gumpalan besar berdasar rata, dengan langit kosong di antaranya supaya pulaunya tetap kelihatan dari atas
# Kasar: letak dan tinggi awan (murah, menentukan bagian langit yang dilewati), digeser supaya langit di tempat mulai cerah. H: 0 dasar lapisan, 1 puncaknya
AWAN_KASAR = '''
float a=Texture2DSampleLevel(Letak,LetakSampler,frac((WP.xy/100+float2(8875,31190)+T*float2(14,5))/120000),0).r, puncak=lerp(.12,1,a);
return float3(saturate(a*3)*smoothstep(0,.04,H)*smoothstep(puncak,puncak*.35,H),a,0);
'''
# Isi: gumpalan dari pola 3D (Awan.h), ditipiskan lagi oleh rincian yang makin kecil di dekat kamera
AWAN_ISI = '''
if(K.x<=.12) return 0; // pinggir awan: hasilnya nol, tidak perlu membaca pola
float3 x=WP/100+T*float3(14,5,0); float jauh=length(WP-KP)/100;
float d=saturate((Texture3DSampleLevel(Pola,PolaSampler,x/3900,0).r*.9+.1-(1-K.x))/max(K.x,.01));
if(d<=0) return 0;
float r=Texture3DSampleLevel(Pola,PolaSampler,x/830,0).g;
if(jauh<9000) r=lerp(r,Texture3DSampleLevel(Pola,PolaSampler,x/210,0).g,.35*saturate(2-jauh/4500));
d=saturate((d-(1-r)*.42)/.58);
d*=smoothstep(.12,.45,K.x); // tanpa ini ujung atasnya jadi serpihan lepas
return saturate(d*2.5)*(.35+.65*H)*Tebal;
'''

# glTF: hijau ke atas. Unreal: hijau ke bawah
TIMBUL = 'float3 n=W*2-1; n.y=-n.y; return normalize(n);'


# Dek kapal induk: gambarnya cuma 4 cm per piksel, jadi butir pelapis antiselip 2 dan 6 cm ditambahkan di sini, hanya di dekat kamera
BUTIR = BISING + '''
float2 p=fmod(WP.xy,4096); float px=length(fwidth(WP.xy)); float2 k=saturate(1.6-px/float2(1.1,3));
#define BUTIR_T(q) (B.satu((q)/1.9)*k.x*.9+B.satu((q)/6.1+7)*k.y*1.1)
float o=BUTIR_T(p);
'''
BUTIR_WARNA = BUTIR + 'return C*(1+(o-.45*k.x-.55*k.y)*.55);'
BUTIR_ARAH = BUTIR + 'return normalize(N+float3(o-BUTIR_T(p+float2(.5,0)),o-BUTIR_T(p+float2(0,.5)),0)*.9);'


# Jenisnya mengikuti gambar putih bawaan; peta timbul dan kilap dikirim kode sebagai angka biasa (tanpa sRGB)
def jenis_putih():
    return unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if unreal.load_asset(PUTIH).get_editor_property('srgb') else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR


class Bahan:
    def __init__(self, nama, **sifat):
        jalur = f'{JALUR}/{nama}'
        if unreal.EditorAssetLibrary.does_asset_exist(jalur):
            self.m = unreal.EditorAssetLibrary.load_asset(jalur)
            MEL.delete_all_material_expressions(self.m)
        else:
            self.m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(nama, JALUR, unreal.Material, unreal.MaterialFactoryNew())
        for k, v in sifat.items():
            self.m.set_editor_property(k, v)
        self.y = -600

    def node(self, jenis, **sifat):
        self.y += 160
        n = MEL.create_material_expression(self.m, getattr(unreal, 'MaterialExpression' + jenis), -900, self.y)
        for k, v in sifat.items():
            n.set_editor_property(k, v)
        return n

    def angka(self, nama, nilai):
        return self.node('ScalarParameter', parameter_name=nama, default_value=nilai)

    def warna(self, nama, *nilai):
        return self.node('VectorParameter', parameter_name=nama, default_value=unreal.LinearColor(*nilai))

    def gambar(self, nama, uv=None):
        n = self.node('TextureSampleParameter2D', parameter_name=nama, texture=unreal.load_asset(PUTIH), sampler_type=jenis_putih())
        if uv:
            self.sambung(uv, '', n, '')
        return n

    def hlsl(self, kode, masuk, banyak=3):
        n = self.node('Custom', code=kode, output_type=getattr(unreal.CustomMaterialOutputType, f'CMOT_FLOAT{banyak}'))
        daftar = []
        for nama in masuk:
            i = unreal.CustomInput()
            i.set_editor_property('input_name', nama)
            daftar.append(i)
        n.set_editor_property('inputs', daftar)
        for nama, isi in masuk.items():
            dari, jalan = isi if isinstance(isi, tuple) else (isi, '')
            self.sambung(dari, jalan, n, nama)
        return n

    def kali(self, a, ja, b, jb=''):
        n = self.node('Multiply')
        self.sambung(a, ja, n, 'A')
        self.sambung(b, jb, n, 'B')
        return n

    def sambung(self, a, ja, b, jb):
        if not MEL.connect_material_expressions(a, ja, b, jb):
            raise RuntimeError(f'{self.m.get_name()}: gagal menyambung {ja} ke {jb}')

    def keluar(self, n, jalan, sifat):
        if not MEL.connect_material_property(n, jalan, sifat):
            raise RuntimeError(f'{self.m.get_name()}: gagal menyambung ke {sifat}')

    def selesai(self, versi):
        MEL.recompile_material(self.m)
        unreal.EditorAssetLibrary.set_metadata_tag(self.m, 'versi', versi)
        unreal.EditorAssetLibrary.save_loaded_asset(self.m, False)


def jet(nama, versi, bolong=False, butir=False):
    b = Bahan(nama, two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED if bolong else unreal.BlendMode.BLEND_OPAQUE)
    warna, timbul, orm, faktor = b.gambar('Warna'), b.gambar('Timbul'), b.gambar('Orm'), b.warna('Faktor', 1, 1, 1, 1)
    cat, arah = b.kali(warna, 'RGB', faktor), b.hlsl(TIMBUL, {'W': (timbul, 'RGB')})
    if butir:
        wp = b.node('WorldPosition')
        cat, arah = b.hlsl(BUTIR_WARNA, {'WP': wp, 'C': cat}), b.hlsl(BUTIR_ARAH, {'WP': wp, 'N': arah})
    b.keluar(cat, '', MP.MP_BASE_COLOR)
    b.keluar(b.kali(orm, 'B', b.angka('Logam', 1)), '', MP.MP_METALLIC)
    b.keluar(b.kali(orm, 'G', b.angka('Kasar', 1)), '', MP.MP_ROUGHNESS)
    b.keluar(arah, '', MP.MP_NORMAL)
    b.keluar(b.hlsl('return lerp(1,A,P);', {'A': (orm, 'R'), 'P': b.angka('PakaiCelah', 0)}, 1), '', MP.MP_AMBIENT_OCCLUSION)
    if bolong:
        b.keluar(warna, 'A', MP.MP_OPACITY_MASK)
    b.selesai(versi)


def nosel(versi):
    b = Bahan('M_Nosel', two_sided=True)
    uv, wn = b.node('TextureCoordinate'), b.angka('Nyala', 0)
    faktor = b.warna('Faktor', .3, .27, .25, 1)
    # logam terbakar: kebiruan dan kecokelatan, garis-garis halus searah kelopak
    b.keluar(b.hlsl(BISING + 'float a=B.banyak(UV*float2(60,3)), c=B.banyak(UV*float2(420,2)); return F*lerp(float3(.75,.8,1),float3(1.2,.95,.7),a)*(.7+.6*c);', {'UV': uv, 'F': faktor}), '', MP.MP_BASE_COLOR)
    b.keluar(b.angka('Logam', .9), '', MP.MP_METALLIC)
    b.keluar(b.hlsl(BISING + 'return saturate(K+(B.banyak(UV*float2(200,4))-.5)*.3);', {'UV': uv, 'K': b.angka('Kasar', .4)}, 1), '', MP.MP_ROUGHNESS)
    b.keluar(b.hlsl('return float3(1,.36,.1)*P*N*N*40;', {'P': b.angka('Pijar', 0), 'N': wn}), '', MP.MP_EMISSIVE_COLOR)
    b.selesai(versi)


def kaca(versi):
    b = Bahan('M_Kaca', two_sided=True, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    f = b.warna('Faktor', .3, .34, .36, 1)
    b.keluar(b.kali(f, '', b.angka('Gelap', .25)), '', MP.MP_BASE_COLOR)
    b.keluar(b.angka('Logam', 0), '', MP.MP_METALLIC)
    b.keluar(b.angka('Kasar', .06), '', MP.MP_ROUGHNESS)
    b.keluar(b.angka('Kilau', 1), '', MP.MP_SPECULAR)
    b.keluar(b.kali(b.angka('Alfa', .4), '', b.angka('Tebal', .7)), '', MP.MP_OPACITY)
    b.selesai(versi)


def api(versi):
    b = Bahan('M_Api', two_sided=True, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE)
    masuk = {'UV': b.node('TextureCoordinate'), 'N': b.node('VertexNormalWS'), 'V': b.node('CameraVectorWS'), 'T': b.node('Time'), 'Kuat': b.angka('Kuat', 1), 'Sumbu': b.warna('Sumbu', 1, 0, 0, 0)}
    b.keluar(b.hlsl(API, masuk), '', MP.MP_EMISSIVE_COLOR)
    b.selesai(versi)


def awan(versi):
    b = Bahan('M_Awan', material_domain=unreal.MaterialDomain.MD_VOLUME, blend_mode=unreal.BlendMode.BLEND_ADDITIVE)
    wp, t, letak = b.node('WorldPosition'), b.node('Time'), b.node('CloudSampleAttribute')
    peta = b.node('TextureObjectParameter', parameter_name='Letak', texture=unreal.load_asset(PUTIH), sampler_type=jenis_putih())
    kasar = b.hlsl(AWAN_KASAR, {'WP': wp, 'T': t, 'H': (letak, 'NormAltitudeInLayer'), 'Letak': peta})
    luar = b.node('VolumetricAdvancedMaterialOutput', const_phase_g=.62, const_phase_g2=-.25, const_phase_blend=.4, multi_scattering_approximation_octave_count=2,
                  const_multi_scattering_contribution=.7, const_multi_scattering_occlusion=.27, const_multi_scattering_eccentricity=.5, ground_contribution=True, gray_scale_material=True)
    b.sambung(kasar, '', luar, 'ConservativeDensity')
    pola = b.node('TextureObjectParameter', parameter_name='Pola', texture=unreal.load_asset(POLA), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    isi = b.hlsl(AWAN_ISI, {'WP': wp, 'KP': b.node('CameraPositionWS'), 'T': t, 'H': (letak, 'NormAltitudeInLayer'), 'K': (b.node('VolumetricAdvancedMaterialInput'), 'ConservativeDensity'), 'Pola': pola, 'Tebal': b.angka('Tebal', .06)}, 1)
    b.keluar(isi, '', MP.MP_SUBSURFACE_COLOR)
    b.keluar(b.angka('Putih', 1), '', MP.MP_BASE_COLOR)
    b.selesai(versi)


def alam(versi):
    b = Bahan('M_Laut', tangent_space_normal=False)
    wp, kp, t = b.node('WorldPosition'), b.node('CameraPositionWS'), b.node('Time')
    dalam = b.gambar('Dalam', b.hlsl('return WP.xy/4800000+.5;', {'WP': wp}, 2))
    b.keluar(b.hlsl(LAUT_WARNA, {'WP': wp, 'KP': kp, 'T': t, 'Dalam': (dalam, 'R')}), '', MP.MP_BASE_COLOR)
    b.keluar(b.hlsl(LAUT_ARAH, {'WP': wp, 'KP': kp, 'T': t}), '', MP.MP_NORMAL)
    b.keluar(b.hlsl(LAUT_KASAR, {'WP': wp, 'KP': kp}, 1), '', MP.MP_ROUGHNESS)
    b.selesai(versi)

    b = Bahan('M_Pulau', tangent_space_normal=False)
    wp, kp, n = b.node('WorldPosition'), b.node('CameraPositionWS'), b.node('VertexNormalWS')
    b.keluar(b.hlsl(PULAU_WARNA, {'WP': wp, 'KP': kp, 'N': n}), '', MP.MP_BASE_COLOR)
    b.keluar(b.hlsl(PULAU_ARAH, {'WP': wp, 'N': n}), '', MP.MP_NORMAL)
    b.keluar(b.angka('Kasar', .9), '', MP.MP_ROUGHNESS)
    b.keluar(b.angka('Kilau', .2), '', MP.MP_SPECULAR)
    b.selesai(versi)

    b = Bahan('M_Bayangan', material_domain=unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    wp = b.node('WorldPosition')
    teduh = b.gambar('Teduh', b.hlsl('return (WP.xy/2500+961.5)/1923;', {'WP': wp}, 2))  # 1923 titik tiap 25 m, sama dengan L di Dunia.cpp
    b.keluar(b.hlsl(BAYANGAN, {'WP': wp, 'Teduh': (teduh, 'R')}), '', MP.MP_EMISSIVE_COLOR)
    b.selesai(versi)

    b = Bahan('M_Bangunan')
    b.keluar(b.hlsl(BANGUNAN_WARNA, {'WP': b.node('WorldPosition'), 'N': b.node('VertexNormalWS'), 'R': b.node('PerInstanceRandom')}), '', MP.MP_BASE_COLOR)
    b.keluar(b.angka('Kasar', .8), '', MP.MP_ROUGHNESS)
    MEL.set_material_usage(b.m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    b.selesai(versi)


def buat():
    versi = hashlib.md5(open(os.path.join(unreal.Paths.project_content_dir(), 'Python', 'bahan.py'), 'rb').read()).hexdigest()
    akhir = f'{JALUR}/M_Bangunan'  # dibuat paling belakang, jadi kalau ini ada dan versinya sama, semuanya sudah jadi
    if unreal.EditorAssetLibrary.does_asset_exist(akhir) and unreal.EditorAssetLibrary.get_metadata_tag(unreal.EditorAssetLibrary.load_asset(akhir), 'versi') == versi:
        return
    jet('M_Pesawat', versi)
    jet('M_PesawatBolong', versi, bolong=True)
    jet('M_Dek', versi, butir=True)
    nosel(versi)
    kaca(versi)
    api(versi)
    awan(versi)
    alam(versi)
    unreal.log('FlightBowok: semua bahan jadi')


if __name__ == '__main__':
    buat()
