# -*- coding: utf-8 -*-
r"""
build_merge.py — H.R.T + H17 in one pack (10 Nov 2026)
======================================================
The user: "รวมแอดออนก็ได้ ... เราเข้าไปใน แอดออนของ HRT นะ แต่แยกไปอีกโฟลเดอร์นึง"
H.R.T (..\H.R.T\BP, RP — built by its own _tools\build_hrt.py) stays as it is, and so does H17 on its own.
This folder holds the combined pack, made from both:

    python _tools\build_merge.py      -> BP\, RP\, "H.R.T + H17.mcaddon"   (old BP/RP go to _backup\)

H17 parts come from _h17\ (a copy of the H17 pack, original content).
What the merge adds (only possible because both now share one player.entity.json):
  - H17 replaces the skin: while an H17 skin is worn, the player's own body / arms / legs (and the head for the
    skins that bring a head) are hidden, so nothing of the real skin peeks out.
  - Playing the violin in an H17 skin: H.R.T's bending arms (real skin) are not drawn; instead the player draws the
    H17 skin's arms (geometry.h17_bend_slim / _wide, H17's own cubes and texture) on bones named like H.R.T's bend
    rig (PRightArm1/2, PLeftArm1/2), so H.R.T's violin animations bend them. The skin's own (attachable) arms hide
    meanwhile. Attachables can't do this themselves: they only follow the player's main skeleton.
  - H2 no longer makes the player invisible (that hid the played violin too); the player is hidden by the render
    controller instead.
Item tags (added to the H17 items): starstore:h17_body = body + arms + legs, starstore:h17_head = head,
starstore:h17_full = everything (H2's own model), starstore:h17_<item> = which skin (picks the arm texture).
"""
import json
import shutil
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
HRT = HERE.parent / 'H.R.T'
H17 = HERE / '_h17'
OUT_BP, OUT_RP = HERE / 'BP', HERE / 'RP'
MCADDON = HERE / 'H.R.T + H17.mcaddon'
NAME = 'H.R.T + H17'
UUIDS = {  # fixed, so a rebuild updates the same pack in the game
    'bp': 'ffd9ec5c-c460-4040-9803-4a1a81f19ca2',
    'bp_data': '6ce5d7f4-355e-4790-b208-7975ac8ec035',
    'bp_script': 'b04d4337-4c74-488f-902e-c8454f1ed345',
    'rp': '5b0be1e4-5777-4a0e-860b-c82e87e84edc',
    'rp_res': '82e32545-de15-4cd5-96c5-fcc8a3d1b810',
}
# what each H17 item covers (by the geometry its attachable draws)
TAGS = {
    'h1_tg5bvs': ['starstore:h17_body'],
    'h2_g5943q': ['starstore:h17_full'],
    'h3_zfeyke': ['starstore:h17_body', 'starstore:h17_head'],
    'h4_485b6j': ['starstore:h17_body'],
    'h5_revcl6': ['starstore:h17_head'],
    'h6_b7z0mz': ['starstore:h17_body'],
    'h7_lf5lsw': ['starstore:h17_body'],
}
WORN = ("(query.equipped_item_any_tag('slot.armor.legs', {tags}) || "
        "query.equipped_item_any_tag('slot.armor.feet', {tags}))")
BODY = WORN.format(tags="'starstore:h17_body', 'starstore:h17_full'")
HEAD = WORN.format(tags="'starstore:h17_head', 'starstore:h17_full'")
# skins with arms: (item, slot, arms geometry kind) — the order is the texture index
ARM_SKINS = [('h1_tg5bvs', 'legs', 'Slim'), ('h4_485b6j', 'legs', 'Slim'), ('h6_b7z0mz', 'legs', 'Wide'),
             ('h7_lf5lsw', 'legs', 'Wide'), ('h3_zfeyke', 'feet', 'Slim')]
PLAYING = "query.equipped_item_any_tag('slot.weapon.mainhand', 'mb:hrt_violin_playing', 'mb:hrt_violin_ending')"
# H.R.T's bend rig (bone, parent, pivot): its violin animations move these
BEND_RIG = [('PRightArm1', 'body', [-5.0132, 22, 0], 'ra', 'rs', 'Upper'), ('PRightArm2', 'PRightArm1', [-6.0132, 18, -1], 'ra', 'rs', 'Bottom'),
            ('PLeftArm1', 'body', [5.0, 22, 0], 'la', 'ls', 'Upper'), ('PLeftArm2', 'PLeftArm1', [6.0, 18, -1], 'la', 'ls', 'Bottom')]


