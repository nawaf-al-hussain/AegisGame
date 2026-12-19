#!/usr/bin/env python3
"""Report which of the model's 403 glTF clips are referenced by the deployed v5 build."""
import json, re, collections, pathlib

ROOT = pathlib.Path('/home/z/my-project/AegisGame')
gltf = json.load(open(ROOT / 'mod-spiderman/public/spiderman/spiderman-animations.gltf'))
names = [a['name'] for a in gltf['animations']]
h = (ROOT / 'mod-spiderman/public/index.html').read_text(encoding='utf-8', errors='ignore')
print('clips in model glTF:', len(names))
print('build bytes:', len(h))

toks = set(re.findall(r'[A-Za-z_][A-Za-z0-9_]{2,}', h))
nameset = set(names)
used = nameset & toks
unused = sorted(nameset - used)
print('UNIQUE clips referenced by deployed v5 build: %d (%.1f%%)' % (len(used), len(used) / len(names) * 100))
print('NOT referenced: %d (%.1f%%)' % (len(unused), len(unused) / len(names) * 100))

def cat(n):
    if n.startswith('bosselectro'): return 'boss: Electro fight'
    if n.startswith(('bosskraven', 'bossrhino', 'bossvenom')): return 'boss: Kraven/Rhino/Venom'
    if n.startswith(('float_fight', 'float_dash', 'float_hurt', 'ground_to_float', 'ground_fight_to_float')): return 'air combat (float fight)'
    if n.startswith(('mc_', 'mcweakness', 'quest_', 'spiderman_quest')): return 'missions/quests/cinematics'
    if n.startswith('spiderman_rhino_chase'): return 'Rhino-chase minigame'
    if n.startswith(('struggle', 'die')): return 'capture/death states'
    if n.startswith(('extra_web', 'mcwebs')): return 'web-pull (yank enemies)'
    if n.startswith(('grapple_gyro', 'grapple_rotate', 'grapple_to')): return 'grapple transitions'
    if n.startswith('crouch'): return 'crouch/stealth'
    if n.startswith(('parkour_jump_car', 'parkour_jump_roof')): return 'parkour variants (car/roof)'
    if n.startswith('swing'): return 'swing transition variants'
    if n.startswith(('jump_from_idle_start', 'jump_from_idle_hight', 'jump_from_run')): return 'jump transitions (alt variants)'
    if n.startswith(('ground_fight_energy', 'ground_fight_seal', 'ground_fight_special_attack',
                     'ground_fight_enter', 'ground_fight_idle_to', 'ground_fight_pre_counter',
                     'ground_fight_qt_roll', 'ground_fight_swith', 'ground_fight_counter_',
                     'ground_fight_avoid', 'ground_fight_run', 'ground_fight_idle_tricky',
                     'idle_to_far', 'idle_to_wall', 'attack_box', 'run_climb',
                     'spiderman_catapult_cance', 'spiderman_catapult_get', 'spiderman_catapult_shoot_start',
                     'wall_run_to_roof_down_run')): return 'combat/skill extras+transitions'
    return 'misc'

c = collections.Counter(cat(n) for n in unused)
print()
for k, v in c.most_common():
    print('  %3d  %s' % (v, k))

print()
print('swing clips still unmapped:', [n for n in unused if n.startswith('swing')])
misc = [n for n in unused if cat(n) == 'misc']
print('misc list (%d):' % len(misc), misc)
