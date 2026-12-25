"""Bridge for Marcus v1: ONE player.json that carries Marcus AND what the other add-ons put in their own player.json.

Why (1 Dec 2026): Bedrock uses only one minecraft:player file (the pack on top wins). Drawing the dolls on the player
without an item needs Marcus's own player files, so Marcus v1 ships a player.json that is
    newest vanilla  +  everything the listed add-ons add to the player (groups, events, sensor triggers, properties)
                    +  Marcus's two properties (mb:marcus_a / mb:marcus_b, 4 bits each)
With Marcus on top every add-on still gets its own player content. The add-ons are only READ (inside their
.mcaddon / .mcpack zips, nothing is extracted or changed). List them in other_addons.txt and rebuild when you add
another add-on that has its own player.json."""
import copy, io, json, os, re, zipfile

TRIGGER_COMPONENTS = ('minecraft:environment_sensor', 'minecraft:damage_sensor')


def parse(data):
    t = data.decode('utf-8-sig', errors='replace')
    try:
        return json.loads(t)
    except Exception:
        t2 = re.sub(r'(?<![:"\\])//[^\n]*', '', t)
        t2 = re.sub(r'/\*.*?\*/', '', t2, flags=re.S)
        t2 = re.sub(r',(\s*[}\]])', r'\1', t2)
        return json.loads(t2)


def canon(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def loose(x):
    """canon() that ignores Molang spelling: Math.Min(a * 7, 100) == math.min(a*7,100)"""
    if isinstance(x, str):
        return re.sub(r'\s+', '', x).lower()
    if isinstance(x, dict):
        return {str(k).lower(): loose(v) for k, v in x.items()}
    if isinstance(x, list):
        return [loose(v) for v in x]
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)  # 0 == 0.0
    return x


def _walk_zip(z, label, out):
    for info in z.infolist():
        n = info.filename.replace('\\', '/')
        low = n.lower()
        if n.endswith('/') or '__macosx' in low:
            continue
        if low.endswith(('.mcpack', '.mcaddon', '.zip')):
            try:
                _walk_zip(zipfile.ZipFile(io.BytesIO(z.read(info))), label, out)
            except Exception:
                pass
        elif low.endswith('.json') and ('entities/' in low or 'entity/' in low):
            data = z.read(info)
            if b'minecraft:player' not in data:
                continue
            try:
                j = parse(data)
            except Exception:
                continue
            for key in ('minecraft:entity', 'minecraft:client_entity'):
                if isinstance(j, dict) and key in j and j[key].get('description', {}).get('identifier') == 'minecraft:player':
                    out.append((key, label, n, j))


def player_files(path):
    """[(kind, add-on label, file, json)] for every minecraft:player file inside an .mcaddon/.mcpack/.zip or folder."""
    out = []
    label = os.path.basename(path.rstrip('\\/'))
    if os.path.isdir(path):
        for dp, _, fn in os.walk(path):
            for f in fn:
                p = os.path.join(dp, f)
                rel = os.path.relpath(p, path).replace('\\', '/')
                if f.endswith('.json') and ('entities/' in rel or 'entity/' in rel):
                    try:
                        j = parse(open(p, 'rb').read())
                    except Exception:
                        continue
                    for key in ('minecraft:entity', 'minecraft:client_entity'):
                        if isinstance(j, dict) and key in j and j[key].get('description', {}).get('identifier') == 'minecraft:player':
                            out.append((key, label, rel, j))
    else:
        _walk_zip(zipfile.ZipFile(path), label, out)
    return out


