"""Run against a Class Widgets 2 checkout. No real draw or user data is used."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

from build import ROOT, build

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
sys.path.insert(0, os.environ.get('CW2_ROOT', str(ROOT.parent / 'Class-Widgets-2')))
from PySide6.QtCore import QObject, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine
from src.core.plugin.api import PluginAPI
from src.core.plugin.archive import PluginArchiveInstaller
from src.core.plugin.components import WidgetsAPI
from src.core.plugin.loader import PluginLoader, check_api_version

app = QGuiApplication([])
engine = QQmlEngine()
requests = []
reply = {'result': {'quickDraw': {'enabled': False, 'message': '课程限制'}}}


class TestPipe(io.BytesIO):
    def write(self, data):
        request = json.loads(data)
        requests.append(request['method'])
        result = dict(version=2, type='rpc', id=request['id'], ok='error' not in reply, **reply)
        super().write((json.dumps(result) + '\n').encode())
        self.seek(0)
        return len(data)


def wait_for(condition):
    deadline = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < deadline, (requests, plugin.label, plugin.detail)
        app.processEvents()
        time.sleep(.005)


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder)
    installer = PluginArchiveInstaller(path)
    package = build(ROOT.parent / 'SecRandom-Integration-SDK')
    info = installer.inspect(package)
    assert check_api_version(info.api_version)
    installer.install(package, expected_plugin_id='sectl.secrandom')
    model = Mock()
    api = PluginAPI.__new__(PluginAPI)
    api._app = SimpleNamespace(widgets_model=model)
    api.widgets = WidgetsAPI(api)
    api.ui = Mock()
    loader = PluginLoader(api, path)
    meta = next(m for m in loader.scan_plugins(path) if m['id'] == info.plugin_id)
    assert meta['_compatible']
    with loader.plugin_import_context(meta['_path']):
        from secrandom_integration import AutomationClient
    with patch.object(AutomationClient, '_connect', TestPipe):
        plugin = loader.load_plugin(meta)
        assert plugin, loader.failures
        widget, name, qml, backend, *_ = model.add_widget.call_args.args
        assert backend == plugin and widget == 'sectl.secrandom.quick'
        component = QQmlComponent(engine, QUrl.fromLocalFile(str(qml)))
        assert component.isReady(), component.errors()
        root = component.create()
        root.setProperty('backend', plugin)
        button = root.findChild(QObject, 'quickDrawButton')
        wait_for(lambda: plugin.detail == '课程限制')
        assert not button.property('enabled')
        plugin.draw()
        assert requests == ['system.integration.status']
        reply = {'result': {}}  # old SecRandom, no quickDraw field
        plugin._probe()
        wait_for(lambda: button.property('enabled'))
        root.setProperty('editMode', True)
        assert not button.property('enabled')
        root.setProperty('editMode', False)
        reply = {'result': {'count': 1}}
        button.clicked.emit()
        plugin.draw()
        wait_for(lambda: plugin.available)
        assert requests.count('draw.quick.trigger') == 1, requests
        reply = {'error': {'code': 'feature_disabled', 'message': '集控锁定'}}
        plugin.draw()
        wait_for(lambda: plugin.detail == '集控锁定')
        assert not button.property('enabled')
        reply = {'result': {'quickDraw': {'enabled': True}}}
        plugin._probe()
        wait_for(lambda: plugin.available)
        # A late probe must neither swallow a click nor overwrite a draw reply.
        entered, release, returned = Event(), Event(), Event()
        def slow_probe(draw):
            if draw:
                return False, '已禁用', '新限制'
            entered.set()
            release.wait(10)
            returned.set()
            return True, '闪抽', '旧状态'

        with patch.object(plugin, '_call', slow_probe):
            plugin._probe()
            wait_for(entered.is_set)
            button.clicked.emit()
            wait_for(lambda: plugin.detail == '新限制')
            release.set()
            wait_for(returned.is_set)
            app.processEvents()
            assert not button.property('enabled')
        plugin._probe()
        wait_for(lambda: plugin.available)
        entered.clear()
        release.clear()
        def slow_draw(draw):
            assert draw
            entered.set()
            release.wait(10)
            return True, '闪抽', '已恢复'

        with patch.object(plugin, '_call', side_effect=slow_draw) as delayed:
            plugin.draw()
            wait_for(entered.is_set)
            plugin._watchdog.start(10)
            wait_for(lambda: plugin.label == '未确认')
            plugin.draw()
            assert not button.property('enabled') and delayed.call_count == 1
            release.set()
            wait_for(lambda: plugin.detail == '已恢复')
        plugin.on_unload()
        assert not button.property('enabled') and not plugin._timer.isActive() and not plugin._watchdog.isActive()
        root.setProperty('backend', None)
        print('PASS archive, install, PluginLoader, QML, restriction, edit mode, duplicate click, rejection, recovery, stale probe, delayed response, unload')
