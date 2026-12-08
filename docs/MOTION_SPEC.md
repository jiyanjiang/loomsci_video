# Motion QA

The first creative-scene pass moved whole assets. That is not enough: rotating a
finished illustration is decoration, not explanation.

## Required motion grammar

A shot must use at least one of:

```text
assemble      parts converge into a structure
separate      parts separate to reveal components
approach      an object moves toward a target with intent
align         relationship between two axes / objects becomes visible
dock          two parts meet at a port and lock
undock        a locked pair separates
lock          a contact becomes a stable state
orbit         an object or part follows a meaningful path
flow          particles / signal move along a path
pulse         a state propagates through a component
draw          a curve or graph is constructed
scan          a region is swept or compared
grow          bars / domains extend from a baseline
compare       two states are shown side by side
```

Whole-asset rotate, scale or jitter may support a shot, but cannot be the only
motion.

## Motion gates

- At least three beats: start -> transition -> reveal.
- The moving part must be identifiable (`asset_id` + `part_id`/pivot).
- The end state must reveal the claim, not merely return to the start.
- No text inside the asset; labels are rendered by the video layer.
- The shot must not be a static frame with a moving camera.
- Frame difference must be concentrated in the intended part.
- A part must not leave the frame or clip through a stage plate.

## Asset support

Tier A assets expose addressable parts and pivots. The renderer may animate:

```text
translate / rotate / scale around a pivot
opacity
staggered assembly
path following
```

The first proof is `examples/motion_quantum.py`: the dilution-refrigerator
plates and chip assemble as separate parts, instead of rotating the whole image.

## Docking example

A spacecraft docking shot is a useful test of the grammar:

```text
target station port (static)
spacecraft body (approach path)
solar panels (settle / flex)
docking port (align then lock)
contact pulse (state change)
```

The shot is not "rotate the spacecraft image". It is:

```text
approach -> align -> contact -> lock -> pulse
```

The final state must visibly differ from the start state.
