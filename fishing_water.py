"""Fishing positions, water conditions, and fish behavior."""

SPOTS = {
    'reed': {
        'name': 'Bờ lau',
        'cue': 'Lá lau rung nhẹ, bọt khí nổi sát bờ. Cá nhỏ tìm chỗ nấp, cá trê thường lượn dưới chân lau.',
        'fish': frozenset({'minnow', 'tilapia', 'catfish', 'loach', 'barb'}),
    },
    'edge': {
        'name': 'Rìa dòng chảy',
        'cue': 'Gợn nước chạy chéo, thoáng thấy bóng cá. Cá chép và cá rô thường đợi thức ăn trôi tới.',
        'fish': frozenset({'carp', 'perch', 'koi', 'goby', 'silver', 'sunfish'}),
    },
}
DEPTHS = {
    'surface': {
        'name': 'Tầng mặt',
        'cue': 'Theo đàn cá nhỏ và ánh vảy gần mặt nước.',
        'fish': frozenset({'minnow', 'perch', 'goby', 'silver', 'sunfish', 'barb'}),
    },
    'bottom': {
        'name': 'Tầng đáy',
        'cue': 'Tìm những loài lục bùn hoặc trú trong bóng tối.',
        'fish': frozenset({'carp', 'catfish', 'eel', 'loach', 'gold'}),
    },
}
STREAM_SPOTS = {
    'eddy': {
        'name': 'Vũng sau đá',
        'cue': 'Bọt nước xoay chậm sau tảng đá. Cá chép, cá koi và cá trê hay trú ở đây.',
        'fish': frozenset({'carp', 'catfish', 'koi', 'whitefish'}),
    },
    'rapid': {
        'name': 'Luồng nước xiết',
        'cue': 'Vệt bọt trắng chạy thẳng. Cá hồi và cá hồi đốm thường đón mồi trong luồng này.',
        'fish': frozenset({'salmon', 'trout', 'brook', 'crystal', 'jade'}),
    },
}
STREAM_DEPTHS = {
    'surface': {
        'name': 'Tầng mặt',
        'cue': 'Tìm cá đón mồi nổi. Trong luồng xiết, dây chịu trọn sức dòng.',
        'fish': frozenset({'salmon', 'trout', 'brook', 'bass', 'koi'}),
    },
    'bottom': {
        'name': 'Tầng đáy',
        'cue': 'Tìm cá bám đá hoặc lục bùn. Tảng đá dưới đáy che bớt dòng chảy.',
        'fish': frozenset({'catfish', 'whitefish', 'jade', 'crystal', 'carp'}),
    },
}
WATER_MAPS = {'quiet': (SPOTS, DEPTHS), 'mist': (STREAM_SPOTS, STREAM_DEPTHS)}
CURRENT_PERIOD_MS = 20 * 60_000
CURRENTS = {
    'low': {'name': 'Dòng êm', 'force': 3},
    'steady': {'name': 'Dòng đều', 'force': 7},
    'high': {'name': 'Dòng dâng', 'force': 13},
}
PATTERNS = {
    'dash': {
        'name': 'Lao ngang',
        'hint': 'Cá đang bơi ngang mặt nước. Kéo thường ở vùng xanh để hạ độ căng nhanh.',
        'normal_relief': 22,
        'power_cost': None,
    },
    'dive': {
        'name': 'Lặn sâu',
        'hint': 'Cá đang ghì dây xuống đáy. Kéo mạnh tốn nhiều lực. Nhả dây nếu dây đã căng.',
        'normal_relief': 7,
        'power_cost': 45,
    },
    'turn': {
        'name': 'Đổi hướng',
        'hint': 'Cá vừa đổi hướng. Khi vào vùng xanh, kéo mạnh ít làm dây căng hơn.',
        'normal_relief': 15,
        'power_cost': 20,
    },
}
DIVE_SPECIES = frozenset({'carp', 'catfish', 'eel', 'loach', 'salmon', 'crystal'})
DASH_SPECIES = frozenset({'perch', 'goby', 'silver', 'sunfish', 'trout', 'brook', 'bass'})


def current_phase(now):
    step, _ = divmod(now, CURRENT_PERIOD_MS)
    phases = tuple(CURRENTS)
    current = phases[step % len(phases)]
    following = phases[(step + 1) % len(phases)]
    return current, following, (step + 1) * CURRENT_PERIOD_MS


def current_pressure(spot, depth, current):
    if not current or spot != 'rapid':
        return 0
    return max(0, CURRENTS[current]['force'] - (4 if depth == 'bottom' else 0))


def weight_at(lake, fish_id, weight, spot, depth, weather, current):
    if not spot or lake not in WATER_MAPS:
        return weight
    spots, depths = WATER_MAPS[lake]
    if spot not in spots:
        return weight
    if fish_id in spots[spot]['fish']:
        weight *= 2
        if weather == 'rain' and spot == 'reed':
            weight = weight * 5 // 4
        if spot == 'rapid' and current == 'high':
            weight = weight * 3 // 2
    if fish_id in depths[depth]['fish']:
        weight = weight * 3 // 2
    return weight


def water_state(lake, spot, depth, weather, now):
    if lake not in WATER_MAPS:
        return None
    lake_spots, lake_depths = WATER_MAPS[lake]
    current, following, ends_at = current_phase(now)
    spots = [
        {'id': key, 'name': place['name'],
         'cue': place['cue'] + (' Mưa nhẹ khiến những loài quanh lau hoạt động mạnh hơn.'
                                if key == 'reed' and weather == 'rain' else ''),
         'pressure': current_pressure(key, depth, current)}
        for key, place in lake_spots.items()
    ]
    depths = [{'id': key, 'name': place['name'], 'cue': place['cue']} for key, place in lake_depths.items()]
    tide = {'id': current, 'name': CURRENTS[current]['name'], 'next_name': CURRENTS[following]['name'],
            'ends_at': ends_at} if lake == 'mist' else None
    return {'spot': spot, 'depth': depth, 'spots': spots, 'depths': depths, 'current': tide}


def water_label(lake, spot, depth):
    spots, depths = WATER_MAPS.get(lake, ({}, {}))
    if spot in spots and depth in depths:
        return f"{spots[spot]['name']} · {depths[depth]['name']}"
    return None


def research_water_notes(fish_id, habitats):
    result = []
    for lake in habitats:
        if lake not in WATER_MAPS:
            continue
        spots, depths = WATER_MAPS[lake]
        result.append({
            'lake': lake,
            'spots': [place['name'] for place in spots.values() if fish_id in place['fish']],
            'depths': [place['name'] for place in depths.values() if fish_id in place['fish']],
        })
    return result


def fish_pattern(fish_id, progress):
    if fish_id in DIVE_SPECIES:
        sequence = ('dive', 'dash', 'turn')
    elif fish_id in DASH_SPECIES:
        sequence = ('dash', 'turn', 'dive')
    else:
        sequence = ('turn', 'dive', 'dash')
    key = sequence[progress % len(sequence)]
    return {'id': key, **PATTERNS[key]}
