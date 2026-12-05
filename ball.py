import pygame
import pymunk

class Ball():
  def __init__(self, space, screen, center, rad, col=(255,255,255), elasticity=1, density=1):
    self.body = pymunk.Body()
    self.body.position = center
    self.shape = pymunk.Circle(self.body, rad)
    self.shape.density = density
    self.shape.elasticity = elasticity
    self.col = col
    self.space = space
    self.space.add(self.body, self.shape)
    self.screen = screen

  def draw(self):
    pygame.draw.circle(self.screen, self.col, self.body.position, self.shape.radius)