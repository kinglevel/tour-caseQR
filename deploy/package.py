"""Bundle only runtime sources. Generate fixed orientation labels with native verification."""
import json
from pathlib import Path
import sys
import zipfile
import qrcode
import reedsolo

sys.path.insert(0, "app")
import labels

out = Path(".site-dist")
(out / "faces.json").write_text(json.dumps(labels.handle({"action": "faces"})))
with zipfile.ZipFile(out / "codec.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for source in ["app/labels.py", "app/decode.py", "optical/distance.py", "optical/probe.py", "optical/layered.py",
                   "vectors.json", "caseqr/eventnaming/naming.json", "caseqr/department-sets.json", *Path("caseqr").rglob("*.py")]:
        archive.write(source)
    archive.write(reedsolo.__file__, "reedsolo.py")
    root = Path(qrcode.__file__).parent
    for source in root.rglob("*.py"):
        if "tests" not in source.parts:
            archive.write(source, source.relative_to(root.parent))
    archive.write("deploy/web/browser.py", "browser.py")

for package in ["reedsolo", "qrcode"]:
    from importlib.metadata import distribution
    license_text = distribution(package).read_text("LICENSE")
    (out / (package + "-LICENSE.txt")).write_text(license_text)
