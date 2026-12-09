"""Export the game plates from the bundled lossless masters using ImageMagick 7."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MASTERS = ROOT / "assets" / "masters"
OUTPUT = ROOT / "game" / "art"
PLATES = {
    "folio": "folio", "room": "room", "inventory": "inventory", "rail": "rail",
    "approach": "path-v1", "path": "path", "gate": "gate", "shelves": "study",
    "study": "study", "turn": "turn", "letter": "letter", "reading": "reading",
    "window": "window", "empty": "empty",
    "street": "street", "listen": "listen", "smile": "smile", "point": "point",
    "casement": "casement", "lacquer": "lacquer", "pavilion": "gate",
}

def export():
    OUTPUT.mkdir(exist_ok=True, parents=True)
    for plate, source in PLATES.items():
        command = ["magick", str(MASTERS / (source + ".png"))]
        if plate == "shelves":
            command.extend(["-crop", "768x432+0+300", "+repage"])
        elif plate == "pavilion":
            command.extend(["-crop", "976x549+0+146", "+repage"])
        command.extend(["-resize", "1280x720^", "-gravity", "center", "-extent", "1280x720",
                        "-quality", "91", str(OUTPUT / (plate + ".webp"))])
        subprocess.run(command, check=True)

if __name__ == "__main__":
    export()
