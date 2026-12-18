"""Model-space joint pockets and inserts. Local Y offsets measured from road surface."""
import numpy as np
import trimesh as tm

COLORS = dict(ejConcrete=[.51,.49,.46,1], ejSteel=[.31,.38,.45,1],
              ejSeal=[.018,.022,.03,1], ejBright=[.72,.76,.79,1])


class Joints:
    def __init__(self, old, crown):
        self.old, self.crown = old, crown
        self.sites = dict(A1=-.5 if old else .7, P3=160.5, P7=374.5, A2=535.5 if old else 534.3)
        self.lo, self.hi = (14.57,22.17) if old else (-5.575,2.325)
        self.half, self.depth, self.edge = (.25,.15,.05) if old else (.41,.20,.1175)

    def grade(self, mesh):
        x,y,z = mesh.vertices.T
        y += np.array([self.crown(min(535.5,max(-.5,t)) if self.old else t) for t in x]) + .05
        if not self.old:
            y -= .015 * abs(z + 1.625)
        return mesh

    def block(self,a,b,l,r,low,high):
        box = tm.creation.box(extents=[b-a,high-low,r-l])
        return self.grade(box.apply_translation([(a+b)/2,(high+low)/2,(l+r)/2]))

    def recess(self,name,mesh,kind):
        pavement = kind in ('LaneMarking','AsphaltWearingSurface') or '_Approach_Asphalt' in name or '_Approach_Marking' in name
        walk = name == 'OLD_Sidewalks' or name.endswith('_Sidewalk_Ext')
        if not (pavement or walk or kind in ('DeckSlab','Backwall')):
            return mesh
        tools = []
        for site,x in self.sites.items():
            a,b = x-self.half,x+self.half
            if mesh.bounds[0,0] >= b or mesh.bounds[1,0] <= a:
                continue
            if pavement or walk:
                l,r = (self.lo,self.hi) if '_Approach_' in name else (-8,26)
                tools.append(self.block(a,b,l,r,.16 if walk else -2,2))
            else:
                zs = [self.lo,self.hi] if self.old else [self.lo,-1.625,self.hi]
                for l,r in zip(zs,zs[1:]):
                    tools.append(self.block(a,b,l,r,-self.depth,1))
                if self.old and site.startswith('P'):
                    tools.append(self.block(x-.025,x+.025,12,25,-1,1))
        if not tools:
            return mesh
        if mesh.volume < 0:
            mesh.invert()
        if not mesh.is_volume:
            mesh.fix_normals(multibody=True)
        return tm.boolean.difference([mesh,*tools],engine='manifold')

    def emit(self,add):
        old = self.old
        for site,x in self.sites.items():
            parts = {}
            def put(part,m):
                parts.setdefault(part,[]).append(m)
            def strip(part,a,b,l,r,low,high):
                # a,b can be pairs of X coordinates at either end of a tooth.
                mesh = tm.creation.box()
                u,v,w = mesh.vertices.T.copy()
                left,right = [np.where(w<0,*np.broadcast_to(t,(2,))) for t in (a,b)]
                mesh.vertices = np.column_stack((x+np.where(u<0,left,right),
                                                 np.where(v<0,low,high),np.where(w<0,l,r)))
                put(part,self.grade(mesh))
            def pin(part,dx,z,lo,hi,rad):
                m = tm.creation.cylinder(radius=rad,height=hi-lo,sections=8)
                m.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
                put(part,self.grade(m.apply_translation([x+dx,(lo+hi)/2,z])))
            h,d,e = self.half,self.depth,self.edge
            zs = [self.lo,self.hi] if old else [self.lo,-1.625,self.hi]
            for l,r in zip(zs,zs[1:]):
                for a,b in [(-h,-e),(e,h)]:
                    strip('Concrete',a,b,l,r,-d,0)
                if old:
                    for a,b in [(-e,-.025),(.025,e)]:
                        strip('Steel',a,b,l,r,-d,.002)
                    for i in range(8):
                        strip('Seal',-.025+i*.00625,-.025+(i+1)*.00625,l,r,-.05,-.007-.004*min(i,7-i))
                else:
                    strip('Seal',-e,e,l,r,-.095,-.036)
                    for a,b in [(-e,-.055),(.055,e)]:
                        strip('Steel',a,b,l,r,-d,-.095)
            if not old:
                # TC-27: four teeth per 1.8 m panel. Clip last panel and split at the crown.
                cuts = sorted([*np.arange(self.lo,self.hi,.225),-1.625,self.hi])
                def tooth(z):
                    return .062*(1-4*abs(((z-self.lo)/.45)%1-.5))
                for l,r in zip(cuts,cuts[1:]):
                    gap = .002 if abs((l-self.lo)/1.8-round((l-self.lo)/1.8)) < 1e-6 else 0
                    l += gap
                    t = np.array([tooth(l),tooth(r)])
                    strip('Steel',-e,t-.012,l,r,-.036,.002)
                    strip('Steel',t+.012,e,l,r,-.036,.002)
            for s in [-1,1]:
                for z in np.arange(self.lo+.10,self.hi-.04,.20):
                    pin('Anchors',s*(e+.065),z,-d-.025,-.035,.008)
                    strip('Anchors',*sorted([s*(e-.005),s*(e+.073)]),z-.008,z+.008,-.085,-.069)
                    pin('Bolts',s*(e-.013 if old else e-.022),z,-.008,.005,.009 if old else .014)
            walks = [(13.37,14.57),(22.17,23.37)] if old else [(2.775,5.775)]
            for l,r in walks:
                # Old bridge: the sidewalk continues past the abutment joints (wingwall length), so full width.
                a, b = -h, h
                top = .20 if old else 0
                strip('Cover',a,b,l,r,top-(.04 if old else .05),top)
                for z in np.arange(l+.055,r-.03,.09):
                    strip('Ribs',a+.045,b-.045,z-.006,z+.006,top,top+.004)
                for z in np.arange(l+.09,r-.04,.30):
                    for dx in [a+.024,b-.024]:
                        pin('Bolts',dx,z,top-.01,top+.005,.012)
            for part,meshes in parts.items():
                mat = dict(Concrete='ejConcrete',Seal='ejSeal',Bolts='ejBright',Ribs='ejBright').get(part,'ejSteel')
                add(f"EJ_{'OLD' if old else 'NEW'}_{site}_{part}",tm.util.concatenate(meshes),mat,
                    'ExpansionJoint',location=site,component=part,installation_mm=round(2000*h),
                    system='Strip seal (estimated)' if old else 'NL-110FL (TC-27)',
                    basis='Illustrative only, estimated' if old else 'TC-27 for information, schematic details')
