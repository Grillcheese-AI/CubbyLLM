"""cubbyllm.snn -- the SNN input (order 0097, stage 1; H-S13): every input fires neurons first, and the router reads the
spikes. Off unless ``CB_SNN_INPUT`` is set.

  afferent  a sense's current (text: the word code W or the trunk's state T), 0053's GIF neurons, the record
  readout   the linear readout over a turn's spikes (facts or talk), its margin line, the saved file
  inlet     what the brain calls: fire on every input, put the record on the route, decide or fall back

Wired: WIRED (``brain_route.BrainRoute.route`` and the server's ``/ask``, under the flag).
"""
__wiring__ = "WIRED"
