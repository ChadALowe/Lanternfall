"""Reads data/sprites.xml plus every data/sprites_*.xml as one document."""
import glob, os
import xml.etree.ElementTree as ET
DATA = os.path.dirname(os.path.abspath(__file__)) + '/../data/'
def sprites():
    root = ET.parse(DATA + 'sprites.xml').getroot()
    for f in sorted(glob.glob(DATA + 'sprites_*.xml')): root.extend(list(ET.parse(f).getroot()))
    return root
