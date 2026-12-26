from threading import Thread

from PySide6.QtCore import Property, QTimer, Qt, Signal, Slot
from ClassWidgets.SDK import CW2Plugin
from secrandom_integration import AutomationClient, AutomationException, DrawChannel


class Plugin(CW2Plugin):
    changed = Signal()
    finished = Signal(int, bool, str, str)

    def __init__(self, api):
        super().__init__(api)
        self._active = False
        self._pending = False
        self._drawing = False
        self._generation = 0
        self._state = (False, '连接中', '正在检查 SecRandom')
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self._probe)
        self._watchdog = QTimer(self, singleShot=True)
        self._watchdog.timeout.connect(self._slow_request)
        self.finished.connect(self._complete, Qt.ConnectionType.QueuedConnection)

    def on_load(self):
        super().on_load()
        self.api.widgets.register('sectl.secrandom.quick', 'SecRandom 闪抽', 'QuickDraw.qml', self)
        self._active = True
        self._probe()

    def on_unload(self):
        self._active = False
        self._generation += 1
        self._timer.stop()
        self._watchdog.stop()
        self._pending = False
        self._show(False, '已停用', '插件已停用')
        super().on_unload()

    @Property(bool, notify=changed)
    def available(self):
        return self._state[0]

    @Property(str, notify=changed)
    def label(self):
        return self._state[1]

    @Property(str, notify=changed)
    def detail(self):
        return self._state[2]

    def _show(self, available, label, detail):
        self._state = (available, label, detail)
        self.changed.emit()

    @Slot()
    def draw(self):
        # An enabled button can be clicked during a background status check.
        # The draw supersedes the probe. Its reply alone can enable the button again.
        if self._active and self.available:
            self._timer.stop()
            self._show(False, '抽取中', '正在等待 SecRandom')
            self._request(True)

    def _probe(self):
        if self._active and not self._pending:
            self._request(False)

    def _slow_request(self):
        # A blocking Windows pipe read can outlast the SDK deadline. Do not start
        # another request until the original worker returns or the pipe closes.
        if self._active and self._pending:
            if self._drawing:
                self._show(False, '未确认', 'SecRandom 尚未响应。请检查抽取记录，未自动重试。')
            else:
                self._show(False, '未响应', '正在等待 SecRandom 返回状态。')

    def _request(self, draw):
        self._pending = True
        self._drawing = draw
        self._watchdog.start(60000 if draw else 2000)
        self._generation += 1
        generation = self._generation

        def run():
            try:
                state = self._call(draw)
            except AutomationException as error:
                blocked = error.error.code in {'feature_disabled', 'ipc_disabled', 'oobe_required'}
                state = (False, '已禁用', error.error.message) if blocked else (
                    draw, '抽取失败' if draw else '不可用', error.error.message
                )
            except Exception:
                state = (False, '未确认', '请先检查 SecRandom 的抽取记录，未自动重试。') if draw else (
                    False, '未连接', '请启动 SecRandom 并启用自动化 IPC。'
                )
            try:
                self.finished.emit(generation, *state)
            except RuntimeError:
                # The host can delete the QObject while a pipe operation is pending.
                pass

        Thread(target=run, name='SecRandom IPC', daemon=True).start()

    @staticmethod
    def _call(draw):
        client = AutomationClient(timeout=60 if draw else 2)
        if draw:
            client.draw(DrawChannel.QUICK)
        else:
            status = client.call('system.integration.status')['result']
            quick = status.get('quickDraw') or {}
            if quick.get('enabled') is False:
                return False, '已禁用', quick.get('message') or '当前已禁用闪抽。'
        return True, '闪抽', '使用 SecRandom 当前名单闪抽'

    @Slot(int, bool, str, str)
    def _complete(self, generation, available, label, detail):
        if not self._active or generation != self._generation:
            return
        self._watchdog.stop()
        self._pending = False
        self._show(available, label, detail)
        self._timer.start(15000 if label == '闪抽' else 3000)
