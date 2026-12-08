# Examples

The example scripts are development utilities; generated media is ignored by
git and is not part of the public repository.

```bash
PYTHONPATH=src python examples/m1_demo.py
PYTHONPATH=src python examples/m2_slice.py
```

`m1_demo.py` verifies the SVG scene/matrix core.  
`m2_slice.py` builds the five-asset 22-second vertical slice.  
`motion_quantum.py` demonstrates part-level assembly rather than whole-image rotation.

For a real paper:

```bash
loomsci_video make --arxiv 2612.06325 --out ./out
```
