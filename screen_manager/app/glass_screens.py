"""zh-hant fork: screens set up on the glass (one fixed firmware for every screen, without a passport).

Such a screen chose its Wi-Fi on its own glass, calls itself tessera-<last six of its MAC> and starts its native API
without a key (ESPHome's provisioning, `api_provisioning: zero-psk`). Home Assistant finds it on the network as it finds
any ESPHome device. New screen → Find screens lists the ones it found and asks each what board it is (its "Screen
board" sensor), and Add gives the screen a key of its own over the zero-key connection, then answers Home Assistant's
flow with that key, so the screen is in Home Assistant with its actions allowed and the editor has it like any other.

The keys are kept in glass-screens.json beside the app's other files, so the pairing loop (ha_pairing) answers Home
Assistant again when it asks for the key later (a new discovery, a reauth), as it does for the screens New screen built.
"""
import asyncio
import base64
import contextlib
import hashlib
import json
import logging
import os
import re
import time
from pathlib import Path

import ha_pairing
from i18n import t
from atomic import write_text
from core.screens import SHAPES

LOG = logging.getLogger('screen_manager')

NODE = re.compile(r'tessera-[0-9a-f]{6}')
API_PORT = 6053
PROBE_SECONDS = 8
BOARD_SENSOR = 'Screen board'
# A screen that did not answer is asked again after this long. One that did is not asked again: every connection counts
# on its glass as Home Assistant (api_is_connected), so asking at every look made it blink between the two waits.
ASK_AGAIN = 60


def board_label(board):
    """What a person calls a board: "Guition ESP32-S3-4848S040, 4 inch" from the catalogue (boards.json)."""
    catalog = (SHAPES.get(board) or {}).get('catalog') or {}
    if not catalog:
        return board or ''
    words = ' '.join(part for part in (catalog.get('name'), catalog.get('model')) if part)
    return f"{words} ({catalog['inch']:g}\")" if catalog.get('inch') else words


async def _connect(host, key):
    from aioesphomeapi import APIClient
    client = APIClient(host, API_PORT, None, noise_psk=key, client_info='Tessera Screen Manager')
    await asyncio.wait_for(client.connect(login=True), PROBE_SECONDS)
    return client


async def _board_of(client):
    """The screen's "Screen board" sensor: the key of its board file (BOARD_ID)."""
    from aioesphomeapi import TextSensorInfo
    entities, _services = await client.list_entities_services()
    sensor = next((e for e in entities if isinstance(e, TextSensorInfo) and e.name == BOARD_SENSOR), None)
    if sensor is None:
        return ''
    got = asyncio.get_running_loop().create_future()

    def on_state(state):
        if getattr(state, 'key', None) == sensor.key and getattr(state, 'state', None) and not got.done():
            got.set_result(state.state)

    client.subscribe_states(on_state)
    with contextlib.suppress(asyncio.TimeoutError):
        return await asyncio.wait_for(got, PROBE_SECONDS)
    return ''


async def probe(node, key=None):
    """What a screen says about itself over the zero key (or the key it already has): {'board', 'mac', 'name',
    'provisionable'}, or None when it does not answer."""
    from aioesphomeapi import ZERO_NOISE_PSK
    client = None
    try:
        client = await _connect(f'{node}.local', key or ZERO_NOISE_PSK)
        info = await client.device_info()
        board = await _board_of(client)
        return {'board': board, 'mac': info.mac_address, 'name': info.friendly_name or info.name,
                'provisionable': bool(getattr(info, 'api_encryption_provisionable', not key))}
    except Exception as error:  # noqa: BLE001 - the screen may be starting, or out of reach of the app
        LOG.info('%s did not answer (%s)', node, type(error).__name__)
        return None
    finally:
        if client is not None:
            with contextlib.suppress(Exception):
                await client.disconnect()


async def give_key(node, key):
    """Give the screen its key of its own, over the zero-key connection (it keeps it in its flash from then on)."""
    from aioesphomeapi import ZERO_NOISE_PSK
    client = await _connect(f'{node}.local', ZERO_NOISE_PSK)
    try:
        # The key as its base64 text: the screen decodes it itself (api_connection.cpp), as Home Assistant sends it.
        return await client.noise_encryption_set_key(key.encode())
    finally:
        with contextlib.suppress(Exception):
            await client.disconnect()


