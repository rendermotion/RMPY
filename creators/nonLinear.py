import maya.cmds as cmds
import maya.api.OpenMaya as om
import pymel.core as pm
from RMPY.creators import deformerBase
from maya.internal.nodes import nonlinear


class NonLinear(deformerBase.WeightGeometryFilterBase):
    """
    Creator of lattice (ffd) deformers, with save / load support.

    On top of the data of WeightGeometryFilterBase (node, attributes, geometry) the dictionary contains:
        lattice, lattice_base: the node names, used to rename the nodes when the lattice is rebuilt.
        divisions: [s, t, u] divisions of the lattice shape.
        base_matrix: world matrix of the base lattice.
        relative_matrix: matrix of the lattice relative to the base lattice
                         (lattice_world_matrix * base_world_matrix.inverse()).
        lattice_parent, base_parent: parents of the lattice and the base, if any.
        point_deltas: {'s_t_u': [x, y, z]} the object space difference between each lattice point
                      and its default (undeformed) position. Only points that were moved are saved.
    """

    extra_path = '/nonLinear/{}'
    deformer_attributes = ['envelope', 'outsideDeformer', 'outsideFalloffDist', 'local',
                           'localInfluenceS', 'localInfluenceT', 'localInfluenceU',
                           'usePartialResolution', 'partialResolution', 'freezeGeometry']
    delta_tolerance = 1e-6

    def __init__(self, *args, **kwargs):
        super(NonLinear, self).__init__(*args, **kwargs)
        self.node_type = 'bend'
        self.handle = None
        self.transform = None
        self.geometry = []

    def geo_base(self, *geometry, **kwargs):
        super(NonLinear, self).geo_base(*geometry, **kwargs)
        node_type = kwargs.pop('type', 'bend')
        self.geometry = geometry
        pm.select(self.geometry)
        self.node, self.handle = pm.nonLinear(type=node_type)
        print(f'{self.handle=}, {self.node=}')
        self.name_convention.rename_name_in_format(self.node, self.handle)

    def get_weights_dictionary(self):
        data = super(NonLinear, self).get_weights_dictionary()
        saved_attributes = {}
        for each_attribute in self.node.listAttr(keyable=True):
            saved_attributes[each_attribute.longName()] = each_attribute.get()
        pp(saved_attributes)
        pp(data)
        data['attributes'].update(saved_attributes)
        return data

    def get_divisions(self):
        shape = self.lattice_shape
        return [cmds.getAttr('{}.{}Divisions'.format(shape, axis)) for axis in 'stu']

    def get_point_deltas(self):
        """Returns {'s_t_u': [x, y, z]} with the object space offset of each moved lattice point
        from its default position."""
        shape = self.lattice_shape
        deltas = {}
        for (s, t, u), default in self._default_points(self.get_divisions()):
            position = cmds.xform('{}.pt[{}][{}][{}]'.format(shape, s, t, u),
                                  query=True, objectSpace=True, translation=True)
            delta = [position[i] - default[i] for i in range(3)]
            if any(abs(each) > self.delta_tolerance for each in delta):
                deltas['{}_{}_{}'.format(s, t, u)] = delta
        return deltas

    # ------------------------------------------------------------------ #
    # writing
    # ------------------------------------------------------------------ #
    def apply_data(self, data):
        """Restores divisions, ffd attributes, transforms, point deltas and weights."""
        self.set_divisions(data['divisions'])
        self.set_attributes(data.get('attributes', {}))
        self.set_matrices(data)
        self.set_point_deltas(data.get('point_deltas', {}), data['divisions'])
        self.set_weights(data.get('geometry', {}))

    def rebuild(self, data):
        self.geo_base(*self.saved_geometry(data), divisions=data['divisions'])
        for node_attr, key in [('_lattice', 'lattice'), ('_lattice_base', 'lattice_base')]:
            if data.get(key) and not cmds.objExists(data[key]):
                getattr(self, node_attr).rename(data[key])
        for node, parent in [(self._lattice, data.get('lattice_parent')),
                             (self._lattice_base, data.get('base_parent'))]:
            if parent and cmds.objExists(parent):
                pm.parent(node, parent)

    def set_divisions(self, divisions):
        if self.get_divisions() == list(divisions):
            return
        shape = self.lattice_shape
        for axis, value in zip('stu', divisions):
            cmds.setAttr('{}.{}Divisions'.format(shape, axis), value)

    def set_matrices(self, data):
        base_matrix = om.MMatrix(data['base_matrix'])
        lattice_matrix = om.MMatrix(data['relative_matrix']) * base_matrix
        cmds.xform(str(self._lattice_base), worldSpace=True, matrix=list(base_matrix))
        cmds.xform(str(self._lattice), worldSpace=True, matrix=list(lattice_matrix))

    def set_point_deltas(self, point_deltas, divisions):
        """Sets every lattice point to its default position plus the saved delta,
        points without a delta are reset to their default position."""
        shape = self.lattice_shape
        for (s, t, u), default in self._default_points(divisions):
            delta = point_deltas.get('{}_{}_{}'.format(s, t, u), [0.0, 0.0, 0.0])
            cmds.xform('{}.pt[{}][{}][{}]'.format(shape, s, t, u), objectSpace=True,
                       translation=[default[i] + delta[i] for i in range(3)])

    @staticmethod
    def _parent(node):
        parent = cmds.listRelatives(str(node), parent=True)
        return parent[0] if parent else None

    @classmethod
    def by_name(cls, node_name):
        """Returns an instance of the class that uses the deformer with the provided name.
        If the node doesn't exist, the instance is returned with only the name set, so load can rebuild it.
        """
        new_class_object = cls()
        if pm.objExists(str(node_name)):
            node_type = cmds.objectType(str(node_name))
            node_type_shape = cmds.listRelatives(str(node_name), shapes=True)
            if node_type_shape and (cmds.objectType(node_type_shape) in ['deformSquash', 'deformBend' ,'deformTwist',
                                                        'deformSine', 'deformWave', 'deformFlare']):
                node_of_interest = cmds.listConnections(f'{node_type_shape[0]}.deformerData')
                if cmds.objectType(node_of_interest) == 'nonLinear':
                    new_class_object.node = pm.ls(node_of_interest[0])[0]
                    return new_class_object
            print("error couldn't create {}, node type is :{}".format(cls.__name__, node_type))
            return None
        new_class_object.node = node_name
        print("WARNING: {} object created, node doesn't exists".format(cls.__name__))
        return new_class_object

if __name__ == '__main__':
    new_deformer = NonLinear()
    new_deformer.geo_base('pCube1', name='squash', type = 'squash')
    # new_deformer = NonLinear().by_name('C_squash01_rig_UDF')
    from pprint import pprint as pp

    print(f'{new_deformer.handle=}, {new_deformer.node=}, {new_deformer.transform=}')
    # pp(new_deformer.get_weights_dictionary())



