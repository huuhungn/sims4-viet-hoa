"""Run with Python 3.7+; fakes only the game's runtime boundary.
Optional argument: a texts.py keyed by the English text (not shipped) to cross-check every hash key."""
import ast
import importlib
import runpy
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'src'))
services = types.ModuleType('services')
sims4 = types.ModuleType('sims4')
commands = types.ModuleType('sims4.commands')
commands.Command = lambda *a, **k: lambda f: f
commands.CommandType = types.SimpleNamespace(Live=1)
printed = []
commands.CheatOutput = lambda _: printed.append
logs = []
log = types.ModuleType('sims4.log')
log.Logger = lambda _: types.SimpleNamespace(exception=lambda *a, **k: logs.append(a))
sims4.commands, sims4.log = commands, log
zone = types.ModuleType('zone')
calls = []


class Zone:
    def on_loading_screen_animation_finished(self, *args, **kwargs):
        calls.append((args, kwargs))
        return 'original-result'


zone.Zone = Zone
for name, module in [('services', services), ('sims4', sims4), ('sims4.commands', commands), ('sims4.log', log), ('zone', zone)]:
    sys.modules[name] = module
syntax = {'feature_version': (3, 7)} if sys.version_info >= (3, 8) else {}  # 3.7 itself has no such argument
for source in (Path(__file__).parent / 'src').rglob('*.py'):  # the game runs Python 3.7
    ast.parse(source.read_text(encoding='utf-8'), str(source), **syntax)
mod = importlib.import_module('vi_savetext')
assert mod._key('') == 0xcbf29ce484222325 and mod._key('a') == 0xaf63dc4c8601ec8c  # FNV-1a 64 reference values
key = 'The Example family moved to Willow Creek.'
value = 'Gia đình Example đã chuyển đến Willow Creek.'
mod.TEXTS[mod._key(key)] = value


def item(text):
    return types.SimpleNamespace(description=text, untouched=42)


custom = item(key + ' Player addition.')
live, saved, lot, world = [item(key) for _ in range(4)]
empty = item('')
manager = {1: live, 2: custom, 3: empty}
save = types.SimpleNamespace(households=[saved], zones=[lot], neighborhoods=[world])
services.household_manager = lambda: manager
services.get_persistence_service = lambda: types.SimpleNamespace(get_save_game_data_proto=lambda: save)
assert mod.translate_save_texts() == {'households': 1, 'saved_households': 1, 'lots': 1, 'worlds': 1}
assert all(x.description == value and x.untouched == 42 for x in (live, saved, lot, world))
assert custom.description == key + ' Player addition.' and empty.description == ''
assert not any(mod.translate_save_texts().values())
services.household_manager = lambda: None
saved.description = key
assert mod.translate_save_texts()['saved_households'] == 1
assert mod._vi('  ' + key.replace(' ', '\n') + ' ') == value
assert all(mod._vi(v) is None for v in mod.TEXTS.values())
assert Zone().on_loading_screen_animation_finished(7, flag=True) == 'original-result'
assert calls[-1] == ((7,), {'flag': True})
services.get_persistence_service = lambda: None
assert Zone().on_loading_screen_animation_finished() == 'original-result' and logs
services.get_persistence_service = lambda: types.SimpleNamespace(get_save_game_data_proto=lambda: None)
services.household_manager = lambda: {9: item(key)}
mod._vi_savetext()
assert printed[-1].startswith('vi.savetext: 1 live households, 0 saved households, 0 lots, 0 worlds'), printed[-1]
services.household_manager = lambda: 1 / 0
mod._vi_savetext()
assert printed[-1].startswith('vi.savetext failed: ZeroDivisionError'), printed[-1]
checked = 0
if len(sys.argv) > 1:
    for en, vi in runpy.run_path(sys.argv[1])['TEXTS'].items():
        assert mod._vi(en) == vi, en[:60]
        checked += 1
print('PASS: hash keys, translation, custom/empty preservation, field isolation, idempotence, proto-only counts, '
      'whitespace contract, hook chaining, error isolation, console command, Python 3.7 syntax; {} known texts, {} cross-checked'.format(len(mod.TEXTS) - 1, checked))