def read_list(list_file):
    paths = []
    for line in open(list_file, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('#'):
            paths.append(line)
    return paths


def _triggers(v):
    t = v.get('triggers', []) if isinstance(v, dict) else []
    return list(t) if isinstance(t, list) else [t]


def merge_player_bp(vanilla, history, addons, log):
    """vanilla = newest vanilla player.json, history = older vanilla player.json files (to recognise plain old-vanilla
    content in the add-ons), addons = [(label, player.json)]. Returns the merged player.json."""
    out = copy.deepcopy(vanilla)
    ent = out['minecraft:entity']
    desc = ent['description']
    ent.setdefault('component_groups', {})
    ent.setdefault('events', {})
    old = [h['minecraft:entity'] for h in history] + [vanilla['minecraft:entity']]
    old_comp = {}
    old_trig = set()
    old_names = {'component_groups': set(), 'events': set()}
    for h in old:
        for k, v in h.get('components', {}).items():
            old_comp.setdefault(k, set()).add(canon(loose(v)))
            if k in TRIGGER_COMPONENTS:
                old_trig |= {canon(t) for t in _triggers(v)}
        for sec in old_names:
            old_names[sec] |= set(h.get(sec, {}))
    for label, j in addons:
        e = j['minecraft:entity']
        added = []
        # description: properties, animations, scripts
        for name, prop in e.get('description', {}).get('properties', {}).items():
            if name not in desc.setdefault('properties', {}):
                desc['properties'][name] = prop
                added.append(f'property {name}')
        for name, anim in e.get('description', {}).get('animations', {}).items():
            if name not in desc.setdefault('animations', {}):
                desc['animations'][name] = anim
                added.append(f'animation {name}')
        for part, items in e.get('description', {}).get('scripts', {}).items():
            have = desc.setdefault('scripts', {}).setdefault(part, [])
            for it in items:
                if canon(it) not in {canon(x) for x in have}:
                    have.append(it)
                    added.append(f'scripts.{part}')
        # components
        for k, v in e.get('components', {}).items():
            if k in TRIGGER_COMPONENTS:
                have = ent['components'].get(k)
                trig = _triggers(have) if have else []
                for t in _triggers(v):
                    c = canon(t)
                    if c in old_trig or c in {canon(x) for x in trig}:
                        continue
                    trig.append(t)
                    added.append(f'{k} trigger -> {t.get("event", {}).get("event") if isinstance(t.get("event"), dict) else t.get("event")}')
                if trig:
                    ent['components'][k] = dict(have or {}, triggers=trig)
                continue
            if canon(loose(v)) in old_comp.get(k, set()):
                continue  # plain (older) vanilla value
            if k not in ent['components']:
                ent['components'][k] = v
                added.append(f'component {k}')
            elif canon(v) != canon(ent['components'][k]):
                log(f'   ! {label}: changes {k} on the player; kept the newest vanilla value')
        # component groups / events
        for sec in ('component_groups', 'events'):
            for k, v in e.get(sec, {}).items():
                if k in ent[sec]:
                    if canon(v) != canon(ent[sec][k]) and k not in old_names[sec]:
                        log(f'   ! {label}: {sec[:-1]} {k} differs from one already merged; kept the first')
                    continue
                if k in old_names[sec]:
                    continue  # old vanilla name no longer used by the game
                ent[sec][k] = v
                added.append(f'{sec[:-1]} {k}')
        log(f'   {label}: ' + (f'{len(added)} things merged: ' + ', '.join(added[:6]) + (' ...' if len(added) > 6 else '') if added else 'plain vanilla, nothing to merge'))
    return out


def missing_refs(player):
    """Events used by sensors / timers / other events and groups used by events that do not exist."""
    ent = player['minecraft:entity']
    text = canon(ent)
    events = set(ent.get('events', {}))
    groups = set(ent.get('component_groups', {}))
    bad = []
    for ev in set(re.findall(r'"event": "([^"]+)"', text)):
        if ev not in events:
            bad.append(f'event {ev}')
    for ev in ent.get('events', {}).values():
        for g in re.findall(r'"component_groups": \[([^\]]*)\]', canon(ev)):
            for name in re.findall(r'"([^"]+)"', g):
                if name not in groups:
                    bad.append(f'group {name}')
    return set(bad)


def check_refs(player, addons, log):
    """No NEW broken references: ones already broken in an add-on's own file (e.g. Wolf Fancy's ammo:2) are only noted."""
    before = set()
    for label, j in addons:
        for b in missing_refs(j):
            before.add(b)
            log(f'   (note) {label} already refers to a missing {b} in its own player.json; left as it is')
    new = missing_refs(player) - before
    for b in sorted(new):
        log(f'   ! missing {b}')
    return not new
