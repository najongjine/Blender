"""Surface measurements in millimetres through the evaluated quad edges."""
from pathlib import Path
import json
import numpy as np


def read_reference():
    source = json.loads(Path(__file__).with_name('reference_metrics.json').read_text(encoding='utf-8'))
    return source['front_profile'],source['side_profile']


class Sections:
    def __init__(self, points, edges):
        self.start, self.end = points[edges].transpose(1,0,2)
        self.points = points

    def at(self, height):
        a,b = self.start,self.end
        keep = (a[:,2]>=height) != (b[:,2]>=height)
        s,t = a[keep],b[keep]
        return s + (t-s)*((height-s[:,2])/(t-s)[:,2])[:,None]

    def torso(self, height):
        p = self.at(height)
        # The arm overlaps the ribs in projection just above the axilla.
        lim = 207 if height<=900 else 150 if height<=1060 else 139 if height<=1100 else 230
        return p[(p[:,0]>=-1e-6) & (p[:,0]<=lim)]

    def xyz(self, height):
        p = self.torso(height)
        return p[:,0].min(),p[:,0].max(),p[:,1].min(),p[:,1].max()
