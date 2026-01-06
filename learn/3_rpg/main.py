import pygame
import asyncio
import logging
from functions import Character

logger = logging.getLogger("pygame")

pygame.init()

window = pygame.display.set_mode((300, 300))
clock = pygame.time.Clock()

character = Character(image_path="images/chain_armor_bandit", position=window.get_rect().center)

async def main():
    """
    Pygame Tutorial 3: Auf einer Karte bewegen
    """

    run = True

    # Keine Taste gedrückt
    taste = ""

    while run:
        clock.tick(200)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            if event.type == pygame.KEYDOWN:
                # Get the name of the pressed key
                taste = pygame.key.name(event.key)
                #tastenwechsel = True
                logger.info(f"Taste: {taste}")

                character.next()

        # Blauer Hintergrund
        window.fill((20, 20, 100))

        character.draw()

        pygame.display.flip()
        await asyncio.sleep(0)  # required for pygbag

    pygame.quit()
    exit()


# This is the program entry point:
asyncio.run(main())
