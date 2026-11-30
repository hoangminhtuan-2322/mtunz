"""Fishing positions and fish behavior at Hồ Tĩnh Lặng."""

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
DIVE_SPECIES = frozenset({'carp', 'catfish', 'eel', 'loach'})
DASH_SPECIES = frozenset({'perch', 'goby', 'silver', 'sunfish'})


def weight_at(fish_id, weight, spot, depth, weather):
    if spot not in SPOTS:
        return weight
    if fish_id in SPOTS[spot]['fish']:
        weight *= 2
        if weather == 'rain' and spot == 'reed':
            weight = weight * 5 // 4
    if fish_id in DEPTHS[depth]['fish']:
        weight = weight * 3 // 2
    return weight


def water_state(spot, depth, weather):
    spots = [
        {'id': key, 'name': place['name'],
         'cue': place['cue'] + (' Mưa nhẹ khiến những loài quanh lau hoạt động mạnh hơn.'
                                if key == 'reed' and weather == 'rain' else '')}
        for key, place in SPOTS.items()
    ]
    depths = [{'id': key, 'name': place['name'], 'cue': place['cue']} for key, place in DEPTHS.items()]
    return {'spot': spot, 'depth': depth, 'spots': spots, 'depths': depths}


def water_label(spot, depth):
    if spot in SPOTS and depth in DEPTHS:
        return f"{SPOTS[spot]['name']} · {DEPTHS[depth]['name']}"
    return None


def fish_pattern(fish_id, progress):
    if fish_id in DIVE_SPECIES:
        sequence = ('dive', 'dash', 'turn')
    elif fish_id in DASH_SPECIES:
        sequence = ('dash', 'turn', 'dive')
    else:
        sequence = ('turn', 'dive', 'dash')
    key = sequence[progress % len(sequence)]
    return {'id': key, **PATTERNS[key]}
