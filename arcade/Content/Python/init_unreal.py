# Dijalankan Unreal sendiri waktu editor dibuka: membuat bahan di /Game/Bahan kalau belum ada atau resepnya berubah
import unreal
import bahan

_tunggu = None


def _coba(_dt):
    if unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
        return
    unreal.unregister_slate_post_tick_callback(_tunggu)
    bahan.buat()


# waktu dijalankan dengan -game, alat editornya tidak ada
if hasattr(unreal, 'EditorAssetLibrary'):
    _tunggu = unreal.register_slate_post_tick_callback(_coba)
