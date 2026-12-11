"""Writes the <i3dMappings> of placeables/liquidDrain/liquidDrain.xml from the exported liquidDrain.i3d.

    python tools/write_mappings.py

Every node the XML names (node, startNode, needleNode, ...) gets its index path ("0>a|b|c") looked up by name.
"""
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
I3D = ROOT / "placeables" / "liquidDrain" / "liquidDrain.i3d"
XML = ROOT / "placeables" / "liquidDrain" / "liquidDrain.xml"
ATTRS = ("node", "startNode", "endNode", "widthNode", "heightNode", "linkNode", "teleportNode", "exactFillRootNode",
         "aiNode", "needleNode")
NODE_TAGS = {"TransformGroup", "Shape", "Light", "Camera", "Dynamic"}


def index_paths():
    scene = ET.parse(I3D).getroot().find("Scene")
    paths = {}

    def walk(node, path):
        name = node.get("name")
        if name in paths:
            sys.exit(f"node name {name} is used twice in the i3d")
        paths[name] = path
        kids = [c for c in node if c.tag in NODE_TAGS]
        for i, c in enumerate(kids):
            walk(c, f"{path}|{i}" if not path.endswith(">") else f"{path}{i}")

    tops = [c for c in scene if c.tag in NODE_TAGS]
    for i, top in enumerate(tops):
        walk(top, f"{i}>")
    return paths


def main():
    paths = index_paths()
    text = XML.read_text(encoding="utf-8")
    tree = ET.fromstring(text)
    used = []
    for el in tree.iter():
        for a in ATTRS:
            v = el.get(a)
            if v and not v[0].isdigit() and v not in used and el.tag != "i3dMapping":
                used.append(v)
    missing = [u for u in used if u not in paths]
    if missing:
        sys.exit(f"not in the i3d: {missing}")
    lines = "\n".join(f'        <i3dMapping id="{u}" node="{paths[u]}"/>' for u in used)
    block = f"<i3dMappings>\n{lines}\n    </i3dMappings>"
    text = re.sub(r"<i3dMappings>.*?</i3dMappings>", block, text, flags=re.S)
    XML.write_text(text, encoding="utf-8", newline="\n")
    print(block)


if __name__ == "__main__":
    main()
