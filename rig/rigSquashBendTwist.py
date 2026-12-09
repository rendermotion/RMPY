from RMPY.rig import rigBase
import pymel.core as pm

class RigSquashBendTwistModel(rigBase.BaseModel):
    def __init__(self):
        super(RigSquashBendTwistModel, self).__init__()
        self.geometry = []
        self.bend = None
        self.twist = None
        self.squash = None


class RigSquashBendTwist(rigBase.RigBase):
    def __init__(self, *args, **kwargs):
        kwargs['model'] = kwargs.pop('model', RigSquashBendTwistModel())
        super(RigSquashBendTwist, self).__init__(*args, **kwargs)
    def create_point_base(self, *args, **kwargs):
        super(RigSquashBendTwist, self).create_point_base(*args, **kwargs)
        self._model.geometry = kwargs.pop('geometry', [])
        self._model.bend = self.create.non_linear.geo_base(self.geometry, type='bend')
        self._model.twist = self.create.non_linear.geo_base(self.geometry, type='twist')
        self._model.squash = self.create.non_linear.geo_base(self.geometry, type='squash')
        pm.matchTransform(self.bend.handle, args[0])
        pm.matchTransform(self.twist.handle, args[0])
        pm.matchTransform(self.squash.handle, args[0])







if __name__ == '__main__':
    my_rig = RigSquashBendTwist()

    print(my_rig.geometry)