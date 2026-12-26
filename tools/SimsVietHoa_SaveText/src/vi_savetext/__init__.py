"""SimsVietHoa SaveText: Vietnamese for the premade texts a save stores as literal English.

A save copies premade household, lot, world and dynasty descriptions and the premade lot and household names as plain
text when the game creates it, so the
translation package cannot reach them. After each zone load this replaces every text that exactly matches a known
English original, or the Vietnamese text of an earlier release (whitespace ignored, matched by hash), with its
current Vietnamese translation, in the live households and in the save data
the game writes next. Custom text is preserved only when it differs after whitespace normalization.
Removing the mod does not undo saved translations. Restart the game after updating; hot reload is unsupported.
Cheat console: vi.savetext -> runs it now and prints counts for each storage layer.
"""
import services
import sims4.commands
import sims4.log
from zone import Zone

from vi_savetext.texts import HOUSEHOLD_NAMES, LOT_NAMES, TEXTS

logger = sims4.log.Logger('SimsVietHoaSaveText')


def _key(text):
    """FNV-1a 64 of the whitespace-normalised text: pure Python, the game's runtime may lack hashlib"""
    h = 0xcbf29ce484222325
    for b in ' '.join(text.split()).encode('utf-8'):
        h = ((h ^ b) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h


def _vi(text, table=TEXTS):
    return table.get(_key(text)) if text else None


def translate_save_texts():
    counts = {'households': 0, 'household_names': 0, 'saved_households': 0, 'lots': 0, 'lot_names': 0, 'worlds': 0, 'dynasties': 0}
    household_manager = services.household_manager()
    if household_manager is not None:
        for household in household_manager.values():
            new = _vi(household.description)
            if new:
                household.description = new  # populate_household_data writes this into the save
                counts['households'] += 1
            new = _vi(household.name, HOUSEHOLD_NAMES)
            if new:
                household.name = new
                counts['household_names'] += 1
    save = services.get_persistence_service().get_save_game_data_proto()
    if save is not None:
        for key, items in (('saved_households', save.households), ('lots', save.zones), ('worlds', save.neighborhoods)):
            for item in items:
                new = _vi(item.description)
                if new:
                    item.description = new
                    counts[key] += 1
        for key, items, table in (('household_names', save.households, HOUSEHOLD_NAMES), ('lot_names', save.zones, LOT_NAMES)):
            for item in items:
                new = _vi(item.name, table)
                if new:
                    item.name = new
                    counts[key] += 1
    counts['dynasties'] = _translate_dynasties()
    return counts


def _translate_dynasties():
    """Live dynasties only: the game writes them into the save itself. Older game versions have no dynasty service."""
    service = getattr(services, 'dynasty_service', lambda: None)()
    if service is None:
        return 0
    from dynasty.dynasty import DynastyMessageType
    count = 0
    for dynasty in list(service._dynasties.values()):
        new = _vi(dynasty.description)
        if new:
            dynasty.set_name_and_description(dynasty.name, new)
            dynasty.distribute_dynasty_msg(DynastyMessageType.UPDATE)  # the interface keeps its own copy
            count += 1
    return count


_original = Zone.on_loading_screen_animation_finished


def _on_loading_screen_animation_finished(self, *args, **kwargs):
    result = _original(self, *args, **kwargs)
    try:
        translate_save_texts()
    except Exception as error:  # never break a zone load over a description
        logger.exception('save text translation failed', exc=error)
    return result


Zone.on_loading_screen_animation_finished = _on_loading_screen_animation_finished


@sims4.commands.Command('vi.savetext', command_type=sims4.commands.CommandType.Live)
def _vi_savetext(_connection=None):
    output = sims4.commands.CheatOutput(_connection)
    try:
        counts = translate_save_texts()
        output('vi.savetext: {} live households, {} household names, {} saved households, {} lots, {} lot names, {} worlds, {} dynasties -> Vietnamese ({} known texts)'.format(
            counts['households'], counts['household_names'], counts['saved_households'], counts['lots'], counts['lot_names'], counts['worlds'], counts['dynasties'], len(TEXTS) + len(LOT_NAMES) + len(HOUSEHOLD_NAMES)))
    except Exception as error:
        output('vi.savetext failed: {!r}'.format(error))
