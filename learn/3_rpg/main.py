import pygame
import asyncio
import logging

from functions import Character

logger = logging.getLogger("pygame")

pygame.init()

window = pygame.display.set_mode((300, 300))
clock = pygame.time.Clock()

character = Character("images/chain_armor_bandit", window.get_rect().center)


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
                logger.info(f"Taste: {taste}")

                character.next()

        # Blauer Hintergrund
        window.fill((50, 200, 50))

        character.draw(window)

        font = pygame.font.SysFont(None, 48)
        text_surface = font.render(str(character.current_frame), True, (255, 255, 255))
        window.blit(text_surface, (50, 50))

        font = pygame.font.SysFont(None, 48)
        text_surface = font.render(str(character.current_mode), True, (255, 255, 255))
        window.blit(text_surface, (50, 80))

        font = pygame.font.SysFont(None, 48)
        text_surface = font.render(str(character.orientation), True, (255, 255, 255))
        window.blit(text_surface, (50, 110))

        pygame.display.flip()
        await asyncio.sleep(0)  # required for pygbag

    pygame.quit()
    exit()


# This is the program entry point:
asyncio.run(main())