def ha_key(node, config=None):
    """The key Home Assistant's ESPHome integration keeps for a screen (its config entry), or None. It is the key the
    screen takes, so an app installed anew, or from another repository (a store of its own), still reaches a screen
    another copy of it added. Read from Home Assistant's own folder (config.yaml maps it); never written."""
    folder = Path(config or os.environ.get('HA_CONFIG', '/homeassistant'))
    try:
        entries = json.loads((folder / '.storage' / 'core.config_entries').read_text(encoding='utf-8'))['data']['entries']
    except (OSError, ValueError, KeyError, TypeError):
        return None
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict) or not isinstance(entry.get('data'), dict):
            continue
        data = entry['data']
        if entry.get('domain') == 'esphome' and (data.get('device_name') == node or str(data.get('host', '')).split('.')[0] == node):
            key = data.get('noise_psk')
            return key if ha_pairing.usable_key(key) else None
    return None


class GlassScreens:
    def __init__(self, path, config=None):
        self.path = Path(path)
        self.config = config  # Home Assistant's folder; HA_CONFIG or /homeassistant when None
        self.kept = self._read()
        self.asked = {}  # node -> (monotonic time, what it said or None)

    def _read(self):
        with contextlib.suppress(OSError, ValueError):
            data = json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(data, dict):
                return {node: meta for node, meta in data.items() if NODE.fullmatch(node) and isinstance(meta, dict)}
        return {}

    def _write(self):
        write_text(self.path, json.dumps(self.kept, ensure_ascii=False, indent=2))  # 0600: it holds the keys

    def key_of(self, node):
        """The key a screen set up on the glass takes: the one this app gave it, else the one Home Assistant has for it
        (ha_key). None for a screen neither knows."""
        key = (self.kept.get(node) or {}).get('api_key')
        return key if ha_pairing.usable_key(key) else ha_key(node, self.config)

    def ours(self):
        """The screens added this way, as ha_pairing's `ours`."""
        return {node: {'api_key': meta['api_key'], 'friendly': meta.get('friendly') or node, 'installed': False}
                for node, meta in self.kept.items() if ha_pairing.usable_key(meta.get('api_key'))}

    async def found(self, ha):
        """The screens of this kind Home Assistant found and has not added, each with its board where it answers."""
        flows = [(flow, ha_pairing.discovered_node(flow)) for flow in await ha.flows()]
        nodes = {}
        for flow, node in flows:
            if node and NODE.fullmatch(node) and node not in nodes:
                name = ((flow.get('context') or {}).get('title_placeholders') or {}).get('name') or node
                nodes[node] = {'node': node, 'name': re.sub(r'\s*\([^)]*\)$', '', name), 'flow_id': flow.get('flow_id')}
        now = time.monotonic()
        self.asked = {node: seen for node, seen in self.asked.items() if node in nodes}
        due = [node for node in nodes if node not in self.asked
               or (self.asked[node][1] is None and now - self.asked[node][0] >= ASK_AGAIN)]
        fresh = await asyncio.gather(*(probe(node, self.key_of(node)) for node in due))
        for node, answer in zip(due, fresh):
            self.asked[node] = (now, answer)
        answers = [self.asked[node][1] for node in nodes]
        out = []
        for screen, answer in zip(nodes.values(), answers):
            board = (answer or {}).get('board') or ''
            out.append({**screen, 'board': board, 'model': board_label(board), 'reachable': answer is not None})
        return out

    async def add(self, ha, node):
        """Give the screen a key, and add it to Home Assistant with it. Returns {'added', 'node', 'name'}."""
        if not NODE.fullmatch(node or ''):
            raise ValueError(t('addon.glass.not_glass'))
        flow = next((f for f in await ha.flows() if ha_pairing.discovered_node(f) == node), None)
        key = self.key_of(node)
        if not key:
            key = base64.b64encode(os.urandom(32)).decode()
        answer = await probe(node)
        if answer is not None and answer.get('provisionable', True):
            if not await give_key(node, key):
                raise ValueError(t('addon.glass.key_refused'))
        name = (answer or {}).get('name') or (flow and ((flow.get('context') or {}).get('title_placeholders') or {}).get('name')) or node
        self.kept[node] = {'api_key': key, 'friendly': re.sub(r'\s*\([^)]*\)$', '', name), 'board': (answer or {}).get('board', '')}
        self._write()
        LOG.info('%s has its key', node)
        if flow is None:
            # Home Assistant has no flow for it (dismissed, or not found yet): the pairing loop looks it up by name.
            return {'added': False, 'node': node, 'name': self.kept[node]['friendly']}
        start = {'type': 'form', 'flow_id': flow.get('flow_id'), 'step_id': flow.get('step_id')}
        entry, last = await ha_pairing.finish(ha, start, key)
        if isinstance(entry, str):
            with contextlib.suppress(Exception):
                await ha_pairing.allow_actions(ha, entry)
        LOG.info('%s: %s', node, 'in Home Assistant' if entry else ha_pairing.answered(last))
        return {'added': bool(entry), 'node': node, 'name': self.kept[node]['friendly']}


