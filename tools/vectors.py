"""Generate deterministic interoperability fixtures with python3 -m tools.vectors."""
import json
from uuid import UUID
from pathlib import Path
from caseqr import Body, encode_pair
from caseqr.orientation import Face, encode_orientation
from caseqr.v2 import encode_label

BASE = UUID("550e8400-e29b-41d4-a716-446655440000")


def examples():
    def uid(i):
        return str(UUID(int=BASE.int + i))

    def case(i, **values):
        return dict(uuid=uid(i), **values)

    wheels = [("100 mm", "32 mm", True, x, y, "125 mm", y=="40 mm")
              for x in ("50 mm", "550 mm") for y in ("40 mm","360 mm")]
    return {
        "trunk": case(0, name="MAC AURA", department="lighting", object_type="trunk",
                      axes=["600 mm", "400 mm", "500 mm"], construction="trunk",
                      body=Body("cuboid", bottom="125 mm"), wheels=wheels, openings=[(5,2)]),
        "custom": case(1, name="PROP RACK", department="scénographie", object_type="rack",
                       axes=["19 1/2 in","21.02 in","18 1/3 in"], construction="rack",
                       openings=[(1,1),(2,1)], group=uid(20), wheelboard=True,
                       added_height="4 1/7 in", links=[("wheelboard",uid(2))]),
        "board": case(2, name="PROP RACK WB", department="scénographie", object_type="wheelboard",
                      axes=["19 1/2 in","21.02 in","5 in"], group=uid(20),
                      body=Body("cuboid", bottom="4 in"), links=[("parent",uid(1))],
                      wheels=[("3 in","1 in",i<2,f"{1+i*4} in","2 in","4 in",i==0)
                              for i in range(4)]),
        "full": case(3, name="ABCDEFGHIJKLMNOP", department="audio", object_type="rack",
                     axes=["700 mm","400 mm","500 mm"], construction="rack", wheels=wheels,
                     group=uid(21), openings=[(1,1),(2,1)],
                     links=[("companion",uid(i)) for i in range(4,8)]),
        "untagged": case(8, name="TOOLS", department="UNSPECIFIED", object_type="roadcase",
                         axes=["650 mm","500 mm","450 mm"], wheelboard=True,
                         body=Body("trapezoid","x",top_span="300 mm")),
    }


def fixtures():
    labels = {}
    for key, fields in examples().items():
        coarse, fine = encode_pair(**fields)
        labels[key] = dict(input=fields, coarse=coarse.hex(), fine=fine.hex())
    # Version 2 frames of the same input records, keyed like the labels above.
    v2 = {key: dict(zip(("identity", "middle", "near"), (frame.hex() for frame in encode_label(**fields))))
          for key, fields in examples().items()}
    return dict(labels=labels, orientation={f.name:encode_orientation(f).hex() for f in Face}, v2=v2)


if __name__ == "__main__":
    data = json.dumps(fixtures(), indent=2, ensure_ascii=False, default=vars)
    (Path(__file__).resolve().parents[1] / "vectors.json").write_text(data+"\n", encoding="utf-8")