def bend_geometry(h17_rp):
    """H17's arm cubes (with their UVs) on H.R.T's bend-rig bones, slim and wide."""
    src = read(h17_rp / 'models/entity/starstore.skin.json')['minecraft:geometry']
    out = []
    for kind in ('Slim', 'Wide'):
        g = next(x for x in src if x['description']['identifier'] == f'geometry.starstore.skin.arms.{kind.lower()}.nohead')
        by = {b['name']: b for b in g['bones']}
        bones = [{'name': 'root', 'pivot': [0, 0, 0]}, {'name': 'waist', 'parent': 'root', 'pivot': [0, 12, 0]},
                 {'name': 'body', 'parent': 'waist', 'pivot': [0, 24, 0]}]
        for name, parent, pivot, arm, sleeve, part in BEND_RIG:
            cubes = by[f'{arm}{part}{kind}'].get('cubes', []) + by[f'{sleeve}{part}{kind}'].get('cubes', [])
            bones.append({'name': name, 'parent': parent, 'pivot': pivot, 'cubes': cubes})
        desc = dict(g['description'], identifier=f'geometry.h17_bend_{kind.lower()}')
        out.append({'description': desc, 'bones': bones})
    return {'format_version': '1.16.0', 'minecraft:geometry': out}


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def write(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')


def copy_tree(src, dst, skip=()):
    for f in sorted(src.rglob('*')):
        rel = f.relative_to(src)
        if f.is_dir() or rel.as_posix() in skip:
            continue
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dst / rel)


