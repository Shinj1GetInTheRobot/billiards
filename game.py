import pygame
import pymunk
from math import sqrt
from ball import Ball
from guard import Guard

FPS = 30
HOLES_OFFSET = 40
HOLES_RADIUS = 20
GUARD_WIDTH = 10
BALL_RADIUS = 12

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


  def run(self):

    background = self.getBackground(self.size)

    whiteBall = Ball(self.space, self.screen, (400,200), BALL_RADIUS)
    # whiteBall.body.velocity = (200, 150)

    guards = []
    for guard in self.getGuardsCoords():
      guards.append(Guard(self.space, self.screen, guard))

    while self.running:
      self.screen.blit(background)
      for event in pygame.event.get():
        if event.type == pygame.QUIT:
          self.running = False
          break

      whiteBall.draw()
      [g.draw() for g in guards]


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
      pygame.draw.circle(background, (255,255,255), c, HOLES_RADIUS+5)

    x = HOLES_OFFSET - HOLES_RADIUS/sqrt(2)
    pygame.draw.rect(
      background, (0,110,0),
      pygame.Rect(x, x, self.size[0] - 2*x, self.size[1] - 2*x)
    )

    for c in self.getHolesCoords():
      pygame.draw.circle(background, (0,0,0), c, HOLES_RADIUS)
      pygame.draw.circle(background, (50,50,50), c, 2)

    # for guard in self.getGuardsCoords():
    #   pygame.draw.polygon(background, (0,255,0), guard)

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