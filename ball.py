import pygame
import pymunk
from math import inf
from constants import *



class Ball():
  def __init__(self, space, screen, center, rad, body_type, col):
    self.body = pymunk.Body(body_type=body_type)
    self.body.position = center
    self.shape = pymunk.Circle(self.body, rad)
    self.space = space
    self.space.add(self.body, self.shape)
    self.screen = screen
    self.col = col
    self.alive = True

  def draw(self):
    if self.alive:
      pygame.draw.circle(self.screen, self.col, self.body.position, self.shape.radius)


class DynamicBall(Ball):
  def __init__(self, space, screen, center, id, catgs, col, elasticity=ELASTICITY, density=DENSITY):
    super().__init__(space, screen, center, BALL_RADIUS, pymunk.Body.DYNAMIC, col)
    self.shape.collision_type = id
    self.shape.filter = pymunk.ShapeFilter(categories=catgs, mask=catgs | INIT_MASK)
    self.shape.density = density
    self.shape.elasticity = elasticity

  def setPartner(self, partnerBall):
    self.par = partnerBall

  def removeSafely(self, space, shape):
    if shape in space.shapes:
      space.remove(shape.body, shape)


class RedBall(DynamicBall):
  def __init__(self, space, screen, center, id, catgs, elasticity=ELASTICITY, density=DENSITY):
    super().__init__(space, screen, center, id, catgs, RED, elasticity, density)

  def wasPocketed(self, arbiter, space, data):
    self.par.score = inf
    self.alive = False

    print("red pocketed!")
    space.add_post_step_callback(self.removeSafely, self.shape)
    return False
    
  def hitGuard(self, arbiter, space, data):
    print("red hit guard!")


class WhiteBall(DynamicBall):
  def __init__(self, space, screen, center, id, catgs, elasticity=ELASTICITY, density=DENSITY):
    super().__init__(space, screen, center, id, catgs, WHITE, elasticity, density)
    self.score = 0

  def wasPocketed(self, arbiter, space, data):
    self.score = -inf
    self.alive = False

    print("white pocketed!")
    space.add_post_step_callback(self.removeSafely, self.shape)
    space.add_post_step_callback(self.removeSafely, self.par.shape)

    return False
    
  def hitGuard(self, arbiter, space, data):
    print("white hit guard!")


class Hole(Ball):
  def __init__(self, space, screen, center):
    super().__init__(space, screen, center, HOLES_RADIUS, pymunk.Body.STATIC, DARK_GREY)
    self.shape.collision_type = HOLES_ID
    self.shape.filter = pymunk.ShapeFilter(categories=INIT_MASK, mask=ALL_MASKS ^ INIT_MASK)