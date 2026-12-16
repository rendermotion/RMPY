from RMPY.rig import rigBase
import pymel.core as pm



class RigSquashBendTwistModel(rigBase.BaseModel):
    def __init__(self):
        super(RigSquashBendTwistModel, self).__init__()
        self.geometry = []
        self.bend = None
        self.twist = None
        self.squash = None
        self.distance_between = None


class RigSquashBendTwist(rigBase.RigBase):
    def __init__(self, *args, **kwargs):
        kwargs['model'] = kwargs.pop('model', RigSquashBendTwistModel())
        super(RigSquashBendTwist, self).__init__(*args, **kwargs)

    def create_point_base(self, *args, **kwargs):
        super(RigSquashBendTwist, self).create_point_base(*args, **kwargs)
        self._model.geometry = kwargs.pop('geometry', [])
        distance_scale = self.transform.point_distance(*args)
        self._model.bend = self.create.nonLinearCreator.NonLinear(name_convention=self.name_convention)
        self.bend.geo_base(self.geometry, type='bend')
        self._model.twist = self.create.nonLinearCreator.NonLinear(name_convention=self.name_convention)
        self.twist.geo_base(self.geometry, type='twist')
        self._model.squash = self.create.nonLinearCreator.NonLinear(name_convention=self.name_convention)
        self.squash.geo_base(self.geometry, type='squash')
        self.twist.node.lowBound.set(0)
        self.squash.node.lowBound.set(0)
        self.squash.node.highBound.set(1.1)
        self.root = pm.group(empty=True)
        self.name_convention.rename_name_in_format(self.root, name='root')
        pm.matchTransform(self.twist.handle, args[0], position=True, rotation=True, scale=False)
        pm.matchTransform(self.bend.handle, args[0], position=True, rotation=True, scale=False)
        pm.matchTransform(self.squash.handle, args[0], position=True, rotation=True, scale=False)
        for each in self.twist.handle, self.bend.handle, self.squash.handle:
            each.scale.set(distance_scale, distance_scale, distance_scale)

        reset_controls, control = self.create.controls.point_base(args[1], type='circular', size=distance_scale / 3)
        self.create.connect.times_factor(control.rotateX,  self.twist.node.endAngle, -1)
        self.create.connect.with_limits(control.translateX, self.squash.node.factor, [[-distance_scale/2, -1],[0,0],[distance_scale, .7]])
        self._model.distance_between = pm.createNode('distanceBetween')
        control.translateY >> self.distance_between.point2Y
        control.translateZ >> self.distance_between.point2Z

        self.create.connect.times_factor(self.distance_between.distance, self.bend.node.curvature, distance_scale/45)
        pm.aimConstraint(reset_controls, self.bend.handle,aimVector=[0,1,0], upVector=[1,0,0],
                         worldUpType='object', worldUpObject=control )
        pm.parent([self.squash.handle, self.bend.handle, self.twist.handle], self.root)
        self.create.constraint.matrix_node_base(self.root,reset_controls, mo=True)
        self.root.setParent(self.rig_system.kinematics)
        self.reset_controls.append(reset_controls)
        self.controls.append(control)
        pm.parent(reset_controls, self.rig_system.controls)

if __name__ == '__main__':
    my_rig = RigSquashBendTwist()
    my_rig.create_point_base('C_squash00_reference_pnt', 'C_squash01_reference_pnt', geometry='pCube1')
    print(my_rig.geometry)