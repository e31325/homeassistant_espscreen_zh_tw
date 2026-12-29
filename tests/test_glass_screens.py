"""zh-hant fork: New screen → Find screens (screen_manager/app/glass_screens.py), without a network: Home Assistant and
the screens are stand-ins."""
import asyncio
import base64
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'screen_manager' / 'app'))
import glass_screens  # noqa: E402


def flow(node, friendly, flow_id, source='zeroconf'):
    return {'flow_id': flow_id, 'handler': 'esphome', 'step_id': 'discovery_confirm',
            'context': {'source': source, 'title_placeholders': {'name': f'{friendly} ({node})'}}}


class FakeHa:
    def __init__(self, flows):
        self._flows, self.posted = flows, []

    async def flows(self):
        return self._flows

    async def flow(self, method, path, data=None):
        self.posted.append((method, path, data))
        if data == {}:  # discovery_confirm: the screen now wants its key
            return {'type': 'form', 'flow_id': path.split('/')[-1], 'step_id': 'encryption_key'}
        return {'type': 'create_entry', 'result': {'entry_id': 'entry1'}}


class FindScreens(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.store = glass_screens.GlassScreens(Path(self.folder.name) / 'glass-screens.json')

    def test_lists_only_screens_set_up_on_the_glass_with_their_board(self):
        ha = FakeHa([flow('tessera-83e850', '觸控螢幕 83E850', 'f1'), flow('kitchen-plug', 'Plug', 'f2'),
                     flow('tessera-000001', 'x', 'f3', source='ignore')])
        probe = mock.AsyncMock(return_value={'board': 'guition', 'mac': 'cc', 'name': '觸控螢幕 83E850', 'provisionable': True})
        with mock.patch.object(glass_screens, 'probe', probe):
            found = asyncio.run(self.store.found(ha))
        self.assertEqual([s['node'] for s in found], ['tessera-83e850'])
        self.assertEqual(found[0]['name'], '觸控螢幕 83E850')
        self.assertIn('ESP32-S3-4848S040', found[0]['model'])

    def test_asks_each_screen_once(self):
        ha = FakeHa([flow('tessera-83e850', '觸控螢幕 83E850', 'f1')])
        probe = mock.AsyncMock(return_value={'board': 'guition', 'mac': 'cc', 'name': 'x', 'provisionable': True})
        with mock.patch.object(glass_screens, 'probe', probe):
            for _ in range(3):
                found = asyncio.run(self.store.found(ha))
        self.assertEqual(probe.await_count, 1)
        self.assertIn('ESP32-S3-4848S040', found[0]['model'])

    def test_add_gives_a_key_answers_the_flow_and_keeps_the_key(self):
        ha = FakeHa([flow('tessera-83e850', '觸控螢幕 83E850', 'f1')])
        probe = mock.AsyncMock(return_value={'board': 'guition', 'mac': 'cc', 'name': '觸控螢幕 83E850', 'provisionable': True})
        give = mock.AsyncMock(return_value=True)
        allow = mock.AsyncMock(return_value=True)
        with mock.patch.object(glass_screens, 'probe', probe), mock.patch.object(glass_screens, 'give_key', give), \
                mock.patch.object(glass_screens.ha_pairing, 'allow_actions', allow):
            answer = asyncio.run(self.store.add(ha, 'tessera-83e850'))
        self.assertTrue(answer['added'])
        key = give.call_args.args[1]
        self.assertEqual(len(base64.b64decode(key)), 32)
        self.assertIn(('post', 'flow/f1', {'noise_psk': key}), ha.posted)
        allow.assert_awaited_once()
        again = glass_screens.GlassScreens(self.store.path)
        self.assertEqual(again.ours()['tessera-83e850']['api_key'], key)
        self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)

    def test_refuses_another_device(self):
        with self.assertRaises(ValueError):
            asyncio.run(self.store.add(FakeHa([]), 'kitchen-plug'))


class GiveKey(unittest.TestCase):
    def test_sends_the_key_as_base64_text(self):
        key = base64.b64encode(bytes(range(32))).decode()
        client = mock.Mock()
        client.noise_encryption_set_key = mock.AsyncMock(return_value=True)
        client.disconnect = mock.AsyncMock()
        with mock.patch.object(glass_screens, '_connect', mock.AsyncMock(return_value=client)):
            self.assertTrue(asyncio.run(glass_screens.give_key('tessera-83e850', key)))
        client.noise_encryption_set_key.assert_awaited_once_with(key.encode())


if __name__ == '__main__':
    unittest.main()