def main():
    hrt_bp, hrt_rp = HRT / 'BP', HRT / 'RP'
    h17_bp, h17_rp = H17 / 'H17 BP', H17 / 'H17 RP'
    hrt_v = read(hrt_bp / 'manifest.json')['header']['version']
    h17_v = read(h17_bp / 'manifest.json')['header']['version']
    version = [1, hrt_v[1] * 100 + hrt_v[2], h17_v[2]]  # goes up whenever either pack goes up

    if OUT_BP.exists() or OUT_RP.exists():
        keep = HERE / '_backup' / time.strftime('%Y-%m-%d_%H%M%S')
        keep.mkdir(parents=True)
        for d in (OUT_BP, OUT_RP):
            if d.exists():
                shutil.move(str(d), str(keep / d.name))

    # ---- BP: H.R.T + H17 items (with tags); H17's invisibility function is left out ----
    copy_tree(hrt_bp, OUT_BP, skip={'manifest.json'})
    for f in sorted((h17_bp / 'items').glob('*.json')):
        item = read(f)
        tags = TAGS.get(f.stem)
        if tags:
            item['minecraft:item']['components']['minecraft:tags'] = {'tags': tags + [f'starstore:h17_{f.stem}']}
        write(OUT_BP / 'items' / f.name, item)
    bp = read(hrt_bp / 'manifest.json')
    bp['header'].update(name=f'{NAME} BP', description='H.R.T + H17 (Star Store) — personal use', uuid=UUIDS['bp'], version=version)
    for m in bp['modules']:
        m['uuid'] = UUIDS['bp_script'] if m['type'] == 'script' else UUIDS['bp_data']
        m['version'] = version
    bp['dependencies'] = [{'uuid': UUIDS['rp'], 'version': version}] + [d for d in bp['dependencies'] if 'module_name' in d]
    write(OUT_BP / 'manifest.json', bp)

    # ---- RP ----
    copy_tree(hrt_rp, OUT_RP, skip={'manifest.json'})
    copy_tree(h17_rp, OUT_RP, skip={'manifest.json', 'pack_icon.png', 'textures/item_texture.json'})
    atlas = read(hrt_rp / 'textures/item_texture.json')
    atlas['resource_pack_name'] = f'{NAME} RP'
    atlas['texture_data'].update(read(h17_rp / 'textures/item_texture.json')['texture_data'])
    write(OUT_RP / 'textures/item_texture.json', atlas)

    # H17 skin arms that bend with the violin, drawn by the player (see the top of this file)
    write(OUT_RP / 'models/entity/h17_bend_arms.geo.json', bend_geometry(h17_rp))
    arm_index = '-1'
    for i, (item, slot, _) in reversed(list(enumerate(ARM_SKINS))):
        arm_index = f"(query.equipped_item_any_tag('slot.armor.{slot}', 'starstore:h17_{item}') ? {i} : {arm_index})"
    wide = ' || '.join(f'variable.h17_arm == {i}' for i, (_, _, kind) in enumerate(ARM_SKINS) if kind == 'Wide')

    player_p = OUT_RP / 'entity/player.entity.json'
    player = read(player_p)
    desc = player['minecraft:client_entity']['description']
    desc['scripts']['pre_animation'] += [
        f'variable.h17_body = {BODY};', f'variable.h17_head = {HEAD};',
        f'variable.h17_arm = {arm_index};', f'variable.h17_wide = {wide};',
    ]
    desc['geometry'].update({'h17_bend_slim': 'geometry.h17_bend_slim', 'h17_bend_wide': 'geometry.h17_bend_wide'})
    for item, _, _ in ARM_SKINS:
        desc['textures'][f'h17_{item}'] = f'textures/models/starstore_skin/{item}'
    changed = 0
    for entry in desc['render_controllers']:
        if isinstance(entry, dict) and 'controller.render.hrt_violin_bend_arms' in entry:
            cond = entry['controller.render.hrt_violin_bend_arms']
            entry['controller.render.hrt_violin_bend_arms'] = cond + ' && !variable.h17_body'
            changed += 1
    if changed != 1:
        raise SystemExit('player.entity.json: H.R.T bend-arm render controller not found — check H.R.T build')
    desc['render_controllers'].append({'controller.render.h17_bend_arms': cond + ' && variable.h17_arm >= 0'})
    write(player_p, player)

    write(OUT_RP / 'render_controllers/h17_merge.render_controllers.json', {
        'format_version': '1.8.0',
        'render_controllers': {
            'controller.render.h17_bend_arms': {
                'arrays': {'textures': {'Array.h17_arms': [f'Texture.h17_{item}' for item, _, _ in ARM_SKINS]}},
                'geometry': 'variable.h17_wide ? Geometry.h17_bend_wide : Geometry.h17_bend_slim',
                'materials': [{'*': 'Material.default'}],
                'textures': ['Array.h17_arms[variable.h17_arm]'],
            },
            # the skin items' own arms hide while the player draws the bending ones
            'controller.render.starstore.skin.hrt': {
                'geometry': 'geometry.default',
                'materials': [{'*': 'material.default'}],
                'textures': ['texture.default'],
                'part_visibility': [{'*': True}] + [
                    {f'{arm}{part}{kind}': '!' + PLAYING}
                    for arm in ('ra', 'rs', 'la', 'ls') for part in ('Upper', 'Bottom') for kind in ('Slim', 'Wide')],
            },
        },
    })
    for item, _, _ in ARM_SKINS:
        p = OUT_RP / f'attachables/{item}.json'
        att = read(p)
        d = att['minecraft:attachable']['description']
        d['render_controllers'] = ['controller.render.starstore.skin.hrt' if r == 'controller.render.starstore.skin' else r for r in d['render_controllers']]
        write(p, att)

    rc_p = OUT_RP / 'render_controllers/hrt_violin.render_controllers.json'
    rc = read(rc_p)
    third = rc['render_controllers']['controller.render.hrt_player.third_person']
    arm = '!variable.hrt_violin_bend && !variable.h17_body'
    third['part_visibility'] += [
        {'body': '!variable.h17_body'}, {'jacket': '!variable.h17_body'},
        {'rightArm': arm}, {'rightSleeve': arm}, {'leftArm': arm}, {'leftSleeve': arm},
        {'rightLeg': '!variable.h17_body'}, {'rightPants': '!variable.h17_body'},
        {'leftLeg': '!variable.h17_body'}, {'leftPants': '!variable.h17_body'},
        {'head': '!variable.h17_head'}, {'hat': '!variable.h17_head'},
    ]
    write(rc_p, rc)

    rp = read(hrt_rp / 'manifest.json')
    rp['header'].update(name=f'{NAME} RP', description='H.R.T + H17 (Star Store) — personal use', uuid=UUIDS['rp'], version=version)
    for m in rp['modules']:
        m['uuid'] = UUIDS['rp_res']
        m['version'] = version
    rp['dependencies'] = [{'uuid': UUIDS['bp'], 'version': version}]
    write(OUT_RP / 'manifest.json', rp)

    with zipfile.ZipFile(MCADDON, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, arc in ((OUT_BP, 'BP'), (OUT_RP, 'RP')):
            for f in sorted(root.rglob('*')):
                if f.is_file():
                    z.write(f, f'{arc}/{f.relative_to(root).as_posix()}')
    print(f'{NAME} v{".".join(map(str, version))} (H.R.T {".".join(map(str, hrt_v))} + H17 {".".join(map(str, h17_v))}) -> {MCADDON.name}')


if __name__ == '__main__':
    main()
