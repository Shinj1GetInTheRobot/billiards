import pygame
import pymunk
from random import randrange
from math import sqrt, inf
from ball import WhiteBall, RedBall, Hole
from guard import Guard
from constants import *

SPACE_DAMPING = 1
CONCURRENT_ATTEMPTS = 2

FPS = 30
HOLES_OFFSET = 40
GUARD_WIDTH = 10

class Game():
  def __init__(self, width, height):
    # Pygame
    self.size = (width, height)
    pygame.init()
    self.screen = pygame.display.set_mode(self.size)
    self.clock = pygame.time.Clock()
    self.running = True

    #Pymunk
    self.space = pymunk.Space()
    self.space.damping = SPACE_DAMPING

    self.whiteBalls = []
    self.redBalls = []
    for i in range(CONCURRENT_ATTEMPTS):
      # Create the white balls
      id = i + BALLS_IDS_OFFSET
      catgs = INIT_MASK << (i + 1)
      whiteBall = WhiteBall(self.space, self.screen, (200 + ((i + 1) % 4)*50, 200), id, catgs)
      self.whiteBalls.append(whiteBall)
      self.space.on_collision(id, HOLES_ID, begin=whiteBall.wasPocketed)
      self.space.on_collision(id, GUARDS_ID, begin=whiteBall.hitGuard)

      # Create the red balls
      id += CONCURRENT_ATTEMPTS
      redBall = RedBall(self.space, self.screen, (200 + i*50, 400), id, catgs)
      self.redBalls.append(redBall)
      self.space.on_collision(id, HOLES_ID, begin=redBall.wasPocketed)
      self.space.on_collision(id, GUARDS_ID, begin=redBall.hitGuard)
      redBall.setPartner(whiteBall)
      whiteBall.setPartner(redBall)

    self.guards = [Guard(self.space, self.screen, coords) for coords in self.getGuardsCoords()]
    self.holes = [Hole(self.space, self.screen, coords) for coords in self.getHolesCoords()]

  def run(self):

    background = self.getBackground(self.size)

    while self.running:
      self.screen.blit(background)
      for event in pygame.event.get():
        if event.type == pygame.QUIT:
          self.running = False
          break

      [whiteBall.draw() for whiteBall in self.whiteBalls]
      [redBall.draw() for redBall in self.redBalls]
      # [g.draw() for g in self.guards]
      # [h.draw() for h in self.holes]

      pygame.display.flip()
      self.space.step(1 / FPS)
      self.clock.tick(FPS)

    pygame.quit()


  def getBackground(self, size):
    background = pygame.Surface(size)

    pygame.draw.rect(
      background, (90,25,0), 
      pygame.Rect(0, 0, *self.size),
      border_radius=50
    )
    
    for c in self.getHolesCoords():
      pygame.draw.circle(background, WHITE, c, HOLES_RADIUS+5)

    x = HOLES_OFFSET - HOLES_RADIUS/sqrt(2)
    pygame.draw.rect(
      background, (0,110,0),
      pygame.Rect(x, x, self.size[0] - 2*x, self.size[1] - 2*x)
    )

    for c in self.getHolesCoords():
      pygame.draw.circle(background, BLACK, c, HOLES_RADIUS)
      pygame.draw.circle(background, DARK_GREY, c, 2)

    for guard in self.getGuardsCoords():
      pygame.draw.polygon(background, GREEN, guard)

    return background


  def getHolesCoords(self):
    return [
      (HOLES_OFFSET, HOLES_OFFSET), 
      (self.size[0]/2, HOLES_OFFSET*3/4),
      (self.size[0] - HOLES_OFFSET, HOLES_OFFSET), 
      (HOLES_OFFSET, self.size[1] - HOLES_OFFSET), 
      (self.size[0]/2, self.size[1] - HOLES_OFFSET*3/4),
      (self.size[0] - HOLES_OFFSET, self.size[1] - HOLES_OFFSET),
    ]

  def getGuardsCoords(self):
    x = HOLES_OFFSET - HOLES_RADIUS/sqrt(2)
    y = HOLES_OFFSET + HOLES_RADIUS/sqrt(2)

    leftVertGuard = [(x,y), (x + GUARD_WIDTH, y + GUARD_WIDTH), (x + GUARD_WIDTH, self.size[1] - y - GUARD_WIDTH), (x, self.size[1] - y)]

    topLeftHorzGuard = [(y,x), (y + GUARD_WIDTH, x + GUARD_WIDTH), (self.size[0]/2 - HOLES_RADIUS, x + GUARD_WIDTH), (self.size[0]/2 - HOLES_RADIUS, x)]
    bottomLeftHorzGuard = self.reflectHorizontal(topLeftHorzGuard, self.size[1]/2)
    
    return [
      topLeftHorzGuard, self.reflectVertical(topLeftHorzGuard, self.size[0]/2), 
      bottomLeftHorzGuard, self.reflectVertical(bottomLeftHorzGuard, self.size[0]/2),
      leftVertGuard, self.reflectVertical(leftVertGuard, self.size[0]/2)
    ]


  def reflectVertical(self, poly, x):
    return [(2*x - a, b) for (a,b) in poly]

  def reflectHorizontal(self, poly, y):
    return [(a, 2*y - b) for (a,b) in poly]

  