import pygame
import pymunk
from pm_util import toInt
from constants import *

ELASTICITY = 1

# Represents one of the guards on the table that the balls bounce off
# The guard is 3 line segments:
#   - a tiny diagonal one
#   - a long horizontal/vertical one
#   - a short vertical/horizontal one
# Construct this wil with Poly, as a list of 4 coordinates in that order
class Guard():

  def __init__(self, space, screen, poly, rad=1, elasticity=ELASTICITY):
    self.bodies = [pymunk.Body(body_type=pymunk.Body.STATIC) for i in range(3)]
    
    self.shapes = [pymunk.Segment(self.bodies[i], poly[i], poly[i+1], rad) for i in range(3)]
    for i in range(3):
      self.shapes[i].elasticity = elasticity
      self.shapes[i].filter = pymunk.ShapeFilter(categories=INIT_MASK, mask=ALL_MASKS ^ INIT_MASK)
    self.space = space
    self.space.add(*self.bodies, *self.shapes)
    self.screen = screen

  # For debugging purposes
  def draw(self):
    for i in range(3):
      pygame.draw.line(self.screen, BLUE, self.shapes[i].a, self.shapes[i].b, toInt(self.shapes[i].radius)*2)