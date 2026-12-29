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
import json
import logging
import os
import re
import time
from pathlib import Path

import ha_pairing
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


class GlassScreens:
    def __init__(self, path):
        self.path = Path(path)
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
        fresh = await asyncio.gather(*(probe(node, (self.kept.get(node) or {}).get('api_key')) for node in due))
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
            raise ValueError('not a screen set up on the glass')
        flow = next((f for f in await ha.flows() if ha_pairing.discovered_node(f) == node), None)
        meta = self.kept.get(node) or {}
        key = meta.get('api_key')
        if not ha_pairing.usable_key(key):
            key = base64.b64encode(os.urandom(32)).decode()
        answer = await probe(node)
        if answer is not None and answer.get('provisionable', True):
            if not await give_key(node, key):
                raise ValueError('the screen did not take its key')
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
