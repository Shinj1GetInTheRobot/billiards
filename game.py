import pygame
import pymunk
from random import random, uniform, choice
from math import sqrt, inf, sin, cos, pi, atan, exp
from ball import Hole, WhiteBall, RedBall
from guard import Guard
from constants import *

SPACE_DAMPING = 0.8
CONCURRENT_ATTEMPTS = 10
SPEED = 200

FPS = 30

HOLES_OFFSET = 40
GUARD_WIDTH = 10

class Game():
  def __init__(self, width, height):
    self.gSeqs = []
    self.topShots = []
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
    self.holes = [Hole(self.baseSpace, self.screen, coords) for coords in self.getHolesCoords()]

    self.spaces = [self.baseSpace.copy() for _ in range(CONCURRENT_ATTEMPTS)]

    self.whiteBalls = []
    self.redBalls = []
    center = (self.size[0] / 2, self.size[1] / 2)

    for i in range(CONCURRENT_ATTEMPTS):
      # Create the white balls
      balls_ids_offset = len(self.getGuardsCoords()) + 1
      idW = i + balls_ids_offset

      whiteBall = WhiteBall(self.spaces[i], self.screen, center, (SPEED, uniform(0, 2*pi)), idW)
      self.whiteBalls.append(whiteBall)

      # Create the red balls
      idR = idW + CONCURRENT_ATTEMPTS
      redBall = RedBall(self.spaces[i], self.screen, (700, center[1]), idR)
      self.redBalls.append(redBall)
        
      redBall.setPartner(whiteBall)
      whiteBall.setPartner(redBall)
      
      self.spaces[i].on_collision(idW, idR, begin=whiteBall.hitRed)
      self.spaces[i].on_collision(idW, HOLES_ID, begin=whiteBall.wasPocketed)
      self.spaces[i].on_collision(idR, HOLES_ID, begin=redBall.wasPocketed)
      for guard in self.guards:
        self.spaces[i].on_collision(idW, guard.id, begin=whiteBall.hitGuard)
        self.spaces[i].on_collision(idR, guard.id, begin=redBall.hitGuard)

    

  def run(self):
    
    background = self.getBackground(self.size)
    holesCoords = self.getHolesCoords()

   

    while self.running:
      
      self.screen.blit(background)
      for event in pygame.event.get():
        if event.type == pygame.QUIT:
          self.running = False
          break

      for redBall in self.redBalls:
        redBall.killIfTooSlow()
        redBall.draw()

      for whiteBall in self.whiteBalls:

        if whiteBall.alive:
          whiteBall.updateScore(holesCoords)
          whiteBall.killIfExpired()
          whiteBall.draw()
        else:
          if (whiteBall.score <= 0 and whiteBall.gSeq not in self.gSeqs):
            self.gSeqs.append(whiteBall.gSeq)
            self.topShots.append((whiteBall.score, whiteBall.velocityPolar))
          self.respawnAndMutate(whiteBall)

      pygame.display.flip()
      [self.spaces[i].step(1 / FPS) for i in range(CONCURRENT_ATTEMPTS)]
      self.clock.tick(FPS)


    pygame.quit()

  

  def respawnAndMutate(self, whiteBall):
    whiteBall.par.reset()

    print(f"self.gSeqs = {self.gSeqs}")
    print(f"self.topShots = {self.topShots}")

    p = 1 / (len(self.topShots) + 1)
    x = random()
    if x <= p:

      if whiteBall.score < 300:
        print("   -> get closer to red")
        whiteBall.reset(perturb(whiteBall.velocityPolar, whiteBall.score / 1000))
      else:
        print("   -> random")
        whiteBall.reset((SPEED, uniform(0, 2*pi)))
      
    else:
      print("   -> red close to hole")
      topShotVelocityPolar = perturb(choice(self.topShots)[1], exp(whiteBall.score))
      whiteBall.reset(topShotVelocityPolar)
      
    # print(f"bestWhite.score = {bestScore}")

    # for i in range(CONCURRENT_ATTEMPTS):
    #   self.redBalls[i].reset()

    #   # bestWhite not hit the red ball...
    #   if bestScore > 0:
    #     self.whiteBalls[i].reset(perturb(bestVelocity, bestScore * i * 0.001))
    #     continue

    #   # bestWhite did hit the red ball...
    #   else:
    #     self.whiteBalls[i].reset(perturb(bestVelocity, (-bestScore) * i * 0.000002))
    #     continue

  
    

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

def perturb(velocityPolar, var):
  return (velocityPolar[0], velocityPolar[1] + uniform(-var, var))