"""Interleaved replica search for layouts that pass the flat readers."""

import math
import random
import collections


TEMPERATURES = (0.6, 1.2, 2.4, 4.0, 8.0, 16.0, 32.0, 48.0)


#============================================
def dominates(a: tuple, b: tuple) -> bool:
	"""Maximize all objectives, requiring a strict gain in at least one."""
	return a != b and all(x >= y for x, y in zip(a, b))


#============================================
class Population:
	"""Keep readable trade-offs for crossover and swap neighboring temperatures."""

	def __init__(self, rng: random.Random, scores: dict, tiles: list, rings: dict) -> None:
		self.rng = rng
		self.scores = scores
		self.tiles = tiles
		self.rings = rings
		self.front = {}
		self.replicas = []
		self.parents = {}
		self.archive = []
		self.trials = collections.Counter()
		self.success = collections.Counter()

	def retain(self, ids: frozenset, gain: int) -> None:
		self.archive.append(ids)
		arcs = collections.Counter(self.rings[i] for i in ids if i in self.rings)
		objectives = (gain, -len(ids), -sum(self.tiles[i].width == self.tiles[i].height == 1 for i in ids),
			sum(n == 4 for n in arcs.values()), sum(min(self.tiles[i].width, self.tiles[i].height) >= 4
			for i in ids if i), len({self.tiles[i].part for i in ids}))
		if any(dominates(other, objectives) for other in self.front.values()):
			return
		self.front = {key: other for key, other in self.front.items() if not dominates(objectives, other)}
		self.front[ids] = objectives

	def start(self, turn: int) -> tuple:
		if not self.replicas:
			pool = list(dict.fromkeys(self.parents.values()))
			pool.extend(ids for ids in self.front if ids not in pool)
			pool = sorted(pool or self.scores, key=self.scores.get, reverse=True)
			self.replicas = [pool[i % len(pool)] for i in range(len(TEMPERATURES))]
		slot = turn % len(TEMPERATURES)
		if not slot and turn:
			for i, (cold, hot) in enumerate(zip(TEMPERATURES, TEMPERATURES[1:])):
				a, b = self.replicas[i:i + 2]
				log_ratio = (self.scores[b] - self.scores[a]) * (1 / cold - 1 / hot)
				if self.rng.random() < math.exp(min(0, log_ratio)):
					self.replicas[i:i + 2] = b, a
		methods = ('rebuild', 'swap', 'compact', 'ring', 'large')
		weights = [1 + 5 * (1 + self.success[m]) / (2 + self.trials[m]) for m in methods]
		method = self.rng.choices(methods, weights)[0]
		self.trials[method] += 1
		return slot, self.replicas[slot], TEMPERATURES[slot], method

	def accept(self, slot: int, method: str, ids: frozenset, gain: int) -> None:
		diff = gain - self.scores[self.replicas[slot]]
		if diff > 0:
			self.success[method] += 1
		if diff >= 0 or self.rng.random() < math.exp(diff / TEMPERATURES[slot]):
			self.replicas[slot] = ids


#============================================
def region(rng: random.Random, patch: tuple, boxes: list, occupied: dict,
		dots: dict, active: set) -> tuple:
	"""Rebuild the area around a new anchor with original dots."""
	y, x = rng.choice(boxes[patch[0]])
	radius = rng.randint(2, 5)
	area = {(row, col) for row in range(y - radius, y + radius + 1)
		for col in range(x - radius, x + radius + 1)}
	add = set(patch)
	reserved = {cell for i in add for cell in boxes[i]}
	drop = {j for cell in area | reserved for j in occupied.get(cell, ())}
	area.update(cell for j in drop for cell in boxes[j])
	add.update(dots[cell] for cell in area - reserved if cell in dots)
	return add - active, drop - add


#============================================
def window(rng: random.Random, side: int, start: int) -> set:
	"""Sample a block, strip, quadrant, disk or disconnected pair of squares."""
	shape = rng.choice(('row', 'column', 'square', 'rectangle', 'quarter', 'disk', 'pair'))
	size = rng.choice((4, 6, 8, 12))
	h = w = min(size, side)
	if shape == 'row':
		h, w = rng.randrange(1, side), side
	elif shape == 'column':
		h, w = side, rng.randrange(1, side)
	elif shape == 'rectangle':
		h, w = rng.randint(1, side), rng.randint(1, side)
	elif shape == 'quarter':
		h = w = side // 2
	area = set()
	for _ in range(2 if shape == 'pair' else 1):
		y = rng.choice((0, side - h)) if shape in ('quarter', 'row') else rng.randint(0, side - h)
		x = rng.choice((0, side - w)) if shape in ('quarter', 'column') else rng.randint(0, side - w)
		area.update((start + y + r, start + x + c) for r in range(h) for c in range(w)
			if shape != 'disk' or (2 * r + 1 - h) ** 2 + (2 * c + 1 - w) ** 2 <= w ** 2)
	return area


#============================================
def transplant(parent: frozenset, donor: frozenset, area: set, boxes: list,
		bars: set, limit: int, dots: dict) -> tuple:
	"""Move whole donor pieces and restore exposed boundary cells with original dots."""
	incoming = {i for i in donor if not area.isdisjoint(boxes[i])}
	reserved = {cell for i in incoming for cell in boxes[i]}
	cut = area | reserved
	drop = {i for i in parent if not cut.isdisjoint(boxes[i])}
	add = incoming - parent
	drop -= incoming
	# Keep existing inventory by splitting surplus incoming bars into original dots.
	excess = len((parent - drop | add) & bars) - limit
	split = set(sorted(add & bars)[:max(0, excess)])
	add -= split
	restore = {cell for i in drop for cell in boxes[i]} - cut
	restore.update(cell for i in split for cell in boxes[i])
	add.update(dots[cell] for cell in restore if cell in dots)
	return add - parent, drop - add


#============================================
def crossover(population: Population, slot: int, side: int, start: int, boxes: list,
		costs: list, bars: set, limit: int, dots: dict) -> list:
	"""Sample archived regions, including those from globally inferior parents."""
	rng = population.rng
	parent = population.replicas[slot]
	others = [ids for ids in population.archive if ids != parent]
	if not others:
		return []
	options = []
	for _ in range(8):
		other = rng.choice(others)
		area = window(rng, side, start)
		pair = []
		for a, b in ((parent, other), (other, parent)):
			add, drop = transplant(a, b, area, boxes, bars, limit, dots)
			pair.append((a, (add, drop)))
		if any(add or drop for _, (add, drop) in pair):
			options.append(pair)
	if not options:
		return []
	if rng.randrange(4) == 0:
		return rng.choice(options)

	def savings(pair: list) -> int:
		return max(sum(costs[i] for i in drop) - sum(costs[i] for i in add) for _, (add, drop) in pair)

	return max(options, key=savings)
