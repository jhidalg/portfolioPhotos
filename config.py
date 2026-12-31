CAM_WIDTH = 320
CAM_HEIGHT = 240

WINDOW_W = 1000
WINDOW_H = 700

STABLE_FRAMES = 2  # number of consecutive detections required
DETECTION_INTERVAL = 8  # frames to skip between detection attempts
DEBUG_CONFIDENCE = True  # print and optionally show confidence

# Paths for UI images
HOME_SCREEN_PATH = "./pokemonHome.jpg"
POKEDEX_UI_PATH = "./Pokedex_Template.jpg"

POSITIONS = {
    "overview_start": (450, 400),
    "line_spacing": 70,
    "number": (200, 100),
    "name": (300, 100),
    "jp_name": (300, 140)
}