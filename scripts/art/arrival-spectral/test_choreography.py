import unittest

import numpy as np
from choreography import VARIANTS, arrival_frame
from render_geometry import particle_mesh
import slow_regard


class ArrivalGeometryTests(unittest.TestCase):
    def pose(self,name,frame,density=1):
        count=540*density
        return arrival_frame(name,frame,density,np.arange(count),
                             np.zeros((count,3)),np.full(count,.71))

    def test_source_endpoints_are_empty(self):
        for variant in VARIANTS:
            for frame in (1,288):
                self.assertTrue(all(not batch for batch in self.pose(variant,frame).values()))

    def test_closed_banks_leave_no_ribbon_slash(self):
        # The early and late horizontal Witness streak and upright Suture slash
        # survived in the old sources even after particle visibility fell to zero.
        for frame in (2,286):
            for variant in ("witness-engine","black-suture"):
                self.assertEqual(self.pose(variant,frame)["surfaces"],[])

    def test_connected_liquid_responds_to_the_population(self):
        widths=[]
        for density in (1,4,8,16):
            wet=[s for s in self.pose("black-suture",180,density)["surfaces"]
                 if s["material"]=="glass"]
            self.assertEqual(len(wet),2)
            verts=wet[0]["vertices"].reshape(-1,2,3)
            widths.append(np.max(np.linalg.norm(verts[:,0]-verts[:,1],axis=1)))
        self.assertTrue(all(a<b for a,b in zip(widths,widths[1:])))

    def test_whole_moth_globe_stays_behind_the_outer_edges_of_both_lids(self):
        ids = np.arange(9600)
        slot = (ids*313)%1600
        ids = ids[(slot<574) | ((slot>=997)&(slot<1040))]
        axes = np.array([[1,0,0],[0,-slow_regard.ISO,slow_regard.ISO],
                         [0,slow_regard.ISO,slow_regard.ISO]])
        for frame in (192,241):
            args = ("witness-engine",frame,None,ids,np.zeros((len(ids),3)),np.full(len(ids),.71))
            normal = slow_regard.choreograph(*args)
            exposed = slow_regard.choreograph(*args,omit_lids=(2,3))
            for layer,side in (("rear",1),("front",-1)):
                lining = next(s["vertices"] for s in normal["surfaces"] if s["layer"]==layer)
                columns,index = np.unique(lining[:,0],return_inverse=True)
                outside = np.full(len(columns),-np.inf)
                np.maximum.at(outside,index,side*(lining@axes[2]))
                for pose,covered in ((normal,True),(exposed,False)):
                    # Include the tips of every ocular flake, including the mantle,
                    # pupil and glint. A copper-only test misses both exterior arcs.
                    vertices = np.concatenate([v for batch in pose["particles"]
                                               for v,_ in particle_mesh(batch,axes)])
                    edge = np.interp(vertices[:,0],columns,outside)
                    overhang = np.max(side*(vertices@axes[2])-edge)
                    if covered:
                        self.assertLessEqual(overhang,0,(frame,layer))
                    else:
                        self.assertGreater(overhang,.10,(frame,layer))


if __name__=="__main__":
    unittest.main()
