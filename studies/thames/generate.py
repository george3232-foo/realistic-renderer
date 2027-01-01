from bridges import *
from camera import flights
import sys

materials()
flights()
river()
new_bridge()
old_bridge()
distant()
if "--bridge" not in sys.argv:
    from harbour import waterfront

    waterfront()
    if "--bank" not in sys.argv:
        from life import traffic

        traffic()
count = sum(len(a) for a, b in B.groups.values())
tris = sum(len(b) // 3 * len(B.instances.get(n, [1])) for (n, m), (a, b) in B.groups.items())
print("unique vertices", count, "triangles", tris, flush=True)
B.export("thames")
