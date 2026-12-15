import pygame
import pymunk
from random import random, uniform, choices
from math import sqrt, inf, sin, cos, pi, atan, exp
from ball import Hole, BallPair
from guard import Guard
from constants import *

CONCURRENT_ATTEMPTS = 50

WIDTH = 960
HEIGHT = 480

SPACE_DAMPING = 0.8
FPS = 30
INIT_W_SPEED = 300
INIT_W_T_ALIVE = 120

HOLES_OFFSET = 40
GUARD_WIDTH = 10

class Game():
  def __init__(self, width, height):
    self.gSeqs = []
    self.topScores = []
    self.topVelocities = []
    self.probabilities = []

    # Pygame
    self.size = (width, height)
    pygame.init()
    self.screen = pygame.display.set_mode(self.size)
    self.clock = pygame.time.Clock()
    self.running = True

    #Pymunk
    self.baseSpace = pymunk.Space()
    self.baseSpace.damping = SPACE_DAMPING
    self.guards = [Guard(self.baseSpace, self.screen, coords, i+1) for i, coords in enumerate(self.getGuardsCoords())]
    self.holes = [Hole(self.baseSpace, coords) for coords in self.getHolesCoords()]
    self.spaces = [self.baseSpace.copy() for _ in range(CONCURRENT_ATTEMPTS)]
    self.ballPairs = []

    balls_ids_offset = len(self.getGuardsCoords()) + 1
    for i in range(CONCURRENT_ATTEMPTS):
      # Create the Ball Pairs
      idW = i + balls_ids_offset
      idR = idW + CONCURRENT_ATTEMPTS
      wPos = (480, 240)
      rPos = (700, 240)

      wVelPolar = (INIT_W_SPEED, uniform(0, 2*pi))
      ballPair = BallPair(self.spaces[i], self.screen, INIT_W_T_ALIVE, wPos, idW, wVelPolar, rPos, idR)
      self.ballPairs.append(ballPair)
      
      self.spaces[i].on_collision(idW, idR, begin=ballPair.whiteHitRed)
      self.spaces[i].on_collision(idW, HOLES_ID, begin=ballPair.whiteWasPocketed)
      self.spaces[i].on_collision(idR, HOLES_ID, begin=ballPair.redWasPocketed)
      for guard in self.guards:
        self.spaces[i].on_collision(idW, guard.id, begin=ballPair.whiteHitGuard)

  def run(self):
    
    background = self.getBackground(self.size)
    holesCoords = self.getHolesCoords()

    while self.running:
      
      self.screen.blit(background)

      for event in pygame.event.get():
        if event.type == pygame.QUIT:
          self.running = False
          break

      for ballPair in self.ballPairs:

        if ballPair.isLive:
          ballPair.draw()
          ballPair.update(holesCoords)
        else:
          self.respawnAndMutate(ballPair)

      pygame.display.flip()
      [self.spaces[i].step(1 / FPS) for i in range(CONCURRENT_ATTEMPTS)]
      self.clock.tick(FPS)

    pygame.quit()

  
  def respawnAndMutate(self, ballPair):

    score = inf if ballPair.wasFoul else (1000 * ballPair.minDistWR + ballPair.minDistRH)

    score = 999999 if score == inf else score   # hack!
    
    if ballPair.whiteGSeq not in self.gSeqs:
      self.gSeqs.append(ballPair.whiteGSeq)
      self.topScores.append(score)
      self.topVelocities.append(ballPair.whiteVelPolar)
      self.probabilities.append(1 / score if score != 0 else 999999)

    else:
      index = self.gSeqs.index(ballPair.whiteGSeq)
      if score < self.topScores[index]:
        self.topScores[index] = score
        self.topVelocities[index] = ballPair.whiteVelPolar
        self.probabilities[index] = 1 / score if score != 0 else 999999

    # Choose a random velocity from self.topVelocities, based on topScores

    # 5% chance of doing a random shot
    if random() < 0.05:
      ballPair.reset((INIT_W_SPEED, uniform(0, 2*pi)), INIT_W_T_ALIVE)
      
    else:
      index = choices(range(len(self.topVelocities)), self.probabilities)[0]
      newVel = perturb(self.topVelocities[index], self.topScores[index] / 1000)
      maxTime = INIT_W_T_ALIVE if self.topScores[index] > 1000 else INIT_W_T_ALIVE*2
      ballPair.reset(newVel, maxTime)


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

def perturb(velocityPolar, var):
  return (velocityPolar[0], velocityPolar[1] + uniform(-var, var))




if __name__ == "__main__":
  game = Game(WIDTH, HEIGHT)
  game.run()