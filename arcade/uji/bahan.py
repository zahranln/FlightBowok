# python3 arcade/uji/bahan.py: jalankan resep bahan dengan tiruan modul unreal, lalu kompilasi setiap potongan HLSL. Butuh glslangValidator (apt install glslang-tools)
import os, re, subprocess, sys, tempfile, types

DI = os.path.dirname(os.path.abspath(__file__))
SEMUA = []
# keluaran tiap jenis node: banyak angka
LEBAR = {'WorldPosition': 3, 'CameraPositionWS': 3, 'VertexNormalWS': 3, 'CameraVectorWS': 3, 'TextureCoordinate': 2, 'Time': 1, 'PerInstanceRandom': 1, 'ScalarParameter': 1, 'VectorParameter': 3}


class Benda:
    def __init__(self, jenis='', *_):
        self.jenis, self.sifat, self.masuk = jenis, {}, {}

    def set_editor_property(self, k, v):
        self.sifat[k] = v

    def get_name(self):
        return self.jenis


def lebar(n, jalan):
    if n.jenis == 'TextureSampleParameter2D':
        return {'RGB': 3, 'R': 1, 'G': 1, 'B': 1, 'A': 1}[jalan]
    if jalan in ('NormAltitudeInLayer', 'ConservativeDensity'):
        return {'CloudSampleAttribute': 1, 'VolumetricAdvancedMaterialInput': 3}[n.jenis]
    assert jalan == '', (n.jenis, jalan)
    if n.jenis == 'Custom':
        return n.sifat['output_type']
    if n.jenis == 'TextureObjectParameter':
        return {'Pola': 'Texture3D', 'Letak': 'Texture2D'}[n.sifat['parameter_name']]
    if n.jenis == 'Multiply':
        a, b = (lebar(*n.masuk[k]) for k in 'AB')
        assert a == b or 1 in (a, b)
        return max(a, b)
    return LEBAR[n.jenis]


def sambung(a, ja, b, jb):
    lebar(a, ja)
    if b.jenis == 'Custom':
        assert jb in [i.sifat['input_name'] for i in b.sifat['inputs']], jb
    if b.jenis == 'VolumetricAdvancedMaterialOutput':
        assert jb == 'ConservativeDensity' and lebar(a, ja) == 3
    b.masuk[jb] = (a, ja)
    return True


class MEL:
    delete_all_material_expressions = recompile_material = set_material_usage = staticmethod(lambda *a: None)
    connect_material_expressions = staticmethod(sambung)

    @staticmethod
    def create_material_expression(m, jenis, x, y):
        n = Benda(jenis)
        SEMUA.append((m.jenis, n))
        return n

    @staticmethod
    def connect_material_property(n, jalan, sifat):
        w = lebar(n, jalan)
        if sifat == 'MP_SUBSURFACE_COLOR' or jalan == '' and n.sifat.get('parameter_name') == 'Putih':
            return w == 1
        assert w == (3 if sifat in ('MP_BASE_COLOR', 'MP_NORMAL', 'MP_EMISSIVE_COLOR') else 1), (sifat, w)
        return True


class Nama:  # enum: namanya sendiri
    def __getattr__(self, k):
        return int(k[-1]) if k.startswith('CMOT_FLOAT') else k


u = types.ModuleType('unreal')
u.MaterialEditingLibrary, u.LinearColor, u.load_asset, u.log, u.CustomInput = MEL, lambda *a: a, lambda j: types.SimpleNamespace(get_editor_property=lambda k: True), lambda t: None, Benda
for k in ('MaterialProperty', 'MaterialSamplerType', 'CustomMaterialOutputType', 'BlendMode', 'TranslucencyLightingMode', 'MaterialShadingModel', 'MaterialUsage', 'MaterialDomain'):
    setattr(u, k, Nama())
u.__getattr__ = lambda k: k[len('MaterialExpression'):] if k.startswith('MaterialExpression') else Benda
u.Paths = types.SimpleNamespace(project_content_dir=lambda: os.path.join(DI, '../Content/'))
u.EditorAssetLibrary = types.SimpleNamespace(does_asset_exist=lambda j: False, set_metadata_tag=lambda *a: None, save_loaded_asset=lambda *a: None)
u.AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=lambda: types.SimpleNamespace(create_asset=lambda nama, *a: Benda(nama)))
sys.modules['unreal'] = u
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(DI, '../Content/Python'))
import bahan  # noqa: E402

bahan.buat()
gagal = 0
hlsl = [(m, n) for m, n in SEMUA if n.jenis == 'Custom']
for m, n in hlsl:
    f = lambda w: w if isinstance(w, str) else f'float{w}' if w > 1 else 'float'
    isi = {k: lebar(*n.masuk[k]) for k in (i.sifat['input_name'] for i in n.sifat['inputs'])}
    w = n.sifat['output_type']
    # glslang keliru mengira struct lokal yang dipakai dua kali itu rekursi, jadi dinaikkan ke luar fungsi
    kode, luar = n.sifat['code'], ''
    if kode.startswith(bahan.BISING):
        kode, luar = 'FB B;' + kode[len(bahan.BISING):], bahan.BISING.replace('} B;', '};')
    tanda = lambda n: ''.join(f', SamplerState {k}Sampler' if isinstance(v, str) else '' for k, v in [(n, isi[n])])
    s = luar + f"{f(w)} Node({', '.join(f(v) + ' ' + k + tanda(k) for k, v in isi.items())})\n{{\n{kode}\n}}\n" + 'float4 main(' + ', '.join(f'{f(v)} i{i} : TEXCOORD{i}' for i, v in enumerate(isi.values()) if not isinstance(v, str)) + ') : SV_Target\n{\n' + f"{f(w)} o=Node({', '.join(f't{v}, sp' if isinstance(v, str) else f'i{i}' for i, v in enumerate(isi.values()))}); return float4({'o' if w == 4 else 'o' + ',0' * (4 - w)});\n}}\n"
    for v, d in (('Texture3D', 3), ('Texture2D', 2)):
        if v in isi.values():
            s = f'{v} t{v} : register(t{d}); SamplerState sp : register(s0);\nfloat4 {v}SampleLevel({v} t, SamplerState s, float{d} u, float m) {{ return t.SampleLevel(s, u, m); }}\n' + s
    with tempfile.NamedTemporaryFile('w', suffix='.frag.hlsl', delete=False) as t:
        t.write(s)
    r = subprocess.run(['glslangValidator', '-D', '-S', 'frag', '-e', 'main', '-V', '-o', os.devnull, t.name], capture_output=True, text=True)
    os.remove(t.name)
    if r.returncode:
        gagal += 1
        print(m, re.sub(r'\n+', '\n', r.stdout), s, sep='\n')
print('GAGAL' if gagal else f'ok, {len({m for m, _ in SEMUA})} bahan, {len(hlsl)} potongan HLSL lolos kompilasi')
sys.exit(bool(gagal))
