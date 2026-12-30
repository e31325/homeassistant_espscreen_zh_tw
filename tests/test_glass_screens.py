"""zh-hant fork: New screen → Find screens (screen_manager/app/glass_screens.py), without a network: Home Assistant and
the screens are stand-ins."""
import asyncio
import base64
import json
import os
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



class Updates(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        self.glass = glass_screens.GlassScreens(root / 'glass-screens.json')
        self.glass.kept = {'tessera-83e850': {'api_key': base64.b64encode(bytes(32)).decode(), 'friendly': 'x'}}
        self.updates = glass_screens.GlassUpdates(self.glass, root, source='http://test/glass')
        self.updates.latest = {'guition': {'build': '261230.1', 'notes': 'n', 'source': 'http://test/glass',
                                           'ota': {'file': 'a.ota.bin', 'sha256': 'x'}}}
        self.screens = [{'node': 'tessera-83e850', 'device_id': 'd1', 'id': 's1', 'name': '觸控螢幕', 'online': True,
                         'board': 'guition'},
                        {'node': 'kitchen', 'device_id': 'd2', 'id': 's2', 'name': 'k', 'online': True}]
        self.registry = [{'device_id': 'd1', 'original_name': 'Screen build', 'entity_id': 'text_sensor.b'}]

    def test_an_older_or_unknown_build_is_due_and_other_screens_are_left_out(self):
        for state, due in (('261229.3', True), ('261230.1', False), ('261231.1', False), ('unknown', True)):
            view = self.updates.view(self.screens, self.registry, {'text_sensor.b': {'state': state}})
            self.assertEqual([s['node'] for s in view['screens']], ['tessera-83e850'])
            self.assertEqual(view['screens'][0]['due'], due, state)
        self.assertEqual(glass_screens.build_tuple('261230.12'), (261230, 12))
        self.assertIsNone(glass_screens.build_tuple('0.83.0'))

    def test_sends_the_image_with_the_screens_key_and_follows_it_back(self):
        image = Path(self.folder.name) / 'a.ota.bin'
        image.write_bytes(b'x')
        ota = mock.Mock(return_value=(0, None))
        fake = mock.Mock(run_ota=ota)
        with mock.patch.object(self.updates, 'newest', mock.AsyncMock(return_value=self.updates.latest['guition'])), \
                mock.patch.object(self.updates, 'image', mock.AsyncMock(return_value=image)), \
                mock.patch.dict(sys.modules, {'esphome.espota2': fake, 'esphome': mock.Mock(espota2=fake)}):
            async def go():
                self.updates.start('tessera-83e850', self.screens[0], '192.168.1.9')
                await asyncio.sleep(0.05)
            asyncio.run(go())
        args, kwargs = ota.call_args
        self.assertEqual(args[0], '192.168.1.9')
        self.assertEqual(kwargs['noise_psk'], self.glass.kept['tessera-83e850']['api_key'])
        self.assertEqual(self.updates.jobs['tessera-83e850']['state'], 'restarting')
        view = self.updates.view(self.screens, self.registry, {'text_sensor.b': {'state': '261230.1'}})
        self.updates.follow(view)
        self.assertEqual(self.updates.jobs['tessera-83e850']['state'], 'done')

    def test_a_refused_upload_fails_and_says_so(self):
        fake = mock.Mock(run_ota=mock.Mock(return_value=(1, None)))
        with mock.patch.object(self.updates, 'newest', mock.AsyncMock(return_value=self.updates.latest['guition'])), \
                mock.patch.object(self.updates, 'image', mock.AsyncMock(return_value=Path('x'))), \
                mock.patch.dict(sys.modules, {'esphome.espota2': fake, 'esphome': mock.Mock(espota2=fake)}):
            async def go():
                self.updates.start('tessera-83e850', self.screens[0], None)
                await asyncio.sleep(0.05)
            asyncio.run(go())
        self.assertEqual(self.updates.jobs['tessera-83e850']['state'], 'failed')
        self.assertEqual(fake.run_ota.call_args.args[0], 'tessera-83e850.local')

    def test_refuses_a_screen_it_did_not_add(self):
        with self.assertRaises(ValueError):
            self.updates.start('kitchen', self.screens[1], None)

    def test_each_board_follows_its_own_build(self):
        # zh-hant fork, more than one board: a screen is offered its own board's build, and a board with no release none.
        self.glass.kept.update({'tessera-aaaaaa': {'api_key': base64.b64encode(bytes(32)).decode(), 'board': 'waveshare7'},
                                'tessera-bbbbbb': {'api_key': base64.b64encode(bytes(32)).decode()}})
        self.updates.latest['waveshare7'] = {'build': '261231.2', 'ota': {'file': 'b.ota.bin', 'sha256': 'y'},
                                             'source': 'http://test/glass'}
        screens = [self.screens[0], {'node': 'tessera-aaaaaa', 'device_id': 'd3', 'online': True, 'board': 'unknown'},
                   {'node': 'tessera-bbbbbb', 'device_id': 'd4', 'online': True, 'board': 'cyd'}]
        view = self.updates.view(screens, self.registry, {'text_sensor.b': {'state': '261230.1'}})
        rows = {row['node']: row for row in view['screens']}
        self.assertEqual((rows['tessera-83e850']['board'], rows['tessera-83e850']['due']), ('guition', False))
        # Offline, it says no board: the one it said when it was added counts.
        self.assertEqual((rows['tessera-aaaaaa']['board'], rows['tessera-aaaaaa']['due']), ('waveshare7', True))
        self.assertEqual(rows['tessera-aaaaaa']['latest']['build'], '261231.2')
        self.assertEqual((rows['tessera-bbbbbb']['due'], rows['tessera-bbbbbb']['latest']), (False, None))

    def test_reads_the_json_of_each_board_once(self):
        asked = []

        async def newest(board, again=False):
            asked.append(board)
        self.glass.kept['tessera-aaaaaa'] = {'api_key': base64.b64encode(bytes(32)).decode(), 'board': 'waveshare7'}
        screens = [self.screens[0], self.screens[1], {'node': 'tessera-aaaaaa', 'board': 'waveshare7'},
                   {'node': 'tessera-83e850', 'board': 'guition'}]
        with mock.patch.object(self.updates, 'newest', newest):
            asyncio.run(self.updates.look(screens))
        self.assertEqual(asked, ['guition', 'waveshare7'])
        self.assertIsNone(asyncio.run(self.updates.newest('../etc')), 'only a board key is asked for')



class KeyFromHomeAssistant(unittest.TestCase):
    """An app installed anew, or from GitHub after a local copy, has no glass-screens.json of its own: it takes the key
    Home Assistant's ESPHome integration keeps for the screen."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        (self.root / '.storage').mkdir()
        self.key = base64.b64encode(bytes(range(32))).decode()
        entries = [{'domain': 'esphome', 'data': {'device_name': 'tessera-83e850', 'host': '192.168.1.9', 'noise_psk': self.key}},
                   {'domain': 'esphome', 'data': {'host': 'tessera-aaaaaa.local', 'noise_psk': 'not a key'}},
                   {'domain': 'hue', 'data': {'device_name': 'tessera-bbbbbb', 'noise_psk': self.key}}, 'junk']
        (self.root / '.storage' / 'core.config_entries').write_text(json.dumps({'data': {'entries': entries}}))
        self.glass = glass_screens.GlassScreens(self.root / 'glass-screens.json', config=self.root)

    def test_takes_home_assistants_key_when_it_has_none_of_its_own(self):
        self.assertEqual(self.glass.key_of('tessera-83e850'), self.key)
        self.assertIsNone(self.glass.key_of('tessera-aaaaaa'), 'a key Home Assistant could not use is no key')
        self.assertIsNone(self.glass.key_of('tessera-bbbbbb'), 'only the ESPHome integration counts')
        self.assertIsNone(self.glass.key_of('tessera-cccccc'))

    def test_its_own_key_goes_first(self):
        own = base64.b64encode(bytes(32)).decode()
        self.glass.kept['tessera-83e850'] = {'api_key': own}
        self.assertEqual(self.glass.key_of('tessera-83e850'), own)

    def test_offers_the_update_to_a_screen_only_home_assistant_knows(self):
        updates = glass_screens.GlassUpdates(self.glass, self.root, source='http://test/glass')
        updates.latest = {'guition': {'build': '261229.2', 'ota': {'file': 'a.ota.bin', 'sha256': 'x'}, 'source': 'http://test/glass'}}
        screens = [{'node': 'tessera-83e850', 'device_id': 'd1', 'online': True, 'board': 'guition'},
                   {'node': 'tessera-cccccc', 'device_id': 'd2', 'online': True}]
        view = updates.view(screens, [], {})
        self.assertEqual([(s['node'], s['due']) for s in view['screens']], [('tessera-83e850', True)])
        with self.assertRaises(ValueError):
            updates.start('tessera-cccccc', screens[1], None)

    def test_no_folder_no_key(self):
        self.assertIsNone(glass_screens.ha_key('tessera-83e850', self.root / 'missing'))



class Download(unittest.TestCase):
    """The OTA image comes whole (it once came as its first few KB: StreamReader.read(n) is what has come so far) and
    only when it is the one the release names."""

    def fetch(self, body, sha):
        import hashlib
        from aiohttp import web

        async def go():
            async def serve(request):
                response = web.StreamResponse()
                await response.prepare(request)
                for start in range(0, len(body), 4096):   # in pieces, as a CDN sends it
                    await response.write(body[start:start + 4096])
                    await asyncio.sleep(0)
                await response.write_eof()
                return response
            app = web.Application()
            app.router.add_get('/glass/a.ota.bin', serve)
            runner = web.AppRunner(app)
            await runner.setup()
            site = web.TCPSite(runner, '127.0.0.1', 0)
            await site.start()
            port = site._server.sockets[0].getsockname()[1]
            try:
                folder = tempfile.mkdtemp()
                updates = glass_screens.GlassUpdates(glass_screens.GlassScreens(Path(folder) / 'g.json'), folder)
                latest = {'source': f'http://127.0.0.1:{port}/glass', 'ota': {'file': 'a.ota.bin', 'sha256': sha(body)}}
                return await updates.image(latest)
            finally:
                await runner.cleanup()
        return asyncio.run(go())

    def test_the_whole_file_comes(self):
        import hashlib
        body = os.urandom(1024 * 1024)
        path = self.fetch(body, lambda data: hashlib.sha256(data).hexdigest())
        self.assertEqual(path.read_bytes(), body)

    def test_another_file_is_refused(self):
        with self.assertRaises(ValueError):
            self.fetch(os.urandom(64 * 1024), lambda data: '0' * 64)



class BuildInDiscovery(unittest.TestCase):
    def test_a_screen_says_its_build_beside_its_firmware(self):
        from core.discovery import discover_screens
        from core.screens import SCREEN_ENTITY_NAMES
        self.assertIn('Screen build', SCREEN_ENTITY_NAMES, 'the screens cache reads it, so a new build shows at once')
        registry = [{'entity_id': 'text.hall_tile_settings', 'platform': 'esphome', 'original_name': 'Tile settings', 'device_id': 'd1'},
                    {'entity_id': 'text_sensor.hall_screen_build', 'platform': 'esphome', 'original_name': 'Screen build', 'device_id': 'd1'}]
        for state, build in (('261229.2', '261229.2'), ('unavailable', None), ('0.83.0', None)):
            screen, = discover_screens(registry, {'text_sensor.hall_screen_build': {'state': state}}, [{'id': 'd1', 'name': 'Hall'}], [])
            self.assertEqual(screen['build'], build, state)


if __name__ == '__main__':
    unittest.main()
