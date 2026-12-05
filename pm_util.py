# Converts a float or tuple of floats to Ints
# Annoying technicality with pygame vs pymunk
def toInt(x):
  if isinstance(x, tuple):
    return int(x[0]), int(x[1])
  return int(x)