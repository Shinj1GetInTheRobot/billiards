import pygame
import pymunk
from math import inf, cos, sin
from constants import *

MAX_WHITE_GUARD_REBOUNDS = 2
MAX_WHITE_RED_REBOUNDS = 1
MAX_RED_GUARD_REBOUNDS = 0

MAX_TIMEOUT_HIT_RED = 100
MAX_TIMEOUT = 500

MIN_RED_VELOCITY = 5

class Ball():
  def __init__(self, space, screen, center, rad, body_type, col):
    self.bodyType = body_type
    self.center = center
    self.rad = rad
    self.space = space
    self.screen = screen
    self.col = col
    self.resetBall()
  
  def resetBall(self):
    self.body = pymunk.Body(body_type=self.bodyType)
    self.body.position = self.center
    self.shape = pymunk.Circle(self.body, self.rad)
    self.space.add(self.body, self.shape)
    self.alive = True

  def draw(self):
    if self.alive:
      pygame.draw.circle(self.screen, self.col, self.body.position, self.shape.radius)

class Hole(Ball):
  def __init__(self, space, screen, center):
    super().__init__(space, screen, center, HOLES_RADIUS, pymunk.Body.STATIC, DARK_GREY)
    self.shape.collision_type = HOLES_ID


class DynamicBall(Ball):
  def __init__(self, space, screen, center, id, col, elasticity, density):
    super().__init__(space, screen, center, BALL_RADIUS, pymunk.Body.DYNAMIC, col)
    self.id = id
    self.elasticity = elasticity
    self.density = density
    self.resetDBStats()
    
  def resetDB(self):
    super().resetBall()
    self.resetDBStats()

  def resetDBStats(self):
    self.shape.collision_type = self.id
    self.shape.density = self.density
    self.shape.elasticity = self.elasticity
    self.guardRebounds = 0

  def setPartner(self, partnerBall):
    self.par = partnerBall

  def removeSafely(self, space, shape):
    # print("removing shape")
    if shape in space.shapes:
      space.remove(shape.body, shape)

  def die(self):
    self.alive = False
    self.space.add_post_step_callback(self.removeSafely, self.shape)


class RedBall(DynamicBall):
  def __init__(self, space, screen, center, id, elasticity=ELASTICITY, density=DENSITY):
    super().__init__(space, screen, center, id, RED, elasticity, density)

  def killIfTooSlow(self):
    if self.par.redRebounds > 0 and self.body.velocity.length < MIN_RED_VELOCITY:
      super().die()

  def reset(self):
    super().resetDB()

  def wasPocketed(self, arbiter, space, data):
    # print("red was pocketed")
    self.par.score = -inf
    super().die()
    arbiter.process_collision = False
    return False
    
  def hitGuard(self, arbiter, space, data):
    # print("red hit guard")
    self.guardRebounds += 1
    if self.guardRebounds > MAX_RED_GUARD_REBOUNDS:
      self.par.die()
      return False
    return True
    


class WhiteBall(DynamicBall):
  def __init__(self, space, screen, center, velocityPolar, id, elasticity=ELASTICITY, density=DENSITY):
    super().__init__(space, screen, center, id, WHITE, elasticity, density)
    self.resetWBStats(velocityPolar)

  def reset(self, newVelocityPolar):
    super().resetDB()
    self.resetWBStats(newVelocityPolar)

  def resetWBStats(self, newVelocityPolar):
    self.gSeq = []
    self.redRebounds = 0
    self.velocityPolar = newVelocityPolar
    self.body.velocity = (cos(newVelocityPolar[1]) * newVelocityPolar[0], sin(newVelocityPolar[1]) * newVelocityPolar[0])
    self.score = inf
    self.timeAlive = 0
    
  def updateScore(self, holesCoords):
    whitePos = self.body.position
    redPos = self.par.body.position

    # Has not hit red yet
    if self.redRebounds == 0:  
      self.score = min(self.score, whitePos.get_distance(redPos))
      return

    # Has hit red!
    self.score = min(self.score, *([-1/redPos.get_distance(coords) for coords in holesCoords]))

  def killIfExpired(self):
    self.timeAlive += 1
    if (self.redRebounds == 0 and self.timeAlive > MAX_TIMEOUT_HIT_RED) or self.timeAlive > MAX_TIMEOUT:
      self.die()
      
    
  def wasPocketed(self, arbiter, space, data):
    # print("white was pocketed")
    self.score = inf
    self.die()
    arbiter.process_collision = False
    return False
    
  def hitGuard(self, arbiter, space, data):
    # print("white hit guard")
    self.guardRebounds += 1
    self.gSeq.append(arbiter.shapes[1].collision_type)
    if self.guardRebounds > MAX_WHITE_GUARD_REBOUNDS and self.redRebounds == 0:
      self.die()
      arbiter.process_collision = False
      return False
    return True

  def hitRed(self, arbiter, space, data):
    # print("white hit red")

    self.redRebounds += 1
    if self.redRebounds > MAX_WHITE_RED_REBOUNDS:
      self.die()
      arbiter.process_collision = False
      return False
    self.score = 0
    return True

  def draw(self):
    super().draw()
    if self.par.alive:
      pygame.draw.line(self.screen, YELLOW, self.body.position, self.par.body.position)

  def die(self):
    self.par.die()
    super().die()

