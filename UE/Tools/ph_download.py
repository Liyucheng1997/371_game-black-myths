"""Downloads the CC0 Poly Haven files used by the environment into Art/ph."""
import json, os, urllib.request, concurrent.futures as cf, hashlib, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "ph")
UA = {"User-Agent": "asset-downloader"}
PLANT = "island_tree_01 island_tree_02 tree_small_02 jacaranda_tree fir_tree_01 fir_sapling fir_sapling_medium pine_sapling_small fern_02 shrub_01 shrub_02 shrub_03 shrub_04 grass_medium_01 grass_medium_02 grass_bermuda_01 moss_01 nettle_plant".split()
SOLID = "pine_roots dead_tree_trunk dead_tree_trunk_02 tree_stump_01 tree_stump_02 root_cluster_01 root_cluster_02 single_root bark_debris_01 dry_branches_medium_01 rock_moss_set_01 rock_moss_set_02 boulder_01 rock_07 rock_09 stone_01 mountainside rock_face_01 rock_face_02 coastal_cliff_01 coastal_cliff_02 coastal_cliff_04 wooden_lantern_01".split()
TEX = "forest_ground_04 leaves_forest_ground forest_leaves_02 forest_floor brown_mud_leaves_01 mud_forest mossy_cobblestone mossy_rock rock_pitted_mossy monastery_stone_floor large_sandstone_blocks grey_roof_tiles roof_slates_02 rough_wood dark_wood old_wood_floor wood_peeling_paint_weathered red_plaster_weathered worn_mossy_plasterwall mossy_stone_wall japanese_stone_wall cliff_side concrete_moss gray_rocks rusty_metal_02 metal_plate seaworn_stone_tiles".split()
def info(a): return json.load(urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/files/" + a, headers=UA), timeout=60))
def get(job):
    url, dst, md5 = job
    if os.path.exists(dst) and hashlib.md5(open(dst, "rb").read()).hexdigest() == md5: return 0
    assert url.startswith("https://dl.polyhaven.org/"), url
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for t in range(4):
        try:
            d = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()
            if hashlib.md5(d).hexdigest() == md5: open(dst, "wb").write(d); return len(d)
        except Exception as e: err = e
    print("FAILED", url, flush=True); return 0
jobs = []
def model(a, r):
    d = info(a)["gltf"][r]["gltf"]; base = os.path.join(ROOT, "models", a)
    out = [(d["url"], os.path.join(base, a + ".gltf"), d["md5"])]
    for k, v in d["include"].items():
        p = os.path.normpath(os.path.join(base, k)); assert p.startswith(os.path.normpath(base)); out.append((v["url"], p, v["md5"]))
    return out
def tex(a):
    d = info(a); out = []
    for k in ("Diffuse", "nor_dx", "arm", "Displacement"):
        v = d[k]["4k"]; v = v.get("jpg") or v.get("png"); out.append((v["url"], os.path.join(ROOT, "tex", a, k + os.path.splitext(v["url"])[1]), v["md5"]))
    return out
with cf.ThreadPoolExecutor(8) as ex:
    fs = [ex.submit(tex, a) for a in TEX] + [ex.submit(model, a, "4k") for a in SOLID] + [ex.submit(model, a, "2k") for a in PLANT]
    for f in fs: jobs += f.result()
print(len(jobs), "files", flush=True)
with cf.ThreadPoolExecutor(10) as ex: print("downloaded %.0f MB" % (sum(ex.map(get, jobs)) / 1e6), flush=True)
