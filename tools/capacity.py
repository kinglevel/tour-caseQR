"""Illustrative CaseQR payload and optical budgets. No encoder is implied."""
from math import floor
from caseqr.header import HEADER_SIZE
from caseqr.dimensions import encode_dimensions
from caseqr.wheels import encode_geometry
from caseqr.geometry import encode_case
from caseqr.openings import encode_openings
from caseqr.eventnaming.eventnaming import LIMIT, validate

from caseqr import department_code

def coarse_bytes(name, *, department):
    """Fixed-width estimate for an already prepared name. Punctuation is provisional."""
    department_code(department)
    validate(name)
    return HEADER_SIZE + 16 + 4 + 1 + (LIMIT * 6 + 7) // 8

def fine_bytes(wheels=4, openings=2, group=True, links=1, *, department, dimensions=None, system=None, wheel_specs=None, body=None):
    custom = 0 if department_code(department) != 15 else 1 + len(department.encode("utf-8"))
    if not isinstance(openings, int):
        openings = len(encode_openings(openings))
    if not 0 <= openings <= 255:
        raise ValueError("Invalid opening count")
    added = 0
    if isinstance(wheels, int):
        if body is not None:
            raise ValueError("Body estimates require measured wheel records or an empty list")
        specs = int(wheels > 0) if wheel_specs is None else wheel_specs
        if not (0 <= specs <= wheels <= 255) or (wheels and not specs):
            raise ValueError("Invalid wheel or definition count")
        size = 7 if dimensions is None else len(encode_dimensions(*dimensions, system=system))
        wheel_size = 7*wheels + 4*specs
    else:
        if dimensions is None or wheel_specs is not None:
            raise ValueError("Wheel records require dimensions and infer their own definitions")
        if body is None:
            box, block = encode_geometry(dimensions, wheels, system=system)
        else:
            box, block, primitive = encode_case(dimensions, wheels, body, system=system)
            added = len(primitive) - 1
        size, wheel_size = len(box), len(block)
    return HEADER_SIZE + 28 + added + size + custom + wheel_size + openings + 16*group + 17*links

if __name__ == "__main__":
    print("Coarse payload bytes", coarse_bytes("MAC AURA", department="lighting"))
    print("Fine payload bytes")
    corners = [("100 mm", "32 mm", True, x, y, "125 mm", y == "40 mm")
               for x in ("50 mm", "550 mm") for y in ("40 mm", "360 mm")]
    print("Symmetric trunk", fine_bytes(wheels=corners, dimensions=("600 mm", "400 mm", "500 mm"),
                                         department="lighting", openings=1, group=False, links=0))
    print("Trunk", fine_bytes(department="lighting", openings=1, group=False, links=0))
    print("Grouped rack", fine_bytes(department="lighting"))
    print("Three links", fine_bytes(department="lighting", links=3))
    print("Four links", fine_bytes(department="lighting", links=4))
    print("Grid, coarse bytes, fine bytes, fine cell mm at 100 mm active width")
    for n in (33, 37, 41):
        usable = floor(n*n*0.75)
        print(n, usable//16, usable*2//12, round(100/(4*n), 3))
