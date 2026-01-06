import pygame
from pathlib import Path
from itertools import chain
from typing import Union, Tuple, Dict, Optional


ORIENTATION_MAPPING = {"UP": 0, "LEFT": 1, "RIGHT": 2, "DOWN": 3}
MODE_PAGE_MAPPING = {
    "ARMS_UP": list(range(0, 7)),
    "ARMS_DOWN": list(range(6, -1, -1)),
    "LANCE_OUT": list(range(7, 12)),
    "LANCE_USE": list(range(12, 16)),
    "LANCE_IN": list(range(11, 6, -1)),
    "WALK": list(range(16, 25)),
    "SWORD_OUT": list((1, 25)),
    "SWORD_USE": list(chain(range(26, 31), range(29, 25, -1))),
    "SWORD_IN": list((25, 1)),
    "BOW_OUT": list(range(31, 36)),
    "BOW_SHOOT": list(range(36, 41)),
    "BOW_RELOAD": list(range(41, 43)),
    "BOW_IN": list(range(25, 30, -1))
}


class Character:
    def __init__(
            self, 
            image_path: Union[str, Path], 
            position: Optional[Tuple] = (0, 0),
            size: Optional[Tuple] = None
        ):

        self.images = self.load_object_images(image_path, size)
        self.position = position

        self.current_mode = "WALK"
        self.current_frame = 0
        self.orientation = "UP"

    def load_object_images(
            self, 
            path: Union[str, Path], 
            size: Optional[Tuple] = None
        ) -> Dict[int, Dict[int, pygame.Surface]]:

        if not isinstance(path, Path):
            path = Path(path)

        images = {key: {} for key in ORIENTATION_MAPPING.values()}

        # Alle pngs im Verzeichnis
        for file in path.glob("*.png"):
            identifier = file.stem
            page, orient = identifier.split("_")
            page = int(page)
            orient = int(orient)

            obj = pygame.image.load(file)
            if size is not None:
                obj = pygame.transform.scale(obj, (50, 50))

            images[orient][page] = obj

        return images
    
    def set_mode(self, mode: str):

        if mode not in MODE_PAGE_MAPPING:
            raise ValueError(
                f"Mode {mode} does not exist! Choose from {list(MODE_PAGE_MAPPING)}"
            )
        
        self.current_mode = mode
        self.current_frame = 0

    def set_orientation(self, orientation: str):

        if orientation not in ORIENTATION_MAPPING:
            raise ValueError(f"Orientation must be in {list(ORIENTATION_MAPPING)}!")
        self.orientation = orientation
        self.current_frame = 0

    def get_image(self):

        mode_pages = MODE_PAGE_MAPPING[self.current_mode]
        page = mode_pages[self.current_frame]

        orientation = ORIENTATION_MAPPING[self.orientation]

        return self.images[orientation][page]

    def next(self):

        mode_pages = MODE_PAGE_MAPPING[self.current_mode]
        if len(mode_pages) > self.current_frame:
            self.current_frame += 1
        elif self.current_mode == "WALK":
            self.current_frame = 0

    def reset(self):
        self.current_frame = 0

    def draw(self, screen):
        image = self.get_image()
        rect = image.get_rect(topleft=self.position)

        screen.blit(image, self.rect)
