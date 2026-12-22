"""Print the six reference orientation payloads."""
from caseqr.orientation import Face, encode_orientation

if __name__ == "__main__":
    for face in Face:
        print(face.name, encode_orientation(face).hex(" "))
