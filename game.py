import pygame
import pymunk
from random import randrange, uniform
from math import sqrt, inf, sin, cos
from ball import Hole, WhiteBall, RedBall
from guard import Guard
from constants import *

SPACE_DAMPING = 0.9
CONCURRENT_ATTEMPTS = 1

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
    center = (self.size[0] / 2, self.size[1] / 2)
    for i in range(CONCURRENT_ATTEMPTS):
      # Create the white balls
      idW = i + BALLS_IDS_OFFSET
      catgs = INIT_MASK << (i + 1)
      whiteVel = (200, (-CONCURRENT_ATTEMPTS + i*2 + 0.5) * 0.8 )
      whiteBall = WhiteBall(self.space, self.screen, center, whiteVel, idW, catgs)
      self.whiteBalls.append(whiteBall)
      self.space.on_collision(idW, HOLES_ID, begin=whiteBall.wasPocketed)
      self.space.on_collision(idW, GUARDS_ID, begin=whiteBall.hitGuard)

      # Create the red balls
      idR = idW + CONCURRENT_ATTEMPTS
      redBall = RedBall(self.space, self.screen, (800, center[1]), idR, catgs)
      self.redBalls.append(redBall)
      self.space.on_collision(idR, HOLES_ID, begin=redBall.wasPocketed)
      self.space.on_collision(idR, GUARDS_ID, begin=redBall.hitGuard)

      redBall.setPartner(whiteBall)
      whiteBall.setPartner(redBall)
      self.space.on_collision(idW, idR, begin=whiteBall.hitRed)

    self.guards = [Guard(self.space, self.screen, coords) for coords in self.getGuardsCoords()]
    self.holes = [Hole(self.space, self.screen, coords) for coords in self.getHolesCoords()]

  def run(self):

    background = self.getBackground(self.size)
    holesCoords = self.getHolesCoords()

    while self.running:

      while self.numRedBallsRemaining() > 0:
        
        self.screen.blit(background)
        for event in pygame.event.get():
          if event.type == pygame.QUIT:
            self.running = False
            break

        [redBall.draw() for redBall in self.redBalls]
        for whiteBall in self.whiteBalls:

          whiteBall.updateScore(holesCoords)
          whiteBall.draw()


        # [g.draw() for g in self.guards]
        # [h.draw() for h in self.holes]

        pygame.display.flip()
        self.space.step(1 / FPS)
        self.clock.tick(FPS)

      bestWhite = min(self.whiteBalls, key=lambda w: w.score)
      self.breedAndMutate(CONCURRENT_ATTEMPTS, bestWhite.velocity)


    pygame.quit()

  def breedAndMutate(self, pop, bestVelocity):
  
    for i in range(pop):

      # Reset the red balls
      [r.reset() for r in self.redBalls]

      # Breed the white balls
      for w in self.whiteBalls:
        w.reset(bestVelocity)



  def numRedBallsRemaining(self):
    return sum(1 for r in self.redBalls if r.alive)

  def numWhiteBallsRemaining(self):
    return sum(1 for w in self.whiteBalls if w.alive)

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

  