# ---- Updates over Wi-Fi (zh-hant/glass_release.py makes them) ----
# Where the newest build is told: the release "glass" of this fork, or `prebuilt_source`/glass for a test on the local
# network. One fixed firmware per board: <board>.json there (guition.json for a Guition 4848S040) names that board's
# build and its OTA image (zh-hant/glass_release.py --board). A board with no such file has no updates over Wi-Fi.
BUILD_SENSOR = 'Screen build'
BUILD = re.compile(r'[0-9]{6}\.[0-9]{1,3}')
OTA_PORT = 3232
LOOK_EVERY = 3600          # seconds between looks at the newest build
FOLLOW_SECONDS = 240       # how long a screen may take to come back with its new build
MOST_OTA = 8 * 1024 * 1024
BOARD_KEY = re.compile(r'[a-z0-9][a-z0-9-]{0,30}')


def build_tuple(text):
    return tuple(int(part) for part in text.split('.')) if isinstance(text, str) and BUILD.fullmatch(text) else None


def glass_source():
    """ESP_SCREENS_GLASS, else the folder glass beside the `prebuilt_source` option (a test on the local network), else
    the release "glass" of this fork on GitHub."""
    import prebuilt
    from core import REPO
    if os.environ.get('ESP_SCREENS_GLASS'):
        return os.environ['ESP_SCREENS_GLASS'].rstrip('/')
    local = prebuilt.option_source()
    return f'{local}/glass' if local else f'{REPO}/releases/download/glass'


