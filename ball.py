import pygame
import pymunk
from math import cos, sin
from constants import *

MAX_WHITE_GUARD_REBOUNDS = 2


class Hole():
  def __init__(self, space, pos):
    self.pos = pos
    self.rad = HOLES_RADIUS
    self.col = DARK_GREY
    self.body = pymunk.Body(body_type=pymunk.Body.STATIC)
    self.body.position = self.pos
    self.shape = pymunk.Circle(self.body, self.rad)
    self.shape.collision_type = HOLES_ID
    space.add(self.body, self.shape)


class DynamicBall():
  def __init__(self, space, pos, velPolar, id):
    self.id = id
    self.pos = pos
    self.rad = BALL_RADIUS
    self.reset(velPolar, space)
    
  def reset(self, velPolar, space):
    self.body = pymunk.Body(body_type=pymunk.Body.DYNAMIC)
    self.body.position = self.pos
    self.body.velocity = (velPolar[0]*cos(velPolar[1]), velPolar[0]*sin(velPolar[1]))
    self.shape = pymunk.Circle(self.body, self.rad)
    self.shape.collision_type = self.id
    self.shape.density = DENSITY
    self.shape.elasticity = ELASTICITY
    space.add(self.body, self.shape)
    self.alive = True

  def setPos(self, newPos):
    self.pos = newPos


class SolutionBallPair():
  def __init__(self, space, screen, wPos, wID, wVelPolar, rPos, rID):
    self.space = space
    self.screen = screen
    self.whiteVelPolar = wVelPolar
    self.maxTimeAlive = YES_WR_T_ALIVE
    self.red = DynamicBall(space, rPos, (0,0), rID)
    self.white = DynamicBall(space, wPos, wVelPolar, wID)
    self.isLive = True
    self.timeAlive = 0
    self.redAlive = True

  def reset(self):
    self.red.reset((0,0), self.space)
    self.white.reset(self.whiteVelPolar, self.space)
    self.isLive = True
    self.redAlive = True
    self.timeAlive = 0

  def update(self):
    if self.timeAlive > self.maxTimeAlive:
      self.die()
    else:
      self.timeAlive += 1

  def draw(self):
    whitePos = self.white.body.position
    pygame.draw.circle(self.screen, BLUE, whitePos, self.white.rad)
    if self.redAlive:
      redPos = self.red.body.position
      pygame.draw.circle(self.screen, GREEN, redPos, self.red.rad)
      pygame.draw.line(self.screen, YELLOW, whitePos, redPos)

  def whiteWasPocketed(self, arbiter, space, data):
    arbiter.process_collision = False
    self.wasFoul = True
    self.die()

  def redWasPocketed(self, arbiter, space, data):
    arbiter.process_collision = False
    self.redAlive = False
    self.space.add_post_step_callback(self.removeSafely, self.red.shape)

  def die(self):
    self.isLive = False
    self.space.add_post_step_callback(self.removeSafely, self.white.shape, self.red.shape)

  def removeSafely(self, *shapes):
    for shape in shapes:
      if shape in self.space.shapes:
        self.space.remove(shape.body, shape)



class BallPair():
  def __init__(self, space, screen, maxTimeAlive, wPos, wID, wVelPolar, rPos, rID, holesCoords):
    self.space = space
    self.screen = screen
    self.whiteVelPolar = wVelPolar
    self.maxTimeAlive = maxTimeAlive
    self.red = DynamicBall(space, rPos, (0,0), rID)
    self.white = DynamicBall(space, wPos, wVelPolar, wID)
    self.resetStats(holesCoords)

  def resetStats(self, holesCoords):
    self.isLive = True
    self.timeAlive = 0
    self.whiteGSeq = []
    self.minDistWR = self.getDistWR()
    self.minDistRH = self.getDistRH(holesCoords)
    self.wasFoul = False

  def reset(self, newVelPolar, newMaxTimeAlive, holesCoords):
    self.whiteVelPolar = newVelPolar
    self.maxTimeAlive = newMaxTimeAlive
    self.red.reset((0,0), self.space)
    self.white.reset(self.whiteVelPolar, self.space)
    self.resetStats(holesCoords)

  def getDistWR(self):
    return self.white.body.position.get_distance(self.red.body.position)

  def getDistRH(self, holesCoords):
    return min([self.red.body.position.get_distance(coords) for coords in holesCoords])

  def update(self, holesCoords):
    if self.minDistWR != 0:
      self.minDistWR = min(self.minDistWR, self.getDistWR())
    elif self.minDistRH != 0:
      self.minDistRH = min(self.minDistRH, self.getDistRH(holesCoords))

    if self.timeAlive > self.maxTimeAlive:
      self.die()
    else:
      self.timeAlive += 1

  def draw(self):
    whitePos = self.white.body.position
    pygame.draw.circle(self.screen, WHITE, whitePos, self.white.rad)
    if self.minDistRH > 0:
      redPos = self.red.body.position
      pygame.draw.circle(self.screen, RED, redPos, self.red.rad)
      # pygame.draw.line(self.screen, YELLOW, whitePos, redPos)

  def whiteWasPocketed(self, arbiter, space, data):
    arbiter.process_collision = False
    self.wasFoul = True
    self.die()

  def whiteHitGuard(self, arbiter, space, data):
    self.whiteGSeq.append(arbiter.shapes[1].collision_type)
    if len(self.whiteGSeq) > MAX_WHITE_GUARD_REBOUNDS and self.minDistWR > 0:
      self.die()

  def whiteHitRed(self, arbiter, space, data):
    self.minDistWR = 0

  def redWasPocketed(self, arbiter, space, data):
    arbiter.process_collision = False
    self.minDistRH = 0
    self.maxTimeAlive = YES_WR_T_ALIVE
    self.space.add_post_step_callback(self.removeSafely, self.red.shape)

  def die(self):
    self.isLive = False
    self.space.add_post_step_callback(self.removeSafely, self.white.shape, self.red.shape)

  def removeSafely(self, *shapes):
    for shape in shapes:
      if shape in self.space.shapes:
        self.space.remove(shape.body, shape)

  def setPos(self, posW, posR):
    self.white.setPos(posW)
    self.red.setPos(posR)