"""Verify the actual SVG runs, text, colours and wire bytes without a browser."""
from copy import deepcopy
import zxingcpp
import re
import unittest
from xml.etree import ElementTree
from labels import (handle, render, templates, orientation, Face, VECTORS, COLOURS, ROOT,
                    cv, np, read, locate, K)
from caseqr import decode_pair
from decode import scan, record, record_v2, raster as load_photo
from labels import candidates, layered
from caseqr.v2 import decode_label
import json
from warehouse import scene
from caseqr.orientation import encode_orientation


def raster(svg):
    root = ElementTree.fromstring(svg)
    width = int(root.attrib["viewBox"].split()[2])
    frame = np.full((width,width),255,np.uint8)
    path = root.find("{*}path").attrib["d"]
    strokes = re.compile(r"M(\d+) (\d+)h(\d+)v1H(\d+)z")
    if strokes.sub("",path):
        raise ValueError("Unrecognised SVG drawing operator")
    for stroke in strokes.finditer(path):
        x,y,n,end = map(int,stroke.groups())
        if x!=end or x+n>width:
            raise ValueError("Invalid run")
        frame[y,x:x+n] = 0
    return root,cv.resize(frame,None,fx=8,fy=8,interpolation=cv.INTER_NEAREST)


class Showroom(unittest.TestCase):
    def test_scanner(self):
        for name in ("trunk", "board", "custom"):
            row = VECTORS[name]
            matches = scan(load_photo((ROOT / "examples" / (name + ".png")).read_bytes()))
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0]["status"], "complete")
            self.assertEqual(matches[0]["fine"], row["fine"])
            self.assertEqual(matches[0]["coarse"], row["coarse"])
        for mode in ("multiple", "shadow", "dark_surround", "rotation"):
            image, expected = scene(mode, 2026, 0)
            self.assertCountEqual([(r["coarse"],r["fine"]) for r in scan(image)],
                                  [(a.hex(), b.hex()) for _,(a,b) in expected])
    def test_isolated_layouts(self):
        from layout_study import layout, trial
        pair = tuple(bytes.fromhex(VECTORS["trunk"][k]) for k in ("coarse", "fine"))
        baseline = layout(pair, False, False)[0]
        for whitening in (True, False):
            for longer in (True, False):
                grid, finder = layout(pair, whitening, longer)
                # The experiment keeps the coarse cells and first fine header intact.
                self.assertTrue(np.array_equal(grid[10:-9:3, 10:-9:3], baseline[10:-9:3, 10:-9:3]))
                self.assertTrue(np.array_equal(grid[9:12, 9:93], baseline[9:12, 9:93]))
                photo = np.pad(grid, 3, constant_values=255).repeat(5, 0).repeat(5, 1)
                self.assertEqual(trial(photo, finder, whitening, pair), (1, 1, 1, 0))

    def test_scanner_errors(self):
        self.assertEqual(scan(np.full((300,300),255,np.uint8)), [])
        with self.assertRaises(ValueError):
            load_photo(b"unrecognized")
        partial = record(bytes.fromhex(VECTORS["custom"]["coarse"]), None)
        self.assertEqual(partial["status"], "coarse")
        self.assertNotIn("axes", partial["data"])
        self.assertIsNone(partial["data"]["department"])
        with self.assertRaises(ValueError):
            record(bytes.fromhex(VECTORS["board"]["coarse"]), bytes.fromhex(VECTORS["trunk"]["fine"]))

    def test_resize(self):
        original = deepcopy(templates()[0])
        def resize(source, width, depth):
            fields = dict(source, axes=[width, depth, source["axes"][2]])
            return handle(dict(action="render", input=fields, mountAxes=source["axes"], version=1))
        medium = resize(original, "800 mm", "600 mm")
        large = resize(medium["input"], "1200 mm", "600 mm")
        wheels = large["model"]["wheels"]
        self.assertEqual([w["mount"] for w in wheels],
                         [[50,40,125], [50,560,125], [1150,40,125], [1150,560,125]])
        self.assertEqual([w["brake"] for w in wheels], [True,False,True,False])
        self.assertEqual(resize(large["input"],"600 mm","400 mm")["fine"], render(original, 100, 1)["fine"])
        with self.assertRaisesRegex(ValueError, "Corner offsets"):
            resize(original, "100 mm", "600 mm")
        original["wheels"][0][3] = "55 mm"
        self.assertEqual(resize(original, "1200 mm", "600 mm")["input"]["wheels"], original["wheels"])

    def verify(self, tag):
        root,image = raster(tag["svg"])
        pair = tuple(bytes.fromhex(tag[k]) for k in ("coarse","fine"))
        self.assertEqual(read(image,K,locate), pair)
        fields = decode_pair(*pair)
        name, department, version, url = root.findall("{*}text")
        self.assertEqual(tag["model"]["objectType"], fields["object_type"])
        self.assertEqual(tag["model"]["construction"], fields["construction"])
        self.assertEqual(root.findall("{*}rect")[-1].attrib["height"], "16")
        self.assertLessEqual(float(department.attrib["font-size"]), 12)
        if len(department.text) <= 8:
            self.assertEqual(department.attrib["font-size"], "12")
        self.assertEqual(version.text, "CASEQR V1")
        self.assertEqual(url.text, "github.com/kinglevel/tour-caseQR")
        self.assertEqual(version.attrib["y"], "136")
        self.assertEqual([name.text, department.text], [fields["name"], tag["display"]])
        self.assertEqual(root.attrib["viewBox"], "0 0 113 161")
        self.assertEqual(root.find("{*}path").attrib["transform"], "translate(0 17)")
        self.assertNotIn(fields["uuid"],tag["svg"])
        self.assertEqual(tag["colour"], COLOURS.get(fields["department"]))

    def test_examples(self):
        for fields in templates():
            self.verify(render(fields, 100, 1))

    def test_published_vectors(self):
        for vector in VECTORS.values():
            tag = render(vector["input"], 100, 1)
            self.verify(tag)
            for layer in ("coarse","fine"):
                self.assertEqual(tag[layer],vector[layer])

    def test_render_model(self):
        tag = render(templates()[0], 125, 1)
        model = tag["model"]
        self.assertEqual(model["axes"], [600, 400, 500])
        self.assertEqual(model["bottom"], 125)
        self.assertEqual(model["labelWidth"], 125)
        self.assertEqual([w["mount"] for w in model["wheels"]],
                         [[50,40,125],[50,360,125],[550,40,125],[550,360,125]])
        self.assertEqual([w["brake"] for w in model["wheels"]], [True,False,True,False])
        self.assertEqual(model["openings"], [(5, 2)])
        imperial = render(VECTORS["custom"]["input"])["model"]
        self.assertAlmostEqual(imperial["axes"][0], 495.3)
        self.assertEqual(imperial["exactMM"], ["495.3", "533.908", "1397/3"])
        self.assertEqual(imperial["shape"], "custom")
        self.assertEqual(render(VECTORS["untagged"]["input"])["model"]["top"], 300)

    def test_universal(self):
        for face in Face:
            tag = orientation(face.name)
            self.assertEqual(scan(raster(tag["svg"])[1])[0]["face"], face.name)
            root,image = raster(tag["svg"])
            self.assertEqual(root.findall("{*}text"),[])
            self.assertEqual(zxingcpp.read_barcode(image).bytes,encode_orientation(face))

    def verify_v2(self, tag):
        root,image = raster(tag["svg"])
        frames = tuple(bytes.fromhex(tag[k]) for k in ("identity","middle","near"))
        corners = next(c for c,_ in candidates(image))
        self.assertEqual(layered.read(image, corners), frames)
        fields = decode_label(*frames)
        name, department, version, url = root.findall("{*}text")
        self.assertEqual(version.text, "CASEQR V2")
        self.assertEqual(url.text, "github.com/kinglevel/tour-caseQR")
        self.assertEqual([name.text, department.text], [fields["name"], tag["display"]])
        self.assertEqual(root.attrib["viewBox"], "0 0 120 168")
        self.assertEqual(root.find("{*}path").attrib["transform"], "translate(0 17)")
        self.assertNotIn(fields["uuid"],tag["svg"])
        self.assertEqual(tag["colour"], COLOURS.get(fields["department"]))
        self.assertEqual(tag["version"], 2)
        # Read the raw pixels without the decoder. One white atom of margin, three of perimeter
        # and six of band precede the data. The centre of each 5 x 5 cell holds its far bit.
        atoms = image.reshape(120,8,120,8)[:,4,:,4]
        cells = atoms[10:-10,10:-10][2::5,2::5].ravel() > 127
        self.assertEqual(np.packbits(cells[:56]).tobytes(), b"CASEQR\x02")
        return fields

    def test_active_version(self):
        """Every page shows the active version: the showroom, the default label and the scanner example."""
        from caseqr import ACTIVE_VERSION
        self.assertEqual(ACTIVE_VERSION, 2)
        self.assertEqual(handle(dict(action="catalog"))["active"], ACTIVE_VERSION)
        gallery = handle(dict(action="showroom"))
        self.assertEqual(len(gallery), 12)
        for tag in gallery:
            self.assertEqual(tag["version"], ACTIVE_VERSION)
            self.assertIn(f"CASEQR V{ACTIVE_VERSION}", tag["svg"])
        self.assertEqual(render(templates()[0])["version"], ACTIVE_VERSION)
        self.assertEqual(handle(dict(action="render", input=templates()[0]))["version"], ACTIVE_VERSION)
        example = "trunk.png" if ACTIVE_VERSION == 1 else f"trunk-v{ACTIVE_VERSION}.png"
        (found,) = scan(load_photo((ROOT / "examples" / example).read_bytes()))
        self.assertEqual((found.get("version", 1), found["status"]), (ACTIVE_VERSION, "complete"))
        # No page hard-codes a version of its own.
        for page in ("main.js", "scanner.js", "index.html"):
            text = (ROOT / "app" / "public" / page).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"\bversion\s*=\s*[12]\b")
        for script in ("app/server.mjs", "deploy/build.mjs"):
            self.assertNotIn("examples/trunk", (ROOT / script).read_text(encoding="utf-8"))

    def test_v2_examples(self):
        for fields in templates():
            tag = render(fields, 100, 2)
            decoded = self.verify_v2(tag)
            older = render(fields, 100, 1)
            self.assertEqual(decoded, decode_pair(*(bytes.fromhex(older[k]) for k in ("coarse","fine"))))
            self.assertEqual(tag["model"], older["model"])

    def test_v2_vectors(self):
        published = json.loads((ROOT / "vectors.json").read_text(encoding="utf-8"))["v2"]
        for key, vector in VECTORS.items():
            tag = render(vector["input"], 100, 2)
            self.verify_v2(tag)
            self.assertEqual({k: tag[k] for k in ("identity","middle","near")}, published[key])

    def test_v2_scanner(self):
        fields = templates()[0]
        tag = render(fields, 100, 2)
        image = raster(tag["svg"])[1]
        def placed(width):
            canvas = np.full((width+60, width+60), 255, np.uint8)
            canvas[30:-30,30:-30] = cv.resize(image, (width, width), interpolation=cv.INTER_AREA)
            return canvas
        # The same label gives more as it gets larger in the picture, and never a guess.
        for width, status, present in ((45, "identity", ["identity"]), (90, "summary", ["identity","middle"]),
                                       (400, "complete", ["identity","middle","near"])):
            (found,) = scan(placed(width))
            self.assertEqual((found["status"], found["version"]), (status, 2))
            for layer in ("identity","middle","near"):
                self.assertEqual(found.get(layer), tag[layer] if layer in present else None)
            self.assertEqual(found["data"]["uuid"], fields["uuid"])
            self.assertEqual("name" in found["data"], status != "identity")
            self.assertEqual("axes" in found["data"], status != "identity")
            self.assertEqual("wheels" in found["data"], status == "complete")
        # A distant label in a large photograph is read from the original pixels, once.
        older = raster(render(fields, 100, 1)["svg"])[1]
        photo = np.full((2160, 3840), 255, np.uint8)
        photo[1000:1048, 900:948] = cv.GaussianBlur(cv.resize(image, (48, 48), interpolation=cv.INTER_AREA), (0, 0), .6)
        photo[1000:1066, 2700:2766] = cv.GaussianBlur(cv.resize(older, (66, 66), interpolation=cv.INTER_AREA), (0, 0), .6)
        encoded = cv.imencode(".png", photo)[1].tobytes()
        reduced, full = load_photo(encoded, original=True)
        self.assertEqual(reduced.shape, (1575, 2800))
        self.assertNotIn(1, [f.get("version", 1) for f in scan(reduced)])
        found = scan(reduced, original=full)
        self.assertCountEqual([(f.get("version", 1), f["status"]) for f in found], [(1, "coarse"), (2, "identity")])
        self.assertEqual({f["data"]["uuid"] for f in found}, {fields["uuid"]})
        # Both versions in one picture, in any rotation.
        older = render(templates()[1], 100, 1)
        sheet = np.full((1100, 2100), 255, np.uint8)
        sheet[70:70+960, 60:60+960] = np.rot90(image, 1)
        sheet[98:98+904, 1120:1120+904] = np.rot90(raster(older["svg"])[1], 3)
        found = scan(sheet)
        self.assertCountEqual([f.get("version", 1) for f in found], [1, 2])
        self.assertCountEqual([f["status"] for f in found], ["complete", "complete"])
        self.assertCountEqual([f["data"]["uuid"] for f in found], [fields["uuid"], templates()[1]["uuid"]])
        # Frames of different labels never combine.
        other = render(templates()[1], 100, 2)
        frames = lambda t: [bytes.fromhex(t[k]) for k in ("identity","middle","near")]
        a, b = frames(tag), frames(other)
        for mixed in ((a[0], b[1], None), (a[0], a[1], b[2]), (b[0], a[1], a[2])):
            with self.assertRaises(ValueError):
                record_v2(*mixed)
        self.assertEqual(record_v2(a[0], None, None)["status"], "identity")

    def test_reject(self):
        with self.assertRaises(ValueError):
            render(templates()[0], 100, 3)
        for value in ("", "Å", "A"*17):
            with self.assertRaises(ValueError):
                render(dict(templates()[0],name=value), 100, 2)
        for value in ("", "Å", "A"*17):
            with self.assertRaises(ValueError):
                render(dict(templates()[0],name=value), 100, 1)


if __name__=="__main__":
    unittest.main()