class GlassUpdates:
    """The newest build of the fixed firmware, which screens set up on the glass run an older one, and sending it."""

    def __init__(self, glass, folder, source=None):
        self.glass, self.folder = glass, Path(folder)
        self.source = source
        self.latest, self.looked = {}, {}  # board -> its newest build (<board>.json), board -> when it was last read
        self.jobs = {}  # node -> {'state', 'message', 'build'}
        self.looking = asyncio.Lock()

    def board_of(self, screen):
        """The board a screen says it is ("Screen board", discovery's `board`), else the one it said when it was added."""
        for board in (screen.get('board'), (self.glass.kept.get(screen.get('node') or '') or {}).get('board')):
            if isinstance(board, str) and board != 'unknown' and BOARD_KEY.fullmatch(board):
                return board
        return None

    async def newest(self, board, again=False):
        """<board>.json of that board's newest build, or None when there is none or it cannot be read."""
        import aiohttp
        if not isinstance(board, str) or not BOARD_KEY.fullmatch(board):
            return None
        async with self.looking:
            if not again and board in self.looked and time.monotonic() - self.looked[board] < LOOK_EVERY:
                return self.latest.get(board)
            source = self.source or glass_source()
            found = None
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as http:
                    async with http.get(f'{source}/{board}.json') as response:
                        if response.status == 200:
                            found = await response.json(content_type=None)
            except (aiohttp.ClientError, TimeoutError, ValueError) as error:
                LOG.info('No answer about the newest firmware of %s: %s', board, type(error).__name__)
            if isinstance(found, dict) and found.get('format') == 1 and build_tuple(found.get('build')) \
                    and found.get('board', board) == board and isinstance(found.get('ota'), dict) \
                    and re.fullmatch(r'[A-Za-z0-9._-]{1,120}', str(found['ota'].get('file', ''))):
                self.latest[board] = {**found, 'source': source}
            self.looked[board] = time.monotonic()
            return self.latest.get(board)

    async def look(self, screens, again=False):
        """The newest build of every board a screen set up on the glass is."""
        boards = {self.board_of(screen) for screen in screens
                  if NODE.fullmatch(screen.get('node') or '') and self.glass.key_of(screen['node'])}
        for board in sorted(b for b in boards if b):
            await self.newest(board, again)

    @staticmethod
    def build_of(screen, registry, states):
        """The build a screen reports ("Screen build"), or None when it has none (a build before updates over Wi-Fi)."""
        for item in registry or []:
            if item.get('device_id') == screen.get('device_id') and item.get('original_name') == BUILD_SENSOR:
                state = (states.get(item.get('entity_id')) or {}).get('state')
                return state if build_tuple(state) else None
        return None

    def view(self, screens, registry, states):
        """Every screen set up on the glass with its board, its build, its board's newest build, whether that is newer,
        and an update under way."""
        out = []
        for screen in screens:
            node = screen.get('node')
            if not node or not NODE.fullmatch(node) or not self.glass.key_of(node):
                continue
            board = self.board_of(screen)
            latest = self.latest.get(board) or {}
            newest = build_tuple(latest.get('build'))
            build = screen.get('build') or self.build_of(screen, registry, states)
            current = build_tuple(build)
            out.append({'node': node, 'id': screen.get('id'), 'name': screen.get('name'), 'online': bool(screen.get('online', True)),
                        'board': board, 'build': build, 'due': bool(newest and (current is None or current < newest)),
                        'latest': {key: latest.get(key) for key in ('build', 'notes', 'released', 'firmware')} if latest else None,
                        'job': self.jobs.get(node)})
        return {'screens': out}

    def start(self, node, screen, host):
        """Send the newest build to one screen, in the background; the view follows it in `job`."""
        if not NODE.fullmatch(node or '') or not self.glass.key_of(node):
            raise ValueError(t('addon.glass.no_key'))
        if (self.jobs.get(node) or {}).get('state') in ('downloading', 'sending', 'restarting'):
            return self.jobs[node]
        board = self.board_of(screen)
        self.jobs[node] = {'state': 'downloading', 'message': '', 'build': (self.latest.get(board) or {}).get('build')}
        asyncio.get_running_loop().create_task(self.run(node, host, board))
        return self.jobs[node]

    async def image(self, latest):
        """The OTA image of a build, checked against its sha256; kept in the app's folder for the next screen."""
        import aiohttp
        entry = latest['ota']
        path = self.folder / 'glass-firmware' / entry['file']  # its board's name is in it (glass_release.py)
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == entry.get('sha256'):
            return path
        # The whole file, in pieces: StreamReader.read(n) gives what has come so far (a few KB), not n bytes.
        data = bytearray()
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=600)) as http:
                async with http.get(f"{latest['source']}/{entry['file']}") as response:
                    response.raise_for_status()
                    async for piece in response.content.iter_chunked(64 * 1024):
                        data += piece
                        if len(data) > MOST_OTA:
                            raise ValueError(t('addon.glass.bad_download'))
        except (aiohttp.ClientError, TimeoutError) as error:
            raise ValueError(t('addon.glass.download_failed', why=type(error).__name__)) from error
        data = bytes(data)
        if hashlib.sha256(data).hexdigest() != entry.get('sha256'):
            raise ValueError(t('addon.glass.bad_download'))
        path.parent.mkdir(parents=True, exist_ok=True)
        # The older builds of the same board go (tessera-zh-hant-<model>-<build>.ota.bin); another board's stays.
        def model(name):
            return re.sub(r'-[0-9]{6}\.[0-9]{1,3}\.ota\.bin$', '', name)
        for old in path.parent.glob('*.ota.bin'):
            if model(old.name) == model(path.name):
                old.unlink()
        path.write_bytes(data)
        return path

    async def run(self, node, host, board):
        job = self.jobs[node]
        try:
            latest = await self.newest(board, again=True)
            if not latest:
                raise ValueError(t('addon.glass.no_release'))
            job['build'] = latest['build']
            path = await self.image(latest)
            job['state'] = 'sending'
            key = self.glass.key_of(node)
            from esphome import espota2
            try:
                code, _ = await asyncio.get_running_loop().run_in_executor(
                    None, lambda: espota2.run_ota(host or f'{node}.local', OTA_PORT, None, path, noise_psk=key))
            except Exception as error:  # noqa: BLE001 - espota2's OTAError and socket errors alike
                raise ValueError(t('addon.glass.send_failed', why=str(error) or type(error).__name__)) from error
            if code != 0:
                raise ValueError(t('addon.glass.refused'))
            job['state'] = 'restarting'
            LOG.info('%s took build %s; it starts again', node, latest['build'])
        except Exception as error:  # noqa: BLE001 - said on the screen's card; the screen keeps its firmware
            job.update(state='failed', message=str(error) or type(error).__name__)
            LOG.warning('Updating %s failed: %s', node, job['message'])

    def follow(self, view):
        """A screen that restarts after its update is done once it reports the build it was sent; failed when it does not
        within FOLLOW_SECONDS."""
        for screen in view['screens']:
            job = self.jobs.get(screen['node'])
            if not job or job['state'] != 'restarting':
                continue
            job.setdefault('since', time.monotonic())
            if screen['build'] == job['build']:
                job['state'] = 'done'
            elif time.monotonic() - job['since'] > FOLLOW_SECONDS:
                job.update(state='failed', message=t('addon.glass.not_back'))
