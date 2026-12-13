import pygame
import pymunk
from math import inf
from random import randrange
from constants import *

MAX_WHITE_GUARD_REBOUNDS = 0
MAX_WHITE_RED_REBOUNDS = 1
MAX_RED_GUARD_REBOUNDS = 0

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
    self.shape.filter = pymunk.ShapeFilter(categories=INIT_MASK, mask=ALL_MASKS ^ INIT_MASK)


class DynamicBall(Ball):
  def __init__(self, space, screen, center, id, catgs, col, elasticity, density):
    super().__init__(space, screen, center, BALL_RADIUS, pymunk.Body.DYNAMIC, col)
    self.id = id
    self.catgs =  catgs
    self.density = density
    self.elasticity = elasticity
    self.resetDBStats()
    
  def resetDB(self):
    super().resetBall()
    self.resetDBStats()

  def resetDBStats(self):
    self.shape.collision_type = self.id
    self.shape.filter = pymunk.ShapeFilter(categories=self.catgs, mask=self.catgs | INIT_MASK)
    self.shape.density = self.density
    self.shape.elasticity = self.elasticity
    self.guardRebounds = 0

  def setPartner(self, partnerBall):
    self.par = partnerBall

  def removeSafely(self, space, shape):
    if shape in space.shapes:
      space.remove(shape.body, shape)

  def die(self, arbiter):
    self.alive = False
    arbiter.process_collision = False
    self.space.add_post_step_callback(self.removeSafely, self.shape)


class RedBall(DynamicBall):
  def __init__(self, space, screen, center, id, catgs, elasticity=ELASTICITY, density=DENSITY):
    super().__init__(space, screen, center, id, catgs, RED, elasticity, density)

  def reset(self):
    super().resetDB()

  def wasPocketed(self, arbiter, space, data):
    self.par.score = -inf
    super().die(arbiter)
    
  def hitGuard(self, arbiter, space, data):
    self.guardRebounds += 1
    if self.guardRebounds > MAX_RED_GUARD_REBOUNDS:
      super().die(arbiter)
    


class WhiteBall(DynamicBall):
  def __init__(self, space, screen, center, velocity, id, catgs, elasticity=ELASTICITY, density=DENSITY):
    super().__init__(space, screen, center, id, catgs, WHITE, elasticity, density)
    self.resetWBStats(velocity)

  def reset(self, newVelocity):

    print("Stats were:")
    print(f"   - redRebounds        = {self.redRebounds}")
    print(f"   - guardRebounds      = {self.guardRebounds}")
    print(f"   - par.guardRebounds  = {self.par.guardRebounds}")

    super().resetDB()
    self.resetWBStats(newVelocity)

  def resetWBStats(self, newVelocity):
    self.score = inf
    self.redRebounds = 0
    self.velocity = newVelocity
    self.body.velocity = newVelocity
    

  def updateScore(self, holesCoords):
    whitePos = self.body.position
    redPos = self.par.body.position

    # Has not hit red yet
    if self.redRebounds == 0:  
      self.score = min(self.score, whitePos.get_distance_squared(redPos))
      return

    # Has hit red!
    self.score = min(self.score, *([redPos.get_distance_squared(coords) for coords in holesCoords]))
    
  def wasPocketed(self, arbiter, space, data):
    self.score = inf
    self.die(arbiter)
    
  def hitGuard(self, arbiter, space, data):
    self.guardRebounds += 1
    if self.guardRebounds > MAX_WHITE_GUARD_REBOUNDS:
      self.die(arbiter)
      return

  def hitRed(self, arbiter, space, data):
    self.redRebounds += 1
    if self.redRebounds > MAX_WHITE_RED_REBOUNDS:
      self.die(arbiter)
      return
    self.score = 0

  def draw(self):
    super().draw()
    if self.par.alive:
      pygame.draw.line(self.screen, YELLOW, self.body.position, self.par.body.position)

  def die(self, arbiter):
    self.space.add_post_step_callback(self.removeSafely, self.par.shape)
    self.par.alive = False
    super().die(arbiter)


