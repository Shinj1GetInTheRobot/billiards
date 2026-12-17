import pygame
import pymunk
from random import uniform, choices, randrange
from math import sqrt, pi
from ball import Hole, BallPair, SolutionBallPair
from guard import Guard
from constants import *

CONCURRENT_ATTEMPTS = 30

STEPS_PER_FRAME = 4
STEP_CONST = 1 / 100

WIDTH = 960
HEIGHT = 480

SPACE_DAMPING = 0.8
FPS = 30

INIT_W_SPEED = 400
NO_WR_T_ALIVE = 120
YES_WR_T_ALIVE = 360
MAX_CONSECUTIVE_NON_IMPROVS = 50

HOLES_OFFSET = 40
GUARD_WIDTH = 10

class Game():
  def __init__(self, width, height):
    self.size = (width, height)
    self.reset(initialised=False)

    # Pygame
    self.size = (width, height)
    pygame.init()
    self.screen = pygame.display.set_mode(self.size)
    self.clock = pygame.time.Clock()
    self.running = True
    self.paused = False

    #Pymunk
    self.baseSpace = pymunk.Space()
    self.baseSpace.damping = SPACE_DAMPING
    self.holesCoords = self.getHolesCoords()
    self.guards = [Guard(self.baseSpace, self.screen, coords, i+1) for i, coords in enumerate(self.getGuardsCoords())]
    self.holes = [Hole(self.baseSpace, coords) for coords in self.holesCoords]
    self.spaces = [self.baseSpace.copy() for _ in range(CONCURRENT_ATTEMPTS)]
    self.balls_ids_offset = len(self.getGuardsCoords()) + 1
    
    self.ballPairs = []
    for i in range(CONCURRENT_ATTEMPTS):
      # Create the Ball Pairs
      idW = i + self.balls_ids_offset
      idR = idW + CONCURRENT_ATTEMPTS

      wVelPolar = (INIT_W_SPEED, uniform(0, 2*pi))


      ballPair = BallPair(self.spaces[i], self.screen, NO_WR_T_ALIVE, self.wPos, idW, wVelPolar, self.rPos, idR, self.holesCoords)
      self.ballPairs.append(ballPair)
      
      self.spaces[i].on_collision(idW, idR, separate=ballPair.whiteHitRed)
      self.spaces[i].on_collision(idW, HOLES_ID, begin=ballPair.whiteWasPocketed)
      self.spaces[i].on_collision(idR, HOLES_ID, begin=ballPair.redWasPocketed)
      for guard in self.guards:
        self.spaces[i].on_collision(idW, guard.id, begin=ballPair.whiteHitGuard)

  def reset(self, initialised=True):
    offset = HOLES_OFFSET + HOLES_RADIUS
    self.wPos = ( (randrange(offset, self.size[0] - offset), randrange(offset, self.size[1] - offset)) )
    self.rPos = ( (randrange(offset, self.size[0] - offset), randrange(offset, self.size[1] - offset)) )
    self.gSeqs = []
    self.topScores = []
    self.topVelocities = []
    self.probabilities = []
    self.consecutiveNonImprovements = []
    self.lockedGSeqs = []
    self.solutionBallPairs = []

    if initialised:
      for ballPair in self.ballPairs:
        if ballPair.isLive:
          ballPair.die()
        ballPair.setPos(self.wPos, self.rPos)
        ballPair.reset((INIT_W_SPEED, uniform(0, 2*pi)), NO_WR_T_ALIVE, self.holesCoords)

  def run(self):
    
    background = self.getBackground(self.size)
    while self.running:
      self.handleUserInput()

      if not self.paused:
        self.screen.blit(background)

        for ballPair in self.ballPairs:
          stepBallPair(ballPair)
          if ballPair.isLive:
            ballPair.draw()
            ballPair.update(self.holesCoords)
          else:
            self.respawnAndMutate(ballPair)

        for solutionPair in self.solutionBallPairs:
          stepBallPair(solutionPair)
          if solutionPair.isLive:
            solutionPair.draw()
            solutionPair.update()
          else:
            solutionPair.reset()
          
      pygame.display.flip()
      self.clock.tick(FPS)
    pygame.quit()

  def handleUserInput(self):
    for event in pygame.event.get():
      if event.type == pygame.QUIT:
        self.running = False
        break
      if event.type == pygame.KEYDOWN:
        if event.key == pygame.K_SPACE:
          self.paused = not self.paused
        elif event.key == pygame.K_r:
          offset = HOLES_OFFSET + HOLES_RADIUS
          self.wPos = ( randrange(offset, self.size[0] - offset), randrange(offset, self.size[1] - offset) )
          self.rPos = ( randrange(offset, self.size[0] - offset), randrange(offset, self.size[1] - offset) )
          self.reset()
        elif event.key == pygame.K_i:
          self.showDebug()
  
  def respawnAndMutate(self, ballPair):
    score = 999999 if ballPair.wasFoul else (1000 * ballPair.minDistWR + ballPair.minDistRH)
    gSeq = ballPair.whiteGSeq

    if gSeq not in self.lockedGSeqs:

      if gSeq not in self.gSeqs:            # Not seen this shot before

        if score == 0:                          # Miraculously went in
          self.lockedGSeqs.append(gSeq)
          self.createNewSolutionBallPair(ballPair.whiteVelPolar)

        else:                                   # Didn't go in -> record the shot
          self.gSeqs.append(gSeq)
          self.topScores.append(score)
          self.topVelocities.append(ballPair.whiteVelPolar)
          self.consecutiveNonImprovements.append(0)
          self.probabilities.append(1 / score)

      else:                                 # Have seen this shot before
        index = self.gSeqs.index(gSeq)

        if score == 0:
          self.lockedGSeqs.append(gSeq)
          self.deleteShotDataAt(index)
          self.createNewSolutionBallPair(ballPair.whiteVelPolar)

        elif score < self.topScores[index]:     # Didn't go in but best so far
          self.topScores[index] = score
          self.topVelocities[index] = ballPair.whiteVelPolar
          self.probabilities[index] = 1 / score
          self.consecutiveNonImprovements[index] = 0

                                                # No improvement for too long -> stop trying
        elif self.consecutiveNonImprovements[index] > MAX_CONSECUTIVE_NON_IMPROVS:
          self.lockedGSeqs.append(gSeq)
          self.deleteShotDataAt(index)

        else:
          self.consecutiveNonImprovements[index] += 1

    # Choose a random velocity from self.topVelocities, based on topScores

    if len(self.topScores) == 0:
      ballPair.reset((INIT_W_SPEED, uniform(0, 2*pi)), NO_WR_T_ALIVE, self.holesCoords)
      
    else:
      index = choices(range(len(self.topVelocities)), self.probabilities)[0]
      newVel = perturb(self.topVelocities[index], self.topScores[index] / 1000)
      maxTime = NO_WR_T_ALIVE if self.topScores[index] > 1000 else YES_WR_T_ALIVE
      ballPair.reset(newVel, maxTime, self.holesCoords)

  def createNewSolutionBallPair(self, solutionWVelPolar):
    idW = 2 * (CONCURRENT_ATTEMPTS + len(self.solutionBallPairs)) + self.balls_ids_offset
    idR = idW + 1
    newSpace = self.baseSpace.copy()
    solutionBallPair = SolutionBallPair(newSpace, self.screen, self.wPos, idW, solutionWVelPolar, self.rPos, idR)
    newSpace.on_collision(idW, HOLES_ID, begin=solutionBallPair.whiteWasPocketed)
    newSpace.on_collision(idR, HOLES_ID, begin=solutionBallPair.redWasPocketed)
    self.solutionBallPairs.append(solutionBallPair)

  def deleteShotDataAt(self, index):
    del self.gSeqs[index]
    del self.topScores[index]
    del self.topVelocities[index]
    del self.consecutiveNonImprovements[index]
    del self.probabilities[index]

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


  def showDebug(self):
    print(f"wPos = {self.wPos}, rPos = {self.rPos}")
    print(f"gSeqs = {self.gSeqs}")
    print(f"topScores = {[round(s) for s in self.topScores]}")
    print(f"consNonImprov = {self.consecutiveNonImprovements}")
    print(f"lockedGSeqs = {self.lockedGSeqs}")
    print(f"Solution pairs:")
    for sol in self.solutionBallPairs:
      print(f"   - {sol.whiteVelPolar}")
    print()
  

def perturb(velocityPolar, var):
  return (velocityPolar[0], velocityPolar[1] + uniform(-var, var))

def stepBallPair(ballPair):
    for _ in range(STEPS_PER_FRAME):
      ballPair.space.step(STEP_CONST)


if __name__ == "__main__":
  game = Game(WIDTH, HEIGHT)
  game.run()