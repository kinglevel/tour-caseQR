"""Verify the actual SVG runs, text, colours and wire bytes without a browser."""
from copy import deepcopy
import zxingcpp
import re
import unittest
from xml.etree import ElementTree
from labels import (handle, render, templates, orientation, Face, VECTORS, COLOURS, ROOT,
                    cv, np, read, locate, K)
from caseqr import decode_pair
from decode import scan, record, raster as load_photo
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
            return handle(dict(action="render", input=fields, mountAxes=source["axes"]))
        medium = resize(original, "800 mm", "600 mm")
        large = resize(medium["input"], "1200 mm", "600 mm")
        wheels = large["model"]["wheels"]
        self.assertEqual([w["mount"] for w in wheels],
                         [[50,40,125], [50,560,125], [1150,40,125], [1150,560,125]])
        self.assertEqual([w["brake"] for w in wheels], [True,False,True,False])
        self.assertEqual(resize(large["input"],"600 mm","400 mm")["fine"], render(original)["fine"])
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
            self.verify(render(fields))

    def test_published_vectors(self):
        for vector in VECTORS.values():
            tag = render(vector["input"])
            self.verify(tag)
            for layer in ("coarse","fine"):
                self.assertEqual(tag[layer],vector[layer])

    def test_render_model(self):
        tag = render(templates()[0], 125)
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

    def test_reject(self):
        for value in ("", "Å", "A"*17):
            with self.assertRaises(ValueError):
                render(dict(templates()[0],name=value))


if __name__=="__main__":
    unittest.main()
