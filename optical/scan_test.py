"""Check an actual photo of the 200 mm synthetic fixture against its known bytes."""
import argparse
import cv2 as cv
from distance import locate
from probe import fixture, read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photo")
    args = parser.parse_args()
    image = cv.imread(args.photo, cv.IMREAD_GRAYSCALE)
    if image is None:
        parser.error("Cannot load image")
    expected = fixture(0)
    identity, detail = read(image, 3, locate, retry=True)
    if identity is None:
        parser.exit(1, "No identity recovered.\n")
    if identity != expected[0] or detail not in (None, expected[1]):
        parser.exit(2, "Decoded bytes do not match test fixture.\n")
    print("Both layers exact" if detail else "Identity exact, detail unavailable")


if __name__ == "__main__":
    main()
