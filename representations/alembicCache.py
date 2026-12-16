import os
import pymel.core as pm
from RMPY.core import dataManager


class AlembicCache(object):
    def __init__(self):
        self.extra_path = 'alembicCache'
        self.file_name = 'alembicCache'

    @staticmethod
    def _load_plugins():
        pm.loadPlugin('AbcExport', quiet=True)
        pm.loadPlugin('AbcImport', quiet=True)

    def _cache_folder(self, extra_folder=''):
        data_manager = dataManager.DataManager()
        folder = f'{data_manager.file_path}/{self.extra_path}/{extra_folder}'
        os.makedirs(folder, exist_ok=True)
        return folder

    def save(self, *geometry_nodes, extra_folder='', start=None, end=None):
        self._load_plugins()
        if start is None:
            start = pm.playbackOptions(q=True, min=True)
        if end is None:
            end = pm.playbackOptions(q=True, max=True)

        file_path = f'{self._cache_folder(extra_folder)}/{self.file_name}.abc'
        roots = ' '.join(f'-root {pm.PyNode(each).fullPath()}' for each in geometry_nodes)
        job = (f'-frameRange {start} {end} -uvWrite -worldSpace -writeFaceSets -writeVisibility '
               f'-dataFormat ogawa {roots} -file "{file_path}"')
        print(file_path)
        pm.AbcExport(j=job)
        return file_path

    def load(self, *geometry_nodes, extra_folder='', file_name='alembicCache'):
        self._load_plugins()
        file_path = f'{self._cache_folder(extra_folder)}/{file_name}.abc'
        connect_nodes = ' '.join(pm.PyNode(each).fullPath() for each in geometry_nodes)
        pm.AbcImport(file_path, connect=connect_nodes)
        return file_path


if __name__ == '__main__':
    geometry_list = pm.ls('geo')[0].getChildren()
    # AlembicCache().save(*geometry_list)
    # AlembicCache().save(*geometry_list, start=10, end=50)
    AlembicCache().load(*geometry_list)
